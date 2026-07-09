# Layer 0: Infrastructure & Scaffolding — Specification

> **Applies to:** FEAT-001 (Project Scaffold & Build Tooling), FEAT-002 (Configuration Module), FEAT-003 (Database Layer)
> **Upstream Dependencies:** None
> **Downstream Dependencies:** FEAT-004 through FEAT-022 (all downstream features)
> **Status:** Draft
> **Last Updated:** 2026-07-09

---

## 1. Goal

Establish the complete project skeleton, tooling configuration, environment-driven configuration layer, and database layer so that every downstream feature (authentication, products, orders, LLM integration, CLI) can be developed against a consistent, verified foundation. By the end of Layer 0, the following must be true:

- The Python package is installable and importable (`python -m shopbot` produces a clean entry-point message).
- All code formatters, linters, type checkers, and test runners pass on the empty scaffold.
- A single `config.py` module is the exclusive source of truth for all environment-driven settings.
- A `db.py` module manages SQLite connections, schema initialization, and all raw query functions with parameterized SQL, WAL mode, and foreign-key enforcement.
- The data directory `~/.shopbot/` (with `sessions/` subdirectory) is created on first database initialization.

---

## 2. Functional Requirements

### 2.1 FEAT-001 — Project Scaffold & Build Tooling

#### 2.1.1 Package Structure

```
shopbot/
├── __init__.py              # Empty or version string
├── __main__.py              # Entry point: `python -m shopbot` → prints usage or version
├── config.py                # (FEAT-002)
├── db.py                    # (FEAT-003)
├── auth.py                  # (Layer 1)
├── agent.py                 # (Layer 3)
├── models.py                # (Layer 3)
├── tools.py                 # (Layer 3)
├── seed.py                  # (Layer 5)
└── main.py                  # (Layer 4)
tests/
├── __init__.py              # Empty
├── conftest.py              # (Layer 6)
├── test_auth.py             # (Layer 6)
├── test_db.py               # (Layer 6)
├── test_tools.py            # (Layer 6)
└── test_agent.py            # (Layer 6)
docs/
├── specs/
│   └── Layer_0.md           # This file
├── architecture_spec.md
└── research/
    └── research.md
pyproject.toml                # Project metadata, dependencies, tool config
.gitignore
README.md
```

#### 2.1.2 `pyproject.toml` Configuration

**Required sections:**
- `[build-system]` — `setuptools` with `wheel` backend
- `[project]` — name (`shopbot`), version (`0.1.0`), Python version constraint (`>=3.12`), runtime dependencies (`openai`, `bcrypt`, `click`, `pydantic`)
- `[project.optional-dependencies]` — `dev` group (`black`, `flake8`, `mypy`, `pytest`, `pytest-cov`)
- `[tool.black]` — `line-length = 88`
- `[tool.flake8]` — `max-line-length = 88`
- `[tool.mypy]` — `python_version = "3.12"`, `strict = true` (or loosened per-module ignore list), `ignore_missing_imports = true` for `bcrypt`
- `[tool.pytest.ini_options]` — `testpaths = ["tests"]`, `addopts = "-v --tb=short"`

#### 2.1.3 `.gitignore` Entries

```
# Environments
.env
venv/
.venv/

# Python
__pycache__/
*.py[cod]
*.egg-info/
dist/
build/

# Tooling
.mypy_cache/
.pytest_cache/

# Application data
~/.shopbot/

# IDE
.vscode/
.idea/
```

#### 2.1.4 `__main__.py` Behavior

When invoked as `python -m shopbot` with no arguments, print a usage banner:

```
ShopBot v0.1.0 — AI Shopping Assistant
Usage: python -m shopbot <command> [options]

Commands:
  register    Create a new account
  login       Sign in to existing account
  chat       Start a shopping session

Run `python -m shopbot <command> --help` for details.
```

Exit with code 0.

#### 2.1.5 Tool Verification

All of the following commands must pass on the empty scaffold (before any feature code is written):

| Command | Expected Result |
|---|---|
| `black --check shopbot/ tests/` | Exit 0, "no files to modify" |
| `flake8 shopbot/ tests/` | Exit 0, no output |
| `mypy shopbot/` | Exit 0 (or only known ignore-list warnings) |
| `pytest` | Exit 0, at least 1 collected test (placeholder, or 0 if no tests yet) |
| `python -m shopbot` | Exit 0, shows usage banner |

