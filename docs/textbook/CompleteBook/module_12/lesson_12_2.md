# Lesson 12.2: Unit Testing Patterns

**Module:** 12 — Testing Strategies  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 12.1 (Test Coverage & Strategies), Lesson 6.5 (Error Handling)  
**Learning Outcomes:**
- Write unit tests using Arrange-Act-Assert pattern
- Mock external dependencies (API, filesystem)
- Use pytest fixtures for reusable test data
- Understand in-memory SQLite for isolation

**Source Files:** `tests/conftest.py`, `tests/test_auth.py`, `tests/test_db.py`, `CLAUDE.md` (Section 4.3-4.5)

---

## Context & Prerequisites

### Why This Matters

Unit tests are the foundation of the testing pyramid. Fast, focused unit tests catch bugs early and run on every commit. Knowing how to isolate units (mock dependencies) makes them reliable and maintainable.

### What You Should Know First

- Lesson 12.1: Coverage targets and testing pyramid
- Lesson 6.5: Error handling in services

### Where This Fits in ShopBot

ShopBot uses pytest with fixtures for in-memory testing. Understanding this pattern prevents slow, brittle tests.

---

## Key Concepts

### Concept 1: Arrange-Act-Assert (AAA) Pattern

**Every unit test follows this structure:**

```python
def test_register_user_success():
    # ARRANGE: Set up test data and mocks
    username = "alice"
    password = "ValidPass123!"
    
    # ACT: Call the function under test
    result = register_user(username, password)
    
    # ASSERT: Verify the result
    assert result["success"] is True
    assert result["user_id"] is not None
```

**Benefits:**
- Clear what's being tested (Act line is obvious)
- Easy to add edge cases (vary Arrange step)
- Readable for someone unfamiliar with code

---

### Concept 2: Mocking External Dependencies

**Unit tests should NOT:**
- Call real OpenRouter API (slow, flaky, costs money)
- Write real files (pollutes filesystem, hard to clean up)
- Use real database (breaks isolation between tests)

**Solution: Mock at I/O boundaries**

```python
from unittest.mock import patch, MagicMock

@patch("shopbot.agent.openai.OpenAI")  # Mock at import location
def test_agent_calls_api(mock_openai):
    # ARRANGE
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    mock_client.chat.completions.create.return_value = MagicMock(
        choices=[MagicMock(finish_reason="end_turn", message=MagicMock(content="Hello"))]
    )
    
    # ACT
    response = call_agent("test input")
    
    # ASSERT
    assert response == "Hello"
    mock_client.chat.completions.create.assert_called_once()
```

**When to mock:**
- External APIs (OpenRouter, database, filesystem)
- Expensive operations (crypto, LLM calls)

**When NOT to mock:**
- Business logic (test real code, not stubbed behavior)
- Data layer (use real in-memory SQLite, not mocked DB)

---

### Concept 3: Fixtures (Reusable Test Setup)

**File:** `tests/conftest.py`

```python
import pytest
import sqlite3
from shopbot.db import init_schema

@pytest.fixture
def in_memory_db():
    """In-memory SQLite database for tests."""
    conn = sqlite3.connect(":memory:")
    init_schema(conn)
    yield conn
    conn.close()

@pytest.fixture
def sample_product(in_memory_db):
    """Insert a sample product."""
    conn = in_memory_db
    conn.execute(
        "INSERT INTO products (name, stock_quantity) VALUES (?, ?)",
        ("Widget", 10)
    )
    conn.commit()
    return {"id": 1, "name": "Widget", "stock": 10}

# Use in tests:
def test_product_exists(sample_product):
    assert sample_product["name"] == "Widget"
```

**Benefits:**
- No duplication (fixtures reused across tests)
- Setup/teardown automatic (yield pattern)
- Readable test names (pass fixture as parameter)

---

### Concept 4: Testing Error Cases

**Critical:** Every error path needs a test.

```python
def test_register_user_duplicate_username(in_memory_db):
    """Test that duplicate username is rejected."""
    # ARRANGE
    register_user("alice", "ValidPass123!")
    
    # ACT: Try to register same username again
    result = register_user("alice", "DifferentPass456!")
    
    # ASSERT: Should fail
    assert result["success"] is False
    assert "duplicate" in result["error"].lower()

def test_place_order_insufficient_stock(in_memory_db, sample_product):
    """Test that insufficient stock is rejected."""
    # ARRANGE
    # sample_product has stock=10
    
    # ACT: Try to order more than available
    result = place_order(user_id=1, product_id=1, quantity=20)
    
    # ASSERT: Should fail
    assert result["success"] is False
    assert "stock" in result["error"].lower()
```

---

## Hands-On: What To Do

### Exercise 1: Write Your First Unit Test

**Goal:** Create a simple test following AAA.

**Steps:**

```python
# tests/test_auth.py
def test_register_user_success(in_memory_db):
    # ARRANGE
    username = "bob"
    password = "SecurePass789!"
    
    # ACT
    result = register_user(username, password)
    
    # ASSERT
    assert result["success"] is True
    assert result["user_id"] == 1  # First user gets ID 1
    
    # Verify it was stored
    user = fetch_user_by_username(username)
    assert user is not None
```

**Run it:**
```bash
pytest tests/test_auth.py::test_register_user_success -v
```

**Check Your Understanding:**
- What does ARRANGE do? (Sets up test data)
- Why use in_memory_db fixture? (Isolation, speed)

---

### Exercise 2: Mock External API

**Goal:** Test agent without calling OpenRouter.

**Steps:**

```python
# tests/test_agent.py
from unittest.mock import patch, MagicMock

@patch("shopbot.agent.openai.OpenAI")
def test_agent_handles_api_error(mock_openai):
    # ARRANGE
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    mock_client.chat.completions.create.side_effect = Exception("API timeout")
    
    # ACT
    result = run_agent_loop("test input", max_retries=1)
    
    # ASSERT
    assert result["error"] is not None
    assert "API timeout" in result["error"]
```

**Check Your Understanding:**
- Why mock the API? (Fast, no cost, reliable)
- What's side_effect? (Simulate error condition)

---

### Exercise 3: Test Error Handling Path

**Goal:** Verify error handling code runs.

**Steps:**

```python
# tests/test_tools.py
def test_place_order_negative_quantity():
    """Negative quantity should be rejected."""
    # ARRANGE
    qty = -5
    
    # ACT
    result = place_order(user_id=1, product_id=1, quantity=qty)
    
    # ASSERT (error handling)
    assert result["success"] is False
    assert "quantity" in result["error"].lower()
    
    # Verify order wasn't created
    orders = fetch_orders_for_user(1)
    assert len(orders) == 0
```

**Check Your Understanding:**
- Why test error cases? (That's where bugs hide)
- Does the order get created on error? (Hint: no, tested above)

---

## Takeaways

**Remember:**
- Arrange-Act-Assert: Clear structure for every test
- Mock external boundaries: API, filesystem, expensive ops
- Don't mock business logic: Test real code
- Fixtures: Reusable setup, no duplication
- Error cases: As important as happy path

**Avoid:**
- Mocking the function you're testing (defeats purpose)
- Tests that depend on each other (each should be independent)
- Complex Arrange steps (use fixtures instead)
- Ignoring error cases (they're bugs too)

**Next:** [Lesson 12.3: Integration Testing](lesson_12_3.md)

---

**Meta:** Good unit tests are fast (run in ms), isolated (no side effects), and clear (AAA pattern). If they're slow or coupled, they're not unit tests anymore.
