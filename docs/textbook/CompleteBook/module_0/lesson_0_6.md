# Lesson 0.6: Reading the Codebase

**Module:** 0 — Foundations & Prerequisites  
**Difficulty:** Beginner  
**Time:** 20 minutes  
**Prerequisites:** Lesson 0.3 (Project Directory Structure)  
**Learning Outcomes:**
- Navigate Python source files confidently
- Understand imports and dependencies
- Read type hints and docstrings
- Use CLAUDE.md as reference

**Source Files:** All Python files in `shopbot/`

---

## Context & Prerequisites

### Why This Matters

You'll spend far more time reading code than writing it. Learning to navigate code quickly—finding functions, understanding dependencies, tracking types—pays dividends.

### What You Should Know First

- Python basics (functions, classes, modules)
- Imports (`from X import Y`)
- Type hints (`def func(x: int) -> str:`)

### Where This Fits in ShopBot

This is your last orientation lesson. After this, you're ready for technical deep dives.

---

## Key Concepts

### Concept 1: Module Imports Show Dependencies

**File:** `shopbot/agent.py` (lines 1–20)

```python
import inspect
import json
import os
import time
from typing import Any, cast

import openai  # Third-party
import pydantic
from openai import OpenAI

from shopbot.auth import validate_session  # Local imports
from shopbot.config import (
    LLM_MAX_TOKENS,
    LLM_MODEL,
    MESSAGE_HISTORY_LIMIT,
    OPENAI_BASE_URL,
    OPENROUTER_API_KEY,
    SESSIONS_DIR,
)
from shopbot.tools import TOOL_DEFINITIONS, TOOL_MAP, USER_ID_TOOLS
```

