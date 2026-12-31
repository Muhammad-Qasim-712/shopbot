"""Tests for FEAT-014: the agentic loop (process_message + helpers).

Covers AC-158 through AC-180 from ``docs/specs/Layer_2&3.md`` §7, plus §6.8.

TDD red-phase: ``shopbot.agent`` does not exist yet. Target symbols are
imported INSIDE each test (via the ``_agent`` helper) so the missing module
surfaces as a per-test FAILURE (not a collection error, not a skip). All
OpenAI/OpenRouter calls are mocked at the boundary (``shopbot.agent.client``);
no real API call is ever made.
"""

import json
import os
import sys
from types import SimpleNamespace
from unittest import mock

import httpx
import openai
import pytest

# Ensure config can import
os.environ.setdefault("OPENROUTER_API_KEY", "test-key-for-tests")
if "shopbot.config" in sys.modules:
    del sys.modules["shopbot.config"]


TOKEN = "11111111-1111-4111-8111-111111111111"


def _agent():
    """Import the agent entry points from shopbot.agent (fail loudly if absent)."""
    try:
        from shopbot.agent import (
            process_message,
            _load_history,
            _persist_history,
        )
    except ImportError:
        pytest.fail("shopbot.agent not implemented yet")
    return process_message, _load_history, _persist_history


# ---------------------------------------------------------------------------
# Fake OpenAI response builders (mirror response.choices[0].message shape)
# ---------------------------------------------------------------------------


def _stop_response(content="Here you go."):
    msg = SimpleNamespace(content=content, tool_calls=None)
    choice = SimpleNamespace(finish_reason="stop", message=msg)
    return SimpleNamespace(choices=[choice])


def _length_response(content="partial response cut off"):
    msg = SimpleNamespace(content=content, tool_calls=None)
    choice = SimpleNamespace(finish_reason="length", message=msg)
    return SimpleNamespace(choices=[choice])


def _tool_call_response(name, arguments, call_id="call_1"):
    fn = SimpleNamespace(name=name, arguments=json.dumps(arguments))
    tool_call = SimpleNamespace(id=call_id, function=fn)
    msg = SimpleNamespace(content=None, tool_calls=[tool_call])
    choice = SimpleNamespace(finish_reason="tool_calls", message=msg)
    return SimpleNamespace(choices=[choice])


# ---------------------------------------------------------------------------
# openai exception builders (real types so `except openai.X` matches)
# ---------------------------------------------------------------------------

_REQ = httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions")


def _timeout_error():
    return openai.APITimeoutError(_REQ)


def _connection_error():
    return openai.APIConnectionError(message="connection failed", request=_REQ)


def _rate_limit_error():
    resp = httpx.Response(429, request=_REQ)
    return openai.RateLimitError("rate limited", response=resp, body=None)


def _auth_error():
    resp = httpx.Response(401, request=_REQ)
    return openai.AuthenticationError("bad key", response=resp, body=None)


def _valid_session(user_id=42):
    return mock.patch(
        "shopbot.agent.validate_session",
        return_value={"success": True, "user_id": user_id},
    )


# ---------------------------------------------------------------------------
# Basic responses & session guards — AC-158..AC-161
# ---------------------------------------------------------------------------


class TestProcessMessageBasics:
    """AC-158 through AC-161: entry-point guards and happy path."""

    def test_process_message_basic_response(self, temp_sessions_dir):
        # AC-158: valid session, no tool calls -> success + string response
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.return_value = _stop_response("Hi!")
            # Act
            result = process_message("hello", TOKEN)
        # Assert
        assert result["success"] is True
        assert isinstance(result["response"], str)

    @pytest.mark.parametrize("empty", ["", "   ", "\n\t"])
    def test_process_message_empty_input(self, empty):
        # AC-159: empty/whitespace message -> empty_message, no API call
        # Arrange
        process_message, _, _ = _agent()
        with (
            mock.patch("shopbot.agent.validate_session") as vs,
            mock.patch("shopbot.agent.client") as client,
        ):
            # Act
            result = process_message(empty, TOKEN)
        # Assert
        assert result["success"] is False
        assert result["error"] == "empty_message"
        vs.assert_not_called()
        client.chat.completions.create.assert_not_called()

    def test_process_message_session_expired(self):
        # AC-160: expired token -> session_expired propagated
        # Arrange
        process_message, _, _ = _agent()
        with (
            mock.patch(
                "shopbot.agent.validate_session",
                return_value={"success": False, "error": "session_expired"},
            ),
            mock.patch("shopbot.agent.client") as client,
        ):
            # Act
            result = process_message("hi", TOKEN)
        # Assert
        assert result["success"] is False
        assert result["error"] == "session_expired"
        client.chat.completions.create.assert_not_called()

    def test_process_message_session_not_found(self):
        # AC-161: invalid token -> session_not_found propagated
        # Arrange
        process_message, _, _ = _agent()
        with (
            mock.patch(
                "shopbot.agent.validate_session",
                return_value={"success": False, "error": "session_not_found"},
            ),
            mock.patch("shopbot.agent.client"),
        ):
            # Act
            result = process_message("hi", TOKEN)
        # Assert
        assert result["success"] is False
        assert result["error"] == "session_not_found"


