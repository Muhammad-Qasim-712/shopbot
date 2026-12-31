# Lesson 9.4: Interface Testing Patterns

**Module:** 9 — User Interfaces  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 9.1-9.3 (All prior UI lessons), Lesson 4.7 (Error Handling)  
**Learning Outcomes:**
- Understand how to test CLI and Web interfaces
- Know where to test (interfaces vs. services)
- Recognize testing patterns for thin I/O layers

**Source Files:** `tests/test_cli.py`, `tests/test_api.py`, `tests/test_orders.py`

---

## Context & Prerequisites

### Why This Matters

Testing interfaces is different from testing services. CLI and Web are I/O wrappers, so you test that they correctly delegate to services (which are already tested separately). Understanding this prevents redundant tests.

### What You Should Know First

- Lessons 9.1-9.3: CLI, Web, shared logic
- Lesson 4.7: Error handling patterns

### Where This Fits in ShopBot

Tests live in tests/ directory. Organized by layer: test_orders.py (services), test_cli.py (CLI), test_api.py (Web).

---

## Key Concepts

### Concept 1: Test Organization by Layer

**Service tests (test_orders.py):**
```python
def test_place_order_success(in_memory_db):
    """Test business logic."""
    result = place_order(user_id=1, product_id=7, quantity=2)
    assert result["success"] is True
    assert result["order_id"] > 0
```

**CLI tests (test_cli.py):**
```python
def test_cli_place_order(cli_runner, in_memory_db):
    """Test CLI delegates to service."""
    result = cli_runner.invoke(cli, ["order", "--product", "7", "--quantity", "2"])
    assert result.exit_code == 0  # Command succeeded
    assert "Order placed" in result.output  # Output contains expected text
```

**Web tests (test_api.py):**
```python
def test_api_place_order(client, in_memory_db):
    """Test API delegates to service."""
    response = client.post("/orders", json={"product_id": 7, "quantity": 2})
    assert response.status_code == 201  # Created
    assert response.json()["success"] is True
```

**Key:** Each layer tests its own responsibility (delegation, I/O formatting).

---

### Concept 2: What NOT to Test in Interfaces

**Bad (redundant with service tests):**
```python
# DON'T: Test business logic in CLI test
def test_cli_insufficient_stock():
    result = cli_runner.invoke(cli, ["order", "--product", "7", "--quantity", "1000"])
    # This tests place_order() which is already tested in test_orders.py
```

**Good (test I/O only):**
```python
# DO: Test CLI correctly displays service errors
def test_cli_order_error_display(cli_runner, in_memory_db):
    result = cli_runner.invoke(cli, ["order", "--product", "7", "--quantity", "1000"])
    assert result.exit_code != 0  # Command failed
    assert "insufficient" in result.output  # Error message shown
```

**Key:** Test that CLI displays errors, not that errors exist (service tests that).

---

### Concept 3: Mocking Services vs. Real Services

**Approach 1: Mock services (fast, but wrong):**
```python
# DON'T mock when testing CLI
@patch('shopbot.orders.place_order')
def test_cli_order(mock_place_order):
    mock_place_order.return_value = {"success": True, "order_id": 42}
    result = cli_runner.invoke(cli, ["order"])
    # This only tests CLI calls the mock, not the real service!
```

**Approach 2: Real services with test DB (correct):**
```python
# DO use real service with in-memory DB
def test_cli_order(cli_runner, in_memory_db):
    result = cli_runner.invoke(cli, ["order", "--product", "7", "--quantity", "2"])
    # This tests: CLI → Service → DB (full integration)
```

**Key:** Mock at I/O boundary (HTTP, filesystem), not service boundary.

---

### Concept 4: Happy Path vs. Error Paths

**Test happy path (happy path is mostly the same across interfaces):**
```python
def test_cli_login_success(cli_runner):
    result = cli_runner.invoke(cli, ["login"], input="alice\nSecurePass123!\n")
    assert result.exit_code == 0
    assert "Logged in" in result.output

def test_api_login_success(client):
    response = client.post("/auth/login", json={"username": "alice", "password": "SecurePass123!"})
    assert response.status_code == 200
    assert response.json()["success"] is True
```

**Test error paths (these are layer-specific):**
```python
def test_cli_login_invalid_password(cli_runner):
    result = cli_runner.invoke(cli, ["login"], input="alice\nWrongPassword\n")
    assert result.exit_code != 0  # CLI shows error
    assert "Login failed" in result.output  # Correct message

def test_api_login_invalid_password(client):
    response = client.post("/auth/login", json={"username": "alice", "password": "WrongPassword"})
    assert response.status_code == 401  # Correct HTTP status
    assert response.json()["success"] is False
```

**Key:** Error behavior might differ per interface (HTTP status vs. exit code), so test both.

---

## Hands-On: What To Do

