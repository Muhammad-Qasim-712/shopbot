# Lesson 13.2: Common ShopBot Mistakes

**Module:** 13 — Debugging & Common Mistakes  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 13.1 (Debugging), Lesson 4.4 (Transactions), Lesson 5.3 (Sessions)  
**Learning Outcomes:**
- Recognize common bugs in ShopBot architecture
- Understand why they happen
- Know how to fix them
- Prevent them in the future

**Source Files:** `shopbot/auth.py`, `shopbot/orders.py`, `shopbot/agent.py`, `tests/`

---

## Context & Prerequisites

### Why This Matters

The same bugs appear over and over. Knowing them prevents you from making the same mistakes. Learning from others' mistakes is much cheaper than learning from your own.

### What You Should Know First

- Lesson 13.1: Debugging tools
- Lesson 4.4: Transactions and locking
- Lesson 5.3: Session validation

### Where This Fits in ShopBot

ShopBot has patterns for common mistakes. Understanding them helps you avoid them.

---

## Key Concepts

### Mistake 1: Not Validating Session Token

**The bug:**
```python
# ✗ WRONG: Trusts token without validation
def place_order(user_id: int, product_id: int, quantity: int):
    # Attacker can call this with any user_id
    # No check that user_id matches the session
```

**Why it happens:**
- Forgetting every operation needs access control
- Assuming token is checked "somewhere"

**The fix:**
```python
# ✓ RIGHT: Validate session before operation
from shopbot.auth import validate_session

def place_order(user_id: int, product_id: int, quantity: int, token: str) -> dict:
    # Validate token
    result = validate_session(token)
    if not result["valid"]:
        return {"success": False, "error": "invalid session"}
    
    # Check user_id matches token
    if result["user_id"] != user_id:
        return {"success": False, "error": "unauthorized"}
    
    # Now safe to proceed
    # ...
```

**Test for it:**
```python
def test_place_order_invalid_token():
    """Should reject order with invalid token."""
    result = place_order(user_id=1, product_id=1, quantity=3, token="invalid")
    assert result["success"] is False
    assert "invalid" in result["error"].lower()

def test_place_order_wrong_user():
    """Should reject order for different user."""
    token = create_session(user_id=1)  # User 1's token
    result = place_order(user_id=2, product_id=1, quantity=3, token=token)
    assert result["success"] is False
    assert "unauthorized" in result["error"].lower()
```

---

### Mistake 2: Missing BEGIN IMMEDIATE for Stock Check

**The bug (race condition):**
```python
# ✗ WRONG: Race condition between check and update
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    conn = get_connection()
    
    # Check stock
    cursor = conn.execute("SELECT stock_quantity FROM products WHERE id = ?", (product_id,))
    stock = cursor.fetchone()[0]
    
    if stock < quantity:  # Thread 1 sees stock=1
        return error      # Thread 2 also sees stock=1, both proceed!
    
    # Two orders placed, stock goes negative!
    conn.execute("UPDATE products SET stock_quantity = stock_quantity - ?", (quantity,))
    conn.commit()
```

**Why it happens:**
- Forgetting that database reads are not atomic
- Assuming check-then-update is safe

**The fix (from Lesson 4.4):**
```python
# ✓ RIGHT: Use BEGIN IMMEDIATE to lock
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")  # ← Lock prevents race condition
        
        cursor = conn.execute("SELECT stock_quantity FROM products WHERE id = ?", (product_id,))
        stock = cursor.fetchone()[0]
        
        if stock < quantity:
            return error
        
        # Only one thread can reach here at a time
        conn.execute("UPDATE products SET stock_quantity = stock_quantity - ?", (quantity,))
        conn.commit()
        return success
    except sqlite3.IntegrityError:
        conn.rollback()
        return error
```

**Test for it (Lesson 12.3):**
```python
def test_concurrent_orders_prevent_oversell():
    """Two concurrent orders don't oversell."""
    results = []
    
    def order_thread():
        result = place_order(user_id=1, product_id=1, quantity=1)
        results.append(result)
    
    t1 = threading.Thread(target=order_thread)
    t2 = threading.Thread(target=order_thread)
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    
    # Only one should succeed (stock=1)
    successes = [r for r in results if r["success"]]
    assert len(successes) == 1
```

---

### Mistake 3: Not Rolling Back on Error

**The bug:**
```python
# ✗ WRONG: Partial transaction if error occurs
def place_order(...) -> dict:
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("UPDATE products SET stock_quantity = stock_quantity - ?", ...)
        conn.execute("INSERT INTO orders ...")  # ← Fails if user_id invalid
        conn.commit()  # Never reached
        # Stock updated but order not inserted!
    except Exception as e:
        # No rollback, database left in inconsistent state
        return error
```

**Why it happens:**
- Forgetting that exceptions interrupt transaction
- Assuming commit() will never fail

**The fix:**
```python
# ✓ RIGHT: Rollback on error
def place_order(...) -> dict:
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("UPDATE products SET stock_quantity = stock_quantity - ?", ...)
        conn.execute("INSERT INTO orders ...")
        conn.commit()
        return success
    except sqlite3.IntegrityError as e:
        conn.rollback()  # ← Undo all changes
        return {"success": False, "error": str(e)}
    finally:
        conn.close()
```

