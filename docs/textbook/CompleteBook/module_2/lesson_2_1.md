# Lesson 2.1: Python 3.12 & Core Language Features

**Module:** 2 — Technology Stack  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 0.2 (Environment Setup)  
**Learning Outcomes:**
- Understand Python 3.12 features ShopBot relies on
- Know what language features matter for systems like ShopBot
- Recognize when to use type hints, dataclasses, f-strings

**Source Files:** `shopbot/auth.py`, `shopbot/db.py`, `shopbot/models.py`

---

## Context & Prerequisites

### Why This Matters

ShopBot targets Python 3.12 specifically. Understanding which features are essential (type hints, f-strings, dataclasses) vs. optional (pattern matching, async) helps you write compatible, maintainable code.

### What You Should Know First

- Lesson 0.2: Environment setup
- Basic Python syntax (functions, classes, imports)

### Where This Fits in ShopBot

Python version choice affects what language features are available. ShopBot chose 3.12 for type hint maturity and modern syntax.

---

## Key Concepts

### Concept 1: Type Hints (PEP 484, 585, 604)

Type hints enable mypy type-checking and improve code clarity.

**File:** `shopbot/auth.py` (lines 139–155)

```python
def login_user(username: str, password: str) -> dict[str, object]:
    """Authenticate user and create a session token."""
    user = fetch_user_by_username(username)
    if user is None:
        return {"success": False, "error": "invalid_credentials"}
    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return {"success": False, "error": "invalid_credentials"}
    token = str(uuid.uuid4())
    insert_session(token, user["id"])
    return {"success": True, "token": token}
```

**Key features:**
- Line 139: `str` for parameters, `dict[str, object]` for return (PEP 585 — no `Dict[str, object]` import needed)
- Line 140: Docstring explains what function does
- Line 156-161: Structured return dict with consistent keys

**Why:** Type hints catch mistakes early (mypy finds type errors before runtime). Readers know what types flow through.

---

### Concept 2: F-Strings (PEP 498, 3.6+)

F-strings enable readable string interpolation.

**File:** `shopbot/db.py` (lines 156–165)

```python
def init_db(path=None):
    """Initialize SQLite database with schema."""
    db_path = path or DB_PATH
    conn = sqlite3.connect(str(db_path))
    c = conn.cursor()
    c.execute(
        f"""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
```

**Key feature:**
- Line 162: Multi-line f-string (readable SQL)
- No string concatenation (cleaner than `"SELECT " + table + " WHERE " + cond`)

**Why:** F-strings are faster than `.format()` and more readable than `%` formatting.

---

### Concept 3: Type Hints with Unions (PEP 604)

Python 3.10+ allows `X | Y` instead of `Union[X, Y]`.

**File:** `shopbot/models.py` (lines 1–25)

```python
from typing import Optional

class OrderInput:
    """Input validation for order placement."""
    product_id: int
    quantity: int
    
    def __init__(self, product_id: int, quantity: int):
        if not isinstance(product_id, int) or product_id < 1:
            raise ValueError("product_id must be positive integer")
        if not isinstance(quantity, int) or quantity < 1:
            raise ValueError("quantity must be positive integer")
        self.product_id = product_id
        self.quantity = quantity
```

**Key features:**
- Union types with `|`: `int | None` instead of `Optional[int]`
- Validation in `__init__` (fail fast)

**Why:** Cleaner syntax, catches errors at system boundaries (LLM input, user input).

---

### Concept 4: Dataclasses (PEP 557)

Python 3.7+ provides `@dataclass` decorator for simple classes.

**File:** `shopbot/db.py` (lines 27–35, hypothetical with dataclass)

```python
from dataclasses import dataclass

@dataclass
class User:
    id: int
    username: str
    password_hash: str
    created_at: str
```

**Benefits:**
- No `__init__` boilerplate (generated automatically)
- Type hints are metadata (enables validation)
- Equality comparison built-in (`user1 == user2`)

