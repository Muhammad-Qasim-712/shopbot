# Lesson 1.1: Layered Architecture Overview

**Module:** 1 — Architecture & Mental Models  
**Difficulty:** Intermediate  
**Time:** 30 minutes  
**Prerequisites:** Lesson 0.7 (Getting Help & Documentation)  
**Learning Outcomes:**
- Understand ShopBot's 5-layer architecture
- Know why layering matters
- See how data flows through layers
- Recognize layering violations

**Source Files:** `CLAUDE.md` (Section 3), `shopbot/main.py`, `shopbot/agent.py`, `shopbot/auth.py`, `shopbot/db.py`

---

## Context & Prerequisites

### Why This Matters

Every architectural decision stems from layering. Understanding this mental model prevents bugs, makes code reusable, and enables testing without mocking.

### What You Should Know First

- You've completed Module 0 (Foundations)
- Basic understanding of what "separation of concerns" means

### Where This Fits in ShopBot

This is Module 1's core lesson. The next 4 lessons explore specific implications of this architecture.

---

## Key Concepts

### Concept 1: The Five Layers

Data flows *downward only*. Each layer calls the layer below it, never above.

```
┌─────────────────────────┐
│   IO LAYER              │  User interaction (CLI prompts, HTTP requests)
│ (main.py, api.py)       │
└────────────┬────────────┘
             │
┌────────────v────────────┐
│  CONTROLLER LAYER       │  Orchestration (LLM loop, routing)
│  (agent.py)             │
└────────────┬────────────┘
             │
┌────────────v────────────┐
│  SERVICE LAYER          │  Business logic (no I/O)
│  (auth.py, orders.py,   │
│   tools.py)             │
└────────────┬────────────┘
             │
┌────────────v────────────┐
│  DATA LAYER             │  Raw SQL (no business rules)
│  (db.py)                │
└────────────┬────────────┘
             │
┌────────────v────────────┐
│  CONFIGURATION          │  Constants & secrets (env vars)
│  (config.py)            │
└─────────────────────────┘
```

**In ShopBot:**
- **IO:** "User typed 'buy 2 mice'"
- **Controller:** "Route this to LLM, get response"
- **Service:** "place_order(user_id=1, product_id=5, quantity=2)"
- **Data:** "INSERT INTO orders ..."
- **Config:** "DB_PATH=/home/user/.shopbot/shopbot.db"

---

### Concept 2: Why Downward-Only Flow Matters

**Problem without layering:**
```
main.py imports from db.py
db.py imports from main.py
main.py imports from agent.py
agent.py imports from main.py
```
Circular imports! Code is fragile; changes cascade everywhere.

**With layering:**
```
main.py → agent.py → auth.py → db.py → config.py
(no upward imports, no cycles)
```
Changes to db.py don't break main.py (main.py only knows about agent.py).

**In ShopBot:** You can test `auth.py` without importing Click or FastAPI. You can swap authentication implementations without touching the CLI.

---

### Concept 3: Reusability Across Interfaces

Both CLI and Web API are IO layers. Both call the same service functions:

```
CLI (main.py)          Web (api.py)
      │                    │
      └─────→ agent.py ←───┘
                   │
          auth.py, orders.py, tools.py
                   │
                 db.py
```

**Example:** `place_order()` in `orders.py` is called by:
- CLI user: `"Buy 2 mice"` → CLI parses → `place_order(user_id=1, product_id=7, quantity=2)`
- Web user: HTTP POST `/api/chat` → API parses body → `process_message()` → `place_order(...)`

Same function, different I/O. No duplication.

---

## Code in Context

### Layering in Practice: The Login Flow

**Layer 1: IO (main.py, lines 64–94)**

```python
@main.command()
@click.option("--username", default=None)
@click.option("--password", default=None)
def login(username: str | None, password: str | None) -> None:
    """Authenticate and create a session."""
    if username is None:
        username = click.prompt("Username")  # IO: user input
    if password is None:
        password = click.prompt("Password", hide_input=True)  # IO: hidden input
    
    # Call down to Service Layer
    result = login_user(username, password)  # → auth.py
    
    if not result.get("success"):
        click.echo("Error: Invalid username or password.", err=True)  # IO: error output
        sys.exit(1)
    
    # Save token to file (IO)
    token = result["token"]
    session_file = _session_file()
    session_file.write_text(token)  # IO: file write
    click.echo(f"✓ Logged in as {username}. Session token saved.")  # IO: success output
```

**Layer 2: Service (auth.py, lines 139–193)**

```python
def login_user(username: str, password: str) -> dict[str, object]:
    """Authenticate user and create a new session token."""
    if not username or not password:
        return {"success": False, "error": "invalid_credentials"}
    
    # Call down to Data Layer
    user = fetch_user_by_username(username)  # → db.py
    if user is None:
        return {"success": False, "error": "invalid_credentials"}
    
    # Business logic: password verification (no I/O)
    try:
        if not bcrypt.checkpw(
            password.encode("utf-8"), user["password_hash"].encode("utf-8")
        ):
            return {"success": False, "error": "invalid_credentials"}
    except (ValueError, TypeError):
        return {"success": False, "error": "invalid_credentials"}
    
    # Create session (call to Data Layer)
    token = str(uuid.uuid4())
    insert_session(token, user["id"])  # → db.py
    
    return {"success": True, "token": token}
```

**Layer 3: Data (db.py, lines 236–250)**

