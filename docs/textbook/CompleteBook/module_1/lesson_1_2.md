# Lesson 1.2: The Five Absolute Layering Rules

**Module:** 1 — Architecture & Mental Models  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 1.1 (Layered Architecture Overview)  
**Learning Outcomes:**
- Understand each of the 5 rules and why it matters
- Recognize violations in code
- Apply rules to design decisions

**Source Files:** `CLAUDE.md` (Section 3.1), `shopbot/main.py`, `shopbot/auth.py`, `shopbot/db.py`, `shopbot/agent.py`

---

## Context & Prerequisites

### Why This Matters

Layering rules aren't suggestions—they're constraints that prevent cascading bugs. Breaking a single rule creates circular dependencies, untestable code, or tight coupling. These 5 rules are why ShopBot can have CLI *and* Web API using identical business logic.

### What You Should Know First

- Lesson 1.1: Understand the 5-layer model
- Know what "tight coupling" means
- Understand circular imports in Python

### Where This Fits in ShopBot

These rules define the guardrails. Everything else flows from them.

---

## Key Concepts

### Concept 1: Rule 1 — Services Never Import IO Modules

**Rule:** `auth.py`, `orders.py`, `tools.py` must not import from `main.py` or `api.py`.

**In ShopBot:**
```python
# ✓ GOOD (auth.py)
from shopbot.db import insert_user, fetch_user_by_username
from shopbot.config import BCRYPT_COST

# ✗ BAD (auth.py)
from shopbot.main import click  # VIOLATION!
```

**Why?** If `register_user()` knows about Click, you can't use it in Web API. Services must be IO-agnostic.

**Consequence of breaking:** Code duplication (CLI and Web implement registration separately).

---

### Concept 2: Rule 2 — DB Layer Never Imports Services

**Rule:** `db.py` must not import from `auth.py`, `orders.py`, or `tools.py`.

**In ShopBot:**
```python
# ✓ GOOD (db.py)
import sqlite3
from shopbot.config import DB_PATH

# ✗ BAD (db.py)
from shopbot.auth import validate_password  # VIOLATION!
```

**Why?** DB layer is raw SQL. Business rules (validation, state machines) belong in service layer. DB doesn't care about business meaning, only data persistence.

**Consequence of breaking:** Business logic scattered across two layers. Hard to find where a rule is enforced.

---

### Concept 3: Rule 3 — All Config Reads from config.py Only

**Rule:** No module reads `os.environ` directly. All environment access goes through `config.py`.

**In ShopBot:**
```python
# ✓ GOOD (any module)
from shopbot.config import OPENROUTER_API_KEY, DB_PATH

# ✗ BAD (any module)
import os
api_key = os.environ["OPENROUTER_API_KEY"]  # VIOLATION!
```

**Why?** `config.py` is the single source of truth. Changes to config logic happen in one place. Easier to mock/override in tests.

**Consequence of breaking:** Config scattered everywhere. Hard to change default paths or add overrides.

---

### Concept 4: Rule 4 — agent.py Is the Only LLM-Coupled Module

**Rule:** Only `agent.py` imports from `openai`. Services never call the LLM directly.

**In ShopBot:**
```python
# ✓ GOOD (agent.py)
from openai import OpenAI
client = OpenAI(api_key=OPENROUTER_API_KEY, base_url=OPENAI_BASE_URL)

# ✗ BAD (orders.py)
from openai import OpenAI  # VIOLATION!
client = OpenAI(...)
```

**Why?** The agentic loop is specialized and fragile. Services are independent. Mixing them makes services hard to test and reuse.

**Consequence of breaking:** Services become dependent on LLM state. Hard to use in non-LLM contexts (batch jobs, cron tasks).

---

### Concept 5: Rule 5 — tools.py Wraps Services + Adds Validation

**Rule:** `tools.py` functions validate LLM input (via Pydantic) then call service functions. No business logic in tools.py.

**In ShopBot:**
```python
# ✓ GOOD (tools.py)
def place_order(product_id: int, quantity: int, user_id: int):
    try:
        input_data = OrderInput(product_id=product_id, quantity=quantity)
    except ValidationError as e:
        return {"success": False, "error": "validation_error"}
    return _place_order(user_id, input_data.product_id, input_data.quantity)  # Delegate

# ✗ BAD (tools.py)
def place_order(product_id, quantity, user_id):
    # Fetch product, check stock, insert order, update stock
    # (BIG BUSINESS LOGIC HERE) — VIOLATION!
```

**Why?** Separation: validation at boundary (tool layer), logic in service layer. Tool just translates LLM input.

**Consequence of breaking:** Business logic duplicated (once in service, once in tool). Bugs fixed in one place don't fix the other.

---

## Code in Context

### Verifying Rule Compliance

**File:** Check `shopbot/auth.py` (lines 11–24)

```python
import re
import sqlite3
import uuid
import bcrypt

from shopbot.config import BCRYPT_COST, SESSION_MAX_AGE_HOURS
from shopbot.db import (
    get_connection,
    insert_user,
    fetch_user_by_username,
    insert_session,
    fetch_session,
    delete_session,
)
```

**Explanation:**
- **Line 11-13:** Imports only stdlib and third-party, no local modules (config is OK)
- **Line 15-23:** Imports from `config` and `db` only (service layer, data layer)
- **Missing:** No imports from `main.py`, `api.py`, or `agent.py` ✓ (Rule 1 respected)

---

### Breaking Rule 1 (Hypothetical)

**File:** `auth.py` (VIOLATION)