# ---------------------------------------------------------------------------
# Tool dispatch — AC-162..AC-167
# ---------------------------------------------------------------------------


class TestToolDispatch:
    """AC-162 through AC-167: tool routing, user_id injection, loop control."""

    def test_tool_dispatch_correct_function(self, temp_sessions_dir):
        # AC-162: list_products tool_call routes to list_products()
        # Arrange
        process_message, _, _ = _agent()
        called = {"n": 0}

        def fake_list_products():
            called["n"] += 1
            return []

        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch.dict(
                "shopbot.agent.TOOL_MAP", {"list_products": fake_list_products}
            ),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = [
                _tool_call_response("list_products", {}),
                _stop_response("Here are the products."),
            ]
            # Act
            process_message("what do you have", TOKEN)
        # Assert
        assert called["n"] == 1

    def test_tool_dispatch_user_id_injected(self, temp_sessions_dir):
        # AC-163: place_order receives the session user_id (not from the LLM)
        # Arrange
        process_message, _, _ = _agent()
        recorded = {}

        def fake_place_order(product_id, quantity, user_id):
            recorded.update(product_id=product_id, quantity=quantity, user_id=user_id)
            return {"success": True, "order_id": 7}

        with (
            _valid_session(user_id=42),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch.dict(
                "shopbot.agent.TOOL_MAP", {"place_order": fake_place_order}
            ),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = [
                _tool_call_response("place_order", {"product_id": 1, "quantity": 2}),
                _stop_response("Shall I place it?"),
                _tool_call_response("place_order", {"product_id": 1, "quantity": 2}),
                _stop_response("Order placed."),
            ]
            # Act — order changes run only after the customer replies
            process_message("order 2 mice", TOKEN)
            process_message("yes", TOKEN)
        # Assert
        assert recorded == {"product_id": 1, "quantity": 2, "user_id": 42}

    def test_unknown_tool_in_api_response(self, temp_sessions_dir):
        # AC-164: unknown tool name -> tool result contains "Unknown tool"
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = [
                _tool_call_response("invalid_tool_name", {}),
                _stop_response("Sorry."),
            ]
            # Act
            process_message("do something weird", TOKEN)
        # Assert — inspect the tool result appended before the second call
        second_call_messages = client.chat.completions.create.call_args_list[1].kwargs[
            "messages"
        ]
        tool_msgs = [m for m in second_call_messages if m.get("role") == "tool"]
        assert tool_msgs
        assert "Unknown tool" in tool_msgs[-1]["content"]

    def test_loop_terminates_on_stop(self, temp_sessions_dir):
        # AC-165: finish_reason "stop" -> single API call, response returned
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.return_value = _stop_response("Done.")
            # Act
            result = process_message("hi", TOKEN)
        # Assert
        assert result["success"] is True
        assert client.chat.completions.create.call_count == 1

    def test_loop_terminates_on_length(self, temp_sessions_dir):
        # AC-166: finish_reason "length" -> partial response, no error
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.return_value = _length_response(
                "partial answer"
            )
            # Act
            result = process_message("tell me everything", TOKEN)
        # Assert
        assert result["success"] is True
        assert "response" in result
        assert "partial answer" in result["response"]

    def test_loop_max_iterations_guard(self, temp_sessions_dir):
        # AC-167: perpetual tool_calls -> fallback after MAX_TOOL_ITERATIONS
        # Arrange
        process_message, _, _ = _agent()

        def fake_list_products():
            return []

        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch.dict(
                "shopbot.agent.TOOL_MAP", {"list_products": fake_list_products}
            ),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = (
                lambda *a, **k: _tool_call_response("list_products", {})
            )
            # Act
            result = process_message("loop forever", TOKEN)
        # Assert
        assert "too many steps" in result["response"].lower()


# ---------------------------------------------------------------------------
# History persistence & loading — AC-168..AC-171
# ---------------------------------------------------------------------------


class TestHistory:
    """AC-168 through AC-171: session-file persistence, loading, truncation."""

    def test_history_persistence(self, temp_sessions_dir):
        # AC-168: after a successful call the session file exists and is JSON
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.return_value = _stop_response("Saved.")
            # Act
            process_message("remember this", TOKEN)
        # Assert
        session_file = temp_sessions_dir / f"{TOKEN}.json"
        assert session_file.exists()
        data = json.loads(session_file.read_text(encoding="utf-8"))
        assert isinstance(data, list)

    def test_history_loaded_on_subsequent_call(self, temp_sessions_dir):
        # AC-169: a pre-existing history file is included in the next API call
        # Arrange
        process_message, _, _ = _agent()
        session_file = temp_sessions_dir / f"{TOKEN}.json"
        prior = [
            {"role": "user", "content": "earlier question"},
            {"role": "assistant", "content": "earlier answer"},
        ]
        session_file.write_text(json.dumps(prior), encoding="utf-8")

        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.return_value = _stop_response("ok")
            # Act
            process_message("follow up", TOKEN)
        # Assert
        sent_messages = client.chat.completions.create.call_args.kwargs["messages"]
        contents = [m.get("content") for m in sent_messages]
        assert "earlier question" in contents
        assert "earlier answer" in contents

    def test_history_truncation(self, temp_sessions_dir):
        # AC-170: history exceeding MESSAGE_HISTORY_LIMIT is truncated
        # Arrange
        process_message, _, _ = _agent()
        session_file = temp_sessions_dir / f"{TOKEN}.json"
        prior = []
        for i in range(25):
            prior.append({"role": "user", "content": f"msg {i}"})
            prior.append({"role": "assistant", "content": f"reply {i}"})
        session_file.write_text(json.dumps(prior), encoding="utf-8")

        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.return_value = _stop_response("ok")
            # Act
            process_message("newest", TOKEN)
        # Assert — no more than MESSAGE_HISTORY_LIMIT (20) user-led exchanges kept
        persisted = json.loads(session_file.read_text(encoding="utf-8"))
        user_turns = [m for m in persisted if m.get("role") == "user"]
        assert len(user_turns) <= 20

    def test_corrupted_session_file_starts_fresh(self, temp_sessions_dir):
        # AC-171: invalid JSON in the session file -> _load_history returns []
        # Arrange
        process_message, _load_history, _ = _agent()
        session_file = temp_sessions_dir / f"{TOKEN}.json"
        session_file.write_text("{ this is not valid json ][", encoding="utf-8")

        with mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir):
            # Act
            history = _load_history(TOKEN)
        # Assert
        assert history == []


