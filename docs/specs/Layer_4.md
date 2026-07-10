# Layer 4: User-Facing CLI Interface Specification

**Features Covered:** FEAT-015 (CLI Entry Point & Command Dispatch), FEAT-016 (REPL Chat Loop)

**Layer Dependencies:** FEAT-004-014 (Authentication, Products, Orders, LLM Integration)

---

## 1. Goal

Layer 4 transforms ShopBot from a headless service into an interactive command-line application. It provides the user-facing entry point (`main.py`) with three subcommands (`register`, `login`, `chat`), implements session token file persistence, and supplies the interactive REPL loop within the `chat` command where users converse with the shopping assistant. Layer 4 sits at the IO boundary: it translates user terminal input into service-layer calls, handles session management transparently, streams/displays LLM responses, and gracefully handles interruption (Ctrl+C). No business logic lives here — it is purely CLI orchestration atop Layers 1-3.

---

## 2. Functional Requirements

### 2.1 CLI Framework & Structure

The CLI is built with `click` (command-line interface toolkit). The entry point is `shopbot/main.py`, invoked as `python -m shopbot <command>` or via a future `shopbot` script entry point.

#### 2.1.1 Entry Point: `main()`

```python
@click.group()
def main() -> None:
    """ShopBot — AI Shopping Assistant CLI.

    Register a new account, log in, or start an interactive shopping session.
    """
    pass
```

**Behavior:**
- Displays brief help text when invoked with no arguments: prints group help via `click` default.
- Invokes `python -m shopbot --help` to show all subcommands.
- All subcommands inherit the entry point group.

---

#### 2.1.2 Subcommand: `register`

```python
@main.command()
@click.option("--username", prompt="Username", help="Alphanumeric, 3-32 chars")
@click.option("--password", prompt=True, hide_input=True, help="Minimum 8 chars")
def register(username: str, password: str) -> None:
    """Register a new account.

    Prompts for username and password if not provided via options.
    Password input is hidden (terminal echo disabled).
    """
    pass
```

**Behavior:**
1. If `--username` is not provided via CLI flag, `click.prompt()` is invoked to request it interactively.
2. If `--password` is not provided via CLI flag, `click.prompt()` with `hide_input=True` requests it (password is not echoed to terminal).
3. Call `register_user(username, password)` from `shopbot.auth`.
4. **On success:**
   - Print: `"✓ Account created successfully. Username: {username}"`
   - Exit code 0.
5. **On failure** (`success=False`):
   - Print error message based on error code:
     - `"invalid_username"` → `"Error: Username must be 3-32 alphanumeric characters."`
     - `"invalid_password"` → `"Error: Password must be at least 8 characters and not a common pattern."`
     - `"username_taken"` → `"Error: Username {username} is already taken."`
   - Exit code 1.

**Signal Handling:**
- If user presses **Ctrl+C during prompts** (before `register_user` is called), `click.prompt()` raises `KeyboardInterrupt`, which propagates to Click's error handler.
- Click displays: `"Aborted."` and exits with code 1 (standard Click behavior).
- **No custom handler needed** — Click handles this automatically.

**Password Input Safety:**
- Use `click.prompt(..., hide_input=True)` to disable terminal echo.
- Never echo, log, or return the plaintext password.
- Never display password validation feedback that reveals password structure.
- **⚠️ Warning:** If user passes `--password` via CLI flag (e.g., `shopbot register --username alice --password MyPass123`), the password will appear in shell history and `ps` output. Only use flag-based passwords in non-interactive/automated contexts.

---

#### 2.1.3 Subcommand: `login`

```python
@main.command()
@click.option("--username", prompt="Username", help="Your username")
@click.option("--password", prompt=True, hide_input=True, help="Your password")
def login(username: str, password: str) -> None:
    """Authenticate and create a session token.

    Prompts for username and password if not provided via options.
    Stores the session token to ~/.shopbot/session.txt for reuse.
    """
    pass
```

**Behavior:**
1. If `--username` or `--password` not provided, `click.prompt()` requests them (password with `hide_input=True`).
2. Call `login_user(username, password)` from `shopbot.auth`.
3. **On success:**
   - Extract session token from response: `token = response["token"]`.
   - Write token to `~/.shopbot/session.txt` in atomic fashion:
     ```python
     session_file = Path.home() / ".shopbot" / "session.txt"
     session_file.parent.mkdir(parents=True, exist_ok=True)
     tmp_path = session_file.with_suffix(".tmp")
     tmp_path.write_text(token, encoding="utf-8")
     os.replace(tmp_path, session_file)
     ```
   - Print: `"✓ Logged in as {username}. Session token saved."`
   - Exit code 0.
4. **On failure** (`success=False`):
   - Print: `"Error: Invalid username or password."` (uniform error; no user enumeration)
   - Exit code 1.
5. **On file I/O failure (write to `~/.shopbot/session.txt` fails):**
   - Catch `OSError` (permission denied, disk full, etc.).
   - Print: `"Error: Could not save session. {os.strerror(errno)}"` (e.g., "Permission denied")
   - Exit code 1.
   - **Do NOT use the token or proceed to REPL** — session file write failure is fatal.

**Signal Handling:**
- If user presses **Ctrl+C during prompts**, Click handles automatically (displays "Aborted." and exits code 1).

**Session Token File Format:**
- **Path:** `~/.shopbot/session.txt` (single file, not per-token; stores the most recent login token)
- **Content:** Plain text UUID4 string, no newline (or stripped on read)
- **Permissions:** No special permissions enforced (readable by user only due to `~/.shopbot/` ownership)
- **Write atomicity:** Use `.tmp` file + `os.replace()` to prevent partial writes on crash
- **Concurrent logins:** If two login processes write simultaneously, last write wins (no locking in MVP)

---

#### 2.1.4 Subcommand: `chat`

```python
@main.command()
@click.option(
    "--token",
    default=None,
    help="Session token (uses saved token if not provided)",
)
def chat(token: str | None) -> None:
    """Start an interactive shopping assistant session.

    If --token is not provided, uses the saved session token from ~/.shopbot/session.txt.
    Starts a REPL loop for multi-turn conversation.
    """
    pass
```

**Behavior:**
1. If `--token` is not provided:
   - Read session token from `~/.shopbot/session.txt`.
   - If file does not exist or is empty, print: `"Error: Not logged in. Run 'shopbot login' first."` and exit code 1.
   - If file exists, use its contents (strip whitespace) as the token.
2. Validate the token by calling `validate_session(token)` from `shopbot.auth` (Layer 1).
   - If invalid (malformed UUID or not found), print: `"Session expired or invalid. Please log in again."` and exit code 1.
   - If expired (> 24h inactivity), print: `"Session expired or invalid. Please log in again."` and exit code 1.
3. Extract `user_id` from `validate_session` response: `user_id = response["user_id"]`.
4. **Enter REPL loop** (see §2.2 below).

**Signal Handling:**
- If user presses **Ctrl+C before REPL starts** (e.g., during session file read or token validation), exception propagates to Click's error handler → displays "Aborted." and exits code 1.

