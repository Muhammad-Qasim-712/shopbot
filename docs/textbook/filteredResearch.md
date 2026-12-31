# ShopBot: Filtered Technical Research

**Purpose:** Beginner-friendly guide preserving all technical requirements and findings without verbose explanations.

**Document Structure:** Progressive learning path from architecture → layers → patterns → implementation.

---

## PART 1: CORE CONCEPTS (Start Here)

### What is ShopBot?

An AI shopping assistant demonstrating:
- Layered architecture (IO → Controller → Service → Data)
- Database safety (transactions, race conditions, SQL injection prevention)
- LLM integration (tool calling, agentic loops)
- Authentication (password hashing, session tokens)
- Both CLI and Web interfaces

### The Layered Architecture Model

```
IO LAYER (main.py, api.py)
    ↓ Service calls
CONTROLLER LAYER (agent.py)
    ↓ Delegation
SERVICE LAYER (auth.py, orders.py, tools.py)
    ↓ Queries
DATA LAYER (db.py)
    ↓ SQL
CONFIGURATION (config.py) [centralized, imported everywhere]
```

**Five Absolute Rules:**

1. Services never import IO modules (no Click, no FastAPI in auth.py)
2. DB layer never imports services (db.py = raw queries only)
3. All config reads from config.py only (no os.environ elsewhere)
4. agent.py is the only LLM-coupled module
5. tools.py wraps services and adds Pydantic validation

**Why This Matters:**
- Test services without HTTP mocking
- CLI and Web API reuse same business logic
- Easy to change layers independently
- Clear contract boundaries prevent bugs

---

## PART 2: TECHNOLOGY STACK (Quick Reference)

### Libraries & Their Purpose

| Component | Library | Key Fact |
|-----------|---------|----------|
| Storage | `sqlite3` (stdlib) | No server, single file, WAL mode for concurrency |
| Passwords | `bcrypt` | ~100ms per hash (rounds=12), salted, OWASP-approved |
| LLM API | `openai` SDK | Routed to OpenRouter at https://openrouter.ai/api/v1 |
| Validation | `pydantic` | Declarative schemas, type coercion, error messages |
| CLI | `click` | Subcommands, options, hidden input (passwords) |
| Web Server | `fastapi` | Async handlers, middleware, CORS |
| ASGI Server | `uvicorn` | Serves FastAPI app, auto-reload in dev |

### Development Tools

| Tool | Purpose |
|------|---------|
| `black` | Format (88 chars, double quotes) |
| `flake8` | Lint (PEP 8) |
| `mypy` | Type check |
| `pytest` | Test runner |
| `pytest-cov` | Coverage (target: ≥80%) |

---

## PART 3: LAYER-BY-LAYER BREAKDOWN

### Layer 0: Configuration (config.py)

**Responsibility:** Single source of truth for all settings.

**Pattern:**
```python
OPENROUTER_API_KEY = _get_required("OPENROUTER_API_KEY", "...")  # Fail if missing
DB_PATH = Path(_get_optional("SHOPBOT_DB_PATH", default_path))   # Use default if missing
```

**Exports:** `OPENROUTER_API_KEY`, `DB_PATH`, `SESSIONS_DIR`, `BCRYPT_COST=12`, `SESSION_MAX_AGE_HOURS=24`, `LLM_MODEL="gpt-4o"`, `LLM_MAX_TOKENS=1024`, `MESSAGE_HISTORY_LIMIT=20`

---

### Layer 1: Database (db.py)

**Responsibility:** All SQL lives here. Raw queries, connection management, schema.

#### Connection Management

```python
conn = get_connection(db_path)  # Opens SQLite connection
# Enables: WAL mode (better concurrency), foreign keys, row factory (dict-like access)
```

**Why WAL?** Writers use separate log file; readers access main DB simultaneously (no blocking).

**Shared cache for tests:** `:memory:` URI allows multiple connections to same in-memory DB.

#### Schema: Four Tables