```python
def fetch_user_by_username(username: str) -> dict[str, Any] | None:
    """Return user dict or None."""
    c = get_connection()
    try:
        row = c.execute(
            "SELECT id, username, password_hash, created_at FROM users WHERE username = ?",
            (username,),  # Parameterized query (SQL injection prevention)
        ).fetchone()
        return _row_to_dict(row)
    finally:
        c.close()
```

**Explanation:**
- **main.py** (IO): Gets input, saves token, shows output
- **auth.py** (Service): Validates credentials, creates session, returns dict
- **db.py** (Data): Executes raw SQL, no business logic
- **No upward flow:** `db.py` doesn't call `auth.py`; `auth.py` doesn't import `main.py`

---

### Rule Violations (What NOT to Do)

**Violation 1: Service layer calling IO**

```python
# ❌ BAD: auth.py should never do this
def login_user(username: str, password: str) -> dict[str, object]:
    from shopbot.main import click  # Layering violation!
    click.echo(f"Logging in {username}...")  # IO in service layer!
    ...
```

**Why it breaks:** You can't test `login_user()` without Click. You can't use it in Web API.

**Violation 2: Data layer calling service**

```python
# ❌ BAD: db.py should never do this
def insert_order(...) -> int:
    from shopbot.orders import validate_stock  # Layering violation!
    validate_stock(...)  # Business logic in data layer!
    ...
```

**Why it breaks:** DB layer becomes coupled to business rules. Hard to reuse or test.

---

## Hands-On: What To Do

### Exercise 1: Trace Data Flow Through Layers

**Goal:** Follow a user action all the way through the stack.

**Steps:**

1. **User scenario:** "I want to buy 2 keyboards"

2. **Trace through the layers:**
   - **IO:** CLI reads input `"Buy 2 keyboards"` (main.py)
   - **Controller:** Passes to LLM loop, LLM calls `place_order` (agent.py)
   - **Service:** Validates stock, inserts order, updates stock (orders.py)
   - **Data:** Executes SQL queries (db.py)
   - **Config:** Reads DB_PATH, BCRYPT_COST, etc. (config.py)

3. **Open each file and find the relevant function:**
   ```bash
   grep -n "def place_order" shopbot/*.py
   ```
   Should show: `orders.py:77`

4. **Read the function end-to-end:**
   - Input validation (service layer)
   - Transaction control (service layer orchestrates)
   - DB calls (delegated to data layer)
   - Structured return (service layer result format)

**Check Your Understanding:**
- Does `place_order()` in `orders.py` call `main.py`? (Hint: no)
- Does `place_order()` know about CLI or HTTP? (Hint: no, it just knows dicts)
- Could you call `place_order()` from Web API without modification? (Hint: yes!)

---

### Exercise 2: Identify Layering Violations

**Goal:** Spot bad layering when you see it.

**Steps:**

1. **Open `shopbot/auth.py`** and check imports (lines 11–24)
   ```python
   from shopbot.db import ...  # ✓ Good: service imports data layer
   ```

2. **Check `shopbot/db.py`** and look for imports from `auth.py` or `main.py`
   ```bash
   grep "from shopbot.auth\|from shopbot.main\|from shopbot.api" shopbot/db.py
   ```
   Should return nothing (good!)

3. **Check `shopbot/main.py`** for imports
   ```bash
   grep "from shopbot" shopbot/main.py
   ```
   Should see: `agent`, `auth` (controller and service, not data)

4. **Question:** Why doesn't `main.py` import `db.py` directly?
   **Answer:** Layering. All data access goes through services, which compose and validate.

**Check Your Understanding:**
- Which files can `main.py` safely import from? (Hint: agent.py, auth.py, config.py — layers at or below)
- If `db.py` imported `main.py`, what would break? (Hint: circular imports, testing, CLI-specific logic in DB)

---

### Exercise 3: Design a New Feature Using Layers

**Goal:** Think in layers before coding.

**Scenario:** Add a "review product" feature where users can rate/review products.

**Steps:**

1. **Plan the layers:**
   - **IO:** CLI command `review product 7 "Great keyboard!"`
   - **Controller:** Route to `place_review()` tool
   - **Service:** `place_review(user_id, product_id, rating, text)` in new file `reviews.py`
   - **Data:** `insert_review()` in `db.py`, new `reviews` table
   - **Config:** No new config needed

2. **Sketch the schema:**
   ```sql
   CREATE TABLE reviews (
       id INTEGER PRIMARY KEY,
       user_id INTEGER NOT NULL REFERENCES users(id),
       product_id INTEGER NOT NULL REFERENCES products(id),
       rating INTEGER CHECK (rating BETWEEN 1 AND 5),
       text TEXT,
       created_at TEXT DEFAULT (datetime('now'))
   )
   ```

3. **Question:** Where would the "show average rating" logic live?
   **Answer:** Service layer (`reviews.py`), not CLI or data layer

**Check Your Understanding:**
- Why doesn't the DB schema enforce "only one review per user per product"? (Hint: business rule, enforced in service layer)
- Could Web API also show reviews? (Hint: yes, same service functions, different IO)

---

## Takeaways

**Remember:**
- 5 layers: IO → Controller → Service → Data → Config
- Data flows downward only (no upward imports)
- Same service layer works for CLI and Web
- Each layer has one responsibility
- Violations create tight coupling and testing headaches

**Avoid:**
- Importing from layers above yours
- Putting business logic in IO or data layers
- Duplicating logic across interfaces
- Circular imports (sign of bad layering)

**Next:** Read [Lesson 1.2: The Five Absolute Layering Rules](lesson_1_2.md) to understand the non-negotiable principles.

---

**Meta:** This mental model is the foundation for everything. Understand it deeply.
