# Features Backlog — ShopBot

> Extracted from `docs/architecture_spec.md` and `docs/research/research.md`.  
> Organized by logical dependency layers. Each feature is atomic and independently deliverable.

---

## Layer 0: Infrastructure & Scaffolding

These features establish the project skeleton, tooling, and data layer. Every downstream feature depends on them.

---

### FEAT-001 — Project Scaffold & Build Tooling

**Scope:** Initialize the Python package structure, install runtime and dev dependencies, configure the build system, and set up tooling (Black, flake8, mypy, pytest) so all subsequent development has a consistent environment.

**Upstream Dependencies:** None.

**Functional Goals:**
- [ ] Create `shopbot/` package with `__init__.py`
- [ ] Define `pyproject.toml` with project metadata, dependencies, and tool config (Black line-length, pytest options, mypy settings)
- [ ] Create `requirements.txt` (or `pip install -e .` path)
- [ ] Create `.gitignore` (exclude `~/.shopbot/`, `.env`, `__pycache__/`, `.mypy_cache/`, `.pytest_cache/`)
- [ ] Initialize git repository
- [ ] Install all dependencies: `openai`, `bcrypt`, `click`, `pydantic`, `black`, `flake8`, `mypy`, `pytest`, `pytest-cov`
- [ ] Verify `black .` , `flake8`, `mypy`, and `pytest` all pass on the empty scaffold

---

### FEAT-002 — Configuration Module (`config.py`)

**Scope:** Implement the single source of truth for all environment-variable-driven configuration: API key, base URL, DB path, session directory, and security constants. All other modules import from here rather than reading `os.environ` directly.

**Upstream Dependencies:** FEAT-001.

**Functional Goals:**
- [ ] Read `OPENROUTER_API_KEY` from environment (required; raise `ConfigurationError` if missing)
- [ ] Default `OPENAI_BASE_URL = "https://openrouter.ai/api/v1"`
- [ ] Default `DB_PATH = Path.home() / ".shopbot" / "shopbot.db"`
- [ ] Default `SESSIONS_DIR = Path.home() / ".shopbot" / "sessions"`
- [ ] Allow `SHOPBOT_DB_PATH` and `SHOPBOT_SESSION_DIR` env var overrides
- [ ] `BCRYPT_COST = 12`, `SESSION_MAX_AGE_HOURS = 24`
- [ ] `LLM_MODEL = "gpt-4o"`, `LLM_MAX_TOKENS = 1024`, `MESSAGE_HISTORY_LIMIT = 20`
- [ ] All constants exported as module-level names

---

### FEAT-003 — Database Layer (`db.py`)

**Scope:** Implement SQLite connection management, schema initialization, WAL mode, foreign-key enforcement, and all raw query functions. Every other module that touches the database calls through this layer.

**Upstream Dependencies:** FEAT-002.

**Functional Goals:**
- [ ] `get_connection()` — opens or reuses a SQLite connection to `DB_PATH`, enables WAL and foreign keys
- [ ] `init_db()` — runs `CREATE TABLE IF NOT EXISTS` for `users`, `sessions`, `products`, `orders`
- [ ] Ensure `~/.shopbot/` and `~/.shopbot/sessions/` directories exist on init
- [ ] User queries: `insert_user()`, `fetch_user_by_username()`, `fetch_user_by_id()`
- [ ] Session queries: `insert_session()`, `fetch_session()`, `update_session_activity()`, `delete_expired_sessions()`
- [ ] Product queries: `fetch_product()`, `fetch_all_products()`, `update_stock()`
- [ ] Order queries: `insert_order()`, `fetch_order()`, `fetch_orders_by_user()`, `update_order_status()`
- [ ] All queries use parameterized `?` placeholders — zero string interpolation
- [ ] `BEGIN IMMEDIATE` isolation on write transactions that depend on a prior read (stock check → order insert)

---

## Layer 1: Authentication & Session Management

These features build on the data layer to provide user registration, login, and session validation.

---

### FEAT-004 — User Registration (`auth.py` — register)

**Scope:** Implement the `register` flow: validate username and password format, hash the password with bcrypt, insert into `users` table, handle duplicate-username rejection.

**Upstream Dependencies:** FEAT-003.