**users**
```sql
id (INTEGER PK AUTOINCREMENT)
username (TEXT NOT NULL UNIQUE)  -- Duplicate username → IntegrityError
password_hash (TEXT NOT NULL)    -- Never plaintext
created_at (TEXT DEFAULT now)
```

**sessions**
```sql
token (TEXT PK)                 -- UUID4 string, fast lookups
user_id (INTEGER FK → users)    -- Can't orphan
created_at (TEXT DEFAULT now)
last_used_at (TEXT DEFAULT now) -- For sliding window expiry
```

**products**
```sql
id (INTEGER PK AUTOINCREMENT)
name (TEXT NOT NULL)
price (REAL NOT NULL)
stock_quantity (INTEGER DEFAULT 0)
description (TEXT DEFAULT '')
```

**orders**
```sql
id (INTEGER PK AUTOINCREMENT)
user_id (INTEGER FK → users)
product_id (INTEGER FK → products)
quantity (INTEGER CHECK > 0)    -- DB constraint, can't order 0
status (TEXT CHECK IN ('pending', 'fulfilled', 'cancelled'))
created_at (TEXT DEFAULT now)
```

#### Query Functions Pattern

```python
def insert_order(user_id, product_id, quantity, conn=None):
    c, owned = _ensure_conn(conn)  # Get or create connection
    try:
        c.execute("INSERT INTO orders ...")
        if owned:
            c.commit()  # Only commit if we own the connection
        return c.lastrowid
    except IntegrityError:
        if owned:
            c.rollback()
        raise
    finally:
        if owned:
            c.close()  # Only close if we own it
```

**Why optional conn?** Allows service functions to compose multiple DB calls atomically:
```python
conn = get_connection()
try:
    conn.execute("BEGIN IMMEDIATE")
    fetch_product(product_id, conn=conn)
    insert_order(..., conn=conn)
    update_stock(..., conn=conn)
    conn.commit()
finally:
    conn.close()
```

#### SQL Injection Prevention

✓ **SAFE:** `c.execute("SELECT * FROM users WHERE username = ?", (username,))`  
✗ **UNSAFE:** `c.execute(f"SELECT * FROM users WHERE username = '{username}'")`

**Rule:** Always use `?` placeholders. Never interpolate user input.

---

### Layer 2: Authentication (auth.py)

**Responsibility:** User registration, login, session creation/validation.

#### Password Validation Rules

```python
_validate_password(password, username):
    • Minimum 8 characters
    • Can't contain username (substring, case-insensitive)
    • Can't contain common passwords (deny-list)
    • Can't contain sequential patterns ("12345", "abcde", etc.)
```

#### Password Hashing

```python
password_hash = bcrypt.hashpw(
    password.encode("utf-8"),
    bcrypt.gensalt(rounds=12)  # ~100ms per hash
)
```

**Why bcrypt?**
- Computationally expensive (100ms) → prevents brute-force
- Includes random salt → same password hashes differently each time
- OWASP standard

**Rule:** Never log or return plaintext passwords.

#### Session Token Generation & Management

```python
token = str(uuid.uuid4())  # "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
insert_session(token, user_id)  # Store in sessions table
```

**Token properties:**
- UUID4: cryptographically random, 2^128 possibilities
- Storage: `~/.shopbot/session.txt` (CLI) or `localStorage` (Web)
- Lookup: Direct query on token PK (fast)

#### Sliding Window Expiry

```python
validate_session(token):
    1. Fetch session from DB
    2. Check: last_used_at < datetime('now', '-24 hours')?
       YES → Delete row, return "session_expired"
       NO  → Update last_used_at = now, return user_id
```

**Behavior:** Every action resets the 24-hour timer. Inactive sessions auto-expire.

---

### Layer 3: Orders & Products (orders.py)

**Responsibility:** Business logic for orders and product browsing.

#### Race Condition Prevention: BEGIN IMMEDIATE

**Problem:** Without transaction isolation, concurrent requests oversell inventory.

```
User A: SELECT stock → 1
User B: SELECT stock → 1
User A: INSERT order, UPDATE stock → succeeds
User B: INSERT order, UPDATE stock → succeeds (BUG: oversold!)
```

