# ShopBot Engineering Textbook: Comprehensive Research

**Document Purpose:** A complete educational guide for beginners to understand every engineering concept, pattern, and architectural decision in the ShopBot project.

**Last Updated:** 2026-07-13  
**Target Audience:** Software engineers new to the project, Python/SQL learners, AI integration enthusiasts

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Technology Stack](#technology-stack)
3. [Architecture & Layering](#architecture--layering)
4. [Core Concepts by Layer](#core-concepts-by-layer)
5. [Data Models & Persistence](#data-models--persistence)
6. [LLM Integration & Agentic Loop](#llm-integration--agentic-loop)
7. [Security & Authentication](#security--authentication)
8. [Error Handling Patterns](#error-handling-patterns)
9. [Testing Strategy & Fixtures](#testing-strategy--fixtures)
10. [Development Workflow](#development-workflow)
11. [Key Design Decisions](#key-design-decisions)
12. [Common Pitfalls & Solutions](#common-pitfalls--solutions)

---

## 1. Project Overview

### What is ShopBot?

ShopBot is an **AI-powered shopping assistant** that enables users to browse products, place orders, check order status, and manage orders through natural language conversation. It demonstrates the integration of large language models (LLMs) into a structured backend system with authentication, persistence, and transactional safety.

**Core Capabilities:**
- User registration & authentication (password hashing, session management)
- Product catalog browsing & search
- Order lifecycle management (place, modify, cancel)
- Conversational AI interface (OpenRouter → OpenAI-compatible API)
- Dual interfaces: CLI (terminal) + Web (FastAPI + HTML/JS)

### Why This Architecture?

ShopBot is intentionally designed to teach:
- **Layered architecture:** Separation of concerns (IO → Controller → Service → Data)
- **Database safety:** Transaction isolation, race condition prevention, parameterized queries
- **LLM integration:** Tool calling, agentic loops, prompt engineering
- **Security patterns:** Password hashing (bcrypt), session tokens (UUID4), input validation
- **Testing:** Unit tests, fixtures, in-memory databases, mock APIs

---

## 2. Technology Stack

### Runtime & Language
- **Python 3.12** — Modern async support, type hints, structural pattern matching
- **No web framework for CLI** — Direct function calls, no HTTP layer for terminal interaction

### Core Libraries

| Library | Purpose | Key Concepts |
|---------|---------|---|
| `sqlite3` (stdlib) | Persistent storage | SQL, foreign keys, transactions, WAL mode |
| `bcrypt` | Password hashing | Computational difficulty, salt, OWASP compliance |
| `openai` (SDK) | LLM API client | Chat completions, tool calling, streaming |
| `pydantic` | Input validation | Schema definitions, type coercion, error messages |
| `click` | CLI framework | Subcommands, options, prompt helpers, getpass |
| `fastapi` | Web server (Layer 6) | Async handlers, middleware, CORS, validation |
| `uvicorn` | ASGI server | Async HTTP serving, hot reload |

### Development Tools

| Tool | Purpose | Config |
|------|---------|--------|
| `black` | Code formatting | 88-char line length, double quotes |
| `flake8` | Linting | PEP 8 compliance, unused imports, style |
| `mypy` | Type checking | Strict mode, catch type errors at dev time |
| `pytest` | Testing | Fixtures, parametrization, coverage reporting |
| `pytest-cov` | Coverage | ≥80% target, identifies untested paths |

---

## 3. Architecture & Layering

### The Layered Model

ShopBot strictly follows a **service-oriented architecture** with clear separation of concerns:

```
┌─────────────────────────────────────────────┐
│         IO LAYER (main.py, api.py)          │
│  CLI (Click) commands, HTTP endpoints       │
│  • User prompts, stdout/stderr output       │
│  • Request/response parsing                 │
│  • Error display formatting                 │
└────────────────┬────────────────────────────┘
                 │
┌─────────────────────────────────────────────┐
│    CONTROLLER LAYER (agent.py)              │
│  Orchestrates LLM interaction                │
│  • Agentic loop (tool dispatch)             │
│  • Session validation                       │
│  • History persistence                      │
│  • Message routing                          │
└────────────────┬────────────────────────────┘
                 │
┌─────────────────────────────────────────────┐
│    SERVICE LAYER (auth.py, orders.py,       │
│                   tools.py)                 │
│  Business logic, no I/O or sessions         │
│  • User registration/login                  │
│  • Order placement with stock validation    │
│  • Transaction-safe operations              │
│  • Tool wrappers with Pydantic validation   │
└────────────────┬────────────────────────────┘
                 │
┌─────────────────────────────────────────────┐
│     DATA LAYER (db.py)                      │
│  Raw SQL, connection management             │
│  • Table definitions (DDL)                  │
│  • Query functions (parameterized)          │
│  • Connection pooling & lifecycle           │
│  • Row factory (dict-like access)           │
└─────────────────────────────────────────────┘
                 │
┌─────────────────────────────────────────────┐
│     CONFIGURATION (config.py)               │
│  Single source of truth for settings        │
│  • Environment variable reading             │
│  • Security constants                       │
│  • Path defaults                            │
└─────────────────────────────────────────────┘
```

### Key Layering Rules

1. **Services never import IO modules** → `auth.py` doesn't know about Click or FastAPI
2. **DB layer never imports services** → `db.py` exposes raw queries, services compose them
3. **Config is centralized** → No `os.environ` reads outside `config.py`
4. **Agent is the only LLM-coupled module** → Isolates OpenRouter/OpenAI integration
5. **Tools wrap services** → `tools.py` handles Pydantic validation, calls `orders.py`

**Why This Matters:**
- **Testability:** Services tested without mocking HTTP; DB tested with in-memory SQLite
- **Reusability:** CLI and web API call the same service functions
- **Safety:** Clear contracts between layers reduce cascading bugs
- **Maintainability:** Logic is colocated; changes to business rules stay in one layer

---

## 4. Core Concepts by Layer

### Layer 0: Configuration (config.py)

**Purpose:** Single source of truth for all configuration constants.

**Key Patterns:**
- **Environment variables as the top-level config source** → Enables deployment flexibility (dev/staging/prod have different paths)
- **Required vs. optional settings** → `_get_required()` raises `ConfigurationError` if missing; `_get_optional()` uses sensible defaults
- **Constants, not magic strings** → `MAX_SESSION_AGE_HOURS`, `BCRYPT_COST`, `LLM_MODEL` defined once

**Example:**
```python
OPENROUTER_API_KEY = _get_required("OPENROUTER_API_KEY", "Set via export OPENROUTER_API_KEY=...")
DB_PATH = Path(_get_optional("SHOPBOT_DB_PATH", str(Path.home() / ".shopbot" / "shopbot.db")))
```

**Learning Points:**
- Env vars drive behavior without code changes
- Separation of concerns: code never contains credentials
- Default values make local development easy (~/. shopbot/ path)

---

### Layer 1: Database (db.py)

**Purpose:** All SQL lives here. Other modules never write raw SQL.

#### Connection Management

**`get_connection(db_path: Path | str | None)`**
- Opens a fresh SQLite connection to `db_path` (or `config.DB_PATH`)
- Enables WAL (Write-Ahead Logging): better concurrency, no file locks during reads
- Enables foreign keys: `PRAGMA foreign_keys=ON` enforces referential integrity
- Sets row factory: `sqlite3.Row` → dict-like access to columns
- **Special case for `:memory:`:** Uses shared cache URI so tests can use multiple connections

**Why WAL mode?**
- Without it: SQLite locks the entire DB file during writes (blocking reads)
- With WAL: Writers use a separate log file, readers still access main DB
- Trade-off: Recovery is slightly slower, but concurrency is much better

#### Schema Definition (DDL)

Four core tables:

**users**
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,      -- bcrypt hash, never plaintext
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
)
```
- **UNIQUE constraint on username** → `IntegrityError` on duplicate
- **created_at defaults to now** → Automatic timestamps

**sessions**
```sql
CREATE TABLE sessions (
    token TEXT PRIMARY KEY,           -- UUID4 string
    user_id INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_used_at TEXT NOT NULL DEFAULT (datetime('now'))
)
```
- **TOKEN as PK** → Fast lookups by token (common operation)
- **REFERENCES users(id)** → Foreign key constraint (can't insert orphaned sessions)
- **last_used_at** → Sliding window for session expiry

**products**
```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    description TEXT DEFAULT ''
)
```
- **stock_quantity >= 0** → Enforced at application level (no DB CHECK)
- **No UNIQUE name** → Same product can't be inserted twice (handled by seed idempotency)

**orders**
```sql
CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'fulfilled', 'cancelled')),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
)
```
- **quantity CHECK (quantity > 0)** → DB-level constraint (can't order 0 items)
- **status CHECK** → Whitelist of valid states (prevents typos)
- **REFERENCES** on both user_id and product_id → Integrity

#### Query Functions with Optional Connection

A key pattern: every query function accepts an optional `conn` parameter.

```python
def insert_order(
    user_id: int,
    product_id: int,
    quantity: int,
    conn: sqlite3.Connection | None = None,
) -> int:
    """Insert an order. Returns the new order id."""
    c, owned = _ensure_conn(conn)  # Get conn; track whether we created it
    try:
        c.execute("INSERT INTO orders ...")
        if owned:  # Only commit if we own the connection
            c.commit()
        return int(c.execute("SELECT last_insert_rowid()").fetchone()[0])
    except sqlite3.IntegrityError:
        if owned:
            c.rollback()
        raise
    finally:
        _close_if_owned(c, owned)  # Only close if we own it
```

**Why This Pattern?**

When a service function needs to do multiple DB operations atomically:
```python
def place_order(user_id: int, product_id: int, quantity: int):
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")  # Acquire exclusive lock
        product = fetch_product(product_id, conn=conn)  # Pass shared conn
        order_id = insert_order(user_id, product_id, quantity, conn=conn)
        update_stock(product_id, -quantity, conn=conn)
        conn.commit()  # All-or-nothing
    except:
        conn.rollback()
    finally:
        conn.close()
```

Without this pattern, each `fetch_product()` and `insert_order()` would auto-commit independently, breaking atomicity.

#### Parameterized Queries (SQL Injection Prevention)

Every query uses `?` placeholders:
```python
c.execute("SELECT * FROM users WHERE username = ?", (username,))  # Safe
# vs.
c.execute(f"SELECT * FROM users WHERE username = '{username}'")  # DANGER!
```

The second is vulnerable: if `username` is `"; DROP TABLE users; --`, the whole table is lost.

**Learning Point:** Always use parameterized queries. Never interpolate user input into SQL strings.

---

### Layer 2: Authentication (auth.py)

**Purpose:** User registration, login, session creation, and validation.

#### Password Validation & Hashing

**Validation Before Hashing:**
```python
def _validate_password(password: str, username: str) -> str | None:
    if len(password) < 8:
        return "invalid_password"
    if username.lower() in password.lower():  # Password contains username
        return "invalid_password"
    for common in COMMON_PASSWORDS:  # Check deny-list (substring match)
        if common in password.lower():
            return "invalid_password"
    return None
```

**Why validate before hashing?**
- Hashing is slow (~100ms with bcrypt.BCRYPT_COST=12); we want fast feedback on invalid input
- Shows user which field is wrong before doing expensive computation

**Bcrypt Hashing:**
```python
password_hash = bcrypt.hashpw(
    password.encode("utf-8"),
    bcrypt.gensalt(rounds=BCRYPT_COST)  # COST = 12 in config
).decode("utf-8")
```

**Why bcrypt?**
- **Slow intentionally** → `rounds=12` means ~100ms per hash (prevents brute-force)
- **Includes salt** → Same password hashes differently each time (attacker can't precompute)
- **OWASP-recommended** → Industry standard for password hashing

#### Session Token Generation

```python
token = str(uuid.uuid4())  # "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
insert_session(token, user["id"])  # Store in sessions table
```

**Why UUID4?**
- **Cryptographically random** → Can't guess or brute-force (2^128 possibilities)
- **Unique** → Very unlikely collisions
- **Stateless** → Don't need a counter or secret key

**Token storage:**
- CLI: `~/.shopbot/session.txt` (plaintext file, readable only by user)
- Web: Sent to client in JSON response; client stores in `localStorage` (cookie alternative)

#### Session Validation with Sliding Window

```python
def validate_session(token: str, conn: sqlite3.Connection | None = None) -> dict:
    session = fetch_session(token, conn=conn)
    if session is None:
        return {"success": False, "error": "session_not_found"}
    
    # Check expiry: last_used_at < datetime('now', '-24 hours')
    expiry_check = conn.execute(
        "SELECT 1 FROM sessions WHERE token = ? AND last_used_at < datetime('now', '-24 hours')",
        (token,)
    ).fetchone()
    
    if expiry_check is not None:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        return {"success": False, "error": "session_expired"}
    
    # Touch last_used_at to reset the clock
    conn.execute(
        "UPDATE sessions SET last_used_at = strftime('%Y-%m-%d %H:%M:%f', 'now') WHERE token = ?",
        (token,)
    )
    return {"success": True, "user_id": session["user_id"]}
```

**Sliding window concept:**
- Every valid action (chat message, order placement) resets the inactivity timer
- Only after 24 hours of zero activity does the session expire
- Example: user logs in at 9:00 AM, uses the chat at 10:30 AM → session now expires at 10:30 PM (not 9:00 AM)

**Why sliding window?**
- User doesn't lose session just because they're reading a long product description
- Still protects against stolen tokens (if attacker doesn't use it, it expires in 24h)

---

### Layer 3: Orders & Product Management (orders.py)

**Purpose:** Core business logic for product browsing and order operations.

#### Race Condition Prevention: BEGIN IMMEDIATE

Consider two users racing to buy the last USB hub:

**Without `BEGIN IMMEDIATE`:**
```
User A: SELECT stock FROM products WHERE id=5  → stock=1
User B: SELECT stock FROM products WHERE id=5  → stock=1
User A: INSERT order(user_a, 5, 1) → succeeds
User B: INSERT order(user_b, 5, 1) → succeeds
Result: oversell (2 items sold, only 1 existed!)
```

**With `BEGIN IMMEDIATE` in place_order():**
```python
c.execute("BEGIN IMMEDIATE")  # Exclusive lock; blocks other writers
product = fetch_product(product_id, conn=c)
if product["stock_quantity"] < quantity:
    c.rollback()
    return {"success": False, "error": "insufficient_stock"}
order_id = insert_order(user_id, product_id, quantity, conn=c)
update_stock(product_id, -quantity, conn=c)
c.commit()
```

Now:
```
User A: BEGIN IMMEDIATE → acquires lock
User B: BEGIN IMMEDIATE → waits for User A's lock
User A: SELECT stock → 1, INSERT order, UPDATE stock to 0, COMMIT → releases lock
User B: BEGIN IMMEDIATE → now acquires lock
User B: SELECT stock → 0, insufficient_stock error → ROLLBACK
```

Result: Only User A gets the item. No oversell.

**Learning Point:** Transactions aren't just for error recovery. They also serialize concurrent access to prevent races.

#### Order Status Transitions

Orders follow a state machine:

```
pending → fulfilled (admin action, not implemented)
pending → cancelled (user action)

fulfilled → (terminal, can't change)
cancelled → (terminal, can't change)
```

Validation happens in the service layer:

```python
def cancel_order(order_id: int, user_id: int):
    # ...
    if order["status"] == "fulfilled":
        return {"success": False, "error": "order_fulfilled"}  # Terminal state
    if order["status"] == "cancelled":
        return {"success": True, "order_id": order_id}  # Idempotent
    # proceed with cancellation
```

**Idempotency pattern:** If the request has already been fulfilled (the desired state already holds), return success without error. This handles retries gracefully.

---

### Layer 4: Tool Definitions & Validation (tools.py)

**Purpose:** Bridge between LLM tool calling and service functions, with Pydantic validation.

#### Tool Definition Structure

Each tool in `TOOL_DEFINITIONS` is a JSON Schema object:

```python
{
    "type": "function",
    "function": {
        "name": "place_order",
        "description": "Place an order for a product. Checks stock availability...",
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {"type": "integer", "description": "The product ID"},
                "quantity": {"type": "integer", "minimum": 1, "description": "Quantity"},
            },
            "required": ["product_id", "quantity"],
        },
    },
}
```

**How LLM tool calling works:**
1. LLM sees `place_order` tool definition
2. User asks "Buy 2 wireless mice"
3. LLM responds: `{"tool_calls": [{"function": {"name": "place_order", "arguments": "{\"product_id\": 7, \"quantity\": 2}"}}]}`
4. Agent loop parses JSON, calls `place_order(product_id=7, quantity=2, user_id=...)`
5. Result returned to LLM for next turn

#### Pydantic Validation at Tool Boundary

```python
def place_order(product_id: int, quantity: int, user_id: int) -> dict[str, object]:
    try:
        input_data = OrderInput(product_id=product_id, quantity=quantity)
    except pydantic.ValidationError as e:
        return {"success": False, "error": "validation_error", "details": str(e)}
    return _place_order(user_id, input_data.product_id, input_data.quantity)
```

**Where validation happens:**
```python
class OrderInput(BaseModel):
    product_id: int = Field(..., gt=0)  # Greater than 0
    quantity: int = Field(..., gt=0)
```

**Why Pydantic?**
- Declarative validation (easier to read than `if product_id <= 0: ...`)
- Type coercion (string "5" becomes int 5)
- Error messages include which field failed
- Prevents LLM from passing negative quantities, None, or strings

#### User ID Injection

Some tools need the authenticated user's ID (to ensure ownership, prevent cross-user access):

```python
USER_ID_TOOLS = {"place_order", "get_order", "list_my_orders", "cancel_order", "modify_order"}

# In agent loop:
if tool_call.function.name in USER_ID_TOOLS:
    kwargs["user_id"] = user_id  # Injected from session, not from LLM
```

**Why not let LLM pass user_id?**
- LLM could pass `user_id=999` to access another user's orders
- Injecting ensures user_id always matches the authenticated session

---

### Layer 5: Agentic Loop (agent.py)

**Purpose:** Core LLM conversation loop with tool dispatch, history management, and error handling.

#### The Loop Structure

```python
def process_message(user_message: str, session_token: str) -> dict:
    # 1. Validate session
    result = validate_session(session_token)
    if not result["success"]:
        return result  # Session error, exit early
    user_id = result["user_id"]
    
    # 2. Load history
    history = _load_history(session_token)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        ...history...,
        {"role": "user", "content": user_message}
    ]
    
    # 3. Run agentic loop
    try:
        final_text = _run_loop(messages, user_id)
    except _ApiError as e:
        return {"success": False, "error": "api_error", "details": e.details}
    
    # 4. Persist history
    messages.append({"role": "assistant", "content": final_text})
    _persist_history(session_token, _truncate_history(messages[1:]))
    
    return {"success": True, "response": final_text}
```

#### The Tool-Call Loop

```python
def _run_loop(messages, user_id):
    for _ in range(MAX_TOOL_ITERATIONS):  # 10-iteration safety cap
        response = _call_llm(messages)
        choice = response.choices[0]
        
        if choice.finish_reason == "tool_calls":
            # LLM wants to call a tool
            _dispatch_tool_calls(messages, choice, user_id)
            # Loop continues, LLM sees tool results
        elif choice.finish_reason == "stop":
            # LLM finished normally (no more tools)
            return str(choice.message.content)
        elif choice.finish_reason == "length":
            # Hit token limit mid-response
            return str(choice.message.content)
        else:
            return "I encountered an unexpected issue..."
    
    # Cap hit — prevent infinite loop
    return "I've taken too many steps..."
```

**Why MAX_TOOL_ITERATIONS?**
- Prevents stuck loops (e.g., LLM keeps calling tools without thinking)
- Bounds latency (each API call ~1-2 seconds, so 10 iterations max ~20 seconds)
- Forces LLM to eventually respond with text

#### Tool Dispatch with Filtering

```python
def _dispatch_tool_calls(messages, choice, user_id):
    # Append the tool_calls message from the LLM
    assistant_msg = {
        "role": "assistant",
        "content": choice.message.content,
        "tool_calls": [...]
    }
    messages.append(assistant_msg)
    
    for tool_call in choice.message.tool_calls:
        kwargs = json.loads(tool_call.function.arguments)
        
        # Inject user_id if needed
        if tool_call.function.name in USER_ID_TOOLS:
            kwargs["user_id"] = user_id
        
        # Dispatch to TOOL_MAP
        try:
            tool_fn = TOOL_MAP[tool_call.function.name]
            sig = inspect.signature(tool_fn)
            # Filter kwargs to only pass params the function accepts
            filtered_kwargs = {k: v for k, v in kwargs.items() if k in sig.parameters}
            result = tool_fn(**filtered_kwargs)
        except KeyError:
            result = {"success": False, "error": f"Unknown tool: ..."}
        except pydantic.ValidationError as e:
            result = {"success": False, "error": "validation_error", "details": str(e)}
        
        # Append tool result
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(result)
        })
```

**Key behaviors:**
- **Unknown tool** → Graceful error (LLM can learn and retry)
- **Validation error** → Structured response (LLM knows what went wrong)
- **Exception catching** → No uncaught exceptions bubble up to the CLI

#### History Persistence & Truncation

**Why persist history?**
- Users can log out and log back in (resume conversation)
- Conversations stored in `~/.shopbot/sessions/<token>.json`
- JSON format: list of message dicts

**Truncation strategy:**
```python
def _truncate_history(history):
    # Keep only newest MESSAGE_HISTORY_LIMIT complete exchanges
    # An "exchange" = user message + all assistant/tool responses
    exchanges = []
    current = []
    for msg in history:
        if msg.get("role") == "user":
            if current:
                exchanges.append(current)
            current = [msg]
        else:
            current.append(msg)
    if current:
        exchanges.append(current)
    
    trimmed = exchanges[-MESSAGE_HISTORY_LIMIT:]  # Keep last 20
    # Flatten back into message list
    return [msg for ex in trimmed for msg in ex]
```

**Why exchange-aware truncation?**
- Can't just drop old messages; might split a tool_calls message from its tool result
- Dropping on exchange boundaries ensures no dangling "tool" message without its preceding "assistant" message

#### Error Handling with Retry/Backoff

```python
def _call_llm(messages):
    try:
        return _raw_call(messages)
    except openai.RateLimitError:
        time.sleep(2)  # Back off
        try:
            return _raw_call(messages)
        except openai.RateLimitError:
            time.sleep(4)  # Back off more
            try:
                return _raw_call(messages)
            except openai.RateLimitError:
                raise _ApiError("The AI service is currently overloaded...")
    except openai.APITimeoutError:
        time.sleep(2)
        try:
            return _raw_call(messages)
        except openai.APITimeoutError:
            raise _ApiError("The request timed out...")
    except Exception:
        raise _ApiError("An unexpected error occurred...")
```

**Error types and recovery:**
- **RateLimitError** → Back off (2s, then 4s, then fail) — API is throttling
- **TimeoutError** → Back off once (API is slow) — try again with delay
- **ConnectionError** → Back off (network flake) — try again
- **AuthenticationError** → Fail immediately (won't succeed on retry)
- **BadRequestError** → Fail immediately (malformed input, won't fix itself)

---

### Layer 6: CLI Interface (main.py)

**Purpose:** User-facing command-line interface with Click framework.

#### Command Structure

```python
@click.group()
def main():
    """ShopBot — AI Shopping Assistant CLI."""
    pass

@main.command()
@click.option("--username", default=None)
@click.option("--password", default=None)
def register(username, password):
    """Register a new account."""
    if username is None:
        username = click.prompt("Username")  # Interactive prompt
    if password is None:
        password = click.prompt("Password", hide_input=True)  # No echo
    
    result = register_user(username, password)
    if result["success"]:
        click.echo(f"✓ Account created successfully. Username: {username}")
    else:
        click.echo(f"Error: {result['error']}", err=True)  # stderr
        sys.exit(1)
```

**Click concepts:**
- **@click.group()** → Top-level command with subcommands
- **@click.command()** → Subcommand
- **@click.option()** → Named parameter (--username)
- **click.prompt()** → Interactive input with default
- **hide_input=True** → Password mode (terminal echo disabled)
- **err=True** → Write to stderr, not stdout

#### Session Persistence

```python
def _session_file() -> Path:
    return Path.home().joinpath(".shopbot", "session.txt")

@main.command()
def login(username, password):
    result = login_user(username, password)
    if result["success"]:
        token = result["token"]
        session_file = _session_file()
        session_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Atomic write: write to temp file, then rename
        tmp_file = session_file.with_suffix(".tmp")
        tmp_file.write_text(token, encoding="utf-8")
        tmp_file.replace(session_file)  # Atomic on POSIX
        
        click.echo(f"✓ Logged in. Session token saved.")
```

**Why atomic write (temp + rename)?**
- If process crashes mid-write, file isn't corrupted
- Rename is atomic on most filesystems (POSIX, Windows)
- Prevents partial session tokens

#### REPL Chat Loop

```python
def _chat_repl(session_token: str, user_id: int) -> None:
    click.echo("\nShopBot — Type 'help' for commands or 'quit' to exit.\n")
    
    while True:
        try:
            user_input = input("You: ").strip()  # Block on stdin
        except (EOFError, KeyboardInterrupt):  # Ctrl+D, Ctrl+C
            click.echo("\nGoodbye!")
            return
        
        if not user_input:
            continue  # Empty input, re-prompt
        
        # Special commands
        if user_input.lower() in ("quit", "exit"):
            click.echo("Goodbye!")
            return
        if user_input.lower() == "help":
            _print_help()
            continue
        
        # Regular chat message
        response = process_message(user_input, session_token)
        
        if response["success"]:
            click.echo(f"\nAssistant: {response['response']}\n")
        else:
            should_exit = _handle_repl_error(response["error"], response.get("details", ""))
            if should_exit:
                return  # Exit REPL on session errors
```

**REPL patterns:**
- **input() blocking on stdin** → User types, enters, we get the line
- **strip() to remove whitespace** → Normalize input
- **"quit" or "exit"** → User-friendly exit (vs. Ctrl+C)
- **Session errors exit REPL** → "Session expired" means re-login required

---

### Layer 7: Web API & Frontend (api.py, index.html, app.js)

**Purpose:** HTTP REST API and modern web chat interface.

#### FastAPI Endpoints

```python
@app.post("/api/register")
def register(body: RegisterRequest) -> JSONResponse:
    result = register_user(body.username, body.password)
    if result["success"]:
        return JSONResponse(status_code=200, content=result)
    return _error_response(
        result,
        {"invalid_username": 400, "invalid_password": 400, "username_taken": 409}
    )

@app.post("/api/chat")
def chat(body: ChatRequest) -> JSONResponse:
    result = process_message(body.message, body.token)
    if result["success"]:
        return JSONResponse(status_code=200, content=result)
    return _error_response(
        result,
        {"session_not_found": 401, "session_expired": 401, "api_error": 500}
    )
```

**Error response mapping:**
- Service layer returns `{"success": False, "error": "..."}` dicts
- API converts to appropriate HTTP status codes (400, 401, 409, 500)
- Frontend can key off error code for conditional behavior

#### Body Size Limiting Middleware

```python
class BodySizeLimitMiddleware:
    async def __call__(self, scope, receive, send):
        # Check Content-Length header (cheap, no body read)
        if content_length > self.max_body_size:
            return 413 Payload Too Large
        
        # For chunked transfer, count bytes incrementally
        async def limited_receive():
            message = await receive()
            received_bytes += len(message["body"])
            if received_bytes > self.max_body_size:
                raise _BodyTooLarge()
            return message
        
        # Proceed with size-checked receive
```

**Why?**
- Prevents DoS via huge request bodies
- Protects against accidental oversized uploads
- Limits to `MAX_BODY_SIZE_BYTES` (16KB by default)

#### Frontend: localStorage & Session Persistence

```javascript
// app.js
const token = localStorage.getItem("shopbot_token");
if (!token) {
    showLoginForm();
} else {
    loadChat(token);
}

async function login(username, password) {
    const response = await fetch("/api/login", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({username, password})
    });
    if (response.ok) {
        const data = await response.json();
        localStorage.setItem("shopbot_token", data.token);  // Persist
        loadChat(data.token);
    }
}

async function sendMessage(message) {
    const token = localStorage.getItem("shopbot_token");
    const response = await fetch("/api/chat", {
        method: "POST",
        body: JSON.stringify({message, token})
    });
    const data = await response.json();
    if (data.success) {
        displayMessage("Assistant", data.response);
    } else if (data.error === "session_expired") {
        logout();  // Redirect to login
    }
}
```

**Session flow:**
1. User logs in via `/api/login`
2. Server returns `{"success": true, "token": "..."}`
3. Client stores token in `localStorage`
4. On page reload, client reads token from `localStorage`, auto-resumes chat
5. Every API call includes token in request body
6. On session expiry or logout, token cleared from `localStorage`

---

## 5. Data Models & Persistence

### Pydantic Models (models.py)

**Purpose:** Input validation at application boundary, type safety.

```python
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9]+$")
    password: str = Field(..., min_length=8, max_length=128)

class OrderInput(BaseModel):
    product_id: int = Field(..., gt=0)  # Greater than 0
    quantity: int = Field(..., gt=0)
```

**Validation features:**
- **min_length, max_length** → String bounds
- **pattern** → Regex (only alphanumeric usernames)
- **gt, ge, lt, le** → Numeric bounds
- **...** (Ellipsis) → Required field

**Type coercion:**
```python
# request body: {"product_id": "5", "quantity": "2"}
# Pydantic coerces: {"product_id": 5, "quantity": 2}
```

### Database to Python Conversion

```python
# DB row (sqlite3.Row)
row = conn.execute("SELECT id, username, password_hash, created_at FROM users WHERE id = 1").fetchone()
# row is: <sqlite3.Row object at ...>
# row["username"] works, but row.username doesn't (no attribute access)

# Convert to dict
user_dict = dict(row)
# {"id": 1, "username": "alice", "password_hash": "...", "created_at": "2026-07-13 ..."}

# Later, convert to Pydantic if needed
user = UserInfo(**user_dict)  # Type-checked, validated
```

**Why this flow?**
- DB returns rows (space-efficient)
- Convert to dicts for flexibility (add/remove fields in service layer)
- Validate with Pydantic only at boundaries (REST input, tool params)

---

## 6. LLM Integration & Agentic Loop

### OpenRouter vs. OpenAI API

**ShopBot uses OpenRouter** (https://openrouter.ai/):
- **Drop-in replacement for OpenAI SDK** → Code stays the same
- **Model variety** → Switch models by changing string (`"gpt-4o"`, `"meta-llama/llama-3-8b"`, etc.)
- **Cost optimization** → Free models for learning, paid models for production

**Configuration:**
```python
from openai import OpenAI

client = OpenAI(
    api_key=OPENROUTER_API_KEY,  # OpenRouter key, not OpenAI
    base_url="https://openrouter.ai/api/v1"  # Endpoint redirect
)

response = client.chat.completions.create(
    model="gpt-4o",  # OpenRouter model string
    messages=[...],
    tools=[...]  # Same tool-calling protocol
)
```

### Tool Calling Protocol

**LLM sees tool definitions:**
```python
{
    "type": "function",
    "function": {
        "name": "place_order",
        "description": "Place an order for a product. Checks stock availability...",
        "parameters": {
            "type": "object",
            "properties": {"product_id": {"type": "integer"}, "quantity": {"type": "integer"}},
            "required": ["product_id", "quantity"]
        }
    }
}
```

**User says:** "Buy 2 wireless mice"

**LLM responds:**
```json
{
    "role": "assistant",
    "content": "I'll help you place an order.",
    "tool_calls": [
        {
            "id": "call_123",
            "type": "function",
            "function": {
                "name": "search_products",
                "arguments": "{\"query\": \"wireless mouse\"}"
            }
        }
    ]
}
```

**Agent processes tool call:**
```python
# Parse arguments (JSON string)
kwargs = json.loads('{"query": "wireless mouse"}')

# Dispatch to tool function
result = search_products(**kwargs)
# result = [{"id": 7, "name": "Wireless Mouse Pro", "price": 29.99, ...}]

# Append result to messages
messages.append({
    "role": "tool",
    "tool_call_id": "call_123",
    "content": json.dumps(result)
})

# LLM sees result, decides to call place_order, etc.
```

**Key insight:** The LLM doesn't directly call functions. It outputs structured JSON describing which function to call. The agent parses, validates, and dispatches.

### System Prompt Engineering

```python
SYSTEM_PROMPT = (
    "You are ShopBot, a helpful shopping assistant. You can browse products, "
    "place orders, check order status, cancel orders, and modify orders. "
    "Use the available tools to perform actions. Be concise and helpful. "
    "Always confirm with the user before placing, cancelling, or modifying "
    "orders. You must only use the tools provided to you. Do not attempt to "
    "access any other functions or data."
)
```

**Purpose:**
- **Role definition** → Sets persona and constraints
- **Tool listing** → Tells LLM what's available
- **Behavior specification** → "Confirm before action", "Be concise"
- **Security constraint** → "Only use provided tools" (prevents prompt injection attempts)

---

## 7. Security & Authentication

### Password Security

| Layer | Mechanism | Why |
|-------|-----------|-----|
| **Input validation** | Min 8 chars, reject common patterns | Reduce guessing |
| **Hashing** | bcrypt with rounds=12 (~100ms) | Slow; thwart brute-force |
| **Salting** | Implicit in bcrypt | Every hash unique; precompute attacks fail |
| **Never log** | No password in logs, errors, responses | Prevent credential theft via logs |

### Session Security

| Aspect | Implementation | Why |
|--------|---|---|
| **Token generation** | UUID4 (2^128 possibilities) | Cryptographically secure, unguessable |
| **Token storage** | UUID string (not hashed) | Fast lookup (primary key in DB) |
| **Expiry** | 24-hour sliding window | Lost token becomes worthless; session survives active use |
| **No cookies** | Tokens in request body | Easier CORS, no HttpOnly/SameSite complexity |
| **Logout** | Delete session row | Immediate revocation |

### Input Validation Layers

```
User Input
    ↓
[Layer 1] Schema validation (Pydantic)
    ↓
[Layer 2] Business logic validation (service layer)
    ↓
[Layer 3] Database constraints (CHECK, FOREIGN KEY, UNIQUE)
```

**Example: place_order(product_id, quantity)**
1. **Pydantic** → `product_id: int = Field(..., gt=0)` rejects strings, negatives
2. **Service** → `if product_id <= 0: return error` (redundant but explicit)
3. **DB** → `FOREIGN KEY REFERENCES products(id)` rejects non-existent products

**Defense in depth:** Multiple validation layers catch errors early.

### SQL Injection Prevention

```python
# Safe: parameterized query
c.execute("SELECT * FROM users WHERE username = ?", (username,))

# Unsafe: string interpolation
c.execute(f"SELECT * FROM users WHERE username = '{username}'")
# If username = "'; DROP TABLE users; --", entire table is deleted
```

**Learning Point:** Always use parameterized queries. Never interpolate user input into SQL.

### Token Exposure Mitigation

**Logging rule:** No tokens in logs.
```python
# Good logging (auth.py, agent.py)
print(f"{request.method} {request.url.path} {response.status_code}")

# Bad logging
print(f"Token: {token}, User: {user_id}")  # Never do this!
```

**Response handling:**
```python
# Token returned to client once (at login)
# Not included in subsequent responses
response = {"success": true, "token": "uuid..."}  # Login only

# Chat responses never include token
response = {"success": true, "response": "Here are your orders..."}  # No token
```

---

## 8. Error Handling Patterns

### Structured Error Returns

Every service function returns a dict:
```python
# Success
{"success": True, "order_id": 42}

# Business logic error
{"success": False, "error": "insufficient_stock"}

# Validation error
{"success": False, "error": "validation_error", "details": "product_id must be > 0"}
```

**Advantages:**
- No exception handling needed at call site
- Errors are data (can be serialized, logged, returned to user)
- Caller decides how to handle each error code

### Exception Hierarchy

```python
# Custom exception for unrecoverable API errors
class _ApiError(Exception):
    def __init__(self, details: str) -> None:
        self.details = details

# Usage in agent.py
try:
    return _raw_call(messages)
except openai.RateLimitError:
    time.sleep(2)
    try:
        return _raw_call(messages)
    except openai.RateLimitError:
        raise _ApiError("The AI service is currently overloaded...")

# Caller handles
try:
    final_text = _run_loop(messages, user_id)
except _ApiError as e:
    return {"success": False, "error": "api_error", "details": e.details}
```

### Error Recovery Strategies

| Error | Strategy | Example |
|-------|----------|---------|
| **Rate limit (429)** | Backoff + retry (2s, then 4s) | If still rate-limited after 2 retries, give up |
| **Timeout** | Backoff + retry once | Network is slow; one retry often works |
| **Connection error** | Backoff + retry | Temporary connectivity; retry helps |
| **Auth failure** | Fail immediately | Won't succeed on retry; fail fast |
| **Bad request** | Fail immediately | Input was malformed; retry won't fix it |

---

## 9. Testing Strategy & Fixtures

### Test Fixtures (conftest.py)

**In-memory SQLite fixture:**
```python
@pytest.fixture
def in_memory_db() -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection(db_path=":memory:")
    conn.execute(CREATE_USERS)
    conn.execute(CREATE_SESSIONS)
    conn.execute(CREATE_PRODUCTS)
    conn.execute(CREATE_ORDERS)
    conn.commit()
    yield conn  # Test runs here
    conn.close()  # Cleanup
```

**Why in-memory?**
- **Speed:** No disk I/O, tests run fast (~1ms vs. 10-100ms for file-based DB)
- **Isolation:** Each test gets a fresh DB (no pollution)
- **Simplicity:** Shared cache URI allows multiple connections to same DB

**Sample user fixture:**
```python
@pytest.fixture
def sample_user(in_memory_db) -> dict:
    conn = in_memory_db
    password_hash = bcrypt.hashpw(b"TestPass123!", bcrypt.gensalt(rounds=12))
    conn.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", ...)
    conn.commit()
    row = conn.execute("SELECT * FROM users WHERE username = ?", ("testuser",)).fetchone()
    return dict(row)
```

### Test Patterns

**Arrange-Act-Assert (AAA):**
```python
def test_place_order_success(in_memory_db, sample_user, sample_product):
    # Arrange
    user_id = sample_user["id"]
    product_id = sample_product["id"]
    
    # Act
    result = place_order(user_id, product_id, 2)
    
    # Assert
    assert result["success"] is True
    assert result["order_id"] is not None
    
    # Verify side effect (stock decremented)
    updated = fetch_product(product_id, conn=in_memory_db)
    assert updated["stock_quantity"] == sample_product["stock_quantity"] - 2
```

**Race condition test:**
```python
def test_concurrent_stock_depletion_prevents_oversell(in_memory_db, sample_user):
    # Only 1 item in stock
    product_id = insert_product("Widget", 10.0, 1)
    
    # Two threads try to buy the last item
    from concurrent.futures import ThreadPoolExecutor
    
    def buy():
        return place_order(sample_user["id"], product_id, 1)
    
    with ThreadPoolExecutor(max_workers=2) as executor:
        future1 = executor.submit(buy)
        future2 = executor.submit(buy)
        result1 = future1.result()
        result2 = future2.result()
    
    # Exactly one should succeed
    assert (result1["success"] and not result2["success"]) or \
           (not result1["success"] and result2["success"])
```

### Mocking External APIs

```python
@pytest.fixture
def mock_openai_client(monkeypatch):
    from unittest.mock import Mock
    mock_client = Mock()
    mock_response = Mock()
    mock_choice = Mock()
    mock_choice.finish_reason = "stop"
    mock_choice.message.content = "Here are your products."
    mock_response.choices = [mock_choice]
    mock_client.chat.completions.create.return_value = mock_response
    
    # Patch the global client in agent.py
    import shopbot.agent
    monkeypatch.setattr(shopbot.agent, "client", mock_client)
    
    return mock_client

def test_process_message_success(mock_openai_client, sample_session_token):
    result = process_message("What products do you have?", sample_session_token)
    assert result["success"] is True
    assert "products" in result["response"].lower()
    mock_openai_client.chat.completions.create.assert_called_once()
```

**Why mock the OpenAI client?**
- Real API calls are slow (~1-2 seconds), expensive (tokens), and non-deterministic
- Mock returns controlled responses in milliseconds
- Tests run fast and consistently

### Coverage Requirements

```bash
pytest --cov=src/ --cov-report=term-missing
```

**Target:** ≥80% overall, 100% on critical paths (auth, stock checks, order state transitions).

**Excluded from coverage:**
- Unreachable exception handlers (e.g., `except Exception:` after all specific exceptions)
- Interactive CLI code (user input simulation is hard)

---

## 10. Development Workflow

### Project Setup

```bash
# Clone
git clone <repo>
cd shopbot

# Virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate      # Windows

# Dependencies
pip install -e .
pip install -e ".[dev]"

# API key
export OPENROUTER_API_KEY=sk-or-v1-...

# Seed database
python -m shopbot.seed

# Run tests
pytest --cov=src/

# Run CLI
python -m shopbot register
python -m shopbot login
python -m shopbot chat

# Run web server
python -m uvicorn shopbot.api:app --host 127.0.0.1 --port 8000 --reload
```

### Code Formatting & Checking

```bash
# Format (auto-fix)
black src/ tests/

# Lint (identify issues)
flake8 src/ tests/

# Type check
mypy src/

# All three together
black src/ tests/ && flake8 src/ tests/ && mypy src/
```

### Adding a New Feature

1. **Identify the layer:** Which layer(s) does it touch?
   - New DB table? → db.py
   - New auth rule? → auth.py
   - New API endpoint? → api.py
   - New tool? → tools.py + orders.py

2. **Write tests first** (TDD):
   - Happy path: feature works as intended
   - Error cases: what goes wrong?
   - Edge cases: boundary conditions?

3. **Implement service layer** (no IO):
   - Pure functions, accept optional `conn` parameter
   - Return structured dicts `{"success": True/False, ...}`
   - Test with in-memory DB

4. **Integrate into higher layers:**
   - If new tool: add to tools.py, TOOL_MAP, TOOL_DEFINITIONS
   - If new API: add FastAPI endpoint to api.py
   - If new CLI command: add Click command to main.py

5. **Update docs:**
   - Add to FEATURES_BACKLOG.md
   - Update CLAUDE.md if patterns change
   - Add docstrings to all public functions

6. **Test coverage:**
   - Run `pytest --cov=src/` — aim for ≥80%
   - Write tests for error cases (they're often missed)

---

## 11. Key Design Decisions

### Why Layers Matter

**Without layering:**
```python
# main.py imports everything, lots of tangling
from sqlite3 import connect
from bcrypt import hashpw

@click.command()
def register(username, password):
    conn = connect("~/.shopbot/shopbot.db")
    hash = hashpw(password.encode(), ...)
    conn.execute("INSERT INTO users ...")
    # Hard to test, mix of concerns
```

**With layers:**
```python
# main.py (IO only)
from shopbot.auth import register_user

@click.command()
def register(username, password):
    result = register_user(username, password)
    click.echo(result["message"])

# auth.py (service layer)
def register_user(username, password):
    hash = bcrypt.hashpw(password.encode(), ...)
    user_id = insert_user(username, hash)
    return {"success": True, "user_id": user_id}

# db.py (data layer)
def insert_user(username, hash):
    conn = get_connection()
    conn.execute("INSERT INTO users ...")
    return conn.lastrowid
```

**Benefits:**
- **Testability:** Test `register_user` without Click, without real DB
- **Reusability:** Same `register_user` used by CLI, web API, tests
- **Separation:** Easy to swap implementations (real DB ↔ mock DB)

### Why SQLite + Raw SQL

**Other options:**
- **ORM (SQLAlchemy):** Abstracts SQL, but adds complexity; ShopBot is small enough to not need it
- **Document DB (MongoDB):** Overkill for relational data (users, orders, products)
- **PostgreSQL:** Overkill for a single-machine app; more setup

**Advantages of SQLite + raw SQL:**
- **No external dependency** → Works offline, single file, no setup
- **Explicit SQL** → Easy to understand queries; no magic
- **Transaction control** → `BEGIN IMMEDIATE` is explicit, not hidden by ORM
- **Low latency** → Suitable for small-to-medium workloads

**Trade-offs:**
- **SQL escaping:** Must use parameterized queries (not hard)
- **Migrations:** No built-in versioning (acceptable for small projects)
- **Concurrency:** WAL mode helps, but single-file DB limits scaling (acceptable for ShopBot's scale)

### Why OpenRouter

**Other options:**
- **Direct OpenAI API:** More expensive, locked to OpenAI models
- **Anthropic API:** Good, but requires separate integration
- **LangChain:** Abstracts LLM calls, but adds middleware bloat

**Advantages of OpenRouter:**
- **Drop-in OpenAI SDK replacement:** No changes to code, just endpoint + key
- **Model variety:** Switch models by string (free tier has good options for learning)
- **Pricing transparency:** Pay-per-token, see costs upfront

### Why Manual Agentic Loop (Not LangChain)

**Other options:**
- **LangChain:** Battle-tested agent framework, lots of tools
- **LlamaIndex:** Document indexing + retrieval

**Advantages of manual loop:**
- **Transparency:** Code is explicit; easy to debug ("where is that loop iteration?")
- **Control:** Easy to add custom logic (history truncation, user_id injection)
- **Learning:** Beginners understand the loop without abstraction layers
- **Size:** ~200 lines of code vs. LangChain's complexity

**Trade-off:** Reinventing the wheel (but it's an instructional wheel).

---

## 12. Common Pitfalls & Solutions

### Pitfall 1: Session Token in Logs

**Bad:**
```python
print(f"User {user_id} logged in with token {token}")
```

**Why:** Token exposure in logs = account compromise vector.

**Good:**
```python
print(f"User {user_id} logged in successfully")
```

### Pitfall 2: Trusting LLM Output

**Bad:**
```python
kwargs = json.loads(tool_call.function.arguments)  # No validation!
result = place_order(**kwargs)  # LLM could have passed user_id=999
```

**Why:** LLM can be jailbroken to output malicious tool calls.

**Good:**
```python
kwargs = json.loads(tool_call.function.arguments)
# Validate with Pydantic
input_data = OrderInput(**kwargs)  # Raises if invalid
# Inject user_id from session, not from LLM
kwargs["user_id"] = user_id
result = place_order(**kwargs)
```

### Pitfall 3: Forgetting BEGIN IMMEDIATE

**Bad:**
```python
def place_order(user_id, product_id, quantity):
    product = fetch_product(product_id)
    if product["stock"] < quantity:
        return error
    # Race: another user could buy the last item here
    insert_order(user_id, product_id, quantity)
    update_stock(product_id, -quantity)
```

**Result:** Oversell (multiple users buy the last item).

**Good:**
```python
def place_order(user_id, product_id, quantity):
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")  # Lock acquired
        product = fetch_product(product_id, conn=conn)
        if product["stock"] < quantity:
            conn.rollback()
            return error
        insert_order(user_id, product_id, quantity, conn=conn)
        update_stock(product_id, -quantity, conn=conn)
        conn.commit()  # Lock released
    finally:
        conn.close()
```

### Pitfall 4: Losing Transaction Context

**Bad:**
```python
def place_order(user_id, product_id, quantity):
    conn = get_connection()
    conn.execute("BEGIN IMMEDIATE")
    # ...
    # Oops, forgot to pass conn=conn to functions
    insert_order(user_id, product_id, quantity)  # Opens its own connection!
    # The insert_order() auto-commits immediately
    # Now our BEGIN IMMEDIATE context is broken
```

**Good:**
```python
def place_order(user_id, product_id, quantity):
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        insert_order(user_id, product_id, quantity, conn=conn)  # Pass conn!
        update_stock(product_id, -quantity, conn=conn)
        conn.commit()
    finally:
        conn.close()
```

### Pitfall 5: Unfiltered Tool Dispatch

**Bad:**
```python
# LLM proposes: place_order(product_id=5, quantity=2, user_id=999)
# We dispatch:
result = place_order(**kwargs)  # Calls with user_id=999!
# User 999's stock is decremented, not the authenticated user's!
```

**Good:**
```python
# Only tools in USER_ID_TOOLS get user_id injection
if tool_name in USER_ID_TOOLS:
    kwargs["user_id"] = user_id  # Inject from session
# Now place_order always uses the authenticated user
result = place_order(**kwargs)
```

### Pitfall 6: Mocking vs. Real Integration

**Bad test:**
```python
@patch('shopbot.db.fetch_product')
def test_place_order(mock_fetch):
    mock_fetch.return_value = {"stock": 100}
    result = place_order(user_id=1, product_id=5, quantity=2)
    assert result["success"]
    # Test passes, but real DB might have no products table!
```

**Why:** Mocking the DB layer means the real SQL never runs. The test doesn't catch SQL bugs.

**Good test:**
```python
def test_place_order(in_memory_db, sample_product):
    # Use real in-memory DB, not mock
    product_id = sample_product["id"]
    result = place_order(user_id=1, product_id=product_id, quantity=2)
    assert result["success"]
    # DB constraints, foreign keys, triggers all run
    updated = fetch_product(product_id, conn=in_memory_db)
    assert updated["stock"] == sample_product["stock"] - 2
```

### Pitfall 7: Forgetting to Truncate History

**Scenario:**
```python
# User has 100 exchanges (user + assistant + tools)
messages = [system_prompt] + history + [new_user_message]
# Without truncation, messages list is huge
response = client.chat.completions.create(
    model="gpt-4o",
    messages=messages,  # Paying for tokens on old history!
)
```

**Good:**
```python
history = _load_history(session_token)
history = _truncate_history(history)  # Keep only last 20 exchanges
messages = [system_prompt] + history + [new_user_message]
response = client.chat.completions.create(messages=messages)
# Now messages list is bounded; cheaper, faster
```

---

## Conclusion: Learning Paths

### For Absolute Beginners

1. **Layers & architecture:** Understand why IO, service, and data layers exist
2. **Database basics:** SQL, parameterized queries, transactions
3. **Authentication:** Password hashing (bcrypt), session tokens (UUID4)
4. **Testing:** Fixtures, in-memory DBs, mocking external APIs
5. **LLM tool calling:** How LLMs request functions, how agents dispatch

**Reading order:**
- Start with CLAUDE.md (architectural rules)
- Read db.py (schema, queries, connections)
- Read auth.py (password hashing, sessions)
- Read orders.py (business logic, transactions)
- Read tools.py (LLM interface, Pydantic)
- Read agent.py (agentic loop, history)
- Read main.py (CLI entry point)

### For Intermediate Engineers

1. **Transaction safety:** `BEGIN IMMEDIATE`, race conditions, isolation levels
2. **Error handling:** Structured returns, retries with backoff, exceptions
3. **Security:** Parameterized queries, bcrypt rounds, session expiry, token injection
4. **API design:** REST endpoints, CORS, status code mapping
5. **Testing strategy:** Coverage, race condition tests, fixtures

**Projects to try:**
- Add a new tool (e.g., "check shipping status")
- Add a new auth requirement (e.g., email verification)
- Add a new order state (e.g., "refunded")
- Implement a cache layer for products

### For Advanced Engineers

1. **Scaling:** Sharding sessions, caching strategies, read replicas
2. **Observability:** Logging, metrics, tracing (without leaking tokens)
3. **LLM optimization:** Prompt caching, token counting, cost optimization
4. **Testing at scale:** Property-based testing, chaos engineering
5. **Deployment:** Docker, CI/CD, environment-specific configs

**Architecture explorations:**
- Move from SQLite to PostgreSQL
- Add Redis for session caching
- Implement message queue for async order processing
- Use LangChain or LlamaIndex for advanced agent patterns

---

## References & Further Reading

**In this repo:**
- `CLAUDE.md` — Engineering constitution (rules, conventions)
- `FEATURES_BACKLOG.md` — Feature breakdown by layer and dependency
- `docs/specs/Layer_*.md` — Detailed specs for each layer

**External resources:**
- **SQLite transactions:** https://www.sqlite.org/atomiccommit.html
- **Bcrypt:** https://pypi.org/project/bcrypt/
- **OpenAI tool calling:** https://platform.openai.com/docs/guides/function-calling
- **Pydantic:** https://docs.pydantic.dev/latest/
- **FastAPI:** https://fastapi.tiangolo.com/
- **Click CLI:** https://click.palletsprojects.com/

**Papers & articles:**
- "Designing Data-Intensive Applications" (Kleppmann) — Distributed systems, transactions
- "Security Engineering" (Anderson) — Security principles, threat modeling
- "The Three-Tier Architecture" — Separation of concerns in applications

---

**End of Research Document**

*This document is a living resource. As ShopBot evolves, sections should be updated to reflect new patterns, tools, or architectural decisions.*