**Functional Goals:**
- [ ] Validate username: alphanumeric, 3–32 characters
- [ ] Validate password: minimum 8 characters, reject common patterns
- [ ] `bcrypt.hashpw(password, bcrypt.gensalt(rounds=12))` — never store plaintext
- [ ] `INSERT INTO users` with UNIQUE constraint; catch `IntegrityError` on duplicate
- [ ] Return structured result: `{"success": True, "user_id": ...}` or `{"success": False, "error": "..."}`
- [ ] Password never logged, echoed, or included in return value

---

### FEAT-005 — User Login & Session Creation (`auth.py` — login)

**Scope:** Implement the `login` flow: fetch user by username, verify password with bcrypt, create a UUID4 session token, insert into `sessions`, return the token.

**Upstream Dependencies:** FEAT-003, FEAT-004.

**Functional Goals:**
- [ ] `bcrypt.checkpw(provided_password, stored_hash)` — verify credentials
- [ ] Generate UUID4 token on successful login
- [ ] `INSERT INTO sessions (token, user_id)` — create session row
- [ ] Return `{"success": True, "token": "..."}` or `{"success": False, "error": "..."}`
- [ ] Token never logged or printed in user-facing output

---

### FEAT-006 — Session Validation & Expiry (`auth.py` — validate)

**Scope:** Implement session lookup, expiry check (24h inactivity), and `last_used_at` touch. Used by the CLI before every `chat` command.

**Upstream Dependencies:** FEAT-003, FEAT-005.

**Functional Goals:**
- [ ] `validate_session(token)` — query `sessions` by token, check `last_used_at` against 24h threshold
- [ ] Touch `last_used_at = datetime('now')` on valid session
- [ ] Return `{"valid": True, "user_id": ...}` or `{"valid": False, "error": "..."}`
- [ ] Distinguish "not found" from "expired" in error messages
- [ ] `delete_expired_sessions()` — cleanup task for stale rows

---

## Layer 2: Core API — Products & Orders

These features implement the business domain: product browsing, order lifecycle, and stock management. They are the "tools" the LLM will call.

---

### FEAT-007 — Product Catalog & Browsing

**Scope:** Implement product lookup and catalog listing. These are read-only queries that the LLM can use to answer "what products are available?" and "what's the price of X?"

**Upstream Dependencies:** FEAT-003.

**Functional Goals:**
- [ ] `list_products()` — return all products with id, name, price, stock, description
- [ ] `get_product(product_id)` — return a single product by id
- [ ] `search_products(query)` — simple name/description substring match
- [ ] Handle empty catalog gracefully (friendly message, not error)
- [ ] Handle non-existent product ID with clear error

---

### FEAT-008 — Place Order (with Stock Validation)

**Scope:** Implement the core `place_order` tool: validate stock availability within a `BEGIN IMMEDIATE` transaction, decrement stock, insert order.

**Upstream Dependencies:** FEAT-003, FEAT-007.

**Functional Goals:**
- [ ] `place_order(user_id, product_id, quantity)` — validate product exists
- [ ] Check `stock_quantity >= quantity` before proceeding
- [ ] `BEGIN IMMEDIATE` → read stock → insert order → update stock → COMMIT
- [ ] Rollback on any failure (IntegrityError, insufficient stock)
- [ ] Return `{"success": True, "order_id": ...}` or `{"success": False, "error": "..."}`
- [ ] Reject `quantity <= 0` with validation error
- [ ] Concurrent stock depletion test: two simultaneous orders for the last item — second must fail

---

### FEAT-009 — Order Status & History

**Scope:** Implement order lookup by ID and order listing by user. The LLM uses these to answer "what's the status of my order?" and "show me my orders."

**Upstream Dependencies:** FEAT-003, FEAT-008.

**Functional Goals:**
- [ ] `get_order(order_id, user_id)` — return order details, product name, status, timestamp
- [ ] `list_user_orders(user_id)` — return all orders for a user, newest first
- [ ] Verify order ownership (user_id must match) — prevent cross-user data access
- [ ] Handle non-existent order ID with clear error

---

### FEAT-010 — Cancel Order

**Scope:** Implement the `cancel_order` tool: validate current status, transition `pending → cancelled`. Reject cancellation of `fulfilled` orders. Idempotent on already-cancelled.

**Upstream Dependencies:** FEAT-003, FEAT-008.