**Solution:** Acquire exclusive lock before read-then-write.

```python
conn.execute("BEGIN IMMEDIATE")  # Exclusive lock
product = fetch_product(product_id, conn=conn)
if product["stock"] < quantity:
    conn.rollback()
    return error
insert_order(..., conn=conn)
update_stock(..., conn=conn)
conn.commit()
```

Now second user waits for lock, sees stock=0, returns "insufficient_stock".

**Rule:** Any read-then-write sequence must be wrapped in `BEGIN IMMEDIATE`.

#### Order Status State Machine

```
pending ──can cancel──> cancelled (restores stock)
pending ──admin only──> fulfilled (terminal)

cancelled → terminal (can't undo)
fulfilled → terminal (can't undo)
```

**Idempotency:** If order already cancelled, return success (handles retries).

---

### Layer 4: Tool Definitions (tools.py)

**Responsibility:** Bridge between LLM and service functions. Validates input.

#### Tool Definition Structure

```python
{
    "type": "function",
    "function": {
        "name": "place_order",
        "description": "Place an order. Checks stock availability...",
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {"type": "integer"},
                "quantity": {"type": "integer", "minimum": 1}
            },
            "required": ["product_id", "quantity"]
        }
    }
}
```

#### Pydantic Validation

```python
class OrderInput(BaseModel):
    product_id: int = Field(..., gt=0)  # Greater than 0
    quantity: int = Field(..., gt=0)

def place_order(product_id: int, quantity: int, user_id: int):
    try:
        input_data = OrderInput(product_id=product_id, quantity=quantity)
    except ValidationError as e:
        return {"success": False, "error": "validation_error", "details": str(e)}
    return _place_order(user_id, input_data.product_id, input_data.quantity)
```

**Benefits:**
- Declares validation rules clearly
- Type coercion (string "5" → int 5)
- Error messages for each field
- Prevents LLM from passing negative quantities, None, etc.

#### User ID Injection (Security)

```python
USER_ID_TOOLS = {"place_order", "get_order", "list_my_orders", "cancel_order", "modify_order"}

if tool_call.function.name in USER_ID_TOOLS:
    kwargs["user_id"] = user_id  # Inject from session, not from LLM
```

