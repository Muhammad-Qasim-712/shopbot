# Lesson 13.1: Debugging Tools & Techniques

**Module:** 13 — Debugging & Common Mistakes  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 12.5 (Test Organization), Lesson 4.4 (Transactions)  
**Learning Outcomes:**
- Use Python debugger (pdb) effectively
- Debug tests with pytest flags
- Inspect database state during development
- Read and interpret stack traces

**Source Files:** `shopbot/`, `tests/`

---

## Context & Prerequisites

### Why This Matters

Debugging is not magic. Good tools and techniques let you understand what code is actually doing vs. what you think it should do. Knowing how to debug prevents hours of frustration.

### What You Should Know First

- Lesson 12.5: How tests work
- Lesson 4.4: Database transactions

### Where This Fits in ShopBot

ShopBot developers use pdb, pytest -s, and sqlite3 CLI to investigate bugs.

---

## Key Concepts

### Concept 1: Python Debugger (pdb)

**Insert breakpoint in code:**

```python
# shopbot/orders.py (line 95)
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        
        # Inspect at this point
        breakpoint()  # ← Python 3.7+ (same as pdb.set_trace())
        
        cursor = conn.execute(
            "SELECT stock_quantity FROM products WHERE id = ?",
            (product_id,)
        )
        # ... rest ...
```

**Run code (enters debugger at breakpoint):**

```bash
python shopbot/main.py

# At breakpoint, you get interactive prompt:
(Pdb) conn  # Print variable
<sqlite3.Connection object at 0x...>

(Pdb) cursor = conn.execute("SELECT * FROM products WHERE id=1")
(Pdb) cursor.fetchone()
(1, 'Widget', 10)  # ← Shows actual data

(Pdb) n  # Next line
(Pdb) s  # Step into function
(Pdb) c  # Continue to next breakpoint
(Pdb) l  # List surrounding code
(Pdb) h  # Help
```

**Common commands:**
- `n` (next): Execute next line
- `s` (step): Step into function
- `c` (continue): Run until next breakpoint
- `l` (list): Show code around current line
- `p <var>` (print): Print variable value
- `pp <var>`: Pretty-print (for dicts/lists)

---

### Concept 2: Debugging Tests with pytest

**Run test with output:**

```bash
# -s: Don't capture output (show print statements)
pytest tests/test_orders.py::test_place_order_success -s -v

# Output includes:
# test_orders.py::test_place_order_success PASSED
# (and any print() statements from test)
```

**Drop into debugger on failure:**

```bash
# -x: Stop at first failure
# --pdb: Drop into debugger on exception
pytest tests/test_orders.py -x --pdb

# Failure occurs, debugger starts at exception
# >>> (Pdb) at the line that failed
```

**Show local variables on error:**

```python
def test_place_order(in_memory_db):
    result = place_order(1, 999, 3)  # Product doesn't exist
    assert result["success"] is True  # ← Fails here
    
    # Run with --tb=short to see locals
```

```bash
pytest tests/test_orders.py::test_place_order --tb=short

# Shows: result = {"success": False, "error": "product not found"}
# Now you see the actual result
```

---

### Concept 3: Inspecting Database State

**File:** `shopbot/db.py`

**During development, query database directly:**

```bash
# Connect to real database
sqlite3 ~/.shopbot/shopbot.db

# List tables
sqlite> .tables
products orders sessions users

# View schema
sqlite> .schema orders
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

# Query data
sqlite> SELECT * FROM orders WHERE user_id = 1;
1|1|1|3|2026-07-14 10:30:00

# View locks (WAL mode)
sqlite> PRAGMA database_list;
main: /home/user/.shopbot/shopbot.db

# Check if transaction is stuck
sqlite> SELECT * FROM sqlite_master WHERE type='table';
# If query hangs, transaction is locked
```

**Check in-memory database during test:**

```python
def test_place_order(in_memory_db):
    result = place_order(1, 1, 3)
    
    # Inspect database state
    cursor = in_memory_db.execute("SELECT * FROM orders")
    orders = cursor.fetchall()
    print(f"Orders in DB: {orders}")
    
    assert len(orders) == 1
```

---

### Concept 4: Reading Stack Traces

**Stack trace anatomy:**

