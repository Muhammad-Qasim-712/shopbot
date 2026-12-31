# Lesson 12.5: Test Organization & Best Practices

**Module:** 12 — Testing Strategies  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lessons 12.1-12.4 (All Testing Strategies lessons)  
**Learning Outcomes:**
- Organize test suite for maintainability
- Use conftest.py fixtures effectively
- Measure and improve coverage
- Know testing anti-patterns to avoid

**Source Files:** `tests/conftest.py`, `pytest.ini`, `CLAUDE.md` (Section 4)

---

## Context & Prerequisites

### Why This Matters

Poorly organized tests are hard to maintain, duplicate setup code, and break each other. Good test organization prevents these problems and makes the suite trustworthy.

### What You Should Know First

- Lessons 12.1-12.4: Unit, integration, E2E testing patterns

### Where This Fits in ShopBot

ShopBot's test suite uses conftest.py for shared fixtures, clear naming conventions, and separate test files per module.

---

## Key Concepts

### Concept 1: Test File Organization

**File:** `CLAUDE.md` (Section 4.2 — Test Structure)

```
tests/
├── conftest.py           # Shared fixtures
├── test_auth.py          # Auth functions (register, login, validate)
├── test_db.py            # Database layer (queries, schema)
├── test_tools.py         # Tool definitions (place_order, etc.)
├── test_agent.py         # Agentic loop (dispatch, message history)
└── test_e2e.py           # End-to-end (CLI, API, full workflows)
```

**Rule:** One test file per module, named `test_<module>.py`

**Benefits:**
- Tests colocate with logic
- Easy to find tests for a function
- Can run tests for one module: `pytest tests/test_auth.py`

---

### Concept 2: conftest.py Fixtures

**File:** `tests/conftest.py`

```python
import pytest
import sqlite3
from shopbot.db import init_schema
from shopbot.auth import register_user

@pytest.fixture
def in_memory_db():
    """In-memory SQLite for test isolation."""
    conn = sqlite3.connect(":memory:")
    init_schema(conn)
    yield conn
    conn.close()

@pytest.fixture
def sample_user(in_memory_db):
    """Pre-registered user for tests."""
    result = register_user("alice", "ValidPass123!")
    return {"user_id": result["user_id"], "username": "alice"}

@pytest.fixture
def sample_product(in_memory_db):
    """Pre-inserted product for tests."""
    in_memory_db.execute(
        "INSERT INTO products (id, name, stock_quantity) VALUES (1, 'Widget', 10)"
    )
    in_memory_db.commit()
    return {"id": 1, "name": "Widget", "stock": 10}
```

**Usage:**
```python
def test_place_order(sample_user, sample_product):
    # Both fixtures available, no duplication
    result = place_order(sample_user["user_id"], sample_product["id"], 3)
    assert result["success"] is True
```

---

### Concept 3: Test Naming Conventions

**File:** `CLAUDE.md` (Section 4.4 — Test Naming)

**Pattern:** `test_<function>_<scenario>`

```python
# ✓ GOOD: Clear what's being tested
def test_register_user_success():
def test_register_duplicate_username_raises():
def test_place_order_insufficient_stock():
def test_cancel_order_already_cancelled_is_idempotent():
def test_modify_order_after_fulfillment_rejected():
def test_concurrent_stock_depletion_prevents_oversell():

# ✗ BAD: Unclear
def test_auth():
def test_order():
def test_edge_case():
```

**Benefits:**
- Clear what each test verifies
- Easy to find test for specific scenario
- Test report is self-documenting

---

### Concept 4: Coverage Measurement

**Run coverage report:**

```bash
# Full coverage with missing lines
pytest --cov=shopbot --cov-report=term-missing tests/

# Output:
# Name                 Stmts   Miss  Cover   Missing
# shopbot/auth.py         95      5    95%    45-47, 120-125
# shopbot/db.py          120     15    87%    63-70, 92-110
# shopbot/orders.py       60      2    96%    45, 89
# TOTAL                  500     30    94%

# Branch coverage (stricter)
pytest --cov=shopbot --cov-branch tests/
```

**Interpreting:**
- 94% > 80% target ✓ (exceeds minimum)
- 95% > 80% in auth.py ✓
- 87% < 90% in db.py ✗ (error handling untested)

**Find untested paths:**
- Look at "Missing" column
- Write tests for those line numbers
- Re-run to verify coverage increased

---

### Concept 5: Anti-Patterns to Avoid

**Anti-Pattern 1: Tests that depend on each other**

```python
# ✗ WRONG: Test 2 depends on Test 1 running first
def test_1_register_user():
    register_user("alice", "pass123")

def test_2_login_alice():
    # Assumes alice was registered by test_1
    login("alice", "pass123")
```

**Fix:** Each test should be independent
```python
# ✓ RIGHT: Both use fixtures, no dependencies
def test_register_user(in_memory_db):
    result = register_user("alice", "pass123")
    assert result["success"] is True

def test_login_alice(in_memory_db):
    register_user("alice", "pass123")  # Setup within test
    result = login("alice", "pass123")
    assert result["success"] is True
```

---

**Anti-Pattern 2: Mocking business logic**