---

### 2.2 REPL Chat Loop (FEAT-016)

The `chat` subcommand enters an interactive REPL (Read-Eval-Print Loop) where the user types messages, the agent loop processes them, and responses are displayed.

#### 2.2.1 Loop Structure

```python
def _chat_repl(session_token: str, user_id: int) -> None:
    """Interactive REPL loop for multi-turn chat."""
    print("\nShopBot — Type 'help' for commands or 'quit' to exit.\n")
    
    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return
        
        if not user_input:
            continue  # Empty input, re-prompt
        
        if user_input.lower() in ("quit", "exit", "bye"):
            print("Goodbye!")
            return
        
        if user_input.lower() == "help":
            _print_help()
            continue
        
        # Process message through agent loop
        # Layer 3 (agent.py) re-validates session before tool execution
        response = process_message(user_input, session_token)
        
        if response["success"]:
            print(f"\nAssistant: {response['response']}\n")
        else:
            error_code = response.get("error", "unknown_error")
            details = response.get("details", "")
            should_exit = _handle_repl_error(error_code, details)
            if should_exit:
                return  # Exit REPL; CLI exits with code 0
```

**Loop Behavior:**

1. **Display welcome message:** `"ShopBot — Type 'help' for commands or 'quit' to exit."`

2. **Input prompt:** Display `"You: "` and wait for user input.

3. **Input handling:**
   - **Ctrl+C (SIGINT):** Caught as `KeyboardInterrupt`. Print `"\nGoodbye!"` and exit cleanly (exit code 0).
   - **EOF (Ctrl+D on Unix, Ctrl+Z+Enter on Windows):** Caught as `EOFError`. Same as Ctrl+C.
   - **Empty input:** Ignored; re-prompt without processing.
   - **Quit commands:** `"quit"`, `"exit"`, `"bye"` (case-insensitive) → print `"Goodbye!"` and exit code 0.
   - **Help:** `"help"` (case-insensitive) → display help menu, re-prompt.

4. **Message processing:**
   - Call `process_message(user_input, session_token)` from `shopbot.agent`.
   - Display response in `"Assistant: {response}"` format.

5. **Error handling:**
   - If `response["success"]` is `False`, extract error code and display user-friendly message (see §2.2.3).
   - Remain in loop; re-prompt.

---

#### 2.2.2 Multi-line Input Support

While the baseline implementation uses `input()` for single-line prompts, the spec accommodates future multi-line input (e.g., for pasting longer queries):