```python
# When error occurs:
Traceback (most recent call last):
  File "shopbot/main.py", line 42, in <module>
    result = agent_loop(messages)
  File "shopbot/agent.py", line 150, in agent_loop
    tool_result = dispatch_tool(call.function.name, args)
  File "shopbot/agent.py", line 200, in dispatch_tool
    return place_order(**args)
  File "shopbot/tools.py", line 45, in place_order
    return orders.place_order(user_id, product_id, quantity)
  File "shopbot/orders.py", line 105, in place_order
    conn.execute("BEGIN IMMEDIATE")
sqlite3.OperationalError: database is locked

# Read bottom-to-top:
# 1. Immediate cause: "database is locked" at orders.py:105
# 2. Called from: tools.py:45 (place_order wrapper)
# 3. Called from: agent.py:200 (dispatch_tool)
# 4. Called from: agent.py:150 (agent_loop)
# 5. Entry point: main.py:42
```

**Interpretation:**
- Error type: `sqlite3.OperationalError` (database error)
- Root cause: "database is locked" (another transaction holds lock)
- Fix: Check for concurrent transactions, use WAL mode, or retry

---

## Hands-On: What To Do

### Exercise 1: Add Breakpoint and Inspect

**Goal:** Debug order placement interactively.

**Steps:**

```python
# shopbot/orders.py (line 95)
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        
        # Add breakpoint before stock check
        breakpoint()  # ← Stop here
        
        cursor = conn.execute(
            "SELECT stock_quantity FROM products WHERE id = ?",
            (product_id,)
        )
        row = cursor.fetchone()
        # ... rest ...
```

**Run:**
```bash
python shopbot/main.py
# At prompt, type: place order
# Debugger activates at breakpoint

(Pdb) cursor.fetchone()  # Check what's returned
(Pdb) print(f"Product ID: {product_id}, Quantity: {quantity}")
(Pdb) c  # Continue
```

**Check Your Understanding:**
- What does breakpoint() do? (Hint: pauses code, enters debugger)
- How do you resume? (Hint: c command)

---

### Exercise 2: Debug Test Failure

**Goal:** Use pytest debugger to inspect test state.

**Steps:**

```python
# tests/test_orders.py
def test_place_order_updates_stock():
    result = place_order(1, 1, 3)
    assert result["success"] is True  # ← Assume this fails
```

**Run with debugger:**
```bash
pytest tests/test_orders.py::test_place_order_updates_stock --pdb -v

# If test fails, debugger starts:
(Pdb) print(result)  # See actual result
{"success": False, "error": "product not found"}

# Now you see the issue: Product 1 wasn't inserted
```

**Check Your Understanding:**
- What does --pdb flag do? (Hint: drop into debugger on failure)
- How does this help? (Hint: see actual vs. expected state)

---

### Exercise 3: Inspect Database via SQL

**Goal:** Query database to understand state.

**Steps:**

```bash
# Create test database
sqlite3 /tmp/test.db

# Create schema
sqlite> CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, stock_quantity INTEGER);

# Insert test data
sqlite> INSERT INTO products VALUES (1, 'Widget', 10);

# Query to understand state
sqlite> SELECT * FROM products;
1|Widget|10

# Check what happens after order
sqlite> UPDATE products SET stock_quantity = stock_quantity - 3 WHERE id = 1;
sqlite> SELECT * FROM products;
1|Widget|7  # ← Stock updated correctly

# Check locks (if transaction hanging)
sqlite> PRAGMA database_list;
```

**Check Your Understanding:**
- How do you connect to database? (Hint: sqlite3 <path>)
- How do you check schema? (Hint: .schema <table>)

---

## Takeaways

**Remember:**
- breakpoint() pauses code, lets you inspect state
- pytest --pdb drops into debugger on failure
- sqlite3 CLI lets you query database directly
- Stack traces: Read bottom-to-top, find root cause
- -s flag shows print() output during tests

**Avoid:**
- Guessing what code does (debug it)
- Assuming state without checking (query DB)
- Ignoring error messages (they're clues)
- Leaving breakpoint() in code (remove after debugging)

**Next:** [Lesson 13.2: Common ShopBot Mistakes](lesson_13_2.md)

---

**Meta:** Good debugging is detective work. Use tools to observe, not guess.
