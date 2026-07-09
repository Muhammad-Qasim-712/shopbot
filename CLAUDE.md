# CLAUDE.md — ShopBot Engineering Constitution

## Project Overview

**ShopBot** is a CLI-based AI shopping assistant powered by the OpenAI API. Users interact with a stateful terminal agent to browse products, place orders, check status, modify orders, and cancel orders. The backend uses SQLite for persistence with bcrypt authentication.

- **Language:** Python 3.12
- **Runtime:** Native Python (no web server for CLI mode)
- **Package Manager:** pip (no requirements.txt yet — install individually or via `pip install -e .` when packaging)
- **Formatter:** Black
- **Linter:** flake8
- **Type Checker:** mypy
- **Test Framework:** pytest
- **ORM:** Raw SQLite3 (stdlib) — no ORM abstraction layer
- **LLM SDK:** `openai` SDK routed through OpenRouter (direct API, no LangChain for the agentic loop)
- **API Provider:** OpenRouter (drop-in `openai` SDK compatibility with `base_url=https://openrouter.ai/api/v1`)
- **CLI Framework:** `click` or `argparse` (stdlib)

---

## 1. Build & Test Commands

```bash
# === Format all Python files ===
black src/ tests/

# === Lint (flake8) ===
flake8 src/ tests/

# === Type check ===
mypy src/

# === Run all tests ===
pytest

# === Run tests with coverage ===
pytest --cov=src/ --cov-report=term-missing

# === Run a single test file ===
pytest tests/test_auth.py -v

# === Run a specific test ===
pytest tests/test_auth.py::test_register_user -v

# === Install dev dependencies ===
pip install black flake8 mypy pytest pytest-cov bcrypt openai click pydantic

# === Set API key (OpenRouter) ===
export OPENROUTER_API_KEY=sk-or-v1-...
# The openai SDK is configured with base_url="https://openrouter.ai/api/v1"
# and api_key from OPENROUTER_API_KEY env var — see config.py

# === Seed sample data (post-DB-init) ===
python -m shopbot.seed
```

---

## 2. Code Style & Conventions

### 2.1 Naming

| Artifact | Convention | Example |
|---|---|---|
| Modules / files | `snake_case` | `auth.py`, `session_manager.py` |
| Classes | `PascalCase` | `SessionManager`, `OrderService` |
| Functions / methods | `snake_case` | `register_user()`, `place_order()` |
| Variables | `snake_case` | `session_token`, `stock_count` |
| Constants | `UPPER_SNAKE_CASE` | `MAX_SESSION_AGE_HOURS` |
| Private (module-internal) | Leading underscore | `_validate_token()` |
| Database tables | `snake_case` (plural) | `users`, `products`, `orders`, `sessions` |
| DB columns | `snake_case` | `password_hash`, `stock_quantity`, `created_at` |

### 2.2 File Structure

```
shopbot/
├── main.py              # Entry point: CLI loop, argparse/click dispatch
├── auth.py              # register, login, session creation/validation
├── config.py            # env vars, constants, DB path
├── db.py                # SQLite connection, schema init, query helpers
├── tools.py             # Tool definitions for the LLM (docstring + schema)
├── agent.py             # Agentic loop: messages array, API call, tool dispatch
├── models.py            # Pydantic models / dataclasses
└── seed.py              # Seed sample data into DB
```

### 2.3 Formatting

- **Line length:** 88 characters (Black default)
- **Indentation:** 4 spaces
- **Quotes:** Double quotes for strings (Black default)
- **Trailing commas:** Yes for multi-line collections
- **Imports:** Grouped per PEP 8 (stdlib → third-party → local), one import per line

### 2.4 Docstrings

- All public functions and methods get a docstring.
- Use triple double-quotes (`"""`).
- First line: summary sentence. Blank line then detailed description if needed.
- Tool functions (in `tools.py`) must include a docstring that describes what the tool does — this becomes the LLM's tool description.

```python
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Place an order for a product.

    Checks stock availability before inserting. Uses BEGIN IMMEDIATE
    to prevent concurrent race conditions.
    """
```

---

## 3. Architecture Patterns

### 3.1 Layered Structure — Core Decoupling

The project follows a strict **service > controller > IO** layering:

```
IO Layer        →  CLI (main.py / click commands)
                        ↓
Controller      →  agent.py   (orchestrates the loop, routes tool_use blocks)
                        ↓
Service Layer   →  auth.py, tools.py   (business logic, no IO or session awareness)
                        ↓
Data Layer      →  db.py   (raw SQL, connection management, schema)
```

**Rules:**
- **Services never import from the IO layer.** `tools.py` does not read CLI flags or print to stdout.
- **`db.py` never imports service modules.** It exposes functions like `fetch_user()`, `insert_order()`, `update_stock()`.
- **`agent.py`** is the only module that couples the LLM SDK to business logic. It calls tool functions and returns results as `tool_result` blocks.

### 3.2 Agentic Loop

The agentic loop is a manual implementation (no LangChain abstraction):

```python
messages = [{"role": "user", "content": user_input}]
while True:
    response = client.chat.completions.create(
        model="gpt-4o",
        max_tokens=1024,
        tools=TOOL_DEFINITIONS,
        messages=messages,
    )
    choice = response.choices[0]
    if choice.finish_reason == "tool_calls":
        for tool_call in choice.message.tool_calls:
            result = dispatch_tool(tool_call.function.name, json.loads(tool_call.function.arguments))
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": str(result),
            })
    else:
        # Final text response — reply to user
        break
```

### 3.3 Tool Definitions

Each tool is defined as a JSON Schema entry alongside a Python function. The Python function's docstring is the tool description. Input validation is done via Pydantic before execution.

