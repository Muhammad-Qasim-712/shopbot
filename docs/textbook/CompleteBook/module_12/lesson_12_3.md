# Lesson 12.3: Integration Testing

**Module:** 12 — Testing Strategies  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 12.2 (Unit Testing Patterns), Lesson 4.4 (Transactions & Locking)  
**Learning Outcomes:**
- Test multiple components together (service + real database)
- Verify race conditions are prevented
- Understand transaction isolation boundaries
- Test business logic workflows end-to-end

**Source Files:** `tests/test_orders.py`, `shopbot/orders.py`, `shopbot/db.py`, `CLAUDE.md` (Section 3.4)

---

## Context & Prerequisites

### Why This Matters

Unit tests verify individual functions in isolation. Integration tests verify components work together correctly. Critical: testing race conditions (concurrent stock depletion) requires a real database with transaction support.

### What You Should Know First

- Lesson 12.2: Unit testing patterns and fixtures
- Lesson 4.4: Transactions and BEGIN IMMEDIATE

### Where This Fits in ShopBot

ShopBot uses integration tests to verify order workflows don't oversell stock when multiple users order simultaneously.

---

## Key Concepts

### Concept 1: Integration vs. Unit

**Unit Test:**
```python
# Mocked database, tests only the function logic
def test_place_order_insufficient_stock(mock_db):
    mock_db.get_stock.return_value = 5
    result = place_order(qty=10)
    assert result["error"] == "insufficient stock"
```

**Integration Test:**
```python
# Real database, tests function + data layer interaction
def test_place_order_insufficient_stock(in_memory_db):
    in_memory_db.execute("INSERT INTO products VALUES (1, 'Widget', 5)")
    result = place_order(product_id=1, qty=10)
    assert result["error"] == "insufficient stock"
```

**Key difference:** Real database catches data layer bugs (foreign key violations, constraints violated).

---

### Concept 2: Testing Race Conditions

**File:** `shopbot/orders.py` (lines 95-112)

```python
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Place order with stock check. Race condition safe via BEGIN IMMEDIATE."""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")  # ← Lock prevents concurrent depletes
        
        # Check stock
        cursor = conn.execute(
            "SELECT stock_quantity FROM products WHERE id = ?",
            (product_id,)
        )
        row = cursor.fetchone()
        if not row or row[0] < quantity:
            return {"success": False, "error": "insufficient stock"}
        
        # Deduct stock
        conn.execute(
            "UPDATE products SET stock_quantity = stock_quantity - ? WHERE id = ?",
            (quantity, product_id)
        )
        
        # Insert order
        cursor = conn.execute(
            "INSERT INTO orders (user_id, product_id, quantity) VALUES (?, ?, ?)",
            (user_id, product_id, quantity)
        )
        order_id = cursor.lastrowid
        conn.commit()
        return {"success": True, "order_id": order_id}
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return {"success": False, "error": str(e)}
    finally:
        conn.close()
```

**Testing concurrent access:**

```python
import threading

def test_concurrent_orders_prevent_oversell(in_memory_db):
    """Verify two concurrent orders don't oversell."""
    # ARRANGE
    in_memory_db.execute(
        "INSERT INTO products (id, name, stock_quantity) VALUES (1, 'Widget', 2)"
    )
    in_memory_db.commit()
    
    results = []
    
    def place_order_thread(qty):
        result = place_order(user_id=1, product_id=1, quantity=qty)
        results.append(result)
    
    # ACT: Two threads each try to order 1 unit (stock=2, should both succeed)
    t1 = threading.Thread(target=place_order_thread, args=(1,))
    t2 = threading.Thread(target=place_order_thread, args=(1,))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    
    # ASSERT: Both should succeed (stock available for both)
    assert len(results) == 2
    assert all(r["success"] for r in results)
    
    # Verify stock is now 0
    cursor = in_memory_db.execute("SELECT stock_quantity FROM products WHERE id=1")
    assert cursor.fetchone()[0] == 0
```

---

### Concept 3: Testing Workflows (Multiple Steps)

**Test a complete order lifecycle:**

```python
def test_order_workflow_complete(in_memory_db):
    """Test: register → place order → check status → modify → cancel."""
    # ARRANGE: Register user
    user_result = register_user("alice", "ValidPass123!")
    user_id = user_result["user_id"]
    
    # Insert product
    in_memory_db.execute(
        "INSERT INTO products (id, name, stock_quantity) VALUES (1, 'Widget', 10)"
    )
    in_memory_db.commit()
    
    # ACT 1: Place order
    order_result = place_order(user_id=user_id, product_id=1, quantity=3)
    order_id = order_result["order_id"]
    
    # ASSERT 1
    assert order_result["success"] is True
    
    # ACT 2: Check order status
    order = get_order(order_id)
    
    # ASSERT 2
    assert order["status"] == "pending"
    assert order["quantity"] == 3
    
    # ACT 3: Modify order (reduce quantity)
    modify_result = modify_order(order_id, new_quantity=2)
    
    # ASSERT 3
    assert modify_result["success"] is True
    order = get_order(order_id)
    assert order["quantity"] == 2
    
    # ACT 4: Cancel order
    cancel_result = cancel_order(order_id)
    
    # ASSERT 4
    assert cancel_result["success"] is True
    order = get_order(order_id)
    assert order["status"] == "cancelled"
```