**Functional Goals:**
- [ ] `cancel_order(order_id, user_id)` — verify order exists and belongs to user
- [ ] Allow cancel only if `status = 'pending'`
- [ ] Reject with clear message if `status = 'fulfilled'` (terminal)
- [ ] Idempotent on `status = 'cancelled'` — return success without error
- [ ] Restore stock quantity on cancellation (add back the ordered quantity)
- [ ] Use `BEGIN IMMEDIATE` for the read-check-write sequence

---

### FEAT-011 — Modify Order (Quantity Change)

**Scope:** Implement the `modify_order` tool: change the quantity of a pending order. Reject if fulfilled. Handle stock re-validation (if increasing quantity, check available stock).

**Upstream Dependencies:** FEAT-003, FEAT-008, FEAT-010.

**Functional Goals:**
- [ ] `modify_order(order_id, user_id, new_quantity)` — verify order exists and belongs to user
- [ ] Allow only if `status = 'pending'`; reject fulfilled with clear message
- [ ] If increasing quantity: check that sufficient stock exists (same race-safe pattern as place_order)
- [ ] If decreasing quantity: restore the difference to stock
- [ ] Use `BEGIN IMMEDIATE` for the read-check-write sequence
- [ ] Return `{"success": True, "new_quantity": ...}` or `{"success": False, "error": "..."}`
- [ ] Reject `new_quantity <= 0`

---

## Layer 3: LLM Integration & Agentic Loop

These features connect the core API to the LLM, enabling the conversational shopping assistant.

---

### FEAT-012 — Pydantic Models (`models.py`)

**Scope:** Define all Pydantic models for input validation at the application boundary, especially LLM-generated tool parameters. Every tool function validates its input through a model before executing.

**Upstream Dependencies:** FEAT-001.

**Functional Goals:**
- [ ] `UserCreate` — username: `str` (3–32, alphanumeric), password: `str` (8+)
- [ ] `UserLogin` — username: `str`, password: `str`
- [ ] `SessionInfo` — token: `str`, user_id: `int`, created_at: `datetime`, last_used_at: `datetime`
- [ ] `Product` — id: `int`, name: `str`, price: `float`, stock_quantity: `int`, description: `str`
- [ ] `OrderInput` — product_id: `int`, quantity: `int` (min 1)
- [ ] `OrderStatus` — order_id: `int`, product_name: `str`, quantity: `int`, status: `str`, created_at: `datetime`
- [ ] `OrderModifyInput` — order_id: `int`, new_quantity: `int` (min 1)

---

### FEAT-013 — Tool Definitions (`tools.py`)

**Scope:** Define the JSON Schema tool definitions and their corresponding Python functions. Each tool pairs a docstring (→ LLM description) with a Pydantic-validated implementation.

**Upstream Dependencies:** FEAT-008, FEAT-009, FEAT-010, FEAT-011, FEAT-012.

**Functional Goals:**
- [ ] `list_products` tool — schema + function, wraps FEAT-007
- [ ] `get_product` tool — schema + function, wraps FEAT-007
- [ ] `place_order` tool — schema + function, wraps FEAT-008
- [ ] `get_order` tool — schema + function, wraps FEAT-009
- [ ] `list_my_orders` tool — schema + function, wraps FEAT-009
- [ ] `cancel_order` tool — schema + function, wraps FEAT-010
- [ ] `modify_order` tool — schema + function, wraps FEAT-011
- [ ] `TOOL_DEFINITIONS` list — the complete array passed to the LLM API
- [ ] `TOOL_MAP` dict — maps tool name string to Python function
- [ ] Each tool function catches exceptions and returns a structured dict (never lets exceptions propagate to the agent loop)

---

### FEAT-014 — Agentic Loop (`agent.py`)

**Scope:** Implement the core LLM conversation loop: build messages array, call OpenRouter API, dispatch `tool_calls`, accumulate results, return final response. Handles truncation, error recovery, and message persistence.

**Upstream Dependencies:** FEAT-002, FEAT-006, FEAT-013.

**Functional Goals:**
- [ ] `process_message(user_message, session_token)` — the main entry point
- [ ] Validate session before processing (via FEAT-006)
- [ ] Load conversation history from `~/.shopbot/sessions/<token>.json`
- [ ] Build messages array: system prompt + history + new user message
- [ ] Call `client.chat.completions.create()` with `tools=TOOL_DEFINITIONS`
- [ ] Handle `finish_reason = "tool_calls"`: iterate tool calls, dispatch via `TOOL_MAP`, append tool results
- [ ] Handle `finish_reason = "stop"`: return assistant text as final response
- [ ] Loop until the model responds with text (max N iterations to prevent infinite loops)
- [ ] Message truncation: keep last `MESSAGE_HISTORY_LIMIT` exchanges, drop oldest
- [ ] Persist updated conversation history back to the session file
- [ ] Handle API errors (timeout, 429, auth failure) with user-friendly messages
- [ ] System prompt constrains the LLM to only use defined tools (prompt-injection mitigation)

