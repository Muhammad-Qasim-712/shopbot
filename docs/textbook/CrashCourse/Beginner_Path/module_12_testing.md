# Module 12: Testing & Coverage (60 minutes)

**Module:** 12 — Testing  
**Duration:** 60 minutes (6 lessons)  
**Difficulty:** Intermediate  
**Prerequisites:** Modules 0-11 (all prior)  
**Learning Outcomes:**
- Can write unit tests with mocks
- Can write integration tests with real database
- Can write E2E tests with full stack
- Can measure code coverage
- Can identify critical paths

**Source Files:** `tests/conftest.py`, `tests/test_*.py`, CLAUDE.md (Section 4)

---

## Core Concepts

### Concept 1: Testing Pyramid - 60/30/10 Distribution

**What it is:** Different test types serve different purposes. Pyramid shape: many unit tests (fast, reliable), fewer integration tests (slower), few E2E tests (fragile).

**Visual:**

```
              E2E (10%)
           Full Stack
            Slow, Fragile
       ─────────────────
      Integration (30%)
       Service + Real DB
      Medium Speed, Medium Cost
   ─────────────────────────────
  Unit (60%)
  Single Function
  Fast, Reliable
```

**Why this ratio:**
- **Unit (60%):** Catch bugs early, run in 100ms, no setup
- **Integration (30%):** Verify layers work together, real database
- **E2E (10%):** Verify full flow, but slow and brittle

**Real Code:**

```python
# File: tests/test_auth.py (Unit test - fast)
def test_register_user_short_password():
    # No database setup needed
    result = register_user("alice", "short")  # <8 chars
    assert result["success"] is False
    assert "short" in result["error"]

# File: tests/test_orders.py (Integration - medium)
def test_concurrent_orders_prevent_oversell(in_memory_db):
    # Real database, real transactions
    in_memory_db.execute("INSERT INTO products VALUES (1, 'Widget', 2)")
    in_memory_db.commit()
    
    result1 = place_order(user_id=1, product_id=1, quantity=1)
    result2 = place_order(user_id=2, product_id=1, quantity=1)
    
    # Both succeed, stock is 0
    assert result1["success"] and result2["success"]
    stock = in_memory_db.execute(
        "SELECT stock_quantity FROM products WHERE id=1"
    ).fetchone()[0]
    assert stock == 0

# File: tests/test_e2e.py (E2E - slow)
def test_place_order_via_agent_e2e(in_memory_db):
    # Mock LLM, test full agent loop
    with patch("openai.OpenAI") as mock_openai:
        # ... setup mocks ...
        response = run_agent(token="...", user_input="I want 3 widgets")
        # Verify order in database
        orders = in_memory_db.execute("SELECT * FROM orders").fetchall()
        assert len(orders) == 1
```

**Key Points:**
- Unit tests: No database, mock dependencies, 1-2ms per test
- Integration: Real database (in-memory :memory:), full layers, 100ms per test
- E2E: Full stack including LLM, 2-5s per test

---

### Concept 2: Mocking Boundaries - Mock I/O, Test Logic

**What it is:** Mock at system boundaries (API, filesystem). Don't mock your own code—test it with real mocks at I/O.

**Wrong vs Right:**

```python
# WRONG - Mocking business logic (defeats the test)
def test_place_order():
    with patch("place_order_service") as mock_service:
        mock_service.return_value = {"success": True}
        result = place_order_wrapper()
        assert result["success"]  # ← Proves nothing, we mocked it!

# RIGHT - Mock external API, test real logic
def test_place_order():
    with patch("openai.OpenAI") as mock_openai:  # ← System boundary
        mock_openai.return_value.chat.completions.create.return_value = ...
        # Real place_order_wrapper() code runs
        # Real database used (or in-memory)
        result = place_order_wrapper()
        assert result["success"]  # ← Proves logic works
```

**Real Code - Mocking OpenRouter API:**

```python
# File: tests/test_agent.py (lines 1-50)
from unittest.mock import patch, MagicMock

def test_agent_handles_tool_call():
    """Test agentic loop without hitting OpenRouter API"""
    with patch("shopbot.agent.openai.OpenAI") as mock_openai:
        # Arrange: Mock LLM response
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(
                finish_reason="tool_calls",
                message=MagicMock(
                    tool_calls=[
                        MagicMock(
                            id="call_1",
                            function=MagicMock(
                                name="place_order",
                                arguments='{"product_id": 1, "quantity": 3}'
                            )
                        )
                    ]
                )
            )]
        )
        
        # Act: Run agent (real code)
        response = run_agent(token="valid_token", user_input="I want 3 widgets")
        
        # Assert: Tool was called
        assert mock_client.chat.completions.create.called
```

---

### Concept 3: Fixtures - Reusable Test Setup

**What it is:** pytest fixtures are functions that set up test data once, reused by many tests. No duplication.

**Real Code:**

