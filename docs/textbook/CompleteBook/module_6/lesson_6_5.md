# Lesson 6.5: Error Handling in Services

**Module:** 6 — Business Logic  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 4.7 (Error Handling & Rollback), Lesson 6.2 (Service Functions)  
**Learning Outcomes:**
- Understand service-layer error handling
- Know error response patterns
- Recognize when to propagate vs. catch errors

**Source Files:** `shopbot/orders.py`, `shopbot/products.py`, `tests/test_orders.py`

---

## Context & Prerequisites

### Why This Matters

Services must handle errors gracefully and return structured responses. Never letting exceptions bubble up ensures the app stays responsive and provides helpful feedback.

### What You Should Know First

- Lesson 4.7: Error handling & rollback
- Lesson 6.2: Service functions

### Where This Fits in ShopBot

Every service function wraps I/O in try-except and returns `{"success": bool, ...}` dicts.

---

## Key Concepts

### Concept 1: Error Response Pattern

**File:** `shopbot/orders.py` (lines 25–120)

```python
def place_order(user_id, product_id, quantity, conn=None) -> dict[str, object]:
    """Place order with comprehensive error handling."""
    
    owned_conn = conn is None
    if conn is None:
        conn = get_connection()
    
    try:
        # Validation errors (caught, return as dict)
        if not isinstance(quantity, int) or quantity <= 0:
            return {"success": False, "error": "invalid_quantity"}
        
        # Business logic errors (checked, return as dict)
        product = fetch_product(product_id, conn=conn)
        if product is None:
            return {"success": False, "error": "product_not_found"}
        
        if product["stock_quantity"] < quantity:
            return {"success": False, "error": "insufficient_stock"}
        
        # Database errors (caught, return as dict)
        conn.execute("BEGIN IMMEDIATE")
        order_id = insert_order(user_id, product_id, quantity, conn=conn)
        update_stock(product_id, -quantity, conn=conn)
        conn.commit()
        
        # Success response
        return {"success": True, "order_id": order_id}
    
    except sqlite3.IntegrityError as e:
        conn.rollback()
        logger.error(f"Integrity error: {e}")
        return {"success": False, "error": "order_failed"}
    
    except sqlite3.OperationalError as e:
        conn.rollback()
        logger.error(f"Database error: {e}")
        return {"success": False, "error": "database_error"}
    
    except Exception as e:
        conn.rollback()
        logger.error(f"Unexpected error: {e}")
        return {"success": False, "error": "internal_error"}
    
    finally:
        if owned_conn:
            conn.close()
```

**Pattern:**
- Catch specific exceptions (IntegrityError, OperationalError)
- Log detailed error for debugging
- Return generic error message to caller
- Always rollback on error
- Always close in finally

---

### Concept 2: Error Categorization

**Validation errors (fail fast, no DB changes):**
```python
if quantity <= 0:
    return {"error": "invalid_quantity"}  # No transaction started
```

**Business logic errors (checked, no exception):**
```python
if product["stock_quantity"] < quantity:
    return {"error": "insufficient_stock"}  # Rollback done
```

**Database errors (exception, catch and handle):**
```python
try:
    conn.execute("INSERT ...")
except sqlite3.IntegrityError:
    return {"error": "database_error"}
```

---

### Concept 3: Don't Log Secrets

**Bad:**
```python
# ✗ WRONG: Logs sensitive data
logger.error(f"Password incorrect for user: {username}")
logger.error(f"Failed with session token: {token}")
```

**Good:**
```python
# ✓ RIGHT: Logs without secrets
logger.error(f"Authentication failed (user logged)")
logger.error(f"Database error occurred")
```

---

## Hands-On: What To Do

### Exercise 1: Test Error Responses

**Goal:** Verify errors are handled gracefully.

**Steps:**

1. **Invalid quantity:**
   ```python
   from shopbot.orders import place_order
   
   result = place_order(user_id=1, product_id=7, quantity=-1)
   print(f"Negative quantity: {result}")
   # {"success": False, "error": "invalid_quantity"}
   ```