---

### 2.2 FEAT-002 — Configuration Module (`config.py`)

#### 2.2.1 Module Interface

```python
# All names are module-level constants. Import directly:
#   from shopbot.config import DB_PATH, OPENROUTER_API_KEY, ...

# --- Required (raises error if missing) ---
OPENROUTER_API_KEY: str          # From os.environ["OPENROUTER_API_KEY"]

# --- API base URL (optional override) ---
OPENAI_BASE_URL: str             # From os.environ.get("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")

# --- Paths (optional overrides) ---
DB_PATH: Path                    # From os.environ.get("SHOPBOT_DB_PATH", Path.home() / ".shopbot" / "shopbot.db")
SESSIONS_DIR: Path               # From os.environ.get("SHOPBOT_SESSION_DIR", Path.home() / ".shopbot" / "sessions")

# --- Security constants ---
BCRYPT_COST: int                 # 12 (no env-var override in baseline)
SESSION_MAX_AGE_HOURS: int       # 24 (no env-var override in baseline)

# --- LLM constants ---
LLM_MODEL: str                   # "gpt-4o" (no env-var override in baseline)
LLM_MAX_TOKENS: int              # 1024 (no env-var override in baseline)
MESSAGE_HISTORY_LIMIT: int       # 20 (no env-var override in baseline)
```

#### 2.2.2 Error Handling

- Raise `ConfigurationError` (a custom exception defined in `config.py`, subclass of `Exception`) if `OPENROUTER_API_KEY` is missing.
- `ConfigurationError` message must include the variable name and a human-readable instruction: `"OPENROUTER_API_KEY is not set. Set it via 'export OPENROUTER_API_KEY=sk-or-v1-...'"`
- Do NOT raise on missing optional overrides — silently fall back to defaults.

#### 2.2.3 Import Rules

- `config.py` must have zero imports from the `shopbot` package. It may import from:
  - `os` (stdlib)
  - `pathlib.Path` (stdlib)
- No other `shopbot.*` module may read `os.environ` directly for configuration values. All environment access goes through `config.py`.

#### 2.2.4 Message History Truncation Rule

While `MESSAGE_HISTORY_LIMIT` is defined in `config.py`, the truncation logic lives in `agent.py`. The invariant is:

> **Truncation preserves structural integrity of the conversation array.**
> 1. The system prompt (index 0, if present) is always preserved.
> 2. When the array exceeds `MESSAGE_HISTORY_LIMIT`, drop the oldest complete user+assistant turn from index 1 until the count is ≤ limit.
> 3. A "complete turn" consists of a user message followed by one or more assistant+tool pairs. Never drop a `tool` result without its triggering `assistant` message with `tool_calls`, and vice versa. Pairs are always dropped together.
> 4. If no full turn can be dropped without violating the pair invariant, keep the oldest remaining messages below the limit.

This rule is referenced in the Layer 3 (FEAT-014) agentic loop spec.

#### 2.2.5 ConfigurationError Serialization

`ConfigurationError` must be a public name so downstream code (e.g., `main.py` entry point) can catch it and print a user-friendly message to stderr before exiting.

---

### 2.3 FEAT-003 — Database Layer (`db.py`)

#### 2.3.1 Connection Management

```python
def get_connection() -> sqlite3.Connection:
    """Open a new connection to DB_PATH.

    Enables:
    - WAL journal mode: PRAGMA journal_mode=WAL
    - Foreign keys: PRAGMA foreign_keys=ON
    - Row factory: sqlite3.Row (dict-like access)
    """
```

- `get_connection()` is idempotent at the module level — but for thread safety, each call opens a new connection. (SQLite connections are not thread-safe by default; `check_same_thread=False` is not set — the current design is single-threaded.)
- The `~/.shopbot/` and `~/.shopbot/sessions/` directories are created by `init_db()` (not by `get_connection()`), using `Path.mkdir(parents=True, exist_ok=True)`.

#### 2.3.2 Schema Initialization

```python
def init_db(db_path: Path | str | None = None) -> None:
    """Create the database directory, connect, and run all CREATE TABLE IF NOT EXISTS statements.

    Opens a connection, runs DDL, then closes the connection (internal connection is not exposed).
    Accepts an optional `db_path` override. When `db_path` is None (default), uses config.DB_PATH.
    When `db_path` is the string `":memory:"` (test mode), skips directory creation and uses an
    ephemeral in-memory database.
    """
```