**Future consideration (out of scope for MVP):** Detect a continuation marker (e.g., `\` at end of line) and append subsequent lines until a complete message is ready. For MVP, assume single-line input.

---

#### 2.2.3 Response Display & Error Handling

**Success response:**
```
Assistant: <response content from LLM>
```

**Error responses (mapped to user-friendly messages and REPL behavior):**

| Error Code | User Message | REPL Behavior |
|---|---|---|
| `session_expired` | `"Session expired. Please log in again."` | **Exit REPL** (code 0); user must re-login |
| `session_not_found` | `"Session invalid. Please log in again."` | **Exit REPL** (code 0); user must re-login |
| `empty_message` | *(ignored — loop re-prompts on empty input)* | Never sent by REPL; Layer 3 should not return |
| `api_error` | `"The AI service is temporarily unavailable. {details}"` | **Re-prompt**; stay in REPL; user retries |
| `tool_error` | `"An error occurred processing your request. Please try again."` | **Re-prompt**; stay in REPL; user retries |

**Implementation note:** The `_handle_repl_error()` helper returns `True` (exit REPL) for session-related errors (`session_expired`, `session_not_found`), and `False` (re-prompt) for transient errors (`api_error`, `tool_error`).

**Help text** (printed on `"help"` command):
```
Available commands:
  help         Show this message
  quit / exit  Leave the chat

Example queries:
  "What products do you have?"
  "Show me the wireless mouse"
  "Place an order for 2 USB-C hubs"
  "Cancel my last order"
  "What's the status of order #42?"
```

---

#### 2.2.4 Error Handling Helper: `_handle_repl_error()`

The REPL loop calls `_handle_repl_error(error_code, details)` to map error codes to user messages and decide whether to exit.

**Function signature:**
```python
def _handle_repl_error(error_code: str, details: str = "") -> bool:
    """
    Display error message to user based on error code.
    
    Returns:
        True if REPL should exit (session-related errors)
        False if REPL should re-prompt (transient errors)
    """
```

**Implementation:**
```python
def _handle_repl_error(error_code: str, details: str = "") -> bool:
    error_messages = {
        "session_expired": "Session expired. Please log in again.",
        "session_not_found": "Session invalid. Please log in again.",
        "api_error": f"The AI service is temporarily unavailable. {details}".strip(),
        "tool_error": "An error occurred processing your request. Please try again.",
    }
    
    message = error_messages.get(error_code, "An unexpected error occurred. Please try again.")
    print(f"\n{message}\n")
    
    # Exit REPL for session errors; continue for transient errors
    return error_code in ("session_expired", "session_not_found")
```

**Call sites:**
- Called by REPL loop when `process_message()` returns `{"success": False, ...}`.
- If returns `True`: REPL loop calls `return` to exit function (and thus the entire chat command).
- If returns `False`: REPL loop calls `continue` to re-prompt.

---

#### 2.2.4 Signal Handling

**Ctrl+C (SIGINT):**
- Caught by `try/except KeyboardInterrupt` in the REPL loop.
- Print newline for visual separation, then `"Goodbye!"`.
- Exit code 0 (clean exit).
- **No error traceback displayed.**

**Ctrl+D (EOF):**
- Caught by `try/except EOFError` in the REPL loop.
- Same behavior as Ctrl+C.

---

#### 2.2.5 Help Command Specification

The `help` command in REPL is a simple built-in:

```python
if user_input.lower() == "help":
    _print_help()
    continue
```

**Matching rules:**
- Case-insensitive: `"help"`, `"HELP"`, `"Help"` all trigger help.
- Exact match only: `"help me"`, `"helpful"`, `"h"` do NOT trigger help (treated as regular message).
- Single word only: No support for `help <topic>` (out of scope for MVP).

**Help text printed by `_print_help()`:**
```
Available commands:
  help         Show this message
  quit / exit  Leave the chat

Example queries:
  "What products do you have?"
  "Show me the wireless mouse"
  "Place an order for 2 USB-C hubs"
  "Cancel my last order"
  "What's the status of order #42?"
```

**After help is displayed:** REPL immediately re-prompts with `"You: "` (no blank lines between help and prompt).

---

#### 2.2.6 Response Streaming (Out of Scope)

The baseline MVP does **not** stream responses. The agent loop returns the complete final response, which is printed as a whole. Future versions may stream token-by-token from the LLM; this is not required for FEAT-016.

---

#### 2.2.7 Layer 3 Session Validation Contract

**Critical:** Layer 3's `process_message(user_message, session_token)` **must re-validate the session token** before executing any tools. This ensures mid-conversation expiry is caught.

**Expected behavior:**
1. Layer 4 calls `validate_session(token)` once at `chat` entry to confirm token validity and extract `user_id`.
2. For each message in REPL, Layer 4 calls `process_message(user_message, session_token)`.
3. Layer 3 (inside `process_message`) calls `validate_session(token)` again before tool execution.
4. If token is expired/invalid mid-conversation, Layer 3 returns error dict: `{"success": False, "error": "session_expired", "details": "..."}`.
5. Layer 4 REPL displays error and exits cleanly.

**Rationale:** A user's inactivity timeout (24h) may expire during a long conversation. Re-validation ensures data consistency and prevents tool execution with stale auth tokens.

---

#### 2.2.8 Layer 1 & 3 Service Return Schemas

**`validate_session(token)` return (from Layer 1):**

```python
# Success case
{
    "valid": True,
    "user_id": <int>
}

# Failure case  
{
    "valid": False,
    "error": "<error_code>"  # e.g., "session_not_found", "session_expired"
}
```

**Expected behavior for Layer 4:**
- On success: Extract `user_id = response["user_id"]` and proceed to REPL.
- On failure: Print `"Session expired or invalid. Please log in again."` and exit code 1.
- If response dict missing `valid` key or has unexpected structure: Treat as failure (print error, exit 1).

---

#### 2.2.9 Response Dictionary Schema

`process_message()` returns a dict with the following structure:

```python
# Success case
{
    "success": True,
    "response": "<LLM text response>"  # Plaintext (no markdown)
}

# Failure case
{
    "success": False,
    "error": "<error_code>",  # e.g., "session_expired", "api_error", "tool_error"
    "details": "<optional details>"  # Human-readable context
}
```

**Error codes that cause REPL exit:**
- `session_expired`
- `session_not_found`

**Error codes that cause re-prompt (REPL continues):**
- `api_error`
- `tool_error`

---

### 2.5 Session Token Persistence & Retrieval

#### 2.5.1 Session File Location & Format

- **File path:** `~/.shopbot/session.txt`
- **Ownership:** User's home directory (implicit permission management via `~/.shopbot/`)
- **Content:** Plain-text UUID4 string (no newlines, no metadata)
- **Example:** `a1b2c3d4-e5f6-7890-abcd-ef1234567890`

#### 2.5.2 Write (Login Command)

When `login` succeeds:
```python
from pathlib import Path
import os

token = login_user(...)["token"]
session_file = Path.home() / ".shopbot" / "session.txt"
session_file.parent.mkdir(parents=True, exist_ok=True)

# Atomic write: use .tmp file + os.replace
tmp_path = session_file.with_suffix(".tmp")
tmp_path.write_text(token, encoding="utf-8")
os.replace(tmp_path, session_file)
```

#### 2.5.3 Read (Chat Command)

When `chat` is invoked without `--token`:
```python
session_file = Path.home() / ".shopbot" / "session.txt"

if not session_file.exists():
    print("Error: Not logged in. Run 'shopbot login' first.")
    sys.exit(1)

token = session_file.read_text(encoding="utf-8").strip()

if not token:
    print("Error: Session file is empty. Please log in again.")
    sys.exit(1)
```

---

### 2.6 Non-Interactive Input (stdin pipes)

When stdin is **not a TTY** (e.g., piped input, redirected file), Click's `prompt()` behavior is:
- **If `--option` flag is provided:** Use flag value; no prompt.
- **If `--option` flag is NOT provided:** Read from stdin line-by-line. Click does **not** display a prompt (since stdout is often also piped).
- **If stdin is exhausted or closed:** Click raises `EOFError` (treated as Ctrl+D).

**Example:**
```bash
echo -e "alice\nMyPassword123!" | python -m shopbot register
# Reads "alice" from first line, "MyPassword123!" from second line
# No interactive prompts displayed
```

**Impact:** This allows scripted registration/login, but users must provide input in correct order (username, then password). For REPL (`chat` command), non-interactive stdin will cause `input("You: ")` to read from stdin until EOF, which is expected behavior.

---

### 2.7 Entry Point Integration with `__main__.py`

The existing `__main__.py` currently prints a usage banner. It must be updated to delegate to the `main()` group:

```python
"""ShopBot entry point — invoked as 'python -m shopbot'."""

from shopbot.main import main

if __name__ == "__main__":
    main()
```

---

## 3. Edge Cases & Rules

| # | Scenario | Handling |
|---|----------|----------|
| **Register Command** |
| 1 | Duplicate username during registration | Print "Error: Username {username} is already taken." → exit 1 |
| 2 | Password too short (<8 chars) | Print "Error: Password must be at least 8 characters..." → exit 1 |
| 3 | Password is common deny-list pattern | Print "Error: Password must be at least 8 characters..." → exit 1 |
| 4 | Username non-alphanumeric | Print "Error: Username must be 3-32 alphanumeric characters." → exit 1 |
| 5 | Username provided via flag | Use flag value; no interactive prompt |
| 6 | Password provided via stdin (echo) | Allowed via non-flag input; not recommended (user's responsibility) |
| **Login Command** |
| 7 | Invalid username or password | Print "Error: Invalid username or password." → exit 1 (uniform error, no enumeration) |
| 8 | Session file write fails (disk full, permission denied) | Print "Error: Could not save session. {strerror}" → exit 1; do NOT use token |
| 9 | Session file already exists (re-login) | Overwrite atomically; no backup |
| 10 | Username / password provided via flags | Use flag values; skip interactive prompt |
| **Chat Command** |
| 11 | Session token file does not exist | Print "Error: Not logged in. Run 'shopbot login' first." → exit 1 |
| 12 | Session token file is empty | Print "Error: Session file is empty. Please log in again." → exit 1 |
| 13 | Token provided via `--token` flag | Use flag value instead of session file |
| 14 | Session token invalid or expired | Print "Session expired or invalid. Please log in again." → exit 1 |
| **REPL Loop** |
| 15 | User input contains multi-line (no line continuation) | Treat as single-line; newline within input causes error/rejection (MVP limitation) |
| 16 | User input is empty (just spaces) | Ignored; re-prompt without API call |
| 17 | User enters "help" | Display help text; re-prompt |
| 18 | User enters "quit" / "exit" / "bye" | Print "Goodbye!" and exit cleanly (exit code 0) |
| 19 | User presses Ctrl+C (SIGINT) | Catch `KeyboardInterrupt`; print newline + "Goodbye!"; exit code 0; no traceback |
| 20 | User presses Ctrl+D (EOF) | Catch `EOFError`; same as Ctrl+C |
| 21 | Agent loop returns `session_expired` error | Print "Session expired. Please log in again." and **exit REPL** with exit code 0 |
| 22 | Agent loop returns `empty_message` error | REPL never sends empty messages; this should not occur |
| 23 | Agent loop returns `api_error` | Print "The AI service is temporarily unavailable. {details}" and re-prompt (do NOT exit) |
| 24 | API response times out | Agent loop retries; error eventually returned → displayed in REPL |
| 25 | User's internet connection drops | Agent loop returns API error; REPL displays and re-prompts |
| 26 | Session file corrupted between chat sessions | Session validation on `chat` entry catches it; user prompted to re-login |
| 27 | Concurrent logins on same machine | Both write to `~/.shopbot/session.txt`; last write wins (MVP limitation — no locking). Token from losing write is discarded. |
| 28 | User types extremely long input (10k+ chars) | Passed to agent loop; agent loop limits message size. REPL does not enforce max length. |
| 29 | User input contains special characters (emoji, unicode) | Accepted; passed to agent loop as-is |
| 30 | REPL session file is deleted mid-conversation | Agent loop calls `validate_session()` → token no longer valid → error returned. REPL displays "Session invalid" and exits. |
| 31 | Stdin is piped (non-TTY) in register/login | `click.prompt()` reads from stdin without displaying prompts. Users must provide input in order (username, password). |
| 32 | Stdin is piped in REPL (`chat` command) | REPL reads lines from stdin instead of terminal. `input("You: ")` prompts still print; each stdin line is processed as a message. Exit on EOF. |
| 33 | Session token format is invalid (not UUID4) | `validate_session()` rejects it; `chat` command prints "Session invalid" and exits 1. |
| 34 | File write fails (disk full, permission denied) | `OSError` caught in `login` command; user-friendly error printed; exit 1. Do NOT proceed to REPL. |
| 35 | User enters extremely long help query (e.g., "help foo bar baz...") | Not a help command (does not match `"help"`); treated as regular message; passed to agent loop. |
| 36 | Session file contains invalid UTF-8 bytes | `read_text(encoding="utf-8")` raises `UnicodeDecodeError`. Catch as `OSError` subclass; print "Error: Session file is corrupted." and exit 1. |
| 37 | Session file is symlink to restricted location | `read_text()` / `write_text()` still work via OS symlink resolution. No special handling needed (MVP accepts this). |
| 38 | Network becomes unavailable mid-REPL | `process_message()` calls agent loop → API call fails → agent loop returns `api_error`. REPL displays error and re-prompts. |

---

## 4. User Scenarios

### 4.1 Fresh User → Register → Login → Chat

1. User runs: `python -m shopbot register`
2. CLI prompts: `Username: ` → user enters `alice`
3. CLI prompts: `Password: ` (hidden) → user enters `SecurePass123!`
4. `register_user("alice", "SecurePass123!")` succeeds.
5. CLI prints: `✓ Account created successfully. Username: alice`
6. User runs: `python -m shopbot login`
7. CLI prompts: `Username: ` → user enters `alice`
8. CLI prompts: `Password: ` (hidden) → user enters `SecurePass123!`
9. `login_user("alice", "SecurePass123!")` succeeds; returns token `a1b2c3d4-...`
10. Token written to `~/.shopbot/session.txt`
11. CLI prints: `✓ Logged in as alice. Session token saved.`
12. User runs: `python -m shopbot chat`
13. REPL starts: `ShopBot — Type 'help' for commands or 'quit' to exit.`
14. User enters: `What products do you have?`
15. Agent loop processes message; LLM calls `list_products()` tool.
16. CLI displays: `Assistant: We have the following products: ...`
17. User enters: `Place an order for 2 Wireless Mice`
18. Agent loop processes; LLM calls `place_order(product_id=1, quantity=2)`.
19. CLI displays: `Assistant: I've placed your order for 2 Wireless Mice. Your order ID is 42.`
20. User enters: `quit`
21. CLI prints: `Goodbye!` and exits with code 0.

### 4.2 Existing User → Chat (Token Reuse)

1. User has a valid token in `~/.shopbot/session.txt` from previous login.
2. User runs: `python -m shopbot chat`
3. CLI reads token from file.
4. `validate_session(token)` confirms token is valid (not expired).
5. REPL starts and user chats.

### 4.3 Expired Session → Re-login

1. User was inactive for > 24 hours since last login.
2. User runs: `python -m shopbot chat`
3. CLI reads token from `~/.shopbot/session.txt`.
4. `validate_session(token)` returns error "session_expired".
5. CLI prints: `Session expired or invalid. Please log in again.` → exit code 1.
6. User runs: `python -m shopbot login` again.
7. New token is generated and saved to `~/.shopbot/session.txt`.
8. User runs: `python -m shopbot chat` → REPL starts with new session.

### 4.4 Ctrl+C in REPL

1. User is in REPL conversation.
2. User presses Ctrl+C.
3. REPL catches `KeyboardInterrupt`, prints: `\nGoodbye!`
4. Exits with code 0 (clean).
5. No error traceback displayed.

### 4.5 Help in REPL

1. User is in REPL.
2. User types: `help`
3. REPL displays:
   ```
   Available commands:
     help         Show this message
     quit / exit  Leave the chat

   Example queries:
     "What products do you have?"
     "Show me the wireless mouse"
     "Place an order for 2 USB-C hubs"
     "Cancel my last order"
     "What's the status of order #42?"
   ```
4. REPL re-prompts: `You: `

### 4.6 Session Expiry Mid-Conversation

1. User is in REPL, actively chatting.
2. After session becomes inactive for 24h (or token is manually deleted), next message is sent.
3. Agent loop calls `validate_session(token)` → returns "session_expired".
4. `process_message` returns error dict with `"error": "session_expired"`.
5. REPL displays: `"Session expired. Please log in again."`
6. REPL exits (not re-prompts) with exit code 0.
7. User must `shopbot login` again.

### 4.7 Registration Failure → Duplicate Username

1. User runs: `python -m shopbot register`
2. Provides username `alice` and password `SecurePass123!`
3. `register_user` returns: `{"success": False, "error": "username_taken"}`
4. CLI prints: `Error: Username alice is already taken.`
5. Exits with code 1.

### 4.8 Flag-Based Registration (Non-Interactive)

1. User runs: `python -m shopbot register --username bob --password MyPass123!`
2. No interactive prompts.
3. `register_user` called directly.
4. Output same as scenario 4.1 (step 5).

### 4.9 Empty REPL Prompt

1. User presses Enter without typing anything.
2. REPL ignores; re-prompts with `You: `.

### 4.10 Long Input in REPL

1. User enters a very long message (e.g., 5000 characters).
2. REPL passes entire message to `process_message`.
3. Agent loop enforces its own limits (API max_tokens).
4. Response returned; REPL displays.

---

## 5. Boundary Rules

### 5.1 Input Validation at CLI Layer

| Field | Source | Validation | Boundary Behavior |
|-------|--------|-----------|-------------------|
| `username` (register) | `--option` or `prompt()` | None at CLI; delegated to `register_user()` | CLI passes to service layer; service returns error dict |
| `password` (register) | `--option` or `prompt(hide_input=True)` | None at CLI; delegated to service layer | Same as above |
| `username` (login) | `--option` or `prompt()` | None at CLI | Passed to `login_user()` |
| `password` (login) | `--option` or `prompt(hide_input=True)` | None at CLI | Passed to `login_user()` |
| `--token` (chat) | Command-line flag | None; passed to `validate_session()` | If invalid, service returns error; CLI displays and exits |
| Session token file | Read from `~/.shopbot/session.txt` | Stripped of whitespace | Passed to `validate_session()` |
| User message in REPL | `input()` | None (empty filtered by REPL loop logic) | Passed to `process_message()` |

**Rationale:** All authentication and business validation happens in the service layer (Layers 1-3). The CLI layer is purely IO-driven — it collects input, invokes services, and displays results. It does NOT re-validate data.

---

### 5.2 Exit Codes

| Scenario | Exit Code |
|----------|-----------|
| Successful `register` | 0 |
| Failed `register` (invalid input, duplicate username) | 1 |
| Successful `login` | 0 |
| Failed `login` (invalid credentials, write failure) | 1 |
| Successful `chat` entry + clean exit (`quit` or Ctrl+C) | 0 |
| Failed `chat` entry (not logged in, token invalid/expired) | 1 |
| Unexpected exception in any command | 1 (via `click` error handler) |

---

### 5.3 Timeout Handling

| Operation | Timeout | Handling |
|-----------|---------|----------|
| Interactive prompt (`input()`) | OS default (infinite) | User can Ctrl+C at any time |
| Session file I/O (read/write) | OS default | `OSError` caught; displayed to user; exit 1 |
| Agent loop call (`process_message`) | Inherited from agent.py (~30s for API) | Agent loop handles; CLI displays result |

---

### 5.4 File System Boundaries

| Path | Access | Handling |
|------|--------|----------|
| `~/.shopbot/session.txt` (read) | Must exist and be readable | If missing, print error and exit 1 |
| `~/.shopbot/session.txt` (write) | Parent `~/.shopbot/` must exist or be creatable | Create parent dirs with `mkdir(parents=True, exist_ok=True)` |
| `~/.shopbot/sessions/{token}.json` (via agent loop) | Created/updated by agent.py | CLI does not manage; delegated to agent.py |

---

### 5.5 Signal Handling & Interruption

| Signal | Location | Handling |
|--------|----------|----------|
| SIGINT (Ctrl+C) | In REPL loop | Caught as `KeyboardInterrupt` by `input()`; caught by `try/except` in loop; print `"\nGoodbye!"`; return from REPL (CLI exits code 0) |
| SIGINT (Ctrl+C) | In register/login prompts (before REPL) | Caught by `click.prompt()` exception handler; Click displays "Aborted." and exits code 1 |
| EOF (Ctrl+D) | In REPL loop | Caught as `EOFError` by `input()`; same handling as Ctrl+C |
| SIGTERM (process kill) | Anywhere | Not caught; OS terminates process immediately; no cleanup (acceptable for MVP) |
| SIGHUP (terminal closed) | Anywhere | Not caught; OS terminates process; same as SIGTERM |

**Note:** EOF (end-of-file) occurs naturally when stdin is closed (piped input exhausted, terminal closed, or Ctrl+D pressed). The REPL loop treats EOF the same as Ctrl+C for consistency.

---

## 6. Acceptance Criteria

### 6.1 Register Command (FEAT-015)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | `register --username alice --password SecurePass123!` (valid) | Exit 0; prints success message with username | `assert exit_code == 0; assert "alice" in stdout` |
| 2 | `register` with interactive prompts (valid input) | Same as above | Interactive test |
| 3 | Duplicate username | Exit 1; prints "already taken" | `assert exit_code == 1; assert "already taken" in stderr` |
| 4 | Password < 8 chars | Exit 1; prints password length error | `assert exit_code == 1; assert "least 8 characters" in stderr` |
| 5 | Password in deny-list | Exit 1; prints password error | `assert exit_code == 1; assert "least 8 characters" in stderr` |
| 6 | Username non-alphanumeric | Exit 1; prints alphanumeric error | `assert exit_code == 1; assert "alphanumeric" in stderr` |
| 7 | Password not echoed to terminal | Interactive test with `hide_input=True` | Code review: `click.prompt(..., hide_input=True)` used |
| 8 | Password never logged/printed | No plaintext password in stdout/stderr | Static analysis / grep |
| 9 | Token not printed/logged | N/A for register | — |

### 6.2 Login Command (FEAT-015)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | `login --username alice --password SecurePass123!` (valid) | Exit 0; prints login success | `assert exit_code == 0; assert "Logged in" in stdout` |
| 2 | `login` with interactive prompts (valid input) | Same as above | Interactive test |
| 3 | Invalid username | Exit 1; prints "Invalid username or password" | `assert exit_code == 1; assert "Invalid" in stderr` |
| 4 | Invalid password | Exit 1; same generic error | Same as above |
| 5 | Session file written | File at `~/.shopbot/session.txt` contains token | `assert token in session_file.read_text()` |
| 6 | Session file write is atomic | File not corrupt on crash simulation | Write to `.tmp`, `os.replace()` to final |
| 7 | Session file overwritten on re-login | Old token replaced with new | Two logins; both tokens written; final file has latest |
| 8 | Token format is UUID4 | Token matches UUID4 regex | `assert uuid.UUID(token, version=4)` |
| 9 | Token never echoed to terminal | No token printed to stdout | Grep stdout for token string; assert 0 matches |
| 10 | Token never logged | Code review: no `print(token)` or logging calls | Static analysis |

### 6.3 Chat Command Entry (FEAT-015, FEAT-016)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | `chat` with valid saved token | REPL enters; displays welcome message | `assert "Type 'help'" in output; assert "You: " prompt appears` |
| 2 | `chat` with valid `--token` flag | REPL enters | Same as above |
| 3 | `chat` without session file | Exit 1; prints "Not logged in" error | `assert exit_code == 1; assert "Not logged in" in stderr` |
| 4 | `chat` with empty session file | Exit 1; prints "Session file is empty" | `assert exit_code == 1; assert "empty" in stderr` |
| 5 | `chat` with expired token | Exit 1; prints "Session expired" | `assert exit_code == 1; assert "expired" in stderr` |
| 6 | `chat` with invalid token format | Exit 1; prints "Session invalid" | `assert exit_code == 1; assert "invalid" in stderr` |
| 7 | Session validation called | `validate_session(token)` invoked before REPL | Mock `validate_session`; assert called with correct token |
| 8 | REPL displays welcome banner | Output includes "ShopBot" and "help" instruction | `assert "ShopBot" in output; assert "help" in output` |

### 6.4 REPL Loop Behavior (FEAT-016)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | User types message → LLM responds | Message sent to agent loop; response printed | `assert "Assistant: " in output` |
| 2 | User types empty message (spaces) | Ignored; re-prompt appears | `assert "You: " re-appears immediately` |
| 3 | User types "help" | Help text displayed; re-prompt appears | `assert "Available commands" in output; assert "You: " re-appears` |
| 4 | User types "quit" | Prints "Goodbye!"; exits with code 0 | `assert "Goodbye!" in output; assert exit_code == 0` |
| 5 | User types "exit" | Same as "quit" | Same as above |
| 6 | User types "bye" | Same as "quit" | Same as above |
| 7 | Help text content | Includes "help", "quit"/"exit", example queries | List all expected strings |
| 8 | User presses Ctrl+C | Prints newline + "Goodbye!"; exits code 0 | Simulate SIGINT; assert clean exit |
| 9 | User presses Ctrl+D (EOF) | Same as Ctrl+C | Simulate EOF; assert clean exit |
| 10 | No error traceback on Ctrl+C | stdout/stderr free of Python traceback | Grep output; assert "Traceback" not present |
| 11 | Ctrl+C in middle of typing | Keyboard interrupt caught; "Goodbye!" printed | Type partial message, send SIGINT |
| 12 | Message with unicode/emoji | Passed to agent loop; response displayed | User types "I want 🎁", agent responds normally |
| 13 | Very long message (10k+ chars) | Passed to agent loop; agent enforces limits | Agent loop should truncate/error; CLI displays result |

### 6.5 Response Display (FEAT-016)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | `process_message` success | Response printed as `Assistant: {content}` | `assert "Assistant: " in output; assert content_present` |
| 2 | `process_message` success with special chars | Response rendered correctly | Unicode/markdown in response displays as-is |
| 3 | `process_message` returns `session_expired` | Prints "Session expired" and exits REPL | `assert "expired" in output; assert exit_code == 0` |
| 4 | `process_message` returns `session_not_found` | Prints "Session invalid" and exits REPL | `assert "invalid" in output; assert exit_code == 0` |
| 5 | `process_message` returns `api_error` | Prints "AI service...available" and re-prompts | `assert "service" in output; assert "You: " re-appears` |
| 6 | `process_message` returns `tool_error` | Prints "error processing" and re-prompts | `assert "error" in output; assert "You: " re-appears` |
| 7 | Multiple turns in REPL | Each response displayed independently | 3+ turns; each response shown; history persisted by agent layer |

### 6.6 Session File Management (FEAT-015)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | Write session file on login success | File created at `~/.shopbot/session.txt` | `assert path.exists(); assert path.read_text() == token` |
| 2 | Read session file on chat | Token read and used for validation | `validate_session(token)` called with read token |
| 3 | Atomic write (crash safety) | Write to `.tmp` then `os.replace()` | Code review: pattern verified |
| 4 | Create parent directory if missing | `~/.shopbot/` created by login command | `mkdir(parents=True, exist_ok=True)` called |
| 5 | Multiple logins overwrite file | Latest token in file | Two logins; final token is the new one |
| 6 | File permissions (user-only) | File readable by user, not world | `Path.chmod()` not explicitly set; inherited from umask |
| 7 | Whitespace stripped on read | Token with leading/trailing whitespace handled | Write `" token "`, read it → stripped before use |
| 8 | Empty file handling | Print error and exit 1 | `if not token:` check after read |

### 6.7 Error Messages (FEAT-015, FEAT-016)

| # | Error Scenario | Expected User Message | Verification |
|---|---|---|---|
| 1 | Register: duplicate username | "Error: Username {username} is already taken." | Exact match |
| 2 | Register: invalid username | "Error: Username must be 3-32 alphanumeric characters." | Exact match |
| 3 | Register: invalid password | "Error: Password must be at least 8 characters and not a common pattern." | Exact match |
| 4 | Login: invalid credentials | "Error: Invalid username or password." | Exact match (no user enumeration) |
| 5 | Login: session write fails | "Error: Could not save session. {strerror}" | Includes OS error string |
| 6 | Chat: not logged in | "Error: Not logged in. Run 'shopbot login' first." | Exact match |
| 7 | Chat: session expired | "Session expired or invalid. Please log in again." | Exact match |
| 8 | REPL: session expired mid-chat | "Session expired. Please log in again." | Exact match; then exit |
| 9 | REPL: api_error | "The AI service is temporarily unavailable. {details}" | Includes agent-provided details |
| 10 | REPL: tool_error | "An error occurred processing your request. Please try again." | Exact match; re-prompt |

### 6.8 Click Integration (FEAT-015)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | `python -m shopbot --help` | Displays all subcommands | Help text includes `register`, `login`, `chat` |
| 2 | `python -m shopbot register --help` | Shows register-specific help | Describes options and prompts |
| 3 | `python -m shopbot login --help` | Shows login-specific help | Describes options and prompts |
| 4 | `python -m shopbot chat --help` | Shows chat-specific help | Describes `--token` option |
| 5 | Subcommand group structure | All three commands under `main()` group | Click group used |
| 6 | Exit code 0 on success | All successful commands exit 0 | Verified per scenario |
| 7 | Exit code 1 on error | All error conditions exit 1 | Verified per scenario |
| 8 | Click error handling | Unexpected exceptions caught and displayed | Click's default error handling works |

### 6.8.5 File I/O Error Handling (Login & Chat)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | Session file write fails (disk full) | Login catches `OSError`; prints "Error: Could not save session. No space left on device."; exit 1 | Simulate ENOSPC; check output |
| 2 | Session file write permission denied | Login catches `OSError`; prints "Error: Could not save session. Permission denied."; exit 1 | Create read-only parent dir; attempt login |
| 3 | Session file read fails (permission denied) | Chat catches `OSError`; prints generic file error; exit 1 | Make file unreadable; run chat command |
| 4 | Session file contains invalid UTF-8 | Chat catches `UnicodeDecodeError` (subclass of `OSError`); treats as corruption; prints error; exit 1 | Write binary garbage to session file; run chat |
| 5 | Session file parent directory missing | Login creates it with `mkdir(parents=True, exist_ok=True)` | Path does not exist; login succeeds and creates it |
| 6 | Session file parent directory not writable | Login catches `OSError` on `mkdir` or `write_text` | Make parent read-only; login exits 1 |

### 6.9 Integration Tests (End-to-End)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | E2E: Register → Login → Chat → Quit | Full flow succeeds without error | All steps complete; exit 0 |
| 2 | E2E: Register with duplicate → re-register new user | First fails, second succeeds | Two register calls; first error, second success |
| 3 | E2E: Login → Chat with multi-turn conversation | Multiple messages exchanged | 3+ user inputs; agent responds each time |
| 4 | E2E: Login → Chat → Ctrl+C | REPL exits cleanly without traceback | No error output; "Goodbye!" printed; exit 0 |
| 5 | E2E: Chat without login | Error message; no REPL entry | Exit 1; correct error message printed |
| 6 | E2E: Session expiry during chat (simulate) | Graceful re-login prompt | Agent returns session_expired; REPL exits; user can re-login |

### 6.10 Code Quality & Safety (FEAT-015, FEAT-016)

| # | Requirement | Verification |
|---|---|---|
| 1 | No plaintext passwords in logs/output | Grep codebase for `password` variable printed/logged; 0 matches |
| 2 | No session tokens in logs/output | Grep codebase for `token` variable printed/logged (only in success dict); minimal matches |
| 3 | Password input uses `hide_input=True` | `click.prompt(..., hide_input=True)` used in register and login |
| 4 | REPL catches KeyboardInterrupt | Try/except block present in REPL loop |
| 5 | REPL catches EOFError | Try/except block present in REPL loop |
| 6 | Atomic session file write | Pattern: write to `.tmp`, then `os.replace()` |
| 7 | Session file parent dir created | `mkdir(parents=True, exist_ok=True)` called |
| 8 | File I/O errors caught | Try/except around file operations; errors displayed to user |
| 9 | No hardcoded paths | All paths derived from config.py or Path.home() |
| 10 | Click subcommands properly registered | All three commands registered to `main()` group |

---

## 7. Out of Scope

The following are **explicitly excluded** from Layer 4 and belong to later layers or future versions:

| Feature | Layer | Rationale |
|---------|-------|-----------|
| Password reset / recovery flow | Layer 5 | Out of scope for MVP single-user CLI |
| Account deletion / management | Layer 5 | Administrative features; future |
| Token revocation / logout command | Layer 5 | MVP assumes one active session per user |
| Session listing / concurrent session management | Layer 5 | MVP allows concurrent sessions; no UI to list/manage |
| Conversation history export / clearing | Layer 5 | Agent.py manages history; CLI does not expose controls |
| Response streaming (token-by-token) | Layer 4 Future | MVP prints complete response at once |
| Multi-line input continuation (e.g., `\` at EOL) | Layer 4 Future | MVP uses single-line `input()` only |
| Syntax highlighting / colored output | Layer 4 Future | MVP uses plain text; future: `colorama` or similar |
| Command auto-complete | Layer 4 Future | Click supports this; deferred for MVP |
| Configuration file (e.g., `~/.shopbot/config.yaml`) | Layer 5 | Config sourced from environment only |
| Alias commands (e.g., `c` for `chat`) | Layer 4 Future | Explicit subcommands only |
| Session lock/mutex for concurrent CLI invocations | Layer 5 | MVP accepts lost-writes; proper locking deferred |
| Order history CSV export | Layer 5 | Report/export features; future |
| Product filtering / search from CLI | Layer 4 | Done via LLM conversation, not CLI flags |
| Web UI / API server mode | Layer 6+ | Native CLI only; server mode future |
| Interactive menus / TUI (Text User Interface) | Layer 4 Future | Simple prompt-response model; TUI deferred |
| Voice input / speech-to-text | Layer 4+ Future | Not in MVP scope |
| Rate limiting / API throttling at CLI layer | Layer 5 | Agent layer handles; CLI displays errors |
| Retry logic for transient failures (beyond agent layer) | Layer 4 | Agent layer handles; CLI trusts result |

---

## 8. Implementation Notes

### 8.1 Main Entry Point (`shopbot/main.py`)

**Structure and function signatures:**

```python
import click
import os
import sys
from pathlib import Path
from shopbot.auth import register_user, login_user, validate_session
from shopbot.agent import process_message

# ============ Main Group ============
@click.group()
def main() -> None:
    """ShopBot — AI Shopping Assistant CLI.
    
    Register a new account, log in, or start an interactive shopping session.
    """
    pass

# ============ Register Command ============
@main.command()
@click.option("--username", default=None, prompt=False, help="Alphanumeric, 3-32 chars")
@click.option("--password", default=None, prompt=False, hide_input=True, help="Minimum 8 chars")
def register(username: str | None, password: str | None) -> None:
    """Register a new account."""
    # Implementation: prompt if not provided, call register_user, handle errors

# ============ Login Command ============
@main.command()
@click.option("--username", default=None, prompt=False, help="Your username")
@click.option("--password", default=None, prompt=False, hide_input=True, help="Your password")
def login(username: str | None, password: str | None) -> None:
    """Authenticate and create a session token."""
    # Implementation: prompt if not provided, call login_user, write session file, handle errors

# ============ Chat Command ============
@main.command()
@click.option("--token", default=None, help="Session token (uses saved token if not provided)")
def chat(token: str | None) -> None:
    """Start an interactive shopping assistant session."""
    # Implementation: read token from file if not provided, validate, enter REPL

# ============ REPL & Helper Functions ============
def _chat_repl(session_token: str, user_id: int) -> None:
    """Interactive REPL loop for multi-turn chat.
    
    Args:
        session_token: Valid UUID4 session token
        user_id: User ID from session validation
        
    Returns: None (exits when user quits or session expires)
    """
    # Implementation: loop structure per §2.2.1

def _print_help() -> None:
    """Display help text in REPL."""
    # Implementation: print help menu (see §2.2.3)

def _handle_repl_error(error_code: str, details: str = "") -> bool:
    """Display error message and decide whether to exit REPL.
    
    Args:
        error_code: Error code from process_message (e.g., "session_expired")
        details: Optional details string (e.g., API error message)
        
    Returns:
        True if REPL should exit (session-related errors)
        False if REPL should re-prompt (transient errors)
    """
    # Implementation: per §2.2.4

if __name__ == "__main__":
    main()
```

**Key implementation notes:**
- `prompt=False` for Click options means prompts only show if `default=None` and no CLI flag provided. Let Click handle the logic.
- All file I/O errors (session file read/write) should catch `OSError` and display user-friendly error message.
- All calls to Layer 1 (`auth`) and Layer 3 (`agent`) functions should handle their return dicts (checking `["success"]` key).
- No passwords or tokens should ever be printed/logged in plaintext.

### 8.1a Click Prompt Behavior (Important)

**Challenge:** We want prompts to appear only when:
1. User does NOT provide `--option` flag, **AND**
2. stdin is a TTY (interactive terminal)

When stdin is piped (non-interactive), we want to read from stdin without showing prompts.

**Solution:** Use `click.prompt()` with careful setup:

```python
@click.option(
    "--username",
    default=None,  # Required to make prompt conditional
    prompt=False,  # Do NOT auto-prompt
    help="Username"
)
def register(username: str | None) -> None:
    # Manually prompt if not provided
    if username is None:
        username = click.prompt("Username")
    
    # Now username is guaranteed non-None
```

**Why this works:**
- If user provides `--username alice`, Click sets `username="alice"` (no prompt).
- If user doesn't provide flag and stdin is TTY, we call `click.prompt()` to prompt.
- If user doesn't provide flag and stdin is piped, `click.prompt()` reads from stdin line-by-line.

**Alternative (simpler but less flexible):**
```python
@click.option(
    "--username",
    prompt="Username"  # Auto-prompt if not provided
)
def register(username: str) -> None:
    # Click handles all logic
```

The alternative is simpler, but `click.prompt()` will show the prompt even in piped input (which is fine — it just goes to stderr).

**Recommendation:** Use the alternative (simpler) for MVP. If tests or users complain about prompts in piped input, switch to manual prompting.

---

### 8.2 `__main__.py` Update

Replace the current usage banner logic with:
```python
from shopbot.main import main

if __name__ == "__main__":
    main()
```

### 8.3 Imports Required

- `click` — command-line interface
- `pathlib.Path` — file operations
- `os` — atomic file operations (`os.replace()`)
- `sys` — exit codes
- `getpass` — **NOT** used; `click.prompt(..., hide_input=True)` handles password hiding
- `shopbot.auth` — `register_user()`, `login_user()`, `validate_session()`
- `shopbot.agent` — `process_message()`

---

### 8.5 Error Handling at Service Layer Boundaries

**Problem:** Service layer functions (Layer 1/3) return dicts with error codes. If an unknown error code is returned, the CLI should gracefully degrade.

**Solution:**

1. **For `register_user()` / `login_user()` errors:**
   - Expected error codes: `invalid_username`, `invalid_password`, `username_taken` (for register); `<any>` (for login, generic).
   - Unexpected codes: Treat as generic error: `"Error: An unexpected error occurred. Please try again."` → exit 1.

2. **For `validate_session()` errors:**
   - Expected return on success: `{"valid": True, "user_id": <int>}`.
   - Expected on failure: `{"valid": False, "error": "<code>"}`.
   - If return dict is missing `valid` or `user_id` keys, treat as invalid token → exit 1.

3. **For `process_message()` errors in REPL:**
   - Expected error codes: `session_expired`, `session_not_found`, `api_error`, `tool_error`.
   - Unexpected codes: `_handle_repl_error()` returns `False` (re-prompt) for unknown codes with generic message.

**Implementation pattern:**
```python
result = service_function(...)
if not isinstance(result, dict):
    # Unexpected return type — treat as error
    print("An unexpected error occurred.")
    sys.exit(1)

if "success" in result and not result["success"]:
    error_code = result.get("error", "unknown_error")
    # Handle error_code...
elif "valid" in result and not result["valid"]:
    # Handle session validation error...
```

### 8.4 Test Fixtures Needed

For Layer 6 (test suite), the following fixtures are assumed:
- In-memory SQLite database (provided by existing `conftest.py`)
- Mock OpenRouter API client (provided by existing test infrastructure)
- Temporary directory for session files (pytest `tmp_path` fixture)

Layer 4 CLI tests will mock:
- `shopbot.auth.register_user` / `login_user` / `validate_session`
- `shopbot.agent.process_message`
- File system operations (session file read/write)
- Click testing via `click.testing.CliRunner`

---

## 9. Dependencies

### 9.1 New External Packages

- **`click`** — already listed in `pyproject.toml` (required for Layer 4)

### 9.2 Internal Dependencies

- `shopbot.auth` — `register_user()`, `login_user()`, `validate_session()` (Layer 1)
- `shopbot.agent` — `process_message()` (Layer 3)
- `shopbot.config` — `SESSIONS_DIR` (Layer 0)

---

## 10. Acceptance Criteria Summary

By end of FEAT-015 and FEAT-016 implementation, the following must be verifiable:

1. **All three subcommands exist** (`register`, `login`, `chat`) and are callable via `python -m shopbot <cmd>`.
2. **Registration flow** creates account with username/password validation delegated to service layer.
3. **Login flow** authenticates user, generates session token, and saves atomically to `~/.shopbot/session.txt`.
4. **Chat command entry** validates token and enters REPL loop or exits with clear error.
5. **REPL loop** accepts user input, displays responses, handles Ctrl+C/Ctrl+D, and supports `help`, `quit` commands.
6. **Session persistence** uses atomic writes; token file is read on `chat` entry.
7. **Error messages** are user-friendly and do NOT leak implementation details.
8. **Exit codes** are correct (0 for success, 1 for errors).
9. **No passwords or tokens logged/printed** to output.
10. **All click/REPL interactive features work** with prompts, hidden input, and proper signal handling.

---

## 11. Implementation Checklist (MUST DO)

A junior developer must verify the following before marking Layer 4 complete:

### Register Command
- [ ] Accepts `--username` and `--password` flags
- [ ] Prompts interactively if flags not provided
- [ ] Password input uses `hide_input=True` (no echo)
- [ ] Calls `register_user()` from Layer 1
- [ ] Handles all three error codes: `invalid_username`, `invalid_password`, `username_taken`
- [ ] Prints correct success/error messages per spec
- [ ] Exits 0 on success, 1 on error
- [ ] Ctrl+C during prompt shows Click's "Aborted." message
- [ ] Password is never printed/logged anywhere

### Login Command
- [ ] Accepts `--username` and `--password` flags
- [ ] Prompts interactively if flags not provided
- [ ] Password input uses `hide_input=True` (no echo)
- [ ] Calls `login_user()` from Layer 1
- [ ] Handles generic "Invalid username or password" error (no user enumeration)
- [ ] Writes session token to `~/.shopbot/session.txt` atomically (`.tmp` + `os.replace()`)
- [ ] Creates parent directory `~/.shopbot/` if missing
- [ ] Catches `OSError` on file write; displays user-friendly error
- [ ] Exits 0 on success, 1 on error
- [ ] Token is never printed to stdout

### Chat Command
- [ ] Accepts optional `--token` flag
- [ ] Reads token from `~/.shopbot/session.txt` if flag not provided
- [ ] Handles missing/empty session file with correct error message
- [ ] Calls `validate_session(token)` from Layer 1
- [ ] Extracts `user_id` from `validate_session` response
- [ ] Enters REPL loop on success; exits with error on failure
- [ ] Catches `UnicodeDecodeError` on file read; treats as corruption

### REPL Loop
- [ ] Displays welcome message: `"ShopBot — Type 'help' for commands or 'quit' to exit."`
- [ ] Prompt: `"You: "` (with trailing space)
- [ ] Strips user input (`.strip()`)
- [ ] Ignores empty input; re-prompts
- [ ] `help` (case-insensitive, exact match) displays help text and re-prompts
- [ ] `quit` / `exit` / `bye` (case-insensitive) prints `"Goodbye!"` and exits
- [ ] Ctrl+C caught as `KeyboardInterrupt`; prints `"\nGoodbye!"` and exits code 0
- [ ] Ctrl+D caught as `EOFError`; same as Ctrl+C
- [ ] Calls `process_message()` from Layer 3 for all other input
- [ ] Displays success response as `"Assistant: {response}"`
- [ ] Calls `_handle_repl_error()` on failure
- [ ] Exits REPL on session_expired/session_not_found errors
- [ ] Re-prompts on api_error/tool_error

### Error Handling Helper
- [ ] `_handle_repl_error()` returns `True` for session errors (exit REPL)
- [ ] `_handle_repl_error()` returns `False` for transient errors (re-prompt)
- [ ] Error messages match spec exactly (no variations)
- [ ] Unknown error codes treated as transient (re-prompt with generic message)

### Code Quality
- [ ] No plaintext passwords in code (no print, no logging)
- [ ] No session tokens printed to stdout (only in response from auth service)
- [ ] All file I/O wrapped in try/except for `OSError`
- [ ] All service layer calls check dict keys defensively
- [ ] Click subcommands properly decorated and registered to `main()` group
- [ ] Entry point in `__main__.py` delegates to `main()`
- [ ] Imports: `click`, `Path`, `os`, `sys`, `shopbot.auth`, `shopbot.agent`
- [ ] Type hints on all functions
- [ ] No hardcoded paths; use `Path.home()` for user directory

---

*End of Layer 4 Specification*