**Test for it:**
```python
def test_place_order_rolls_back_on_error(in_memory_db):
    """Order fails if user doesn't exist (foreign key)."""
    # No user inserted
    result = place_order(user_id=999, product_id=1, quantity=3)
    
    assert result["success"] is False
    
    # Verify no partial order created
    cursor = in_memory_db.execute("SELECT * FROM orders")
    orders = cursor.fetchall()
    assert len(orders) == 0  # No order, stock unchanged
```

---

### Mistake 4: Mocking the Wrong Layer

**The bug (in tests):**
```python
# ✗ WRONG: Mocking the function you're testing
@patch("shopbot.orders.place_order")
def test_place_order(mock_place_order):
    mock_place_order.return_value = {"success": True}
    result = place_order(1, 1, 3)
    assert result["success"]  # Duh, you mocked it!
```

**Why it happens:**
- Misunderstanding mock scope
- Testing the mock, not the function

**The fix:**
```python
# ✓ RIGHT: Mock external boundaries (API, filesystem)
@patch("shopbot.agent.openai.OpenAI")  # Mock LLM, not business logic
def test_place_order_via_agent(mock_openai, in_memory_db):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    # Mock returns a tool call
    
    # Test real business logic
    result = agent_loop([...])
    assert result["success"] is True
```

---

### Mistake 5: Forgetting Transaction Cleanup

**The bug:**
```python
# ✗ WRONG: Connection not closed if exception occurs
def place_order(...) -> dict:
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        # ...
        conn.commit()
    except Exception as e:
        conn.rollback()
        # Oops, connection left open if exception occurs
```

**Why it happens:**
- Forgetting that exceptions skip remaining code
- Connection pool exhaustion (all connections in use)

**The fix:**
```python
# ✓ RIGHT: finally ensures cleanup
def place_order(...) -> dict:
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        # ...
        conn.commit()
        return success
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return error
    finally:
        conn.close()  # ← Always runs, even on exception
```

---

## Hands-On: What To Do

### Exercise 1: Spot the Bugs

**Goal:** Identify common mistakes.

**Code snippet:**
```python
def cancel_order(order_id: int) -> dict:
    conn = get_connection()
    
    # Get order
    order = fetch_order_by_id(order_id)
    if not order:
        return {"error": "not found"}
    
    # Update status
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", ("cancelled", order_id))
    conn.commit()
    
    return {"success": True}
```

**Bugs:**
1. No session validation (who is cancelling?)
2. No BEGIN IMMEDIATE (if concurrent cancel?)
3. No rollback on error
4. Connection never closed

**Check Your Understanding:**
- Which bug is most critical? (Hint: session validation)
- Which bug causes race condition? (Hint: missing BEGIN IMMEDIATE)

---

### Exercise 2: Fix the Code

**Goal:** Apply fixes from this lesson.

**Steps:**

```python
# ✓ FIXED
def cancel_order(order_id: int, token: str) -> dict:
    # Validate session
    result = validate_session(token)
    if not result["valid"]:
        return {"success": False, "error": "invalid session"}
    
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")  # ← Lock
        
        # Check order exists and belongs to user
        cursor = conn.execute(
            "SELECT user_id, status FROM orders WHERE id = ?",
            (order_id,)
        )
        row = cursor.fetchone()
        if not row:
            return {"success": False, "error": "not found"}
        
        user_id, status = row
        if user_id != result["user_id"]:
            return {"success": False, "error": "unauthorized"}
        
        if status == "fulfilled":
            return {"success": False, "error": "cannot cancel fulfilled order"}
        
        # Update
        conn.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            ("cancelled", order_id)
        )
        conn.commit()
        return {"success": True}
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return {"success": False, "error": str(e)}
    finally:
        conn.close()
```

**Check Your Understanding:**
- What does BEGIN IMMEDIATE do? (Hint: locks, prevents race conditions)
- Why validate session? (Hint: authorization check)

---

### Exercise 3: Write Tests for All Mistakes

**Goal:** Ensure mistakes don't regress.

**Steps:**

```python
def test_cancel_order_requires_session():
    """Should reject without valid session."""
    result = cancel_order(1, token="invalid")
    assert result["success"] is False

def test_cancel_order_concurrent_access():
    """Two concurrent cancels should not corrupt state."""
    # Use threading to simulate concurrent access
    results = []
    def cancel():
        result = cancel_order(1, token=valid_token)
        results.append(result)
    
    t1 = threading.Thread(target=cancel)
    t2 = threading.Thread(target=cancel)
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    
    # Only one should succeed (idempotent)
    successes = [r for r in results if r["success"]]
    assert len(successes) == 1

def test_cancel_fulfilled_order_rejected():
    """Cannot cancel already-fulfilled order."""
    order_id = create_fulfilled_order()
    result = cancel_order(order_id, token=valid_token)
    assert result["success"] is False
    assert "fulfilled" in result["error"].lower()
```

---

## Takeaways

**Remember:**
- Every operation: Validate session first
- Check-then-update: Use BEGIN IMMEDIATE to lock
- Errors: Always rollback in except block
- Cleanup: Always close connection in finally block
- Test mocks: Mock external boundaries, not business logic

**Avoid:**
- Forgetting authorization (trust is not security)
- Assuming reads are atomic (they're not)
- Ignoring exceptions (data corruption)
- Leaving resources open (connection exhaustion)

**Next:** [Lesson 13.3: Error Messages & Diagnosis](lesson_13_3.md)

---

**Meta:** The best debugging is prevention. Know common mistakes, test for them, and prevent them.