---

### Concept 4: Testing Error Boundaries

**Verify business logic rejects invalid state transitions:**

```python
def test_cancel_fulfilled_order_rejected(in_memory_db):
    """Can't cancel an already-fulfilled order."""
    # ARRANGE: Create fulfilled order
    order_id = create_test_order(status="fulfilled")
    
    # ACT: Try to cancel
    result = cancel_order(order_id)
    
    # ASSERT: Should be rejected
    assert result["success"] is False
    assert "fulfilled" in result["error"].lower()
    
    # Verify order is still fulfilled (not changed)
    order = get_order(order_id)
    assert order["status"] == "fulfilled"
```

---

## Hands-On: What To Do

### Exercise 1: Write Integration Test for Order Workflow

**Goal:** Test multiple services together.

**Steps:**

```python
# tests/test_orders.py
def test_place_order_updates_stock(in_memory_db):
    # ARRANGE
    in_memory_db.execute(
        "INSERT INTO products (id, name, stock_quantity) VALUES (1, 'Widget', 10)"
    )
    in_memory_db.commit()
    
    # ACT
    result = place_order(user_id=1, product_id=1, quantity=3)
    
    # ASSERT: Order created
    assert result["success"] is True
    
    # ASSERT: Stock updated
    cursor = in_memory_db.execute("SELECT stock_quantity FROM products WHERE id=1")
    stock = cursor.fetchone()[0]
    assert stock == 7  # 10 - 3
```

**Run it:**
```bash
pytest tests/test_orders.py::test_place_order_updates_stock -v
```

**Check Your Understanding:**
- Does unit test catch stock update bug? (Hint: no, mocked DB)
- Does integration test catch it? (Hint: yes, real DB)

---

### Exercise 2: Test Race Condition

**Goal:** Verify concurrent access doesn't cause oversell.

**Steps:**

```python
import threading
import time

def test_concurrent_orders_race_condition(in_memory_db):
    """Two users order simultaneously; prevent oversell."""
    # ARRANGE
    in_memory_db.execute(
        "INSERT INTO products (id, name, stock_quantity) VALUES (1, 'Widget', 1)"
    )
    in_memory_db.commit()
    
    results = []
    
    def order_thread(user_id):
        result = place_order(user_id=user_id, product_id=1, quantity=1)
        results.append(result)
    
    # ACT: Two threads order (stock=1, only one should succeed)
    t1 = threading.Thread(target=order_thread, args=(1,))
    t2 = threading.Thread(target=order_thread, args=(2,))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    
    # ASSERT: Exactly one succeeded
    successes = [r for r in results if r["success"]]
    assert len(successes) == 1  # Only one order placed
```

**Check Your Understanding:**
- What prevents race condition? (Hint: BEGIN IMMEDIATE locks)
- Without BEGIN IMMEDIATE, would test fail? (Hint: yes, both orders succeed)

---

### Exercise 3: Test State Transitions

**Goal:** Verify orders follow valid state machine.

**Steps:**

```python
def test_order_state_transitions(in_memory_db):
    """Verify valid order state transitions."""
    order_id = create_test_order(status="pending")
    
    # pending → fulfilled (should work)
    result = fulfill_order(order_id)
    assert result["success"] is True
    
    # fulfilled → pending (should fail, not a valid transition)
    result = modify_order(order_id, new_quantity=5)
    assert result["success"] is False
    assert "fulfilled" in result["error"].lower()
```

**Check Your Understanding:**
- Why test invalid transitions? (Hint: catch logic bugs)
- Where would you catch this bug in unit test? (Hint: hard, needs state context)

---

## Takeaways

**Remember:**
- Integration tests use real database, not mocks
- Test complete workflows, not just happy paths
- Race conditions: Verify locking prevents oversell
- State machines: Test all transitions (valid and invalid)
- Error boundaries: Verify business rules enforced

**Avoid:**
- Mocking the database in integration tests (defeats purpose)
- Ignoring concurrent access (that's where race conditions hide)
- Testing only happy path (errors are bugs too)
- Tests that depend on each other (use fixtures for setup)

**Next:** [Lesson 12.4: End-to-End Testing](lesson_12_4.md)

---

**Meta:** Integration tests are slower than unit tests, but they catch real bugs. The testing pyramid says "fewer of them," but each one is worth it.
