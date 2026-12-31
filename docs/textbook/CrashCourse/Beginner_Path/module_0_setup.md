# Module 0: Foundations & Setup (30 minutes)

**Module:** 0 — Setup & Foundations  
**Duration:** 30 minutes (single essential lesson)  
**Difficulty:** Intermediate  
**Prerequisites:** Python 3.12 installed, basic terminal knowledge  
**Learning Outcomes:**
- Can set up ShopBot development environment locally
- Can identify each core file and what layer it belongs to
- Can run tests to verify installation
- Can explain why project structure matters for testing

**Source Files:** `shopbot/` directory structure, `CLAUDE.md`

---

## Core Concepts

### Concept 1: Project Structure = Layered Architecture

**What it is:** ShopBot's files are organized into exactly 5 layers, each with specific responsibilities. No file imports "upward" to a higher layer.

**Why it matters:** This layering enables testing without mocks, prevents bugs, and makes code reusable. A file in one layer never needs to know about files in layers above it.

**Visual:**
```
┌─────────────────────────────────────────┐
│ Layer 5: IO (User Interaction)          │ main.py (CLI)
├─────────────────────────────────────────┤
│ Layer 4: Controller (Orchestration)     │ agent.py (agent loop)
├─────────────────────────────────────────┤
│ Layer 3: Service (Business Logic)       │ auth.py, tools.py, orders.py
├─────────────────────────────────────────┤
│ Layer 2: Data (Raw Database)            │ db.py (SQLite queries)
├─────────────────────────────────────────┤
│ Layer 1: Configuration                  │ config.py (constants, env vars)
└─────────────────────────────────────────┘
         ↓ Data flows only downward
```

**Key Points:**
- Layer 5 can call Layer 4, but Layer 4 NEVER imports Layer 5
- Services (Layer 3) never do I/O directly—db.py (Layer 2) handles that
- Config (Layer 1) is constants, no logic
- Testing Layer 3 requires no mocks (all I/O is in Layer 2, passed in)

---

### Concept 2: File Organization Reflects Responsibilities

**What it is:** Each file has one clear purpose. Files in the same layer have the same responsibility level.

**Why it matters:** Clear responsibilities = predictable code locations = faster debugging. You know where to look for order logic (Layer 3: tools.py, orders.py) vs. where to find SQL queries (Layer 2: db.py).

**File Map:**

| File | Layer | Responsibility | Key Point |
|------|-------|-----------------|-----------|
| `config.py` | 1 | Constants, env vars, secrets | Read once at startup |
| `db.py` | 2 | SQLite queries, schema init | Raw SQL, no logic |
| `auth.py` | 3 | Password hashing, sessions | Business rules (bcrypt cost, session age) |
| `tools.py` | 3 | Tool definitions, dispatch | JSON schema → Python → Service |
| `agent.py` | 4 | LLM loop, message history | Orchestrates Layers 2-3 |
| `main.py` | 5 | CLI (Click), REPL loop | User interaction only |

**Real File Paths:**
```
shopbot/
├── config.py              # Layer 1: Constants
├── db.py                  # Layer 2: Database (raw SQL)
├── auth.py                # Layer 3: Services (business logic)
├── tools.py               # Layer 3: Services (tool wrapper)
├── agent.py               # Layer 4: Controller (LLM orchestration)
├── main.py                # Layer 5: IO (CLI entry point)
└── models.py              # Layer 3: Pydantic validation models
tests/
├── conftest.py            # Shared test fixtures
├── test_auth.py           # Tests for Layer 3 (auth service)
├── test_db.py             # Tests for Layer 2 (database)
└── test_tools.py          # Tests for Layer 3 (tools)
```

**Key Points:**
- When you need to change password hashing → edit `auth.py` (Layer 3), not `db.py`
- When you need a new database table → edit `db.py` (Layer 2)
- When you need a new CLI command → edit `main.py` (Layer 5)
- Cross-layer dependencies are forbidden (e.g., db.py can NEVER import main.py)

---

### Concept 3: Development Workflow = Quality Assurance

**What it is:** ShopBot enforces code quality via 4 automated checks: tests, linting, type checking, formatting.

**Why it matters:** These catches bugs BEFORE they reach users. A single developer is less error-prone when the code itself enforces standards.

**The Workflow:**

```python
# File: shopbot/db.py (you just modified a function)

# Step 1: Run tests (does logic work?)
$ pytest tests/test_db.py
# Expected: PASSED

# Step 2: Format code (Black style)
$ black shopbot/db.py
# Expected: reformatted X lines

# Step 3: Lint (PEP 8 compliance)
$ flake8 shopbot/db.py
# Expected: no violations

# Step 4: Type check (mypy)
$ mypy shopbot/db.py
# Expected: Success: no issues found
```