---

## Layer 4: CLI Interface

These features implement the user-facing command-line interface.

---

### FEAT-015 — CLI Entry Point & Command Dispatch (`main.py`)

**Scope:** Implement the `click`-based CLI with `register`, `login`, and `chat` subcommands. Handle session token persistence, routing, and user I/O (prompts, `getpass` for passwords).

**Upstream Dependencies:** FEAT-004, FEAT-005, FEAT-014.

**Functional Goals:**
- [ ] `python -m shopbot` entry point via `__main__.py`
- [ ] `register` subcommand: prompt for username/password, call FEAT-004, display result
- [ ] `login` subcommand: prompt for username/password, call FEAT-005, persist token to `~/.shopbot/session.txt`
- [ ] `chat` subcommand: read session token (from `--token` flag or `~/.shopbot/session.txt`), enter REPL loop, call FEAT-014 for each input
- [ ] `--help` on all subcommands
- [ ] `getpass.getpass()` for password input — no echo, no history
- [ ] Graceful exit on `Ctrl+C`, `Ctrl+D`, `"exit"`, `"quit"`
- [ ] Error messages printed to stderr, not stdout

---

### FEAT-016 — REPL Chat Loop

**Scope:** The interactive chat experience within the `chat` subcommand: display prompts, stream or print LLM responses, handle multi-line input, maintain session context.

**Upstream Dependencies:** FEAT-015.

**Functional Goals:**
- [ ] `You: ` prompt, read line from stdin
- [ ] Print assistant response with `ShopBot: ` prefix
- [ ] Handle special commands within REPL: `/help`, `/clear`, `/exit`
- [ ] Multi-line input detection (e.g., paste support)
- [ ] Graceful handling of empty input (re-prompt)
- [ ] Error display: API errors shown as `[Error: ...]` without crashing the REPL

---

## Layer 5: Data & Operations

These features support the application lifecycle: seeding, maintenance, and idempotent operations.

---

### FEAT-017 — Seed Data Script (`seed.py`)

**Scope:** Implement an idempotent seed script that populates the products table with sample data. Safe to run multiple times — uses `INSERT OR IGNORE` or checks existence first.

**Upstream Dependencies:** FEAT-003.

**Functional Goals:**
- [ ] Insert 6–10 sample products (name, price, stock, description)
- [ ] Idempotent: skip products that already exist (by name or id)
- [ ] Runnable via `python -m shopbot.seed`
- [ ] Log what was inserted / skipped to stdout
- [ ] Include a mix of price ranges and stock levels

---

## Layer 6: Web Frontend Interface (REST API & UI)

These features expose the ShopBot engine via HTTP and provide a modern web-based chat interface.

---

### FEAT-018 — FastAPI Service Layer & REST Endpoints

**Scope:** Implement a lightweight HTTP server using FastAPI to expose core authentication and chat functionality as JSON REST endpoints. The API acts as a bridge between the web frontend and the Python business logic.

**Upstream Dependencies:** FEAT-004, FEAT-005, FEAT-014.

**Functional Goals:**
- [ ] Initialize FastAPI app with standard middleware (CORS, logging, error handling)
- [ ] `POST /api/register` — accepts JSON `{"username": "...", "password": "..."}`, calls FEAT-004, returns `{"success": true, "user_id": ...}` or error
- [ ] `POST /api/login` — accepts JSON `{"username": "...", "password": "..."}`, calls FEAT-005, returns `{"success": true, "token": "..."}` or error
- [ ] `POST /api/chat` — accepts JSON `{"message": "...", "token": "..."}`, validates session (FEAT-006), calls FEAT-014, returns `{"success": true, "response": "..."}` or error
- [ ] Secure token handling: tokens in request body (not cookies for this MVP)
- [ ] Error responses include `{"success": false, "error": "...", "code": "..."}`
- [ ] Rate limiting on auth endpoints (optional but recommended)
- [ ] CORS configured for frontend origin
- [ ] Request validation via Pydantic models
- [ ] Runnable via `python -m uvicorn shopbot.api:app --reload` or custom CLI wrapper

