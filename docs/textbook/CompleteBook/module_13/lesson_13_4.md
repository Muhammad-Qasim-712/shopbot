# Lesson 13.4: Prevention Patterns

**Module:** 13 — Debugging & Common Mistakes  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lessons 13.1-13.3 (Debugging & Common Mistakes)  
**Learning Outcomes:**
- Use type hints to catch errors at import time
- Write code that prevents common mistakes
- Use static analysis tools (mypy, flake8)
- Create code review checklists

**Source Files:** `shopbot/`, type hints, CI/CD tools

---

## Context & Prerequisites

### Why This Matters

Prevention is better than debugging. Catching bugs before runtime prevents them from reaching production. Type hints, linting, and tests are your safety net.

### What You Should Know First

- Lessons 13.1-13.3: Debugging and common mistakes

### Where This Fits in ShopBot

ShopBot uses type hints, mypy, and tests to prevent bugs proactively.

---

## Key Concepts

### Concept 1: Type Hints Catch Errors Early

**Without type hints (error at runtime):**
```python
# shopbot/orders.py (no hints)
def place_order(user_id, product_id, quantity):
    # What types are these? Unknown until runtime
    # If caller passes string for quantity:
    # place_order("1", "2", "abc")  ← Only fails when used

conn.execute(
    "UPDATE products SET stock_quantity = stock_quantity - ?",
    (quantity,)  # ← If quantity is "abc", SQL fails
)
# ERROR: TypeError: unsupported operand type(s) for -: 'int' and 'str'
```

**With type hints (error at import time):**
```python
# shopbot/orders.py (with hints)
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    # Types are explicit
    conn.execute(
        "UPDATE products SET stock_quantity = stock_quantity - ?",
        (quantity,)  # ← mypy checks this is int
    )

# Type checker catches this at import time:
mypy shopbot/
# ERROR: Argument 3 to "place_order" has incompatible type "str"; expected "int"
```

**Benefits:**
- Errors caught before running code
- IDE autocomplete works better
- Documentation is built-in

---

### Concept 2: Static Analysis Tools

**File:** `CLAUDE.md` (Section 1 — Build & Test Commands)

**Type checking:**
```bash
# Check all type hints
mypy shopbot/

# Output:
# shopbot/orders.py:95: error: Argument 3 to "place_order" has incompatible type "str"; expected "int"
# shopbot/auth.py:50: error: Incompatible return value type (got "None", expected "dict")
```

**Linting (code quality):**
```bash
# Check for common mistakes
flake8 shopbot/ tests/

# Output:
# shopbot/orders.py:105: E501 line too long (95 > 88 characters)
# shopbot/auth.py:50: F841 local variable 'x' is assigned to but never used
```

**Formatting:**
```bash
# Enforce consistent style
black shopbot/ tests/

# Reformats code to standard
```

---

### Concept 3: Transaction Patterns

**Pattern for preventing race conditions:**

```python
def safe_transaction(operation):
    """Template for safe database transactions."""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")  # ← Lock first
        result = operation(conn)
        conn.commit()
        return {"success": True, "result": result}
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return {"success": False, "error": f"constraint: {e}"}
    except sqlite3.OperationalError as e:
        conn.rollback()
        return {"success": False, "error": f"database: {e}"}
    finally:
        conn.close()  # ← Always cleanup

# Usage
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    def operation(conn):
        # Check stock
        cursor = conn.execute(
            "SELECT stock_quantity FROM products WHERE id = ?",
            (product_id,)
        )
        stock = cursor.fetchone()[0]
        if stock < quantity:
            raise ValueError("insufficient stock")
        
        # Place order
        cursor = conn.execute(
            "INSERT INTO orders (user_id, product_id, quantity) VALUES (?, ?, ?)",
            (user_id, product_id, quantity)
        )
        return cursor.lastrowid
    
    return safe_transaction(operation)
```

---

### Concept 4: Session Validation Pattern

**Pattern to prevent authorization bugs:**

```python
# Before every operation: validate session
def require_session(func):
    """Decorator: validate session before operation."""
    def wrapper(token: str, *args, **kwargs):
        result = validate_session(token)
        if not result["valid"]:
            return {"success": False, "error": "invalid session"}
        return func(result["user_id"], *args, **kwargs)
    return wrapper

# Usage
@require_session
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    # user_id is guaranteed valid (from session)
    # No need to validate token
    return orders.place_order(user_id, product_id, quantity)

# Call: place_order(token="...", product_id=1, quantity=3)
# If token invalid, function never runs
```

