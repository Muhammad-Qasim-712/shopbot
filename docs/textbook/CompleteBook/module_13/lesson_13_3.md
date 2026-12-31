# Lesson 13.3: Error Messages & Diagnosis

**Module:** 13 — Debugging & Common Mistakes  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 13.2 (Common Mistakes), Lesson 4.4 (Transactions)  
**Learning Outcomes:**
- Read and interpret common error messages
- Diagnose root cause from error alone
- Know when error is your bug vs. user error
- Map errors to fixes

**Source Files:** `shopbot/`, test outputs, stack traces

---

## Context & Prerequisites

### Why This Matters

Errors have patterns. Learning to read them prevents you from blindly trying random fixes. The error message often tells you exactly what went wrong.

### What You Should Know First

- Lesson 13.2: Common mistakes
- Lesson 4.4: Transactions and locking

### Where This Fits in ShopBot

ShopBot errors come from database, validation, and concurrency. Understanding them saves debugging time.

---

## Key Concepts

### Error 1: "database is locked"

**What it means:**
```
sqlite3.OperationalError: database is locked
```

**Causes:**
- Another connection holds a write lock (BEGIN IMMEDIATE)
- WAL checkpoint happening (reading during checkpoint)
- Timeout waiting for lock

**How to diagnose:**
```python
# Is there a long-running transaction?
# Check with: sqlite3 ~/.shopbot/shopbot.db
sqlite> PRAGMA busy_timeout = 5000;  # 5 second timeout

# Check for concurrent writes
# Look for multiple threads/processes calling place_order
```

**Fixes:**
```python
# Add timeout retry logic
def place_order_with_retry(...):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            conn = get_connection()
            conn.execute("BEGIN IMMEDIATE")
            # ... do work ...
            return success
        except sqlite3.OperationalError as e:
            if "locked" in str(e) and attempt < max_retries - 1:
                time.sleep(0.1 * (2 ** attempt))  # Exponential backoff
                continue
            return {"success": False, "error": str(e)}
```

---

### Error 2: "FOREIGN KEY constraint failed"

**What it means:**
```
sqlite3.IntegrityError: FOREIGN KEY constraint failed
```

**Causes:**
- Inserting order with user_id that doesn't exist
- Deleting product that has orders
- Schema has foreign key constraints enabled

**How to diagnose:**
```python
# Check which foreign key failed
try:
    conn.execute("INSERT INTO orders (user_id, product_id, quantity) VALUES (999, 1, 3)")
    conn.commit()
except sqlite3.IntegrityError as e:
    print(f"Error: {e}")  # Tells you which constraint failed
    # You'd see: "FOREIGN KEY constraint failed"
    # Root cause: user_id 999 doesn't exist
```

**Fixes:**
```python
# 1. Validate foreign keys before insert
user = fetch_user_by_id(user_id)
if not user:
    return {"success": False, "error": "user not found"}

product = fetch_product_by_id(product_id)
if not product:
    return {"success": False, "error": "product not found"}

# 2. Now safe to insert
conn.execute("INSERT INTO orders ...")
```

---

### Error 3: "UNIQUE constraint failed"

**What it means:**
```
sqlite3.IntegrityError: UNIQUE constraint failed: users.username
```

**Causes:**
- Trying to register username that already exists
- Duplicate session token (very rare)

**How to diagnose:**
```python
# Error message tells you which column
# "UNIQUE constraint failed: users.username"
# → users table, username column is duplicate

def register_user(username, password):
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, hash_password(password))
        )
        conn.commit()
    except sqlite3.IntegrityError as e:
        if "username" in str(e):
            return {"success": False, "error": "username already taken"}
        return {"success": False, "error": str(e)}
```

---

### Error 4: "no such table"

**What it means:**
```
sqlite3.OperationalError: no such table: products
```

**Causes:**
- Database not initialized (init_schema not called)
- Using wrong database file
- Typo in table name

**How to diagnose:**
```python
# Check schema
sqlite3 ~/.shopbot/shopbot.db ".tables"
# Should show: orders products sessions users

# If empty, schema not initialized
# Call init_schema() first
```

**Fixes:**
```python
# Ensure init_schema runs on startup
if __name__ == "__main__":
    init_schema()  # ← Creates tables if missing
    run_agent()
```

---

### Error 5: "no such column"

**What it means:**
```
sqlite3.OperationalError: no such column: user_ids
```

**Causes:**
- Typo in column name (user_ids vs. user_id)
- Schema changed, code not updated
- Migration not applied

**How to diagnose:**
```python
# Check schema
sqlite3 ~/.shopbot/shopbot.db ".schema orders"
# Shows actual columns: id, user_id, product_id, quantity

# Find typo in query
# "SELECT user_ids FROM orders"  ← Wrong!
# Should be: "SELECT user_id FROM orders"
```

---

### Error 6: "NOT NULL constraint failed"

**What it means:**
```
sqlite3.IntegrityError: NOT NULL constraint failed: orders.quantity
```

**Causes:**
- Trying to insert NULL where NOT NULL required
- Function parameter defaults to None