Tables created (see `architecture_spec.md` §2.2–2.5 for full DDL):

```sql
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sessions (
    token        TEXT PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id),
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    last_used_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS products (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL,
    price          REAL    NOT NULL,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    description    TEXT    DEFAULT ''
);

CREATE TABLE IF NOT EXISTS orders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    status     TEXT    NOT NULL DEFAULT 'pending'
                         CHECK (status IN ('pending', 'fulfilled', 'cancelled')),
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
```

- `init_db()` MUST be idempotent — running it multiple times must not error or duplicate data.
- `init_db()` MUST create the directory `~/.shopbot/` and `~/.shopbot/sessions/` if they do not exist.
- `init_db()` MUST close its internal connection before returning (the caller does not manage a connection handle).
- When `db_path` is `:memory:` (test mode), `init_db()` skips directory creation, uses `:memory:` as the database path, and the connection is ephemeral (closed on return).

#### 2.3.3 Query Functions

All query functions accept an **optional `conn` parameter** to support transaction-safe composition:

```python
# Every query function's first param after domain args:
conn: sqlite3.Connection | None = None
```

**Connection lifecycle rule:**
- If `conn` is provided: the function uses that connection and does **not** close it. The caller manages lifecycle.
- If `conn` is `None` (default): the function calls `get_connection()` internally, runs the query, calls `conn.close()`, and returns. The caller does not manage any connection.

This lets singleton reads (`fetch_product(42)`) work without connection boilerplate, while transaction callers pass the same `conn` to every query function in a transaction block.

All query functions use `sqlite3` parameterized queries (`?` placeholders). No string interpolation or f-strings for SQL values.

**User queries:**

```python
def insert_user(username: str, password_hash: str, conn: sqlite3.Connection | None = None) -> int:
    """Insert a new user. Returns the new user's id. Raises sqlite3.IntegrityError on duplicate username."""

def fetch_user_by_username(username: str, conn: sqlite3.Connection | None = None) -> dict | None:
    """Return user dict (id, username, password_hash, created_at) or None."""

def fetch_user_by_id(user_id: int, conn: sqlite3.Connection | None = None) -> dict | None:
    """Return user dict or None."""
```

**Session queries:**

```python
def insert_session(token: str, user_id: int, conn: sqlite3.Connection | None = None) -> None:
    """Insert a new session row."""

def fetch_session(token: str, conn: sqlite3.Connection | None = None) -> dict | None:
    """Return session dict (token, user_id, created_at, last_used_at) or None."""

def update_session_activity(token: str, conn: sqlite3.Connection | None = None) -> None:
    """UPDATE last_used_at = datetime('now') WHERE token = ?."""

def delete_expired_sessions(max_age_hours: int | None = None, conn: sqlite3.Connection | None = None) -> int:
    """DELETE sessions where last_used_at < datetime('now', ?).

    Default `max_age_hours` is SESSION_MAX_AGE_HOURS from config.py.
    This is an IDLE timeout: sessions are deleted based on last_used_at,
    not created_at — an actively used session never expires.
    Returns count deleted.
    """
```

**Product queries:**

```python
def fetch_product(product_id: int, conn: sqlite3.Connection | None = None) -> dict | None:
    """Return product dict (id, name, price, stock_quantity, description) or None."""

def fetch_all_products(conn: sqlite3.Connection | None = None) -> list[dict]:
    """Return list of all product dicts. Empty list if no products."""

def update_stock(product_id: int, delta: int, conn: sqlite3.Connection | None = None) -> None:
    """Adjust stock by delta (positive to increase, negative to decrease).

    WARNING: When called without `conn`, this function uses its own connection
    and the UPDATE auto-commits independently. This is SAFE only for standalone
    adjustments (e.g., admin restock). For read-then-write sequences (e.g., order
    placement), the caller MUST provide `conn` and wrap both the read and write
    in a BEGIN IMMEDIATE / COMMIT block.
    """
```

**Order queries:**