```python
# ✗ WRONG: Mocking the function you're testing
@patch("shopbot.orders.place_order")
def test_place_order(mock_place_order):
    mock_place_order.return_value = {"success": True}
    result = place_order(...)
    assert result["success"]  # Duh, you mocked it to return this
```

**Fix:** Mock only external boundaries
```python
# ✓ RIGHT: Mock API, test real logic
@patch("shopbot.agent.openai.OpenAI")
def test_place_order(mock_openai, in_memory_db):
    # Real database, real business logic
    result = place_order(1, 1, 3)  # Real code
    assert result["success"] is True
```

---

**Anti-Pattern 3: Overly complex test setup**

```python
# ✗ WRONG: 20 lines of setup for 1 line of test
def test_order():
    conn = sqlite3.connect(":memory:")
    init_schema(conn)
    conn.execute("INSERT INTO users VALUES (...)")
    conn.execute("INSERT INTO products VALUES (...)")
    conn.execute("INSERT INTO sessions VALUES (...)")
    # ... 15 more lines ...
    result = place_order(...)
    assert result
```

**Fix:** Use fixtures
```python
# ✓ RIGHT: Setup in fixture, test is clear
def test_order(sample_user, sample_product):
    result = place_order(sample_user["id"], sample_product["id"], 3)
    assert result["success"] is True
```

---

## Hands-On: What To Do

### Exercise 1: Create conftest.py with Reusable Fixtures

**Goal:** Build fixture library to eliminate duplication.

**Steps:**

```python
# tests/conftest.py
import pytest
from shopbot.db import get_connection, init_schema
from shopbot.auth import register_user

@pytest.fixture
def in_memory_db():
    """Each test gets fresh database."""
    conn = get_connection(":memory:")
    init_schema(conn)
    yield conn
    conn.close()

@pytest.fixture
def sample_user(in_memory_db):
    """Default test user."""
    result = register_user("testuser", "TestPass123!")
    return result["user_id"]

@pytest.fixture
def sample_order(sample_user, in_memory_db):
    """Pre-created order for tests."""
    order_result = place_order(sample_user, product_id=1, quantity=3)
    return order_result["order_id"]

# Use in test:
def test_get_order(sample_order):
    order = get_order(sample_order)
    assert order is not None
```

**Check Your Understanding:**
- How many databases created for 100 tests? (Hint: 100, one per test via fixture)
- Why separate fixture? (Hint: reusability, no duplication)

---

### Exercise 2: Measure and Improve Coverage

**Goal:** Find untested code, write tests.

**Steps:**

```bash
# 1. Run coverage
pytest --cov=shopbot --cov-report=term-missing tests/

# Output shows:
# shopbot/db.py 120 15 87% 63-70, 92-110

# 2. Look at lines 63-70 in db.py
# (These are error paths not covered)

# 3. Write test for error path
def test_insert_order_invalid_product():
    """Foreign key constraint should fail."""
    result = place_order(user_id=1, product_id=999, quantity=1)
    assert result["success"] is False

# 4. Re-run coverage
pytest --cov=shopbot --cov-report=term-missing tests/
# db.py coverage should increase to 90%+
```

**Check Your Understanding:**
- Is 87% good? (Hint: below 80% target for critical paths)
- What lines are untested? (Hint: error handling)

---

### Exercise 3: Rename Tests to Follow Convention

**Goal:** Verify tests are self-documenting.

**Before:**
```python
def test_auth():
def test_order_workflow():
def test_edge_case():
```

**After:**
```python
def test_register_user_success():
def test_register_user_duplicate_username_rejected():
def test_place_order_insufficient_stock_rejected():
def test_place_order_concurrent_orders_prevent_oversell():
def test_cancel_fulfilled_order_rejected():
```

**Run tests:**
```bash
pytest tests/ -v
# Output now clearly shows what each test does
# test_register_user_success PASSED
# test_register_user_duplicate_username_rejected PASSED
```

**Check Your Understanding:**
- Can you understand what each test does from name alone? (Hint: yes)
- Is test report self-documenting? (Hint: yes)

---

## Takeaways

**Remember:**
- One test file per module (test_auth.py, test_orders.py)
- conftest.py: Shared fixtures, no duplication
- Naming: `test_<function>_<scenario>` is clear
- Coverage: Measure with pytest --cov, target 80%+
- Independent tests: Each uses fixtures, no dependencies

**Avoid:**
- Tests depending on each other (causes cascading failures)
- Mocking business logic (defeats purpose)
- Complex setup in test functions (move to fixtures)
- Ignoring coverage reports (they show gaps)
- Unclear test names (make them self-documenting)

**Next:** [Lesson 13.1: Debugging Tools & Techniques](../module_13/lesson_13_1.md) (Module 13)

---

**Meta:** Good test organization is boring until the day you need to debug a failing test. Then it's the difference between 5 minutes and 5 hours.

---

## Module 12 Complete ✅

You now understand:
- ✓ Test coverage targets and strategies
- ✓ Unit testing with mocks and isolation
- ✓ Integration testing with real databases
- ✓ End-to-end testing with agent loops
- ✓ Test organization and best practices

**Ready for:** Module 13 (Debugging & Common Mistakes)