# ---------------------------------------------------------------------------
# API error handling — AC-172..AC-177
# ---------------------------------------------------------------------------


class TestApiErrorHandling:
    """AC-172 through AC-177: retry/backoff behavior for API failures."""

    def test_api_timeout_retry_success(self, temp_sessions_dir):
        # AC-172: first call times out, retry succeeds
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("time.sleep"),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = [
                _timeout_error(),
                _stop_response("recovered"),
            ]
            # Act
            result = process_message("hi", TOKEN)
        # Assert
        assert result["success"] is True

    def test_api_timeout_retry_failure(self, temp_sessions_dir):
        # AC-173: both calls time out -> api_error
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("time.sleep"),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = [
                _timeout_error(),
                _timeout_error(),
            ]
            # Act
            result = process_message("hi", TOKEN)
        # Assert
        assert result["success"] is False
        assert result["error"] == "api_error"

    def test_api_rate_limit_backoff(self, temp_sessions_dir):
        # AC-174: 429 then success -> response returned after backoff
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("time.sleep"),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = [
                _rate_limit_error(),
                _stop_response("ok after backoff"),
            ]
            # Act
            result = process_message("hi", TOKEN)
        # Assert
        assert result["success"] is True

    def test_api_rate_limit_exhausted(self, temp_sessions_dir):
        # AC-175: three consecutive 429s -> api_error
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("time.sleep"),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = [
                _rate_limit_error(),
                _rate_limit_error(),
                _rate_limit_error(),
            ]
            # Act
            result = process_message("hi", TOKEN)
        # Assert
        assert result["success"] is False
        assert result["error"] == "api_error"

    def test_api_auth_error_no_retry(self, temp_sessions_dir):
        # AC-176: 401 -> immediate api_error, exactly one API call
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("time.sleep"),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = _auth_error()
            # Act
            result = process_message("hi", TOKEN)
        # Assert
        assert result["success"] is False
        assert result["error"] == "api_error"
        assert client.chat.completions.create.call_count == 1

    def test_api_connection_error(self, temp_sessions_dir):
        # AC-177: connection fails twice -> api_error
        # Arrange
        process_message, _, _ = _agent()
        with (
            _valid_session(),
            mock.patch("time.sleep"),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = [
                _connection_error(),
                _connection_error(),
            ]
            # Act
            result = process_message("hi", TOKEN)
        # Assert
        assert result["success"] is False
        assert result["error"] == "api_error"


# ---------------------------------------------------------------------------
# Persistence robustness & structural guarantees — AC-178..AC-180
# ---------------------------------------------------------------------------


class TestPersistenceRobustness:
    """AC-178 through AC-180: atomic writes, JSON tool results, prompt safety."""

    def test_atomic_session_file_write(self, temp_sessions_dir):
        # AC-178: a failure before os.replace leaves the original file intact
        # and does not raise.
        # Arrange
        process_message, _, _persist_history = _agent()
        session_file = temp_sessions_dir / f"{TOKEN}.json"
        original = [{"role": "user", "content": "original content"}]
        session_file.write_text(json.dumps(original), encoding="utf-8")

        with (
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.os.replace", side_effect=OSError("disk full")),
        ):
            # Act — must swallow the OSError, not propagate
            _persist_history(TOKEN, [{"role": "user", "content": "new content"}])
        # Assert — original file untouched
        assert json.loads(session_file.read_text(encoding="utf-8")) == original

    def test_tool_result_appended_as_json_string(self, temp_sessions_dir):
        # AC-179: tool results are appended as serialized JSON strings
        # Arrange
        process_message, _, _ = _agent()

        def fake_list_products():
            return [{"id": 1, "name": "Wireless Mouse"}]

        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch.dict(
                "shopbot.agent.TOOL_MAP", {"list_products": fake_list_products}
            ),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.side_effect = [
                _tool_call_response("list_products", {}),
                _stop_response("Here are the products."),
            ]
            # Act
            process_message("list please", TOKEN)
        # Assert — the tool message content is a JSON-decodable string
        second_call_messages = client.chat.completions.create.call_args_list[1].kwargs[
            "messages"
        ]
        tool_msgs = [m for m in second_call_messages if m.get("role") == "tool"]
        assert tool_msgs
        assert isinstance(tool_msgs[-1]["content"], str)
        json.loads(tool_msgs[-1]["content"])  # must be valid JSON

    def test_system_prompt_not_leaked(self, temp_sessions_dir):
        # AC-180: the user message is sent as a separate "user" role entry and
        # is never concatenated into the system prompt.
        # Arrange
        process_message, _, _ = _agent()
        secret = "INJECTED-USER-PAYLOAD-9x7"
        with (
            _valid_session(),
            mock.patch("shopbot.agent.SESSIONS_DIR", temp_sessions_dir),
            mock.patch("shopbot.agent.client") as client,
        ):
            client.chat.completions.create.return_value = _stop_response("ok")
            # Act
            process_message(secret, TOKEN)
        # Assert
        sent_messages = client.chat.completions.create.call_args.kwargs["messages"]
        system_msgs = [m for m in sent_messages if m.get("role") == "system"]
        user_msgs = [m for m in sent_messages if m.get("role") == "user"]
        assert system_msgs
        assert all(secret not in (m.get("content") or "") for m in system_msgs)
        assert any(secret == m.get("content") for m in user_msgs)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