```python
def insert_order(user_id: int, product_id: int, quantity: int, conn: sqlite3.Connection | None = None) -> int:
    """Insert an order. Returns the new order id.

    WARNING: When called without `conn`, this function opens its own connection
    and auto-commits outside any application-level transaction. For read-then-write
    sequences, the caller MUST provide `conn` and wrap the operation in
    a BEGIN IMMEDIATE / COMMIT block.
    """

def fetch_order(order_id: int, conn: sqlite3.Connection | None = None) -> dict | None:
    """Return order dict (id, user_id, product_id, quantity, status, created_at) or None."""

def fetch_orders_by_user(user_id: int, conn: sqlite3.Connection | None = None) -> list[dict]:
    """Return list of order dicts, newest first (ORDER BY created_at DESC)."""

def update_order_status(order_id: int, new_status: str, conn: sqlite3.Connection | None = None) -> None:
    """UPDATE status = ? WHERE id = ?.
    Caller is responsible for BEGIN IMMEDIATE / COMMIT and CHECK constraint validation.
    """
```

#### 2.3.4 Transaction Safety

`db.py` does NOT manage transactions itself (no `BEGIN`/`COMMIT` calls in query functions). Callers (service layer in `tools.py` or `auth.py`) are responsible for transaction boundaries:

```python
conn = get_connection()
try:
    conn.execute("BEGIN IMMEDIATE")
    # Pass `conn` to every query function so they all see the same connection
    product = fetch_product(product_id, conn=conn)
    order_id = insert_order(user_id, product_id, quantity, conn=conn)
    update_stock(product_id, -quantity, conn=conn)
    conn.commit()
except Exception:
    conn.rollback()
    raise
finally:
    conn.close()
```

When callers pass `conn`, query functions do NOT close the connection — that is the caller's responsibility. When callers omit `conn` (standalone reads), the query function handles its own connection lifecycle.

This keeps `db.py` functions composable — they can be used inside or outside transactions.

#### 2.3.5 Error Handling in `db.py`

- `sqlite3.IntegrityError` (constraint violations, duplicate keys, FK violations) is NOT caught in `db.py`. It propagates to the caller, which interprets it in domain context.
- `sqlite3.OperationalError` (DB locked, disk full) is NOT caught in `db.py`. It propagates up.
- `get_connection()` does NOT close the connection implicitly — the caller is responsible for `conn.close()`.

---

## 3. Edge Cases & Rules

### 3.1 FEAT-001 — Scaffold

| Edge Case | Rule |
|---|---|
| `pyproject.toml` is missing | `pip install -e .` fails with clear error — documented in README as setup step |
| `__pycache__/` exists | Must be in `.gitignore` — never committed |
| `.env` file present | Must be in `.gitignore` — never committed |
| Dependency version conflict | Pinned in `pyproject.toml` with `>=` ranges; lock file not required |
| Running `python -m shopbot` from outside the project root | Must work if package is installed (`pip install -e .`) |
| No `README.md` | Must exist with setup instructions (single paragraph + commands) |

### 3.2 FEAT-002 — Configuration

| Edge Case | Rule |
|---|---|
| `OPENROUTER_API_KEY` is empty string | Treated as missing — raise `ConfigurationError` |
| `SHOPBOT_DB_PATH` points to a non-existent directory | `init_db()` creates parent directories; `config.py` does not validate path existence |
| `SHOPBOT_SESSION_DIR` overlaps with `DB_PATH` directory | Acceptable — both are created by `init_db()` |
| Multiple modules import `config.py` | Module-level constants are evaluated once at import time — safe |
| Override env var set to whitespace-only string | Treated as absent — use default. Validate with `.strip()` |

### 3.3 FEAT-003 — Database

