# Lesson 4.6: Indexes & Query Optimization

**Module:** 4 — Database Layer  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 4.3 (Raw SQL Queries)  
**Learning Outcomes:**
- Understand indexes and their purpose
- Know when to add indexes
- Recognize query performance issues

**Source Files:** `shopbot/db.py` (lines 240–260)

---

## Context & Prerequisites

### Why This Matters

Indexes speed up searches but slow down writes. Understanding the trade-off helps you optimize queries without premature optimization.

### What You Should Know First

- Lesson 4.3: Raw SQL queries

### Where This Fits in ShopBot

ShopBot creates indexes on frequently-searched columns (username, product_id).

---

## Key Concepts

### Concept 1: Indexes Speed Up Searches

**Without index:** Linear scan (slow for large tables)
```
SELECT * FROM users WHERE username = 'alice'
→ Scan all 10M rows, check each username
→ ~5 seconds
```

**With index:** Tree lookup (fast)
```
CREATE INDEX idx_users_username ON users(username);
SELECT * FROM users WHERE username = 'alice'
→ B-tree lookup: log(10M) ≈ 24 comparisons
→ ~1 millisecond
```

**Trade-off:** Index slows down INSERT/UPDATE/DELETE (must update index).

---

### Concept 2: When to Index

**Index these columns:**
- Columns in WHERE clauses (frequently searched)
- Columns in JOIN conditions (foreign keys)
- Columns in ORDER BY (for sorting)

**Don't index:**
- Rarely-searched columns
- Low-cardinality columns (few unique values)
- Columns that change frequently

**File:** `shopbot/db.py` (lines 240–260)

```python
def init_db(path=None):
    """Initialize database with indexes."""
    # ... CREATE TABLE statements ...
    
    # Create indexes on frequently-searched columns
    c.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_orders_product_id ON orders(product_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_sessions_token ON sessions(token)")
    
    conn.commit()
```

---

### Concept 3: Query Optimization

**Slow query (no index):**
```python
c.execute("SELECT * FROM orders WHERE created_at > ? ORDER BY created_at DESC", (cutoff,))
# Without index: Full table scan, then sort (slow)
```

**Optimized query (with index):**
```python
c.execute("CREATE INDEX idx_orders_created_at ON orders(created_at)")
c.execute("SELECT * FROM orders WHERE created_at > ? ORDER BY created_at DESC", (cutoff,))
# With index: Tree lookup, already sorted (fast)
```

---

## Hands-On: What To Do

### Exercise 1: Measure Query Speed

**Goal:** See index impact on performance.

**Steps:**

1. **Create large table:**
   ```python
   import sqlite3
   import time
   
   conn = sqlite3.connect("test.db")
   c = conn.cursor()
   
   c.execute("CREATE TABLE users (id INT, username TEXT)")
   for i in range(100000):
       c.execute("INSERT INTO users VALUES (?, ?)", (i, f"user{i}"))
   conn.commit()
   ```

2. **Query WITHOUT index:**
   ```python
   start = time.time()
   result = c.execute("SELECT * FROM users WHERE username = 'user99999'").fetchone()
   elapsed = time.time() - start
   print(f"Without index: {elapsed:.3f}s")  # ~0.1-0.2s
   ```

3. **Create index:**
   ```python
   start = time.time()
   c.execute("CREATE INDEX idx_users_username ON users(username)")
   conn.commit()
   index_time = time.time() - start
   print(f"Index creation: {index_time:.3f}s")  # ~0.05s
   ```

4. **Query WITH index:**
   ```python
   start = time.time()
   result = c.execute("SELECT * FROM users WHERE username = 'user99999'").fetchone()
   elapsed = time.time() - start
   print(f"With index: {elapsed:.3f}s")  # ~0.001s (100x faster!)
   ```

**Check Your Understanding:**
- How much faster is indexed query? (Hint: 100+ times faster)
- Did index creation take long? (Hint: no, one-time cost)

---

### Exercise 2: Check ShopBot Indexes

**Goal:** Verify appropriate indexes exist.

**Steps:**

1. **List indexes:**
   ```bash
   sqlite3 ~/.shopbot/shopbot.db ".indices"
   ```

2. **Verify coverage:**
   - idx_users_username (needed for login)
   - idx_orders_user_id (needed for user's orders)
   - idx_orders_product_id (needed for product's orders)
   - idx_sessions_token (needed for session validation)

**Check Your Understanding:**
- Are all frequently-searched columns indexed? (Hint: yes)
- Could you add more indexes? (Hint: yes, but unnecessary for ShopBot's scale)

---

### Exercise 3: Recognize N+1 Query Problem

**Goal:** Spot common performance anti-pattern.

**Bad (N+1 queries):**
```python
# Get all users
users = c.execute("SELECT * FROM users").fetchall()

# For each user, get their orders (N additional queries!)
for user in users:
    orders = c.execute("SELECT * FROM orders WHERE user_id = ?", (user['id'],)).fetchall()
    print(f"{user['username']}: {len(orders)} orders")
# Total: 1 query + N queries (N+1 = slow)
```

**Good (1 query with JOIN):**
```python
# Get users with order counts (1 query)
result = c.execute("""
    SELECT users.username, COUNT(orders.id) as order_count
    FROM users
    LEFT JOIN orders ON users.id = orders.user_id
    GROUP BY users.id
""").fetchall()

for row in result:
    print(f"{row['username']}: {row['order_count']} orders")
# Total: 1 query (fast)
```

---

## Takeaways

**Remember:**
- Index: Fast lookup, slow writes
- Index columns: WHERE, JOIN, ORDER BY
- B-tree: log(n) lookup vs. linear scan
- N+1 problem: Use JOINs, not loops
- Measure before optimizing (premature optimization is evil)

**Avoid:**
- Over-indexing (slows writes unnecessarily)
- Indexing low-cardinality columns (all same value)
- N+1 queries (use JOINs)

**Next:** [Lesson 4.7: Error Handling & Rollback](lesson_4_7.md)

---

**Meta:** Indexes are low-hanging fruit for performance. One index can make queries 100x faster. But they're not free—measure first.