```python
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "place_order",
            "description": place_order.__doc__,
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "integer"},
                    "quantity": {"type": "integer", "minimum": 1},
                },
                "required": ["product_id", "quantity"],
            },
        },
    },
]
```

### 3.4 Error Handling

- **Tool execution failures** return structured error messages as `tool_result` content — never let the exception propagate uncaught.
- **Database errors** (constraint violations, deadlocks) are caught in `db.py` and re-raised as domain-specific exceptions or returned as error dicts.
- **API errors** (rate limits, auth failures) are caught in `agent.py` with exponential backoff.
- Use `try/except/finally` for transaction rollback:

```python
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        # ... check stock, insert order, update stock ...
        conn.commit()
        return {"success": True, "order_id": order_id}
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return {"success": False, "error": f"Invalid reference: {e}"}
    finally:
        conn.close()
```

### 3.5 Configuration

```python
# config.py
import os
from pathlib import Path

OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]
OPENAI_BASE_URL = "https://openrouter.ai/api/v1"
DB_PATH = Path.home() / ".shopbot" / "shopbot.db"
SESSIONS_DIR = Path.home() / ".shopbot" / "sessions"
LLM_MODEL = "openai/gpt-4o"          # or "openai/gpt-4o-mini" for cheaper runs
BCRYPT_COST = 12
```

- Never hardcode secrets.
- `OPENROUTER_API_KEY` is read from the environment.
- The `openai` SDK is configured with `base_url="https://openrouter.ai/api/v1"` — this makes it a drop-in replacement for direct OpenAI access.
- All persistent data goes under `~/.shopbot/`.

**Why OpenRouter?** OpenRouter provides a unified API for many LLM providers. The `openai` Python SDK points to OpenRouter's endpoint so you can use free or low-cost models for learning. Switch the `model` string (e.g. `"openai/gpt-4o-mini"`, `"meta-llama/llama-3-8b"`) without changing any code.

### 3.6 Session Management

- Sessions use UUID4 tokens stored in a `sessions` database table.
- Conversation history per session: stored as JSON files in `~/.shopbot/sessions/{token}.json`.
- Session token passed as CLI flag (`--token`) or stored in `~/.shopbot/session.txt`.

---

## 4. Testing Mandates

### 4.1 Coverage Requirements

- **Overall coverage target:** ≥80%.
- **Critical paths must be 100%:** Auth flow, stock-check race conditions, order status transitions.
- **Run coverage check:** `pytest --cov=src/ --cov-report=term-missing`

### 4.2 Test Structure

```
tests/
├── conftest.py        # Fixtures: in-memory SQLite DB, test client, sample data
├── test_auth.py       # Registration, login, session validation
├── test_db.py         # Schema init, queries, edge cases
├── test_tools.py      # Each tool: happy path + all error states
└── test_agent.py      # Agentic loop dispatch, tool routing, error handling
```

### 4.3 Mocking Rules

- **External API calls (OpenRouter/OpenAI) must be mocked** in all tests except integration tests. Use `unittest.mock.patch` to patch `openai.OpenAI` or `httpx.Client`.
- **Database:** Use an in-memory SQLite database (`:memory:`) in `conftest.py` — do not mock `db.py` functions unless testing a specific error condition. Tests should exercise real SQL against the in-memory DB.
- **File system:** Use `tmp_path` fixture (pytest built-in) for session file writes.
- **Never mock the code under test's own functions** unless testing at the boundary of that function. Mock at the I/O boundary (API client, filesystem).

### 4.4 Test Naming

Tests follow `test_<function>_<scenario>` pattern:

```python
def test_register_user_success():
def test_register_duplicate_username_raises():
def test_place_order_insufficient_stock():
def test_cancel_order_already_cancelled_is_idempotent():
def test_cancel_fulfilled_order_rejected():
def test_modify_order_after_fulfillment_rejected():
def test_concurrent_stock_depletion_prevents_oversell():
```

### 4.5 Test Structure (AAA Pattern)

Every test uses Arrange-Act-Assert:

```python
def test_place_order_success(in_memory_db, sample_product):
    # Arrange
    user_id = 1
    product_id = sample_product["id"]  # stock = 10

    # Act
    result = place_order(user_id=user_id, product_id=product_id, quantity=3)

    # Assert
    assert result["success"] is True
    assert result["order_id"] is not None
```

### 4.6 Edge Cases Every Test Suite Must Cover

| Service | Required Test Scenarios |
|---|---|
| **Auth** | Registration success, duplicate username, missing fields, invalid password format, session expiry, invalid token |
| **Products** | Product lookup (exists, missing), stock query, empty catalog |
| **Orders** | Place order (in-stock, insufficient stock, negative quantity, non-existent product), check status, modify (pending, fulfilled → rejected), cancel (pending → success, already cancelled → idempotent, fulfilled → rejected) |
| **Agent** | Tool dispatch by name, unknown tool name, API error recovery, message truncation at limit |

---

## 5. Security & Operational Rules

1. **Parameterized queries everywhere.** Never use f-strings or string concatenation for SQL.
2. **bcrypt cost ≥ 12.** Never log or echo passwords.
3. **Session tokens are never logged or printed** in user-facing output.
4. **API key from environment only (`OPENROUTER_API_KEY`).** Never hardcode or commit.
5. **`~/.shopbot/` and `.env` must be in `.gitignore`.**
6. **Transaction safety:** Use `BEGIN IMMEDIATE` for any write that depends on a prior read (stock check → order insert).
7. **Tool input validation:** Validate all LLM-proposed parameters via Pydantic before execution. Never trust the LLM.
8. **`seed.py` is idempotent** — safe to run multiple times.