### Exercise 1: Test Service vs. CLI vs. Web

**Goal:** Understand which layer tests what.

**Scenario: Place order with insufficient stock**

**Service test (test_orders.py):**
```python
def test_place_order_insufficient_stock(in_memory_db):
    # Reduce stock to 1
    conn = in_memory_db
    conn.execute("UPDATE products SET stock_quantity = 1 WHERE id = 7")
    
    # Try to buy 2
    result = place_order(user_id=1, product_id=7, quantity=2)
    
    assert result["success"] is False
    assert result["error"] == "insufficient_stock"
```

**CLI test (test_cli.py):**
```python
def test_cli_order_insufficient_stock(cli_runner, in_memory_db):
    # Reduce stock
    conn = in_memory_db
    conn.execute("UPDATE products SET stock_quantity = 1 WHERE id = 7")
    
    # Try via CLI
    result = cli_runner.invoke(cli, ["order", "--product", "7", "--quantity", "2"])
    
    assert result.exit_code != 0  # Failed
    assert "insufficient" in result.output  # Error shown
```

**Web test (test_api.py):**
```python
def test_api_order_insufficient_stock(client, in_memory_db):
    # Reduce stock
    conn = in_memory_db
    conn.execute("UPDATE products SET stock_quantity = 1 WHERE id = 7")
    
    # Try via API
    response = client.post("/orders", json={"product_id": 7, "quantity": 2})
    
    assert response.status_code == 400  # Bad request
    assert response.json()["error"] == "insufficient_stock"
```

**Observation:**
- All three test the same business logic (service test)
- CLI and Web test how errors are displayed
- No duplication of business logic testing

**Check Your Understanding:**
- Should CLI test business logic? (Hint: no, service tests that)
- What should CLI test? (Hint: I/O formatting and delegation)

---

### Exercise 2: Verify Test Coverage

**Goal:** Ensure each layer is tested.

**Checklist:**

```bash
# Service tests (business logic)
pytest tests/test_orders.py -v
# Should test: success, insufficient_stock, invalid_input, etc.

# CLI tests (I/O formatting)
pytest tests/test_cli.py -v
# Should test: command output, error display, token handling

# Web tests (HTTP formatting)
pytest tests/test_api.py -v
# Should test: status codes, JSON response, error codes

# No duplication
grep -r "place_order" tests/
# Should find tests in all 3 files, but testing different aspects
```

**Check Your Understanding:**
- Do all layers have tests? (Hint: yes)
- Is business logic tested in multiple layers? (Hint: no, only in service)

---

### Exercise 3: Design Test for New Feature

**Goal:** Practice testing new interfaces.

**Scenario:** Add "get-user-orders" command (list user's orders).

**Service test (test_orders.py):**
```python
def test_get_user_orders_empty(in_memory_db):
    """Test user with no orders."""
    result = get_user_orders(user_id=1)
    assert result["success"] is True
    assert result["orders"] == []

def test_get_user_orders_with_data(in_memory_db):
    """Test user with orders."""
    # Create an order
    place_order(user_id=1, product_id=7, quantity=2)
    
    # Fetch orders
    result = get_user_orders(user_id=1)
    assert result["success"] is True
    assert len(result["orders"]) == 1
```

**CLI test (test_cli.py):**
```python
def test_cli_list_orders(cli_runner, in_memory_db):
    """Test CLI displays orders."""
    result = cli_runner.invoke(cli, ["orders"])
    assert result.exit_code == 0
    assert "Order" in result.output  # Shows orders
```

**Web test (test_api.py):**
```python
def test_api_list_orders(client, in_memory_db):
    """Test API returns JSON."""
    response = client.get("/orders")
    assert response.status_code == 200
    assert "orders" in response.json()
```

---

## Takeaways

**Remember:**
- Layer separation: Test each layer's responsibility separately
- Service tests: Business logic (stock, validation, state)
- Interface tests: I/O formatting (CLI output, HTTP codes)
- No duplication: Don't test business logic in interface tests
- Real dependencies: Use real services + test DB, not mocks

**Avoid:**
- Mocking services (defeats the purpose of integration)
- Testing business logic in CLI/Web tests (redundant)
- No error path testing (test both success and failure)
- Assuming happy path is enough (error handling matters)

**Next:** [Lesson 10.1: Creational Patterns](../module_10/lesson_10_1.md) (Module 10)

---

**Meta:** Good test organization mirrors good code organization. Separate concerns in tests, and they stay maintainable.

---

## Module 9 Complete ✅

You now understand:
- ✓ CLI user interface (Click framework)
- ✓ Web user interface (FastAPI framework)
- ✓ Shared business logic across interfaces (zero duplication)
- ✓ Interface testing patterns (test I/O, not logic)

**Ready for:** Module 10 (Design Patterns) or any other module
