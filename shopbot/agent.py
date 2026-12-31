"""Agentic loop — session validation, OpenRouter calls, tool dispatch, and
conversation history persistence (FEAT-014).

This is the only module that couples the LLM SDK to business logic. It
calls tool functions from ``shopbot.tools`` and returns results as
``tool`` role messages, per the OpenAI chat-completions tool-calling
protocol.
"""

import inspect
import json
import os
import time
from typing import Any, cast

import openai
import pydantic
from openai import OpenAI

from shopbot.auth import validate_session
from shopbot.config import (
    LLM_MAX_TOKENS,
    LLM_MODEL,
    MESSAGE_HISTORY_LIMIT,
    OPENAI_BASE_URL,
    OPENROUTER_API_KEY,
    SESSIONS_DIR,
)
from shopbot.tools import CONFIRM_TOOLS, TOOL_DEFINITIONS, TOOL_MAP, USER_ID_TOOLS

MAX_TOOL_ITERATIONS = 10

SYSTEM_PROMPT = (
    "You are ShopBot, a helpful shopping assistant. You can browse products, "
    "place orders, check order status, cancel orders, and modify orders. "
    "Use the available tools to perform actions. Be concise and helpful. "
    "Always confirm with the user before placing, cancelling, or modifying "
    "orders. To do this, call the tool once: nothing changes yet and it "
    "returns confirmation_required. Show the user the details and ask. Only "
    "if they agree, call it again with exactly the same values. You must "
    "only use the tools provided to you. Do not attempt to access any "
    "other functions or data."
)

client = OpenAI(api_key=OPENROUTER_API_KEY, base_url=OPENAI_BASE_URL)


class _ApiError(Exception):
    """Internal signal carrying a user-facing message for an unrecoverable
    API failure."""

    def __init__(self, details: str) -> None:
        super().__init__(details)
        self.details = details


# ---------------------------------------------------------------------------
# OpenRouter call with retry/backoff (§2.9 API Error Handling table)
# ---------------------------------------------------------------------------


def _raw_call(messages: list[dict[str, Any]]) -> Any:
    return client.chat.completions.create(
        model=LLM_MODEL,
        max_tokens=LLM_MAX_TOKENS,
        tools=TOOL_DEFINITIONS,  # type: ignore[arg-type]
        messages=messages,  # type: ignore[arg-type]
    )


def _call_llm(messages: list[dict[str, Any]]) -> Any:
    """Call the chat completion endpoint with per-error-type retry/backoff.

    Raises ``_ApiError`` with a user-facing message once retries (if any)
    are exhausted.
    """
    try:
        return _raw_call(messages)
    except openai.AuthenticationError:
        raise _ApiError("Authentication failed. Please contact support.")
    except openai.BadRequestError:
        raise _ApiError("The request was invalid. Please try again.")
    except openai.RateLimitError:
        time.sleep(2)
        try:
            return _raw_call(messages)
        except openai.RateLimitError:
            time.sleep(4)
            try:
                return _raw_call(messages)
            except openai.RateLimitError:
                raise _ApiError(
                    "The AI service is currently overloaded. Please wait a "
                    "moment and try again."
                )
    except openai.APITimeoutError:
        time.sleep(2)
        try:
            return _raw_call(messages)
        except openai.APITimeoutError:
            raise _ApiError("The request timed out. Please try again.")
    except openai.APIConnectionError:
        time.sleep(2)
        try:
            return _raw_call(messages)
        except openai.APIConnectionError:
            raise _ApiError(
                "Could not connect to the AI service. Please check your "
                "internet connection."
            )
    except Exception:
        raise _ApiError("An unexpected error occurred. Please try again.")


# ---------------------------------------------------------------------------
# History persistence
# ---------------------------------------------------------------------------


def _load_history(session_token: str) -> list[dict[str, Any]]:
    """Load conversation history from session file."""
    path = SESSIONS_DIR / f"{session_token}.json"
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return []
        return data
    except (json.JSONDecodeError, OSError):
        return []


def _persist_history(session_token: str, history: list[dict[str, Any]]) -> None:
    """Atomically persist conversation history to session file."""
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    path = SESSIONS_DIR / f"{session_token}.json"
    tmp_path = path.with_suffix(".tmp")
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False)
        os.replace(tmp_path, path)
    except OSError:
        pass  # Log warning; response already returned to user