```python
# File: tests/conftest.py (Shared fixtures)
import pytest
import sqlite3
from shopbot.db import init_schema

@pytest.fixture
def in_memory_db():
    """Fresh in-memory database for each test"""
    conn = sqlite3.connect(":memory:")
    init_schema(conn)  # Create tables
    yield conn  # ← Test runs here
    conn.close()  # Cleanup

@pytest.fixture
def sample_product(in_memory_db):
    """Pre-inserted product (depends on in_memory_db)"""
    in_memory_db.execute(
        "INSERT INTO products (id, name, stock_quantity, price) VALUES (?, ?, ?, ?)",
        (1, "Widget", 10, 29.99)
    )
    in_memory_db.commit()
    return {"id": 1, "name": "Widget", "stock": 10}

@pytest.fixture
def sample_user(in_memory_db):
    """Pre-registered user"""
    password_hash = bcrypt.hashpw(b"password123", bcrypt.gensalt(rounds=12))
    in_memory_db.execute(
        "INSERT INTO users (id, username, password_hash) VALUES (?, ?, ?)",
        (1, "alice", password_hash)
    )
    in_memory_db.commit()
    return {"id": 1, "username": "alice"}

# File: tests/test_orders.py (Using fixtures)
def test_place_order_success(in_memory_db, sample_product, sample_user):
    # Arrange: Fixtures automatically run
    # sample_product → Widget with 10 in stock
    # sample_user → alice registered
    
    # Act
    result = place_order(
        user_id=1, product_id=1, quantity=3,
        conn=in_memory_db
    )
    
    # Assert
    assert result["success"] is True
    stock = in_memory_db.execute(
        "SELECT stock_quantity FROM products WHERE id=1"
    ).fetchone()[0]
    assert stock == 7  # 10 - 3

def test_place_order_insufficient_stock(in_memory_db, sample_product):
    # Same fixtures, different assertion
    result = place_order(user_id=1, product_id=1, quantity=15)
    assert result["success"] is False
```

**Key Points:**
- `@pytest.fixture` marks reusable setup
- `yield` separates setup from cleanup
- Fixtures cascade (sample_product depends on in_memory_db)
- Tests receive fixtures as parameters (pytest auto-injects)

---

## How It Works

### Pattern: Testing a Critical Path

**Scenario:** Test order placement (critical—must test all cases)

```python
# File: tests/test_orders.py (60-70 lines)

class TestPlaceOrder:
    """Order placement testing (happy path + errors)"""
    
    def test_place_order_success(self, in_memory_db, sample_product, sample_user):
        # Happy path: Order succeeds
        result = place_order(user_id=1, product_id=1, quantity=3)
        assert result["success"] is True
        assert "order_id" in result
    
    def test_place_order_product_not_found(self, in_memory_db):
        # Error case: Product doesn't exist
        result = place_order(user_id=1, product_id=999, quantity=1)
        assert result["success"] is False
        assert "not found" in result["error"]
    
    def test_place_order_insufficient_stock(self, in_memory_db, sample_product):
        # Error case: Insufficient stock
        result = place_order(user_id=1, product_id=1, quantity=100)
        assert result["success"] is False
        assert "insufficient" in result["error"]
    
    def test_concurrent_orders_prevent_oversell(self, in_memory_db, sample_product):
        # Race condition test: Two orders simultaneously
        import threading
        results = []
        
        def order():
            result = place_order(user_id=1, product_id=1, quantity=7)
            results.append(result)
        
        # Two threads order 7 items each (total stock=10)
        t1 = threading.Thread(target=order)
        t2 = threading.Thread(target=order)
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        
        # Only one should succeed (BEGIN IMMEDIATE prevents race)
        successes = [r for r in results if r["success"]]
        assert len(successes) == 1
```

---

## Common Pitfalls

### ✗ Mistake 1: Testing Without Assertions

**Wrong:** Test runs but doesn't verify anything  
**Right:** Every test has `assert` that would fail if code breaks

### ✗ Mistake 2: Mocking the Code Under Test

**Wrong:** Mock `place_order_service()` inside test  
**Right:** Mock at boundaries only (OpenRouter API, filesystem)

### ✗ Mistake 3: No Critical Path Coverage

**Wrong:** 40% coverage everywhere  
**Right:** 100% on critical paths (auth, orders, race conditions)

---

## Exercises

### Exercise 1: Write a Unit Test (5 min)

Test: `register_user("alice", "pass")` with short password

```python
def test_register_user_short_password():
    result = register_user("alice", "pass")  # <8 chars
    assert result["success"] is False
    assert "short" in result["error"]
```

### Exercise 2: Write an Integration Test (5 min)

Test: Place order with real database, verify stock decreased

```python
def test_place_order_decreases_stock(in_memory_db, sample_product):
    place_order(user_id=1, product_id=1, quantity=3)
    stock = in_memory_db.execute(
        "SELECT stock_quantity FROM products WHERE id=1"
    ).fetchone()[0]
    assert stock == 7  # 10 - 3
```

---

## Success Criteria

- [ ] Write 3+ unit tests (mocked)
- [ ] Write 3+ integration tests (real DB)
- [ ] Write 1 E2E test
- [ ] Achieve 80%+ coverage
- [ ] 100% coverage on critical paths
- [ ] Run: `pytest --cov=shopbot --cov-report=term-missing`

**If checked → You can test like a pro**

---

## Takeaways

**3 things:**

1. **Testing Pyramid** → 60% unit, 30% integration, 10% E2E (fast tests first)
2. **Mock boundaries, not logic** → Mock OpenRouter API, test real code with real database
3. **Fixtures eliminate duplication** → Setup once in conftest.py, reuse across tests

**Next:** Module 13 (Debugging) teaches how to find bugs in tests

⏱️ **Time: 60 min**