**Why:** Less code, more clarity. ShopBot uses dicts for DB results, but dataclasses would be cleaner for domain objects.

---

## Code in Context

### Type Hints Enable Mypy Checking

**File:** `shopbot/db.py` (lines 63–85)

```python
def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Get SQLite connection, creating DB if needed."""
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn

def fetch_user(user_id: int, conn: sqlite3.Connection | None = None) -> dict[str, object] | None:
    """Fetch user by ID. Returns dict or None."""
    c, owned = _ensure_conn(conn)
    try:
        row = c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None
    finally:
        if owned:
            c.close()
```

**Why:**
- Line 63: `db_path: str | None` (optional parameter)
- Line 64: `sqlite3.Connection` (type-checkable return)
- Line 71: `dict[str, object] | None` (return either dict or None)

Run `mypy shopbot/db.py` catches type errors before runtime.

---

## Hands-On: What To Do

### Exercise 1: Add Type Hints

**Goal:** Add type hints to an existing function.

**File:** Create `test_function.py`

```python
# ✗ NO TYPE HINTS
def calculate_total(items, tax_rate):
    total = 0
    for item in items:
        total += item["price"] * item["quantity"]
    return total * (1 + tax_rate)

# ✓ ADD TYPE HINTS
def calculate_total(items: list[dict[str, float]], tax_rate: float) -> float:
    total = 0
    for item in items:
        total += item["price"] * item["quantity"]
    return total * (1 + tax_rate)
```

**Steps:**
1. Create the function above
2. Run `mypy test_function.py` — should pass
3. Add incorrect call: `calculate_total(["string"], 0.1)` 
4. Run `mypy` again — should catch type error

**Check:** mypy catches the error without running code.

---

### Exercise 2: Compare Python Versions

**Goal:** Understand syntax changes across Python versions.

**Comparison:**

```python
# Python 3.8 (old type hints)
from typing import Dict, Optional, Union

def login(user: Dict[str, str]) -> Union[bool, str]:
    pass

# Python 3.10+ (new syntax)
def login(user: dict[str, str]) -> bool | str:
    pass
```

**Changes:**
- `Dict` → `dict` (no import needed)
- `Union[X, Y]` → `X | Y` (cleaner)
- `Optional[X]` → `X | None`

**Check:** ShopBot uses Python 3.12, so all code uses the modern syntax.

---

### Exercise 3: Type-Check the Auth Module

**Goal:** Run mypy on actual ShopBot code.

**Steps:**

1. Open terminal, navigate to ShopBot repo
2. Run: `mypy shopbot/auth.py`
3. Look for any type errors (there shouldn't be any)
4. If errors: read them carefully, understand the type conflict

**Check Your Understanding:**
- What does mypy check? (Hint: type consistency without running code)
- Can mypy find logic errors? (Hint: no, only type errors)
- Why type hints in Python but not JavaScript? (Hint: Python is dynamically typed; JS devs use TypeScript or JSDoc)

---

## Takeaways

**Remember:**
- Type hints are for static analysis (mypy), not runtime (ignored by Python)
- Modern Python (3.10+) uses `X | Y` syntax, not `Union[X, Y]`
- F-strings are the standard for string interpolation
- Type hints catch errors before runtime; mypy is fast
- Dataclasses reduce boilerplate for domain objects

**Avoid:**
- Ignoring type hint errors ("mypy is too strict")
- Mixing old syntax (`Dict[str, str]`) with new (`dict[str, str]`)
- Using `%` formatting or `.format()` instead of f-strings
- Type hints on trivial functions (obvious types don't need hints)

**Next:** [Lesson 2.2: Package Management & pip](lesson_2_2.md)

---

**Meta:** Type hints aren't about runtime safety—they're about code readability and early error detection. Modern Python tooling (mypy, IDE autocomplete) makes them invaluable.