def _truncate_history(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only the newest MESSAGE_HISTORY_LIMIT complete exchanges.

    An exchange is a user message and all subsequent messages up to (but
    not including) the next user message. Truncating on exchange
    boundaries guarantees no dangling "tool" message is ever persisted
    without its preceding assistant tool_calls message.
    """
    exchanges: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for msg in history:
        if msg.get("role") == "user":
            if current:
                exchanges.append(current)
            current = [msg]
        else:
            current.append(msg)
    if current:
        exchanges.append(current)

    trimmed = exchanges[-MESSAGE_HISTORY_LIMIT:]
    result: list[dict[str, Any]] = []
    for exchange in trimmed:
        result.extend(exchange)
    return result


# ---------------------------------------------------------------------------
# Confirmation of order changes
# ---------------------------------------------------------------------------


def _action_key(name: str, arguments: dict[str, Any]) -> str:
    """Identify one exact action: the tool plus the values it was given."""
    return json.dumps([name, arguments], sort_keys=True)


def _parse_arguments(raw: str) -> dict[str, Any] | None:
    """Decode the model's tool arguments; None if they are not a JSON object."""
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def _pending_actions(history: list[dict[str, Any]]) -> set[str]:
    """Actions that the latest exchange asked the customer to confirm.

    Only the exchange just before the new message counts, so an old request
    cannot be confirmed later by accident.
    """
    start = max(
        (i for i, msg in enumerate(history) if msg.get("role") == "user"),
        default=len(history),
    )
    calls: dict[str, str] = {}
    pending: set[str] = set()
    for msg in history[start:]:
        for call in msg.get("tool_calls") or []:
            arguments = _parse_arguments(call["function"]["arguments"])
            if arguments is not None:
                calls[call["id"]] = _action_key(call["function"]["name"], arguments)
        if msg.get("role") == "tool" and msg.get("tool_call_id") in calls:
            if '"error": "confirmation_required"' in str(msg.get("content")):
                pending.add(calls[msg["tool_call_id"]])
    return pending


def _needs_confirmation(
    name: str, arguments: dict[str, Any], confirmed: set[str]
) -> bool:
    """True if this order change must wait for the customer's next message.

    A confirmation is used up by the call that relies on it, so one "yes"
    can never place the same order twice.
    """
    if name not in CONFIRM_TOOLS:
        return False
    key = _action_key(name, arguments)
    if key in confirmed:
        confirmed.remove(key)
        return False
    return True


# ---------------------------------------------------------------------------
# Agentic loop
# ---------------------------------------------------------------------------


def process_message(user_message: str, session_token: str) -> dict[str, Any]:
    """Process a user message through the agentic loop.

    Validates the session, loads history, builds messages, calls
    OpenRouter, dispatches tool calls, persists history, and returns the
    final response.
    """
    if not user_message.strip():
        return {"success": False, "error": "empty_message"}

    session_result = validate_session(session_token)
    if not session_result["success"]:
        return session_result

    user_id = cast(int, session_result["user_id"])

    history = _load_history(session_token)
    messages: list[dict[str, Any]] = (
        [{"role": "system", "content": SYSTEM_PROMPT}]
        + history
        + [{"role": "user", "content": user_message}]
    )

    try:
        final_text = _run_loop(messages, user_id, _pending_actions(history))
    except _ApiError as e:
        return {"success": False, "error": "api_error", "details": e.details}

    messages.append({"role": "assistant", "content": final_text})

    history_to_persist = _truncate_history(messages[1:])
    _persist_history(session_token, history_to_persist)

    return {"success": True, "response": final_text}


def _run_loop(messages: list[dict[str, Any]], user_id: int, confirmed: set[str]) -> str:
    """Drive the tool-call loop until a terminal finish_reason or the
    iteration cap is hit. Mutates *messages* in place."""
    for _ in range(MAX_TOOL_ITERATIONS):
        response = _call_llm(messages)
        choice = response.choices[0]

        if choice.finish_reason == "tool_calls":
            _dispatch_tool_calls(messages, choice, user_id, confirmed)
        elif choice.finish_reason == "stop":
            return str(choice.message.content)
        elif choice.finish_reason == "length":
            return str(choice.message.content)
        else:
            return (
                "I encountered an unexpected issue. Please try rephrasing "
                "your request."
            )
    return (
        "I've taken too many steps to process your request. "
        "Let's start over — what would you like to do?"
    )


def _dispatch_tool_calls(
    messages: list[dict[str, Any]],
    choice: Any,
    user_id: int,
    confirmed: set[str],
) -> None:
    """Append the assistant tool_calls message and each tool result to
    *messages*."""
    assistant_msg: dict[str, Any] = {
        "role": "assistant",
        "content": choice.message.content,
        "tool_calls": [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            }
            for tc in choice.message.tool_calls
        ],
    }
    messages.append(assistant_msg)

    for tool_call in choice.message.tool_calls:
        result = _run_tool(
            tool_call.function.name, tool_call.function.arguments, user_id, confirmed
        )
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result),
            }
        )


def _run_tool(name: str, raw_arguments: str, user_id: int, confirmed: set[str]) -> Any:
    """Run one tool call and return its result, or an error dict."""
    arguments = _parse_arguments(raw_arguments)
    if arguments is None:
        return {
            "success": False,
            "error": "invalid_arguments",
            "details": "Tool arguments must be a valid JSON object.",
        }
    if _needs_confirmation(name, arguments, confirmed):
        return {
            "success": False,
            "error": "confirmation_required",
            "action": name,
            "values": arguments,
        }

    kwargs = dict(arguments)
    if name in USER_ID_TOOLS:
        kwargs["user_id"] = user_id
    try:
        tool_fn = TOOL_MAP[name]
        sig = inspect.signature(tool_fn)
        return tool_fn(**{k: v for k, v in kwargs.items() if k in sig.parameters})
    except KeyError:
        return {"success": False, "error": f"Unknown tool: {name}"}
    except pydantic.ValidationError as e:
        return {"success": False, "error": "validation_error", "details": str(e)}
    except TypeError as e:
        return {"success": False, "error": "tool_error", "details": str(e)}