| Edge Case | Rule |
|---|---|
| `init_db()` called twice | Idempotent — `CREATE TABLE IF NOT EXISTS` and `mkdir(exist_ok=True)` |
| `init_db()` called with `:memory:` | Skips directory creation, uses ephemeral in-memory DB, closes connection on return |
| `init_db()` internal connection lifecycle | Opens a connection, runs DDL, closes it. Caller does not receive a connection handle — no leak |
| `~/.shopbot/` is read-only | `init_db()` raises `PermissionError` — propagate to user |
| Concurrent `get_connection()` calls | Each call returns a new connection (single-threaded design; no pooling) |
| `fetch_*`/`insert_*` called without `conn=` inside an active transaction | The function opens a *separate* connection — won't see uncommitted data / writes go to a different connection. **Bug.** Caller must pass `conn=` to stay within the transaction connection |
| `fetch_*`/`insert_*` called with explicit `conn=` | Function uses the caller's connection, does not close it — caller manages lifecycle |
| `conn=None` query makes writes appear on a connection opened with `conn=` | They are distinct connections — writes on connection A are invisible to connection B until A commits. See isolation rule above |
| `fetch_*` returns no rows | Return `None` (singular) or `[]` (plural) — never raise |
| `insert_*` with bad FK | `sqlite3.IntegrityError` propagates to caller |
| `update_stock` with negative delta below zero | Stock can go negative? **No.** Caller must validate. `db.py` does not enforce `stock_quantity >= 0` (that's a business rule, not a schema constraint) |
| `insert_order` with `quantity = 0` | SQL `CHECK (quantity > 0)` rejects — `sqlite3.IntegrityError` propagates |
| `update_order_status` with invalid status string | SQL `CHECK (status IN (...))` rejects — `IntegrityError` propagates |
| WAL mode already set | `PRAGMA journal_mode=WAL` is idempotent — returns "wal" but does not error |
| Foreign keys already enabled | `PRAGMA foreign_keys=ON` is idempotent |
| `delete_expired_sessions` with no expired rows | Returns 0 — no error |
| `delete_expired_sessions` default `max_age_hours` | Must read from `config.SESSION_MAX_AGE_HOURS` (24), not a hardcoded literal — avoids drift |

---

## 4. User Scenarios

### 4.1 Fresh Developer Setup (FEAT-001)

1. Developer clones the repository.
2. Runs `python -m venv .venv && source .venv/bin/activate`.
3. Runs `pip install -e .` (installs runtime deps) and `pip install -e ".[dev]"` (installs dev deps).
4. Runs `black --check .` → passes.
5. Runs `flake8 shopbot/ tests/` → passes.
6. Runs `mypy shopbot/` → passes.
7. Runs `pytest` → passes (placeholder test or empty suite).
8. Runs `python -m shopbot` → sees usage banner.

### 4.2 Configuration Validation (FEAT-002)

1. Developer has not set `OPENROUTER_API_KEY`.
2. Any module imports `config.py` → `ConfigurationError` is raised with message: `"OPENROUTER_API_KEY is not set. Set it via 'export OPENROUTER_API_KEY=sk-or-v1-...'"`
3. Developer sets the env var, re-imports → constants are populated.

### 4.3 Database Initialization (FEAT-003)

1. User runs the application for the first time.
2. `init_db()` is called → `~/.shopbot/` and `~/.shopbot/sessions/` are created.
3. `shopbot.db` is created with all four tables.
4. Tables are empty — `fetch_all_products()` returns `[]`.
5. User runs `python -m shopbot seed` → products are inserted.
6. `fetch_all_products()` now returns product list.

### 4.4 Idempotent Re-initialization (FEAT-003)

1. `init_db()` is called again on second application start.
2. No error — tables already exist, directory already exists.
3. Existing data in `shopbot.db` is preserved.

---

## 5. Boundary Rules

### 5.1 Invalid Inputs

| Module | Input | Boundary Rule |
|---|---|---|
| `config.py` | Missing `OPENROUTER_API_KEY` | Raise `ConfigurationError` |
| `config.py` | Empty-string `OPENROUTER_API_KEY` | Raise `ConfigurationError` (treated as missing) |
| `config.py` | Whitespace-only `OPENROUTER_API_KEY` | Raise `ConfigurationError` (treated as missing) |
| `db.py` | `insert_user()` with `username` exceeding schema length | SQLite `TEXT` has no practical limit — application layer (FEAT-004) enforces 32-char max. `db.py` accepts any length |
| `db.py` | `insert_user()` with empty `username` | `username NOT NULL` constraint — empty string is a valid TEXT value; `db.py` accepts it. Application layer (FEAT-004) must reject empty usernames before calling `insert_user()` |
| `db.py` | `insert_order()` with `quantity = 0` | `CHECK (quantity > 0)` — `IntegrityError` |
| `db.py` | `fetch_order()` with non-existent ID | Returns `None` |
| `db.py` | `update_order_status()` with invalid status | `CHECK` constraint — `IntegrityError` |

### 5.2 Timeouts / Resource Exhaustion

| Scenario | Rule |
|---|---|
| `~/.shopbot/` disk full | `sqlite3.OperationalError("database or disk is full")` — propagates to user |
| `~/.shopbot/` permissions locked | `PermissionError` on `mkdir()` — propagates |
| Database file locked by another process | `sqlite3.OperationalError("database is locked")` — WAL mode mitigates for reads, writes may still collide |

### 5.3 Empty States

| Scenario | Return Value |
|---|---|
| No products in DB | `fetch_all_products()` → `[]` |
| No orders for a user | `fetch_orders_by_user(user_id)` → `[]` |
| No matching user | `fetch_user_by_username()` → `None` |
| No matching session | `fetch_session()` → `None` |
| No expired sessions to delete | `delete_expired_sessions()` → `0` |

### 5.4 Concurrency

- The current architecture is single-threaded, single-process. No connection pooling or mutex locking is implemented.
- `BEGIN IMMEDIATE` is the responsibility of the caller (service layer), not `db.py`.
- `get_connection()` returns a new connection each call — do not cache connections at the module level.

---

## 6. Acceptance Criteria

Each criterion is programmatically verifiable via pytest.

### 6.1 FEAT-001 — Scaffold

| ID | Criterion | Verification |
|---|---|---|
| A1 | `shopbot/` package is importable | `python -c "import shopbot; print(shopbot.__name__)"` produces "shopbot", exit 0 |
| A2 | `__main__.py` prints usage banner | `python -m shopbot` prints "ShopBot v0.1.0" to stdout, exit 0 |
| A3 | `pyproject.toml` is valid | `pip install -e .` succeeds; `pip install -e ".[dev]"` succeeds |
| A4 | Black is configured | `black --check shopbot/ tests/` passes (exit 0) |
| A5 | flake8 is configured | `flake8 shopbot/ tests/` passes (exit 0) |
| A6 | mypy is configured | `mypy shopbot/` passes (exit 0) |
| A7 | pytest is configured | `pytest` passes (exit 0, at least 0 tests collected) |
| A8 | `.gitignore` exists | File exists, contains `__pycache__/`, `~/.shopbot/`, `.env` |
| A9 | `README.md` exists | File exists, non-empty |

### 6.2 FEAT-002 — Config

| ID | Criterion | Verification |
|---|---|---|
| B1 | `OPENROUTER_API_KEY` read from env | Set `OPENROUTER_API_KEY=test-key` → `config.OPENROUTER_API_KEY == "test-key"` |
| B2 | Missing key raises `ConfigurationError` | Unset `OPENROUTER_API_KEY` → `import shopbot.config` raises `ConfigurationError` |
| B3 | `OPENAI_BASE_URL` defaults to OpenRouter | With no `OPENAI_BASE_URL` override → `config.OPENAI_BASE_URL == "https://openrouter.ai/api/v1"` |
| B4 | `OPENAI_BASE_URL` overridable | Set `OPENAI_BASE_URL=https://custom.api/v1` → `config.OPENAI_BASE_URL == "https://custom.api/v1"` |
| B5 | `DB_PATH` defaults to `~/.shopbot/shopbot.db` | No override → `config.DB_PATH == Path.home() / ".shopbot" / "shopbot.db"` |
| B6 | `DB_PATH` overridable via `SHOPBOT_DB_PATH` | Set `SHOPBOT_DB_PATH=/tmp/mydb.db` → `config.DB_PATH == Path("/tmp/mydb.db")` |
| B7 | `SESSIONS_DIR` defaults to `~/.shopbot/sessions` | No override → `config.SESSIONS_DIR == Path.home() / ".shopbot" / "sessions"` |
| B8 | `SESSIONS_DIR` overridable via `SHOPBOT_SESSION_DIR` | Set `SHOPBOT_SESSION_DIR=/tmp/sess` → `config.SESSIONS_DIR == Path("/tmp/sess")` |
| B9 | `BCRYPT_COST == 12` | Assert equality |
| B10 | `SESSION_MAX_AGE_HOURS == 24` | Assert equality |
| B11 | `LLM_MODEL == "gpt-4o"` | Assert equality |
| B12 | `LLM_MAX_TOKENS == 1024` | Assert equality |
| B13 | `MESSAGE_HISTORY_LIMIT == 20` | Assert equality |
| B14 | Empty-string key treated as missing | `OPENROUTER_API_KEY=""` → `ConfigurationError` |

### 6.3 FEAT-003 — Database

| ID | Criterion | Verification |
|---|---|---|
| C1 | `init_db()` creates all four tables | Query `sqlite_master` — all four table names present |
| C2 | `init_db()` is idempotent | Run twice, no exception |
| C3 | `init_db()` creates `~/.shopbot/` directory | `Path.exists()` on `DB_PATH.parent` |
| C4 | `init_db()` creates `~/.shopbot/sessions/` directory | `Path.exists()` on `SESSIONS_DIR` |
| C4b | `init_db()` closes its internal connection | After `init_db()` returns, the internal `sqlite3.Connection` object is garbage-collected — assert no resource warning |
| C4c | `init_db(db_path=":memory:")` skips directory creation | Set `SHOPBOT_DB_PATH=:memory:` → `Path.exists()` on `DB_PATH.parent` is not required (directory never created) |
| C5 | `get_connection()` returns a connection | Type is `sqlite3.Connection` |
| C6 | WAL mode is enabled | `PRAGMA journal_mode` returns `"wal"` |
| C7 | Foreign keys are enabled | `PRAGMA foreign_keys` returns `1` |
| C8 | `insert_user()` returns an integer id | Assert `isinstance(result, int)` |
| C9 | `fetch_user_by_username()` returns dict | Keys match schema columns |
| C10 | `fetch_user_by_username()` returns `None` for missing | Query unknown username → `None` |
| C11 | `insert_user()` duplicate raises `IntegrityError` | Insert same username twice → `IntegrityError` |
| C12 | `fetch_all_products()` returns list | Empty list if no products |
| C13 | `fetch_product()` returns `None` for missing | Query non-existent id → `None` |
| C14 | `insert_order()` returns integer id | Assert `isinstance(result, int)` |
| C15 | `insert_order()` with bad FK raises `IntegrityError` | Non-existent `user_id` or `product_id` → `IntegrityError` |
| C16 | `insert_order()` with `quantity=0` raises `IntegrityError` | `CHECK` constraint violation |
| C17 | `fetch_order()` returns `None` for missing | Query non-existent id → `None` |
| C18 | `fetch_orders_by_user()` returns newest first | Compare `created_at` of two orders |
| C19 | `update_order_status()` changes status | Fetch after update → status matches |
| C20 | `update_order_status()` with invalid status raises `IntegrityError` | `CHECK` constraint violation |
| C21 | `update_stock()` adjusts stock correctly | Fetch before and after — delta matches |
| C22 | `delete_expired_sessions()` returns count | Insert old session, delete → returns 1 |
| C23 | All queries use parameterized `?` placeholders | Code review: no f-strings or `%` formatting in SQL strings |
| C24 | Every query function accepts optional `conn` param | Signature inspection: each function has `conn: sqlite3.Connection \| None = None` |
| C25 | Calling query function without `conn` auto-closes | Call `fetch_user_by_id(1)` → assert connection is closed after (check with `conn.total_changes` raises `sqlite3.ProgrammingError`) |
| C26 | Calling with `conn` does not close it | Pass explicit connection → assert connection is still open after function returns |

---

## 7. Out of Scope

The following are explicitly **not** part of Layer 0 and will be implemented in later layers:

- **Authentication logic** (password hashing, session token generation, login/register flows) — Layer 1 (FEAT-004, FEAT-005, FEAT-006)
- **Business logic** (place order, cancel order, modify order, stock validation) — Layer 2 (FEAT-007 through FEAT-011)
- **Pydantic models** for tool input validation — Layer 3 (FEAT-012)
- **Tool definitions** for LLM integration — Layer 3 (FEAT-013)
- **Agentic loop** — Layer 3 (FEAT-014)
- **CLI subcommands** (`register`, `login`, `chat`) — Layer 4 (FEAT-015, FEAT-016)
- **Seed data script** — Layer 5 (FEAT-017)
- **Test fixtures and test suites** — Layer 6 (FEAT-018 through FEAT-022)
- **Connection pooling or multi-threaded access** — not required for single-user CLI
- **Database migration system** — schema changes are additive only; no Alembic or migration scripts
- **Configuration file** (`.yaml`, `.toml`, `.ini`) — env vars only
- **Logging framework** — `print()` to stderr for errors, no `logging` module in baseline
- **Docker containerization** — single-machine CLI deployment does not warrant it
- **CI/CD pipeline configuration** — no GitHub Actions or similar in baseline