---

### Concept 5: Testing as Prevention

**Every common mistake has a test:**

```python
class TestOrderSafety:
    """Tests that prevent common mistakes."""
    
    def test_requires_session(self):
        """Mistake 1: No session validation."""
        result = place_order(user_id=1, product_id=1, quantity=3)  # No token
        assert result["success"] is False
    
    def test_prevents_race_condition(self):
        """Mistake 2: Race condition on stock check."""
        # This test would fail without BEGIN IMMEDIATE
        pass  # (Lesson 12.3)
    
    def test_rolls_back_on_error(self):
        """Mistake 3: No rollback."""
        # Verify partial transaction doesn't happen
        pass  # (Lesson 12.3)
    
    def test_closes_connection(self):
        """Mistake 4: Connection leak."""
        # Verify connection pool not exhausted
        pass  # Not yet implemented
```

---

## Hands-On: What To Do

### Exercise 1: Add Type Hints

**Goal:** Make types explicit, catch errors early.

**Steps:**

**Before:**
```python
def fetch_user_by_id(id):
    return db.query("SELECT * FROM users WHERE id = ?", (id,))
```

**After:**
```python
from typing import Optional, Dict, Any

def fetch_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """Fetch user by ID, return None if not found."""
    cursor = db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    if row:
        return {"id": row[0], "username": row[1], "password_hash": row[2]}
    return None
```

**Run type checker:**
```bash
mypy shopbot/db.py
# No errors!
```

**Check Your Understanding:**
- What does Optional[Dict] mean? (Hint: dict or None)
- How does mypy catch errors? (Hint: checks types without running)

---

### Exercise 2: Fix Code Review Issues

**Goal:** Use static analysis to find and fix bugs.

**Steps:**

```bash
# 1. Run linter
flake8 shopbot/ tests/

# Output:
# shopbot/orders.py:95: F841 local variable 'status' is assigned to but never used
# shopbot/auth.py:50: E501 line too long (100 > 88 characters)
# shopbot/db.py:30: W293 blank line contains whitespace

# 2. Fix each issue
# F841: Remove unused variable 'status'
# E501: Split long line
# W293: Remove trailing whitespace

# 3. Re-run to verify
flake8 shopbot/ tests/
# No output = no issues
```

**Check Your Understanding:**
- What's flake8? (Hint: style/quality checker)
- Can it find logic bugs? (Hint: no, only style/obvious mistakes)

---

### Exercise 3: Create Code Review Checklist

**Goal:** Formalize prevention patterns.

**Template:**

```markdown
# Code Review Checklist

## Security & Authorization
- [ ] Every operation validates session token
- [ ] User ID checked to match token (no privilege escalation)
- [ ] Secrets not logged or echoed

## Database & Concurrency
- [ ] Transactions use BEGIN IMMEDIATE
- [ ] Errors have rollback in except block
- [ ] Connections closed in finally block
- [ ] Foreign key constraints checked

## Type Safety
- [ ] All functions have type hints
- [ ] mypy passes with no errors
- [ ] Input validated with Pydantic

## Testing
- [ ] Critical paths have 100% coverage
- [ ] Error cases tested
- [ ] Concurrent access tested (if relevant)

## Code Quality
- [ ] flake8 passes
- [ ] black formatting applied
- [ ] No unused variables
- [ ] No hardcoded secrets
```

---

## Takeaways

**Remember:**
- Type hints catch errors at import time, not runtime
- mypy: Static type checking (Python 3.5+)
- flake8: Style and quality checks
- black: Consistent formatting
- Tests: Safety net for logic errors
- Patterns: Repeat safe patterns, avoid repeating mistakes

**Avoid:**
- Skipping type hints (makes refactoring fragile)
- Ignoring linter warnings (they're clues)
- Not running mypy/flake8 in CI (bugs ship)
- Handwaving "it works" without tests

**Next:** [Lesson 14.1: Moving from Dev to Production](../module_14/lesson_14_1.md) (Module 14)

---

**Meta:** The best bugs are the ones that never happen. Prevention beats debugging.

---

## Module 13 Complete ✅

You now understand:
- ✓ Debugging tools (pdb, pytest, sqlite3)
- ✓ Common ShopBot mistakes (session, race conditions, rollback)
- ✓ How to read error messages
- ✓ Prevention patterns (types, linting, testing)

**Ready for:** Module 14 (Production & Scaling) or review earlier modules