**Reading imports tells you:**
- What this module depends on
- Layering (does it import from IO layer? It shouldn't)
- External libraries (openai, pydantic)
- Internal modules (auth, config, tools)

**In ShopBot:** `agent.py` imports from `auth`, `config`, `tools`. It doesn't import from `main` or `api` (good layering). This tells you `agent.py` is at the controller level.

---

### Concept 2: Type Hints Document Intent

**File:** `shopbot/orders.py` (lines 77–82)

```python
def place_order(
    user_id: int,
    product_id: int,
    quantity: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Place an order for a product.

    Checks stock availability before inserting...
    """
```

**Reading type hints tells you:**
- What types this function accepts
- What it returns (`dict[str, object]`)
- Optional parameters (`conn: ... = None`)
- Union types (`sqlite3.Connection | None` means either a connection or None)

**Why it matters:** Types are executable documentation. Mypy verifies them.

---

### Concept 3: Docstrings Explain Logic

Docstrings (""" """) immediately after function definition explain *why*, not *what* (code shows what).

**File:** `shopbot/db.py` (lines 148–161)

```python
def insert_order(
    user_id: int,
    product_id: int,
    quantity: int,
    conn: sqlite3.Connection | None = None,
) -> int:
    """Insert an order. Returns the new order id.

    WARNING: When called without *conn*, this function uses its own connection
    and the INSERT auto-commits independently. This is SAFE only for standalone
    adjustments. For read-then-write sequences (e.g., order placement), the
    caller MUST provide *conn* and wrap both in a ``BEGIN IMMEDIATE`` block.
    """
```

**Reading this tells you:**
- What the function does (insert order)
- What it returns (order id)
- When it's safe to use standalone vs. with explicit conn
- A warning about transaction safety

---

### Concept 4: CLAUDE.md Is Your Reference

**File:** `CLAUDE.md` (sections 2–3)

Contains:
- Code style conventions (naming, formatting)
- Architecture patterns (layering, error handling)
- Testing mandates (coverage, fixtures)
- Security rules (parameterized queries, bcrypt)

**When stuck:**
- "How should I name this?" → Look at "Naming" section
- "How should I handle errors?" → Look at "Error Handling" section
- "How should I write tests?" → Look at "Testing" section

---

## Code in Context

### Navigating a Real Function

**File:** `shopbot/auth.py` (lines 95–132)

```python
def register_user(
    username: str,
    password: str,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Register a new user account.

    Args:
        username: Alphanumeric, 3-32 characters.
        password: Minimum 8 chars, not in common deny-list, not equal to username.
        conn: Optional shared connection for transaction composition.

    Returns:
        On success: {"success": True, "user_id": int}
        On error: {"success": False, "error": "invalid_username" |
            "invalid_password" | "username_taken"}
    """
    pw_error = _validate_password(password, username)
    if pw_error:
        return {"success": False, "error": pw_error}

    user_error = _validate_username(username)
    if user_error:
        return {"success": False, "error": user_error}

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_COST)
    ).decode("utf-8")

    try:
        user_id = insert_user(username, password_hash, conn=conn)
        return {"success": True, "user_id": user_id}
    except sqlite3.IntegrityError:
        return {"success": False, "error": "username_taken"}
```

**Reading strategy:**
1. **Type hints** (lines 96–99): Takes 3 params, returns dict
2. **Docstring** (lines 100–110): What it does, arg descriptions, return values
3. **Validation** (lines 111–118): Checks input before expensive operations
4. **Hashing** (lines 120–123): Password hashed (never plaintext)
5. **Error handling** (lines 125–131): Catches known errors, returns structured dicts

---

## Hands-On: What To Do

### Exercise 1: Trace an Import Chain

**Goal:** Follow imports to understand dependencies.

**Steps:**

1. **Open `shopbot/main.py`** and find line 9:
   ```python
   from shopbot.agent import process_message
   ```

2. **Open `shopbot/agent.py`** and look at imports (lines 1–29)
   - It imports `validate_session` from `auth`
   - It imports `TOOL_MAP` from `tools`

3. **Open `shopbot/auth.py`** and look at imports (lines 11–24)
   - It imports `bcrypt`, `uuid`
   - It imports from `db`

4. **Open `shopbot/db.py`** and look at imports (lines 7–11)
   - It imports `sqlite3` (stdlib)
   - It imports from `config`

5. **Draw the dependency chain:**
   ```
   main.py
     ↓
   agent.py
     ├→ auth.py
     │   └→ db.py
     │       └→ config.py
     └→ tools.py
         └→ orders.py
             └→ db.py
   ```

**Check Your Understanding:**
- Does `auth.py` import from `main.py`? (Hint: no, good layering)
- Why does `agent.py` import from `auth` and `tools`? (Hint: it calls functions from these modules in the agentic loop)

---

### Exercise 2: Read a Function End-to-End

**Goal:** Fully understand one function by reading all its parts.

**Steps:**

1. **Open `shopbot/auth.py`** and find `validate_session()` (line 200)

2. **Read the type hints** (lines 201–202):
   - Takes `token: str` and optional `conn`
   - Returns `dict[str, object]`

3. **Read the docstring** (lines 203–213):
   - Validates a session token
   - Returns success with user_id, or error with reason

4. **Read the implementation** (lines 214–262):
   - Fetches session from DB
   - Checks if expired
   - Updates last_used_at
   - Returns structured result

5. **Ask yourself:**
   - What happens if the token doesn't exist?
   - What happens if the session is expired?
   - What gets updated in the database?

**Check Your Understanding:**
- Why does this function accept an optional `conn` parameter? (Hint: for transaction composition)
- What does "sliding window" mean in the context of session expiry? (Hint: see docstring, Lesson 5.5)

---

### Exercise 3: Understand Return Values

**Goal:** Learn to read structured error returns.

**Steps:**

1. **Open `shopbot/auth.py`** and find `login_user()` (line 139)

2. **Read what it returns:**
   - Success: `{"success": True, "token": "uuid4-string"}`
   - Error: `{"success": False, "error": "invalid_credentials"}`

3. **In `shopbot/main.py`** (line 76), see how it's handled:
   ```python
   result = login_user(username, password)
   if not result.get("success"):
       click.echo("Error: Invalid username or password.", err=True)
       sys.exit(1)
   ```

4. **Pattern:** Always check `result["success"]` first

**Check Your Understanding:**
- Why return a dict instead of raising an exception? (Hint: easier to handle in layers, caller can decide what to do)
- What's the difference between `result.get("success")` and `result["success"]`? (Hint: get returns None if key missing, [] would raise KeyError)

---

## Takeaways

**Remember:**
- Imports show dependencies and layering
- Type hints are executable documentation
- Docstrings explain the why
- CLAUDE.md is your reference guide
- Structured returns (dicts with "success" key) are ShopBot's error pattern

**Avoid:**
- Ignoring type hints (they catch bugs)
- Writing functions without docstrings
- Mixing concerns (check imports for bad layering)
- Not reading CLAUDE.md (answers are there)

**Next:** Move to [Lesson 1.1: Layered Architecture Overview](../module_1/lesson_1_1.md) to understand the architecture that ties it all together.

---

**Meta:** You can now read ShopBot code confidently. The technical modules await.