---

### FEAT-019 — Responsive HTML/CSS Chat Interface

**Scope:** Create a single-page chat application with a modern UI that mimics popular chat apps. The interface communicates with the FastAPI backend via `fetch()` and displays real-time conversation without page reloads.

**Upstream Dependencies:** FEAT-018.

**Functional Goals:**
- [ ] `templates/index.html` — single-page app structure
  - [ ] Fixed header with ShopBot branding and logout button
  - [ ] Scrollable message container (center, full height minus header/footer)
  - [ ] Fixed input bar at bottom with send button and input field
  - [ ] Login/register forms shown before chat (toggle with button or route)
- [ ] `static/styles.css` — responsive design
  - [ ] Message bubbles: alternating left (user) / right (assistant) alignment
  - [ ] User messages: light background, right-aligned
  - [ ] Assistant messages: colored background (e.g., blue), left-aligned
  - [ ] Input field spans full width at bottom, send button inline
  - [ ] Mobile responsive: stack on small screens, adapt font sizes
  - [ ] Dark mode support (optional but nice-to-have)
- [ ] `static/app.js` — frontend logic
  - [ ] `fetch()` calls to `/api/register`, `/api/login`, `/api/chat`
  - [ ] On send: capture input, POST to `/api/chat` with current token
  - [ ] Append user message to DOM immediately (optimistic UI)
  - [ ] Show loading spinner / "ShopBot is thinking..." while API request pending
  - [ ] Append assistant response to DOM when received
  - [ ] Store token in `localStorage` for session persistence across page reloads
  - [ ] Clear messages and reset UI on logout
  - [ ] Handle API errors gracefully: display error message in chat or alert
- [ ] No external CDN dependencies — inline all CSS and use vanilla JS (no jQuery, React, etc. for MVP)

---

## Layer 7: Developer Experience & Testing

---

### FEAT-020 — Test Infrastructure & Fixtures (`conftest.py`)

**Scope:** Set up pytest fixtures for in-memory SQLite, sample data, and mock API clients. Every test file imports from here.

**Upstream Dependencies:** FEAT-001.

**Functional Goals:**
- [ ] `in_memory_db` fixture — creates an in-memory SQLite DB, runs `init_db()`, yields connection, tears down
- [ ] `sample_product` fixture — inserts a product, returns its dict
- [ ] `sample_user` fixture — registers a user, returns user dict
- [ ] `sample_session` fixture — creates a session for `sample_user`, returns token
- [ ] `mock_openai_client` fixture — patches `openai.OpenAI` to return controlled responses
- [ ] `tmp_session_dir` fixture — uses `tmp_path` for session file isolation

---

### FEAT-021 — Auth Tests (`test_auth.py`)

**Scope:** Full test coverage for registration, login, and session validation — happy paths, error states, and boundary conditions.

**Upstream Dependencies:** FEAT-020, FEAT-004, FEAT-005, FEAT-006.

**Functional Goals:**
- [ ] `test_register_user_success` — valid registration returns user_id
- [ ] `test_register_duplicate_username_raises` — duplicate username returns error
- [ ] `test_register_invalid_username_short` — < 3 chars rejected
- [ ] `test_register_invalid_username_special_chars` — non-alphanumeric rejected
- [ ] `test_register_short_password_rejected` — < 8 chars rejected
- [ ] `test_login_success` — valid credentials return token
- [ ] `test_login_wrong_password` — bad password returns error
- [ ] `test_login_nonexistent_user` — unknown username returns error
- [ ] `test_session_validation_valid` — valid token returns user_id
- [ ] `test_session_validation_expired` — expired token returns error
- [ ] `test_session_validation_invalid_token` — garbage token returns error

---

### FEAT-022 — Database Tests (`test_db.py`)

**Scope:** Test schema initialization, query functions, constraint enforcement, and edge cases.

**Upstream Dependencies:** FEAT-018, FEAT-003.

**Functional Goals:**
- [ ] `test_init_db_creates_tables` — all four tables exist after init
- [ ] `test_init_db_idempotent` — running init twice doesn't error
- [ ] `test_unique_username_constraint` — duplicate username raises IntegrityError
- [ ] `test_product_foreign_key_on_orders` — inserting order with bad product_id fails
- [ ] `test_order_status_check_constraint` — invalid status string rejected
- [ ] `test_wal_mode_enabled` — connection has WAL journal mode
- [ ] `test_foreign_keys_enabled` — PRAGMA foreign_keys returns 1

