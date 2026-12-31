# Lesson 4.4: Transactions & ACID

**Module:** 4 — Database Layer  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 4.3 (Raw SQL Queries & Parameterization)  
**Learning Outcomes:**
- Understand transactions and ACID properties
- Know how to write atomic operations
- Recognize race conditions and how transactions prevent them

**Source Files:** `shopbot/orders.py` (lines 77–123), `shopbot/db.py`

---

## Context & Prerequisites

### Why This Matters

Transactions ensure "all-or-nothing" operations. Without them, partial failures (e.g., deduct stock but fail to create order) corrupt data.

### What You Should Know First

- Lesson 4.3: Parameterized queries

### Where This Fits in ShopBot

Order placement uses transactions: check stock + insert order + update stock (all succeed or all fail).

---

## Key Concepts

### Concept 1: ACID Properties

**Atomicity:** All-or-nothing (no partial updates)  
**Consistency:** Data stays valid (constraints enforced)  
**Isolation:** Concurrent transactions don't interfere  
**Durability:** Committed data survives crashes

**Example:** Transferring $100 between accounts.
```sql
BEGIN TRANSACTION
  UPDATE accounts SET balance = balance - 100 WHERE id = 1
  UPDATE accounts SET balance = balance + 100 WHERE id = 2
COMMIT
```

If crash between statements: transaction rolled back (no partial transfer).

---

### Concept 2: Transaction Lifecycle

```python
try:
    conn.execute("BEGIN")        # Start transaction
    conn.execute("INSERT ...")   # Operation 1
    conn.execute("UPDATE ...")   # Operation 2
    conn.commit()                # Commit (make permanent)
except Exception:
    conn.rollback()              # Undo all operations
finally:
    conn.close()
```

**Key points:**
- BEGIN: Start transaction (lock acquired)
- COMMIT: Make permanent
- ROLLBACK: Undo all changes
- No COMMIT? Changes lost on close

---

### Concept 3: Isolation Levels

**File:** `shopbot/orders.py` (lines 95–112)

```python
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Place order (atomic: check stock + insert + update)."""
    conn = get_connection()
    try:
        # BEGIN IMMEDIATE: Exclusive lock (prevents concurrent writes)
        conn.execute("BEGIN IMMEDIATE")
        
        # Check stock (read)
        product = fetch_product(product_id, conn=conn)
        if product["stock_quantity"] < quantity:
            conn.rollback()
            return {"success": False, "error": "insufficient_stock"}
        
        # Insert order + update stock (writes)
        order_id = insert_order(user_id, product_id, quantity, conn=conn)
        update_stock(product_id, -quantity, conn=conn)
        
        # Commit (make permanent)
        conn.commit()
        return {"success": True, "order_id": order_id}
    except sqlite3.Error:
        conn.rollback()
        return {"success": False, "error": "order_failed"}
    finally:
        conn.close()
```

**Key:**
- `BEGIN IMMEDIATE`: Acquires lock immediately (prevents race)
- Check stock + insert + update all within one transaction
- Rollback undoes all if any step fails

---

## Hands-On: What To Do

### Exercise 1: Demonstrate Transaction Rollback

**Goal:** See all-or-nothing behavior.

**Steps:**

1. **Create test script:**
   ```python
   import sqlite3
   
   conn = sqlite3.connect(":memory:")
   c = conn.cursor()
   c.execute("CREATE TABLE accounts (id INT, balance INT)")
   c.execute("INSERT INTO accounts VALUES (1, 100), (2, 50)")
   conn.commit()
   
   # Successful transaction
   try:
       conn.execute("BEGIN")
       c.execute("UPDATE accounts SET balance = balance - 10 WHERE id = 1")
       c.execute("UPDATE accounts SET balance = balance + 10 WHERE id = 2")
       conn.commit()
       print("✓ Transfer succeeded")
   except Exception as e:
       conn.rollback()
       print(f"✗ Transfer failed: {e}")
   
   # Check balance
   result = c.execute("SELECT balance FROM accounts WHERE id = 1").fetchone()
   print(f"Account 1 balance: {result[0]}")  # Should be 90
   
   # Failed transaction (rollback)
   try:
       conn.execute("BEGIN")
       c.execute("UPDATE accounts SET balance = balance - 50 WHERE id = 1")
       raise Exception("Simulated error")  # Forced failure
       c.execute("UPDATE accounts SET balance = balance + 50 WHERE id = 2")
       conn.commit()
   except Exception:
       conn.rollback()
       print("✓ Transaction rolled back")
   
   # Check balance (should still be 90, not 40)
   result = c.execute("SELECT balance FROM accounts WHERE id = 1").fetchone()
   print(f"Account 1 balance after rollback: {result[0]}")  # Should be 90 (unchanged)
   ```

2. **Run it:** Observe rollback prevents partial updates

**Check Your Understanding:**
- What happens without rollback? (Hint: partial updates corrupt data)
- When should you commit? (Hint: after all operations succeed)

---

### Exercise 2: Test Race Condition

**Goal:** Understand why `BEGIN IMMEDIATE` matters.

**Scenario:** Two users buy last keyboard (only 1 in stock).

**Steps:**

1. **Simulate race condition:**
   ```python
   # User 1 checks stock (quantity = 1)
   # User 2 checks stock (quantity = 1)
   # User 1 inserts order, updates stock (quantity = 0)
   # User 2 inserts order (quantity = -1) ✗ Oversell!
   ```

2. **Fix with transaction:**
   ```python
   # User 1 BEGIN IMMEDIATE (locks table)
   # User 1 checks stock (quantity = 1)
   # User 1 inserts order, updates stock (quantity = 0)
   # User 1 commits (releases lock)
   # User 2 BEGIN IMMEDIATE (waits for lock)
   # User 2 checks stock (quantity = 0 now)
   # User 2 fails with "insufficient_stock" ✓
   ```

**Check Your Understanding:**
- Why does `BEGIN IMMEDIATE` prevent oversell? (Hint: exclusive lock prevents concurrent writes)

---

### Exercise 3: Audit ShopBot Transactions

**Goal:** Verify all multi-step operations use transactions.

**Steps:**

1. **Find transaction patterns:**
   ```bash
   grep -n "BEGIN IMMEDIATE" shopbot/*.py
   ```

2. **Verify order placement uses it:**
   ```bash
   grep -A 10 "def place_order" shopbot/orders.py | grep BEGIN
   ```

**Check Your Understanding:**
- Does place_order use BEGIN IMMEDIATE? (Hint: yes)
- Why is it necessary? (Hint: prevents race condition on stock check + insert)

---

## Takeaways

**Remember:**
- Transaction: Multiple operations grouped (all-or-nothing)
- ACID: Atomicity, Consistency, Isolation, Durability
- BEGIN IMMEDIATE: Acquire lock before operations start
- COMMIT: Make permanent; ROLLBACK: Undo all
- Transactions prevent race conditions and data corruption

**Avoid:**
- Forgetting ROLLBACK on errors
- Checking data then inserting without transaction (race condition)
- Long transactions that hold locks (reduce concurrency)

**Next:** [Lesson 4.5: Concurrent Access & Locks](lesson_4_5.md)

---

**Meta:** Transactions are your safety net. Every multi-step operation should be in one. Better to be paranoid than corrupt data.