**Why?** Prevents: `place_order(product_id=5, user_id=999)` (accessing another user's account).

---

### Layer 5: Agentic Loop (agent.py)

**Responsibility:** LLM conversation loop with tool dispatch, history management.

#### Entry Point: process_message()

```python
def process_message(user_message, session_token):
    1. Validate session (returns user_id or error)
    2. Load conversation history from file
    3. Build messages: [system_prompt, ...history, new_user_message]
    4. Run agentic loop (call LLM, dispatch tools)
    5. Persist updated history to file
    6. Return final response to user
```

#### Tool-Call Loop

```python
for _ in range(MAX_TOOL_ITERATIONS):  # 10 iterations max
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=messages,
        tools=TOOL_DEFINITIONS
    )
    
    if response.finish_reason == "tool_calls":
        # LLM wants to call a tool
        _dispatch_tool_calls(messages, response, user_id)
        # Append results to messages, loop continues
    
    elif response.finish_reason == "stop":
        # LLM finished, return text
        return response.content
    
    elif response.finish_reason == "length":
        # Hit token limit
        return partial_response
    
    else:
        return "Unexpected finish reason"

# Cap reached
return "Too many iterations"
```

**Why MAX_TOOL_ITERATIONS=10?** Prevents infinite loops; bounds latency (~20s max).

#### Tool Dispatch

```python
def _dispatch_tool_calls(messages, choice, user_id):
    # Append assistant message with tool_calls
    assistant_msg = {"role": "assistant", "tool_calls": [...]}
    messages.append(assistant_msg)
    
    for tool_call in choice.message.tool_calls:
        kwargs = json.loads(tool_call.function.arguments)
        
        # Inject user_id if needed (security)
        if tool_call.function.name in USER_ID_TOOLS:
            kwargs["user_id"] = user_id
        
        # Dispatch
        try:
            tool_fn = TOOL_MAP[tool_call.function.name]
            filtered_kwargs = {k: v for k, v in kwargs.items() if k in sig.parameters}
            result = tool_fn(**filtered_kwargs)
        except (KeyError, ValidationError, TypeError) as e:
            result = {"success": False, "error": "tool_error", "details": str(e)}
        
        # Append tool result
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(result)
        })
```

#### History Persistence & Truncation

**Storage:** `~/.shopbot/sessions/<token>.json` (JSON array of message dicts).

**Truncation:** Keep last MESSAGE_HISTORY_LIMIT=20 exchanges only.

**Exchange:** One user message + all subsequent assistant/tool responses until next user message.

**Why exchange-aware?** Can't split "tool_calls" message from its result.

#### Error Handling & Retry

```python
def _call_llm(messages):
    try:
        return client.chat.completions.create(...)
    
    except RateLimitError:
        time.sleep(2)
        try:
            return client.chat.completions.create(...)
        except RateLimitError:
            time.sleep(4)
            try:
                return client.chat.completions.create(...)
            except RateLimitError:
                raise ApiError("Service overloaded...")
    
    except (TimeoutError, ConnectionError):
        time.sleep(2)
        try:
            return client.chat.completions.create(...)
        except (TimeoutError, ConnectionError):
            raise ApiError("Request failed...")
    
    except (AuthenticationError, BadRequestError):
        raise ApiError("Request invalid...")
    
    except Exception:
        raise ApiError("Unexpected error...")
```

**Strategy:**
- **Rate limit:** Back off (2s, 4s), retry twice
- **Timeout/Connection:** Back off (2s), retry once
- **Auth/BadRequest:** Fail immediately (won't fix)
- **Other:** Fail with generic message

---

### Layer 6: CLI Interface (main.py)

**Responsibility:** User I/O via Click framework.

#### Commands

```python
shopbot register [--username] [--password]
shopbot login [--username] [--password]
shopbot chat [--token]
```

**Password input:** `click.prompt(..., hide_input=True)` (no echo, secure).

#### Session Persistence

```python
session_file = ~/.shopbot/session.txt

# Atomic write (temp + rename)
tmp_file = session_file.with_suffix(".tmp")
tmp_file.write_text(token)
tmp_file.replace(session_file)  # Atomic on POSIX
```

#### REPL Chat Loop

```python
while True:
    try:
        user_input = input("You: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("Goodbye!")
        break
    
    if not user_input:
        continue
    
    if user_input.lower() in ("quit", "exit"):
        break
    
    response = process_message(user_input, session_token)
    
    if response["success"]:
        print(f"Assistant: {response['response']}")
    else:
        if error in ("session_expired", "session_not_found"):
            break  # Exit REPL
        else:
            continue  # Re-prompt
```

---

### Layer 7: Web API (api.py)

**Responsibility:** HTTP REST endpoints for web frontend.

#### Endpoints

```python
POST /api/register
    Input: {"username": "...", "password": "..."}
    Output: {"success": true, "user_id": ...} | {"success": false, "error": "..."}
    Status: 200 on success, 400 (invalid), 409 (duplicate)

POST /api/login
    Input: {"username": "...", "password": "..."}
    Output: {"success": true, "token": "..."} | {"success": false, "error": "..."}
    Status: 200 on success, 401 on invalid credentials

POST /api/chat
    Input: {"message": "...", "token": "..."}
    Output: {"success": true, "response": "..."} | {"success": false, "error": "..."}
    Status: 200 on success, 401 (session error), 500 (API error)

POST /api/logout
    Input: {"token": "..."}
    Output: {"success": true}
    Status: 200 (always, idempotent)

GET /
    Returns: index.html (single-page app)

GET /static/*
    Returns: CSS, JS files
```

#### Error Response Mapping

```python
"invalid_username" → 400
"invalid_password" → 400
"username_taken" → 409
"session_not_found" → 401
"session_expired" → 401
"api_error" → 500
```

#### Body Size Limiting Middleware

```python
class BodySizeLimitMiddleware:
    • Checks Content-Length header (cheap)
    • Counts bytes incrementally for chunked requests
    • Rejects if > MAX_BODY_SIZE_BYTES (16KB)
    • Returns 413 Payload Too Large
```

---

## PART 4: KEY PATTERNS & TECHNIQUES

### Pattern 1: Structured Error Returns

```python
# Success
{"success": True, "order_id": 42}

# Error
{"success": False, "error": "insufficient_stock"}

# Error with details
{"success": False, "error": "validation_error", "details": "..."}
```

**Advantage:** No exception handling needed; errors are data.

### Pattern 2: Transaction Composition

```python
def service_operation(..., conn=None):
    owned = conn is None
    c = conn if conn else get_connection()
    try:
        # Use c for all DB calls
        return result
    finally:
        if owned:
            c.close()
```

**Use case:** Multiple DB calls must happen atomically.

### Pattern 3: Idempotent Operations

```python
def cancel_order(order_id, user_id):
    order = fetch_order(order_id)
    
    if order["status"] == "fulfilled":
        return error  # Can't cancel fulfilled
    
    if order["status"] == "cancelled":
        return {"success": True}  # Already done, success anyway
    
    # Proceed with cancellation
```

**Behavior:** Retries are safe; desired state already holds.

### Pattern 4: Validation Layers

```
1. Pydantic (at boundary) → type coercion, field validation
2. Service logic → business rule validation
3. Database constraints → CHECK, FOREIGN KEY, UNIQUE
```

### Pattern 5: User ID Injection

```python
# Never let LLM pass user_id
kwargs = json.loads(llm_arguments)
# LLM can't see or influence user_id
if tool in USER_ID_TOOLS:
    kwargs["user_id"] = user_id  # From session only
result = tool(**kwargs)
```

---

## PART 5: SECURITY REQUIREMENTS

### Authentication

- ✓ `bcrypt.hashpw()` with `rounds=12` (~100ms per hash)
- ✓ Password validation (min 8 chars, no common patterns, no username substring)
- ✓ UUID4 tokens (2^128 possibilities)
- ✓ Sliding window session expiry (24 hours inactivity)
- ✗ Never log or return plaintext passwords

### Database

- ✓ Parameterized queries (always use `?`)
- ✓ Foreign key constraints enabled
- ✓ `BEGIN IMMEDIATE` for read-then-write
- ✓ CHECK constraints on order quantity and status

### API & Web

- ✓ CORS configured for frontend origin only
- ✓ Body size limit (16KB)
- ✓ Error responses never expose sensitive data
- ✓ Tokens in request body (not cookies)
- ✗ Never log tokens, passwords, credentials

### Input Validation

- ✓ Pydantic models at boundaries
- ✓ User ID injected from session, not from input
- ✓ Product/order IDs validated before use
- ✓ Quantities must be > 0 (DB + Pydantic)

---

## PART 6: TESTING STRATEGY

### Test Fixtures (conftest.py)

```python
in_memory_db
    • Fresh SQLite DB for each test
    • All 4 tables created
    • Shared cache URI for multiple connections

sample_user
    • Pre-inserted test user
    • Password hashed with bcrypt

sample_session
    • Pre-inserted session for sample_user
    • Tracks created_at and last_used_at

sample_product
    • Pre-inserted product with stock

mock_openai_client
    • Patches agent.client
    • Returns controlled responses
    • Tracks call history
```

### Test Patterns

**Arrange-Act-Assert:**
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
    updated = fetch_product(product_id, conn=in_memory_db)
    assert updated["stock_quantity"] == sample_product["stock_quantity"] - 2
```

### Critical Test Scenarios

| Component | Must Test |
|-----------|-----------|
| **Auth** | Success, duplicate username, weak password, invalid credentials, session expiry, invalid token |
| **Orders** | Place (success, insufficient stock, negative qty), cancel (pending, fulfilled rejection, idempotent), modify (increase, decrease, insufficient stock) |
| **Products** | Lookup (exists, not found), search, empty catalog |
| **Agent** | Tool dispatch, unknown tool, API timeout + retry, session validation, history persistence, truncation |
| **DB** | Schema init, constraints, foreign keys, WAL mode, unique username |

### Race Condition Test

```python
def test_concurrent_stock_depletion():
    # Insert product with stock=1
    product_id = insert_product("Widget", 10.0, 1)
    
    # Two threads try to buy
    from concurrent.futures import ThreadPoolExecutor
    def buy():
        return place_order(user_id, product_id, 1)
    
    with ThreadPoolExecutor(max_workers=2) as executor:
        r1 = executor.submit(buy).result()
        r2 = executor.submit(buy).result()
    
    # Exactly one succeeds, one fails with insufficient_stock
    assert (r1["success"] and not r2["success"]) or \
           (not r1["success"] and r2["success"])
```

### Coverage Target

- Overall: ≥80%
- Critical paths (auth, stock checks, order state): 100%

---

## PART 7: COMMON MISTAKES & SOLUTIONS

| Mistake | Solution |
|---------|----------|
| **Token in logs** | Never print token; log user_id only |
| **LLM passes user_id** | Inject from session; filter kwargs before dispatch |
| **Missing BEGIN IMMEDIATE** | Wrap read-then-write in transaction |
| **Losing transaction context** | Always pass `conn=conn` to nested calls |
| **Mocking DB instead of using in-memory** | Use real in-memory SQLite for tests |
| **Forgetting history truncation** | Truncate to MESSAGE_HISTORY_LIMIT exchanges |
| **String interpolation in SQL** | Always use `?` placeholders |

---

## PART 8: LEARNING PATHS

### Beginner (Start Here)

1. Read CLAUDE.md (architectural rules)
2. Study db.py (schema, connections, queries)
3. Study auth.py (password hashing, sessions)
4. Study orders.py (transactions, state machine)
5. Study tools.py (LLM interface, Pydantic)
6. Study agent.py (agentic loop)
7. Study main.py (CLI)
8. Write tests (use fixtures)

### Intermediate

- Add a new tool (e.g., product reviews)
- Add database table with migration
- Implement API caching layer
- Write race condition tests
- Optimize query performance

### Advanced

- PostgreSQL migration
- Redis session caching
- Async order processing
- LangChain integration
- Distributed tracing

---

## PART 9: QUICK REFERENCE

### File Responsibilities

| File | Imports | Exports |
|------|---------|---------|
| `config.py` | `os`, `Path` | Constants, `_get_required()`, `_get_optional()` |
| `db.py` | `sqlite3`, `config` | `get_connection()`, `init_db()`, query functions |
| `auth.py` | `bcrypt`, `uuid`, `db` | `register_user()`, `login_user()`, `validate_session()` |
| `orders.py` | `db` | `place_order()`, `cancel_order()`, `modify_order()` |
| `models.py` | `pydantic` | `UserCreate`, `OrderInput`, `Product`, etc. |
| `tools.py` | `pydantic`, `orders` | `TOOL_DEFINITIONS`, `TOOL_MAP`, tool functions |
| `agent.py` | `openai`, `tools`, `auth` | `process_message()`, `_run_loop()` |
| `main.py` | `click`, `agent`, `auth` | Click commands (register, login, chat) |
| `api.py` | `fastapi`, `agent`, `auth` | FastAPI app, endpoints |

### Command Reference

```bash
# Setup
python -m venv .venv
source .venv/bin/activate
pip install -e .
export OPENROUTER_API_KEY=sk-or-v1-...

# Format & Check
black src/ tests/
flake8 src/ tests/
mypy src/
pytest --cov=src/

# Run
python -m shopbot register
python -m shopbot login
python -m shopbot chat
python -m uvicorn shopbot.api:app --reload

# Seed
python -m shopbot.seed
```

---

**End of Filtered Research Document**

*This condensed version preserves all technical requirements and specifications while removing verbose explanations. Use alongside code and CLAUDE.md for complete understanding.*