---

### FEAT-023 — Tools Tests (`test_tools.py`)

**Scope:** Test every tool function — happy path, all error states, stock race conditions, order state transitions.

**Upstream Dependencies:** FEAT-020, FEAT-013.

**Functional Goals:**
- [ ] `test_list_products` — returns catalog
- [ ] `test_list_products_empty_catalog` — no products, friendly message
- [ ] `test_get_product_exists` — single product lookup
- [ ] `test_get_product_not_found` — non-existent ID
- [ ] `test_place_order_success` — valid order decrements stock and returns order_id
- [ ] `test_place_order_insufficient_stock` — quantity > stock rejected
- [ ] `test_place_order_negative_quantity` — rejected by validation
- [ ] `test_place_order_nonexistent_product` — rejected
- [ ] `test_get_order_success` — returns order with product name
- [ ] `test_get_order_wrong_owner` — cross-user access rejected
- [ ] `test_get_order_not_found` — non-existent ID
- [ ] `test_cancel_order_pending` — pending → cancelled, stock restored
- [ ] `test_cancel_order_fulfilled_rejected` — fulfilled cannot be cancelled
- [ ] `test_cancel_order_already_cancelled_idempotent` — no-op on already cancelled
- [ ] `test_modify_order_increase_quantity` — stock re-checked, sufficient stock permits
- [ ] `test_modify_order_increase_insufficient_stock` — rejected
- [ ] `test_modify_order_decrease_quantity` — stock restored correctly
- [ ] `test_modify_order_fulfilled_rejected` — fulfilled cannot be modified
- [ ] `test_concurrent_stock_depletion_prevents_oversell` — race condition test

---

### FEAT-024 — Agent Loop Tests (`test_agent.py`)

**Scope:** Test the agentic loop: tool dispatch routing, message construction, history persistence, error recovery, and truncation.

**Upstream Dependencies:** FEAT-020, FEAT-014.

**Functional Goals:**
- [ ] `test_tool_dispatch_by_name` — correct function called for each tool name
- [ ] `test_unknown_tool_name` — graceful error, no crash
- [ ] `test_api_error_recovery` — API timeout returns user-friendly message
- [ ] `test_session_validation_called` — session checked before every message
- [ ] `test_history_persistence` — messages saved to session file
- [ ] `test_history_truncation` — old messages dropped when limit exceeded
- [ ] `test_loop_terminates_on_stop_reason` — doesn't infinite-loop

---

## Dependency Graph (Summary)

```
FEAT-001 (Scaffold)
  ├── FEAT-002 (Config)
  │     └── FEAT-003 (Database)
  │           ├── FEAT-004 (Register)
  │           │     └── FEAT-005 (Login)
  │           │           └── FEAT-006 (Session Validation)
  │           │                 └── FEAT-014 (Agent Loop) ──→ FEAT-015 (CLI) ──→ FEAT-016 (REPL)
  │           │                                             └─→ FEAT-018 (FastAPI) ──→ FEAT-019 (Web UI)
  │           ├── FEAT-007 (Catalog)
  │           │     └── FEAT-008 (Place Order)
  │           │           ├── FEAT-009 (Order Status)
  │           │           ├── FEAT-010 (Cancel Order)
  │           │           └── FEAT-011 (Modify Order)
  │           ├── FEAT-012 (Pydantic Models)
  │           ├── FEAT-013 (Tool Definitions) ←── (FEAT-007..011)
  │           └── FEAT-017 (Seed Data)
  ├── FEAT-020 (Test Fixtures)
  │     ├── FEAT-021 (Auth Tests)
  │     ├── FEAT-022 (DB Tests)
  │     ├── FEAT-023 (Tools Tests)
  │     └── FEAT-024 (Agent Tests)
```

Features within a layer can often be developed in parallel (e.g., FEAT-007 through FEAT-011 share FEAT-003 as a dependency but are independent of each other). The vertical slice (FEAT-001 → FEAT-003 → FEAT-007 → FEAT-008 → FEAT-012 → FEAT-013 → FEAT-014 → FEAT-015) produces a shippable "place an order via chat" MVP. Adding FEAT-018 and FEAT-019 enables the same core functionality via HTTP REST + web browser.