```python
# ✗ WRONG
import click  # Importing from Click means we know about CLI!

def register_user(username: str, password: str):
    # Validate...
    click.echo(f"Registered {username}!")  # IO in service layer!
    return {"success": True}
```

**Why this breaks:**
- Web API calls `register_user()` → gets Click output in service layer (wrong!)
- Can't test `register_user()` without Click installed
- Service is coupled to CLI framework

**Fix:** Move output to `main.py` (IO layer)
```python
# ✓ RIGHT
def register_user(username: str, password: str):
    # Validate...
    return {"success": True, "user_id": id}

# In main.py (IO layer)
result = register_user(username, password)
if result["success"]:
    click.echo(f"Registered {username}!")  # Output in IO layer
```

---

## Hands-On: What To Do

### Exercise 1: Audit Actual Imports

**Goal:** Verify ShopBot follows all 5 rules.

**Steps:**

1. **Check auth.py imports:**
   ```bash
   head -25 shopbot/auth.py
   ```
   Question: Does it import from `main.py`, `api.py`, or `agent.py`? (Hint: no)

2. **Check db.py imports:**
   ```bash
   head -15 shopbot/db.py
   ```
   Question: Does it import from `auth.py`, `orders.py`, or `tools.py`? (Hint: no)

3. **Check agent.py imports:**
   ```bash
   grep "from shopbot" shopbot/agent.py | head -10
   ```
   Question: Does it import `openai`? Does any other module? (Hint: agent.py only)

4. **Check for os.environ:**
   ```bash
   grep -r "os.environ" shopbot/*.py
   ```
   Question: Do any modules read `os.environ` directly? (Hint: no, only config.py)

**Check Your Understanding:**
- Why doesn't `tools.py` contain business logic? (Hint: separates validation from logic)
- Why can't `db.py` import `auth.py`? (Hint: would create circular dependency; DB should have no business rules)

---

### Exercise 2: Spot the Violation

**Goal:** Identify rule-breaking patterns.

**Scenario 1:**
```python
# In orders.py
from shopbot.main import click

def place_order(user_id, product_id, quantity):
    click.echo("Processing order...")  # IO in service layer
    # ... business logic ...
```

**Question:** Which rule is violated? (Hint: Rule 1)  
**Impact:** Can't use in Web API; service knows about CLI framework.

**Scenario 2:**
```python
# In db.py
from shopbot.auth import validate_password

def insert_order(...):
    if not validate_password(...):  # Business logic in DB layer
        raise ValueError("Invalid")
```

**Question:** Which rule is violated? (Hint: Rule 2)  
**Impact:** DB layer has business rules; can't reuse DB functions independently.

**Scenario 3:**
```python
# In orders.py (NOT in agent.py or tools.py)
from openai import OpenAI

def place_order(...):
    client = OpenAI(...)  # LLM coupling in service layer
```

**Question:** Which rule is violated? (Hint: Rule 4)  
**Impact:** Service can't run without LLM; makes testing harder.

---

### Exercise 3: Design a Violation-Free Feature

**Goal:** Add "product ratings" feature while respecting all 5 rules.

**Steps:**

1. **Identify each layer's responsibility:**
   - IO (main.py, api.py): Accept user input, display results
   - Service (new file: ratings.py): Validate rating, insert into DB, return success/error
   - Data (db.py): Raw SQL `INSERT INTO ratings`
   - Config (config.py): Any new constants
   - Tools (tools.py): Wrap service function, validate via Pydantic

2. **Sketch the function:**
   ```python
   # ratings.py (service layer - pure logic)
   def submit_rating(user_id: int, product_id: int, rating: int) -> dict:
       """Submit a rating (no IO, no LLM, no config reads)"""
       # Validate...
       insert_rating(user_id, product_id, rating)  # Call db layer
       return {"success": True, "rating_id": id}
   
   # tools.py (LLM boundary - validation only)
   def submit_rating(product_id: int, rating: int, user_id: int):
       try:
           input_data = RatingInput(product_id=product_id, rating=rating)
       except ValidationError as e:
           return {"success": False, "error": "validation_error"}
       return _submit_rating(user_id, input_data.product_id, input_data.rating)
   
   # main.py (CLI layer - IO only)
   result = submit_rating(product_id=7, rating=5, user_id=1)
   if result["success"]:
       click.echo(f"✓ Rated product {product_id} with {rating} stars")
   ```

3. **Check:** Does each layer follow its rule? (Hint: yes—no upward imports)

**Check Your Understanding:**
- Why doesn't ratings.py have an LLM call? (Hint: LLM logic goes in agent.py only)
- Why does tools.py validate input? (Hint: LLM output can be wrong; validate at boundary)

---

## Takeaways

**Remember:**
- Rule 1: Services never import IO (enable reuse across CLI/Web)
- Rule 2: DB layer never imports services (keep data layer pure)
- Rule 3: All config from config.py (single source of truth)
- Rule 4: Only agent.py uses LLM (isolate fragile code)
- Rule 5: tools.py validates + delegates (boundary pattern)

**Avoid:**
- Putting IO (prints, HTTP) in service layer
- Putting business logic in DB or IO layers
- Reading os.environ outside config.py
- Mixing LLM code with services
- Duplicating logic to work around layering

**Next:** Read [Lesson 1.3: Separation of Concerns](lesson_1_3.md) to understand the broader implications of these rules.

---

**Meta:** These rules aren't arbitrary. Each prevents a specific class of bugs. Breaking even one cascades through the architecture.