**Real Example Catching Bugs:**

```python
# Your code:
def login_user(username, password):  # Whoops: missing type hints
    if not password:
        return None  # Whoops: should return dict for consistency
    # ...

# mypy catches this:
$ mypy shopbot/auth.py
# error: Function is missing a type hint for one or more arguments [arg-type]
# error: Incompatible return value type (got "None", expected "dict")

# You fix it:
def login_user(username: str, password: str) -> dict:
    if not password:
        return {"success": False, "error": "password required"}
    # ...

# Now mypy passes
```

**Key Points:**
- Tests verify behavior (did the code do what it should?)
- Type hints prevent whole categories of bugs (wrong argument types)
- Linting enforces style (consistent code)
- Formatting removes arguments (spaces, quotes)

---

## How It Works in ShopBot

### Pattern 1: Setup → Test → Verify

**Scenario:** New developer joins, needs to set up ShopBot locally

**Step-by-step:**
```
1. Clone repository
   └─ Get the full codebase
   
2. Create virtual environment (venv)
   └─ Isolate Python packages (don't affect system Python)
   
3. Install dependencies (pip install -e .)
   └─ Install shopbot in "editable" mode (changes visible immediately)
   
4. Run tests (pytest)
   └─ Verify installation worked
   └─ If tests pass: environment is correct
   
5. Run ShopBot (python shopbot/main.py)
   └─ Start CLI chat
```

**Real Setup Commands:**

```bash
# File: terminal

# 1. Navigate to repo
$ cd /c/projects/shopbot

# 2. Create isolated Python environment
$ python -m venv venv
# Creates: ./venv/ directory with isolated Python

# 3. Activate it
$ source venv/bin/activate  # On Windows: venv\Scripts\activate
# Now: your Python comes from ./venv, not system

# 4. Install ShopBot in editable mode
$ pip install -e .
# Installs shopbot package, any changes are immediately visible

# 5. Verify tests run
$ pytest
# Expected output:
# collected 23 items
# tests/test_auth.py ....... [30%]
# tests/test_db.py ........ [65%]
# tests/test_tools.py ...... [100%]
# ======================== 23 passed in 2.34s ========================

# 6. Run development tools
$ black shopbot/  # Format
$ flake8 shopbot/  # Lint
$ mypy shopbot/    # Type check
```

---

## Common Pitfalls to Avoid

### ✗ Mistake 1: Installing Packages Without Virtual Environment

**What happens:**
- When: You run `pip install bcrypt` without `venv` activated
- Result: Packages go into system Python. Later, system updates break your code.
- Why: System Python is shared; isolation prevents conflicts

**The wrong way:**
```bash
# WRONG - No venv activated
$ pip install bcrypt
# Packages go to: /usr/lib/python3.12/site-packages/
# Problem: System updates can break these packages
```

**The right way:**
```bash
# RIGHT - venv activated first
$ source venv/bin/activate
$ pip install bcrypt
# Packages go to: ./venv/lib/python3.12/site-packages/
# Isolated, safe, easy to delete/recreate
```

**Why it matters:** When you inevitably break your Python environment, a virtual environment lets you delete it and start fresh in 30 seconds. System Python breakage takes hours to debug.

---

### ✗ Mistake 2: Forgetting to Run Quality Checks Before Committing

**What happens:**
- When: You write code, test it locally, push to main
- Result: Type hints fail on CI, linting fails, tests fail
- Why: You ran tests but skipped mypy/flake8

**The wrong way:**
```bash
# WRONG - Only ran tests
$ pytest  # passes
$ git commit -m "feat: new feature"
$ git push

# On CI:
# ❌ mypy failed: incompatible return type
# ❌ flake8 failed: line too long
# PR blocked, developer frustrated
```

**The right way:**
```bash
# RIGHT - All 4 checks before commit
$ pytest        # tests pass
$ black shopbot/  # format code
$ flake8 shopbot/ # lint check
$ mypy shopbot/   # type check
$ git commit -m "feat: new feature"
$ git push

# On CI:
# ✅ All checks passed, PR approved
```

**Why it matters:** You catch problems locally (instant feedback) instead of on CI (blocking team). One minute of checks saves 10 minutes of back-and-forth.

---

### ✗ Mistake 3: Editing Code in Different Layers (Violating Architecture)