**How to diagnose:**
```python
# Check schema
sqlite3 ~/.shopbot/shopbot.db ".schema orders"
# Shows: quantity INTEGER NOT NULL

# Find code passing None
conn.execute(
    "INSERT INTO orders (user_id, product_id, quantity) VALUES (?, ?, ?)",
    (user_id, product_id, None)  # ← quantity is None!
)
```

---

## Hands-On: What To Do

### Exercise 1: Interpret Error Messages

**Goal:** Map errors to root causes.

**Scenarios:**

**Scenario 1:**
```
ERROR: sqlite3.IntegrityError: FOREIGN KEY constraint failed
```
**Diagnosis:** User ID or product ID doesn't exist
**Fix:** Validate IDs before insert

**Scenario 2:**
```
ERROR: sqlite3.OperationalError: database is locked
```
**Diagnosis:** Another transaction holds lock
**Fix:** Wait and retry, or use BEGIN IMMEDIATE

**Scenario 3:**
```
ERROR: sqlite3.IntegrityError: UNIQUE constraint failed: users.username
```
**Diagnosis:** Username already registered
**Fix:** Check if user exists first, reject if duplicate

**Check Your Understanding:**
- Which error is most common? (Hint: FOREIGN KEY for missing data)
- Which error is concurrency bug? (Hint: "database is locked")

---

### Exercise 2: Read Stack Trace and Find Root Cause

**Goal:** Trace back from error to source.

**Stack trace:**
```
Traceback (most recent call last):
  File "shopbot/main.py", line 50, in <module>
    run_cli()
  File "shopbot/main.py", line 30, in run_cli
    result = agent_loop(messages, token)
  File "shopbot/agent.py", line 120, in agent_loop
    tool_result = dispatch_tool(call.function.name, json.loads(args))
  File "shopbot/agent.py", line 200, in dispatch_tool
    return place_order(**args)
  File "shopbot/tools.py", line 45, in place_order
    return orders.place_order(user_id, product_id, quantity)
  File "shopbot/orders.py", line 105, in place_order
    conn.execute("BEGIN IMMEDIATE")
sqlite3.OperationalError: database is locked
```

**Reading bottom-to-top:**
1. **Immediate error:** "database is locked" at orders.py:105
2. **Caller:** tools.py:45 (place_order wrapper)
3. **Caller:** agent.py:200 (dispatch_tool)
4. **Caller:** agent.py:120 (agent_loop)
5. **Entry:** main.py:50 (run_cli)

**Root cause:** Another transaction holds lock, place_order can't acquire it

**Fix:** Add retry logic or increase busy_timeout

---

### Exercise 3: Write Error Handling

**Goal:** Catch and report common errors.

**Steps:**

```python
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Place order with comprehensive error handling."""
    # Validate inputs
    if quantity <= 0:
        return {"success": False, "error": "quantity must be positive"}
    
    # Check user exists
    user = fetch_user_by_id(user_id)
    if not user:
        return {"success": False, "error": "user not found"}
    
    # Check product exists
    product = fetch_product_by_id(product_id)
    if not product:
        return {"success": False, "error": "product not found"}
    
    # Attempt transaction with error handling
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        
        # Check stock
        cursor = conn.execute("SELECT stock_quantity FROM products WHERE id = ?", (product_id,))
        stock = cursor.fetchone()[0]
        if stock < quantity:
            return {"success": False, "error": "insufficient stock"}
        
        # Place order
        cursor = conn.execute(
            "INSERT INTO orders (user_id, product_id, quantity) VALUES (?, ?, ?)",
            (user_id, product_id, quantity)
        )
        order_id = cursor.lastrowid
        
        # Update stock
        conn.execute("UPDATE products SET stock_quantity = stock_quantity - ? WHERE id = ?", (quantity, product_id))
        conn.commit()
        
        return {"success": True, "order_id": order_id}
    
    except sqlite3.OperationalError as e:
        conn.rollback()
        if "locked" in str(e):
            return {"success": False, "error": "database busy, try again"}
        return {"success": False, "error": f"database error: {e}"}
    
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return {"success": False, "error": f"constraint violation: {e}"}
    
    finally:
        conn.close()
```

**Check Your Understanding:**
- Which errors are caught separately? (Hint: OperationalError vs. IntegrityError)
- Why catch them separately? (Hint: different handling strategies)

---

## Takeaways

**Remember:**
- Read error message bottom-to-top in stack trace
- Error message usually tells you root cause
- "database is locked" → concurrency issue
- "FOREIGN KEY constraint" → missing data
- "UNIQUE constraint" → duplicate data
- NOT NULL, no such column → typo or schema mismatch

**Avoid:**
- Ignoring error messages (they're clues)
- Generic error handling (catch specifically)
- Assuming error is user's fault (could be yours)
- Not checking data before insert (causes constraint errors)

**Next:** [Lesson 13.4: Prevention Patterns](lesson_13_4.md)

---

**Meta:** The error message is your friend. Read it, understand it, fix the root cause.
