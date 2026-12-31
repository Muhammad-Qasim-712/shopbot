# Lesson 4.7: Error Handling & Rollback

**Module:** 4 — Database Layer  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 4.4 (Transactions & ACID)  
**Learning Outcomes:**
- Understand SQLite exceptions and error codes
- Know how to handle constraint violations
- Recognize patterns for safe error recovery

**Source Files:** `shopbot/db.py`, `shopbot/orders.py` (lines 77–123)

---

## Context & Prerequisites

### Why This Matters

Database errors (constraint violations, deadlocks, I/O errors) must be caught and handled. Unhandled exceptions leave transactions open or data corrupted.

### What You Should Know First

- Lesson 4.4: Transactions & ACID

### Where This Fits in ShopBot

Every operation catches `sqlite3.Error` and rolls back on failure.

---

## Key Concepts

### Concept 1: Common SQLite Exceptions

**sqlite3.IntegrityError:** Constraint violated
```python
# Example: Duplicate username (UNIQUE constraint)
try:
    c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", ("alice", "hash"))
    c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", ("alice", "hash"))
except sqlite3.IntegrityError as e:
    return {"success": False, "error": "duplicate_username"}
```

**sqlite3.OperationalError:** Table locked, DB corrupted
```python
# Example: Timeout waiting for lock
try:
    c.execute("BEGIN IMMEDIATE")
except sqlite3.OperationalError as e:
    if "database is locked" in str(e):
        return {"success": False, "error": "database_busy"}
```

**sqlite3.ProgrammingError:** Bad SQL syntax
```python
# Example: Typo in column name
try:
    c.execute("SELECT invalid_column FROM users")
except sqlite3.ProgrammingError as e:
    logger.error(f"SQL error: {e}")  # Log for debugging
```

---

### Concept 2: Try-Except-Finally Pattern

**File:** `shopbot/orders.py` (lines 95–123)

```python
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Place order (safe: rolls back on error)."""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        
        # Fetch and check stock
        product = fetch_product(product_id, conn=conn)
        if product["stock_quantity"] < quantity:
            conn.rollback()
            return {"success": False, "error": "insufficient_stock"}
        
        # Insert order + update stock
        order_id = insert_order(user_id, product_id, quantity, conn=conn)
        update_stock(product_id, -quantity, conn=conn)
        
        conn.commit()
        return {"success": True, "order_id": order_id}
    except sqlite3.IntegrityError as e:
        # Foreign key constraint (product doesn't exist)
        conn.rollback()
        return {"success": False, "error": "invalid_product"}
    except sqlite3.Error as e:
        # Any other DB error (deadlock, I/O, corruption)
        conn.rollback()
        logger.error(f"Database error: {e}")
        return {"success": False, "error": "order_failed"}
    finally:
        conn.close()  # Always close, even on error
```

**Key points:**
- `try:` Attempt operation
- `except sqlite3.IntegrityError:` Handle constraint violation
- `except sqlite3.Error:` Handle any other DB error
- `finally:` Clean up (close connection)

---

### Concept 3: Don't Swallow Errors Silently

**Bad:**
```python
# ✗ WRONG: Silent failure
try:
    c.execute("INSERT INTO orders ...")
except:
    pass  # Silently ignore error
```

**Good:**
```python
# ✓ RIGHT: Handle and return error to user
try:
    c.execute("INSERT INTO orders ...")
except sqlite3.IntegrityError as e:
    logger.warning(f"Constraint violation: {e}")
    return {"success": False, "error": "invalid_order"}
except sqlite3.Error as e:
    logger.error(f"Database error: {e}")
    return {"success": False, "error": "database_error"}
```

---

## Hands-On: What To Do

### Exercise 1: Catch Constraint Violations

**Goal:** Handle duplicate key error.

**Steps:**

1. **Create test:**
   ```python
   import sqlite3
   
   conn = sqlite3.connect(":memory:")
   c = conn.cursor()
   c.execute("CREATE TABLE users (id INT PRIMARY KEY, username TEXT UNIQUE)")
   
   # Insert first user (OK)
   c.execute("INSERT INTO users VALUES (1, 'alice')")
   conn.commit()
   
   # Try duplicate (error)
   try:
       c.execute("INSERT INTO users VALUES (2, 'alice')")
       conn.commit()
   except sqlite3.IntegrityError as e:
       print(f"✓ Caught constraint violation: {e}")
       conn.rollback()
   ```

2. **Run it:** Observe error is caught

**Check Your Understanding:**
- What exception is raised? (Hint: sqlite3.IntegrityError)
- What does rollback do? (Hint: undoes the failed insert)

---

### Exercise 2: Audit Error Handling

**Goal:** Verify ShopBot errors are handled.

**Steps:**

1. **Search for try-except:**
   ```bash
   grep -n "except sqlite3" shopbot/*.py
   ```

2. **Verify patterns:**
   - Always rollback on error
   - Always close in finally
   - Log errors for debugging

**Check Your Understanding:**
- Does every transaction have try-except-finally? (Hint: critical ones do)
- Are errors returned as dicts? (Hint: yes, never raise uncaught)

---

### Exercise 3: Simulate Failure & Recovery

**Goal:** Test transaction rollback.

**Steps:**

1. **Create scenario:**
   ```python
   import sqlite3
   
   conn = sqlite3.connect(":memory:")
   c = conn.cursor()
   c.execute("CREATE TABLE accounts (id INT, balance INT)")
   c.execute("INSERT INTO accounts VALUES (1, 100), (2, 50)")
   conn.commit()
   
   # Simulate transfer with failure
   try:
       conn.execute("BEGIN IMMEDIATE")
       c.execute("UPDATE accounts SET balance = balance - 30 WHERE id = 1")
       c.execute("UPDATE accounts SET balance = balance + 30 WHERE id = 2")
       
       # Simulate error mid-transaction
       raise sqlite3.Error("Simulated network failure")
       
       conn.commit()
   except sqlite3.Error as e:
       print(f"Error caught: {e}")
       conn.rollback()
       print("✓ Transaction rolled back")
   
   # Check: Balance should be unchanged
   result = c.execute("SELECT * FROM accounts WHERE id = 1").fetchone()
   print(f"Account 1: {result}")  # Should be (1, 100) unchanged
   ```

2. **Run it:** Verify rollback prevents partial updates

---

## Takeaways

**Remember:**
- Always wrap DB operations in try-except
- Catch specific errors (IntegrityError, OperationalError, ProgrammingError)
- ROLLBACK on any error (undo all changes)
- CLOSE in finally (always clean up)
- Return errors as dicts, never raise uncaught

**Avoid:**
- Bare `except:` (catches everything, hides bugs)
- Forgetting to rollback (corrupts data)
- Forgetting to close (connection leak)
- Swallowing errors silently (hard to debug)

**Next:** [Lesson 4.8: Data Migration Patterns](lesson_4_8.md)

---

**Meta:** Error handling is defensive programming. It's boring until you need it. Then it's the difference between a graceful failure and data corruption.