2. **Product not found:**
   ```python
   result = place_order(user_id=1, product_id=999, quantity=1)
   print(f"Non-existent product: {result}")
   # {"success": False, "error": "product_not_found"}
   ```

3. **Insufficient stock:**
   ```python
   result = place_order(user_id=1, product_id=7, quantity=10000)
   print(f"Out of stock: {result}")
   # {"success": False, "error": "insufficient_stock"}
   ```

4. **Valid order:**
   ```python
   result = place_order(user_id=1, product_id=7, quantity=1)
   print(f"Valid order: {result}")
   # {"success": True, "order_id": N}
   ```

**Check Your Understanding:**
- Are errors returned as dicts? (Hint: yes)
- Does app crash on error? (Hint: no, caught and handled)
- Can you distinguish error types? (Hint: yes, "error" field)

---

### Exercise 2: Verify Rollback on Error

**Goal:** Confirm transactions are rolled back.

**Steps:**

1. **Set up scenario:**
   ```python
   from shopbot.db import get_connection
   from shopbot.orders import place_order
   
   conn = get_connection()
   c = conn.cursor()
   
   # Check initial state
   product = c.execute("SELECT stock_quantity FROM products WHERE id = 7").fetchone()
   initial_stock = product["stock_quantity"]
   print(f"Initial stock: {initial_stock}")
   ```

2. **Trigger error mid-transaction:**
   ```python
   # Simulate error by using invalid user_id (foreign key constraint)
   result = place_order(user_id=999, product_id=7, quantity=2)
   print(f"Result: {result}")  # Error (user doesn't exist)
   ```

3. **Verify rollback:**
   ```python
   # Stock should be unchanged (rollback worked)
   product = c.execute("SELECT stock_quantity FROM products WHERE id = 7").fetchone()
   final_stock = product["stock_quantity"]
   print(f"Final stock: {final_stock}")  # Same as initial
   print(f"Rollback successful: {initial_stock == final_stock}")
   ```

**Check Your Understanding:**
- Is rollback automatic on error? (Hint: yes, in except block)
- Did stock change? (Hint: no, transaction rolled back)

---

### Exercise 3: Audit Error Handling

**Goal:** Verify all service functions handle errors properly.

**Checklist:**

```python
# For each service function, verify:

# 1. Try-except-finally pattern
# grep -n "try:" shopbot/*.py

# 2. Specific exception handling (not bare except)
# grep -n "except sqlite3" shopbot/*.py

# 3. Rollback on error
# grep -n "conn.rollback()" shopbot/*.py

# 4. Always close in finally
# grep -n "finally:" shopbot/*.py

# 5. Returns dict with success field
# grep -n '"success":' shopbot/*.py

# 6. No secrets in logs
# grep -n "logger.*password\|logger.*token" shopbot/*.py
```

**Run these and verify all are present.**

---

## Takeaways

**Remember:**
- All service functions: try-except-finally pattern
- Specific exceptions: IntegrityError, OperationalError, not bare except
- Rollback: Always on error
- Response: Dict with "success" and "error" fields
- Logging: Never log passwords, tokens, or PII
- Validation: Fail fast for invalid input (before transactions)

**Avoid:**
- Bare except (hides bugs)
- Letting exceptions propagate (breaks calling code)
- Not rolling back (corrupts data)
- Logging secrets (leaks credentials)
- Catching Exception too broadly (masks real bugs)

**Next:** [Lesson 7.1: Tool System Overview](../module_7/lesson_7_1.md) (Module 7)

---

**Meta:** Error handling in services is invisible infrastructure. When it works, callers don't even know errors happened. That's the goal.

---

## Module 6 Complete ✅

You now understand:
- ✓ Business logic overview (rules engine, service layer)
- ✓ Service functions & dependency injection (testability)
- ✓ Order management flow (state machines, idempotency)
- ✓ Product catalog & inventory (stock validation)
- ✓ Error handling in services (try-except-finally pattern)

**Ready for:** Module 7 (LLM Integration & Tools) or any other module