**What happens:**
- When: You put business logic in db.py or I/O in auth.py
- Result: Can't test service layer without mocking database
- Why: Layers separate concerns; crossing layers couples them

**The wrong way:**
```python
# WRONG - Business logic in db.py (Layer 2)
# File: shopbot/db.py
def place_order(user_id, product_id, quantity):
    conn = sqlite3.connect(DB_PATH)
    # This is fine so far...
    
    # But then you add business logic (Layer 3 responsibility):
    if quantity > 100:  # ← This is business logic
        quantity = 100  # ← Should be in Layer 3, not Layer 2
    # Problem: Can't test "max 100" without database
```

**The right way:**
```python
# RIGHT - Business logic in tools.py (Layer 3)
# File: shopbot/tools.py
def place_order_tool(user_id: int, product_id: int, quantity: int) -> dict:
    """Service function: validates and places order."""
    if quantity > 100:  # ← Business logic in Layer 3
        return {"success": False, "error": "max quantity is 100"}
    
    # Then call Layer 2:
    result = db.place_order(user_id, product_id, quantity)
    return result

# File: shopbot/db.py (Layer 2)
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Raw database operation: no validation."""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("BEGIN IMMEDIATE")
        # Just execute SQL, no logic
        conn.execute("INSERT INTO orders (...) VALUES (...)")
        conn.commit()
        return {"success": True}
    finally:
        conn.close()

# Benefit: Can test max quantity validation without database
```

**Why it matters:** Layering enables unit testing. If business logic is in db.py, you must mock the database to test it. If business logic is in tools.py, you test it directly.

---

## Hands-On Exercises

### Exercise 1: Set Up Your Environment (5 minutes)

**Goal:** Get ShopBot running locally and verify tests pass

**Setup:**
```bash
# Nothing needed, just a terminal
```

**Task:**
1. Open terminal in `/c/projects/shopbot`
2. Check if `venv/` exists: `ls venv/`
3. If not, create it: `python -m venv venv`
4. Activate: `source venv/bin/activate` (or `venv\Scripts\activate` on Windows)
5. Install: `pip install -e .`
6. Run tests: `pytest`
7. Expected output: All tests pass (23 passed in X.XXs)

**Expected output:**
```
======================== test session starts ========================
collected 23 items

tests/test_auth.py ....... [30%]
tests/test_db.py ........ [65%]
tests/test_tools.py ...... [100%]

======================== 23 passed in 2.34s ========================
```

**Verify your understanding:**
- [ ] Can you activate your venv without looking at instructions?
- [ ] Can you run pytest and see all tests pass?
- [ ] Can you explain what "editable mode" (`pip install -e .`) means?

---

### Exercise 2: Identify Files by Layer (5 minutes)

**Goal:** Learn which file belongs to which layer

**Task:**
1. Open `shopbot/main.py` - Which layer? (Look for: user prompts, Click decorators)
2. Open `shopbot/agent.py` - Which layer? (Look for: LLM calls, message history)
3. Open `shopbot/auth.py` - Which layer? (Look for: business logic, bcrypt)
4. Open `shopbot/db.py` - Which layer? (Look for: raw SQL, no validation)
5. Open `shopbot/config.py` - Which layer? (Look for: constants, os.environ)

**Expected answers:**
- main.py → Layer 5 (IO)
- agent.py → Layer 4 (Controller)
- auth.py → Layer 3 (Service)
- db.py → Layer 2 (Data)
- config.py → Layer 1 (Config)

**Verify your understanding:**
- [ ] Can you name what layer each file is in?
- [ ] Can you explain what responsibility each layer has?
- [ ] Can you say which file you'd edit to add a new CLI command?

---

## Success Criteria

After this module, you should be able to:

- [ ] Set up ShopBot development environment (venv, pip install)
- [ ] Run tests and verify they pass
- [ ] Identify which layer each file belongs to
- [ ] Explain why downward-only data flow matters
- [ ] Run all 4 quality checks (pytest, black, flake8, mypy)

**If you can check all boxes → You're ready for Module 1.**

---

## Takeaways

**Remember these 3 things:**

1. **Layers enable testing** → Services never do I/O directly, so you can test them without database mocks

2. **Downward-only flow prevents bugs** → main.py never imports db.py; changes to db.py don't break main.py

3. **Quality checks catch problems early** → mypy catches type errors, flake8 catches style issues, tests verify logic. Run them before every commit.

**Next module builds on:** You now know where files are. Module 1 teaches WHY they're organized this way (the 5-layer architecture in detail).

⏱️ **Time: 30 min**
