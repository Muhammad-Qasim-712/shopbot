# Module 13: Debugging & Root Cause Analysis (45 minutes)

**Module:** 13 — Debugging  
**Duration:** 45 minutes (4 lessons)  
**Difficulty:** Intermediate  
**Prerequisites:** Modules 4-6, 12 (Database, Logic, Testing)  
**Learning Outcomes:**
- Can identify top 5 ShopBot bugs by pattern
- Can use debugger (pdb) to inspect code
- Can read stack traces bottom-to-top
- Can write tests to catch bugs before deployment

**Source Files:** `shopbot/db.py`, `shopbot/tools.py`, `shopbot/agent.py`

---

## Core Concepts

### Concept 1: Top 5 ShopBot Bugs - Patterns to Know

**What it is:** Common bugs in this architecture. Learn patterns so you recognize them in your code.

**Bug 1: No Session Validation**

```python
# WRONG - Attacker can use any user_id
def place_order(user_id, product_id, quantity):
    # No check that user_id belongs to this token!
    conn.execute("INSERT INTO orders (...) VALUES (?, ?, ?)",
                 (user_id, product_id, quantity))

# RIGHT - Validate session first
def place_order_tool(product_id, quantity, token):
    session = validate_session(token)  # ← Check token
    if not session:
        return {"success": False, "error": "unauthorized"}
    user_id = session["user_id"]  # ← From validated session only
    return place_order_service(user_id, product_id, quantity)
```

**Bug 2: Missing BEGIN IMMEDIATE (Race Condition)**

```python
# WRONG - Race condition!
stock = conn.execute("SELECT stock FROM products WHERE id=?").fetchone()[0]
if stock >= qty:
    conn.execute("UPDATE products SET stock = stock - ? WHERE id=?", (qty, pid))
# Between SELECT and UPDATE, another thread could order the same stock!

# RIGHT - Lock prevents race
conn.execute("BEGIN IMMEDIATE")  # ← Acquire lock
try:
    stock = conn.execute("SELECT stock FROM products WHERE id=?").fetchone()[0]
    if stock >= qty:
        conn.execute("UPDATE products SET stock = stock - ? WHERE id=?", (qty, pid))
    conn.commit()
except:
    conn.rollback()
```

**Bug 3: No Rollback (Partial Transaction)**

```python
# WRONG - Partial update on error
try:
    conn.execute("INSERT INTO orders (...)")
    conn.execute("UPDATE products SET stock = stock - ? WHERE id=?", (qty, pid))
    conn.commit()
except sqlite3.IntegrityError:
    pass  # ← Oops! If second query failed, first one still committed!

# RIGHT - Rollback on any error
try:
    conn.execute("BEGIN IMMEDIATE")
    conn.execute("INSERT INTO orders (...)")
    conn.execute("UPDATE products SET stock = stock - ? WHERE id=?", (qty, pid))
    conn.commit()
except sqlite3.IntegrityError:
    conn.rollback()  # ← Undo both queries
finally:
    conn.close()
```

**Bug 4: Connection Leak (Resource Exhaustion)**

```python
# WRONG - If exception occurs, connection never closes
conn = sqlite3.connect(DB_PATH)
cursor = conn.execute("SELECT * FROM users WHERE id=?", (user_id,))  # ← Could raise
row = cursor.fetchone()
conn.close()

# RIGHT - Finally ensures cleanup
try:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("SELECT * FROM users WHERE id=?", (user_id,))
    row = cursor.fetchone()
finally:
    conn.close()  # ← Always runs, even if exception
```

**Bug 5: Mocking the Code Under Test**

```python
# WRONG - Testing the mock, not the real code
@patch("shopbot.tools.place_order_service")  # ← Mocking your own function!
def test_place_order(mock_service):
    mock_service.return_value = {"success": True}
    result = place_order_wrapper()
    assert result["success"]  # ← Proves nothing, the mock always succeeds

# RIGHT - Mock external boundaries only
@patch("sqlite3.connect")  # ← Mock the boundary (database)
def test_place_order(mock_connect):
    mock_conn = MagicMock()
    mock_connect.return_value = mock_conn
    # Real place_order_wrapper() code runs
    # Real business logic tested
```

---

### Concept 2: Debugging Tools & Techniques

**What it is:** Tools to inspect running code and find the bug.

**pdb - Python Debugger:**

```python
# In code:
def place_order(user_id, product_id, quantity):
    breakpoint()  # ← Execution pauses here (Python 3.7+)
    # Or: import pdb; pdb.set_trace()
    
    # At the breakpoint, you can:
    # n        → next line
    # s        → step into function
    # c        → continue (exit debugger)
    # p var    → print variable value
    # pp var   → pretty-print (better format)
    # l        → list surrounding code
    # w        → show stack (where am I?)
    # h        → help
```

**pytest with -s (Show Print Output):**

```bash
# Add print() to code:
def place_order(...):
    print(f"DEBUG: stock = {stock}")  # ← Visible if you use -s
    print(f"DEBUG: quantity = {quantity}")

# Run with -s flag:
pytest tests/test_orders.py -s -v
# Output shows all print() statements
```

**sqlite3 CLI (Inspect Database):**

```bash
# Open database
sqlite3 ~/.shopbot/shopbot.db

# Look at data
> SELECT * FROM orders LIMIT 5;
> SELECT * FROM products;
> SELECT user_id, COUNT(*) FROM orders GROUP BY user_id;

# Inspect schema
> .schema orders
> .schema products

# Check constraints
> PRAGMA foreign_keys;
```

---

### Concept 3: Reading Stack Traces - Bottom-Up Analysis

**What it is:** When code crashes, the stack trace shows the call chain. Read from bottom-to-top to find the root cause.

**Real Example:**

```
Traceback (most recent call last):
  File "shopbot/main.py", line 42, in <module>
    cli()
  File "shopbot/main.py", line 38, in cli
    response = chat(token)
  File "shopbot/agent.py", line 150, in run_agent
    response = client.chat.completions.create(...)
  File "shopbot/agent.py", line 200, in run_agent
    result = dispatch_tool("place_order", args, user_id)
  File "shopbot/agent.py", line 225, in dispatch_tool
    return place_order_wrapper(product_id, quantity, user_id)
  File "shopbot/tools.py", line 95, in place_order_wrapper
    conn.execute("BEGIN IMMEDIATE")
sqlite3.OperationalError: database is locked
```

**Read bottom-to-top:**

1. **Root cause (BOTTOM):** `sqlite3.OperationalError: database is locked` at `shopbot/tools.py:95`
2. **Why:** Another transaction holds the lock (probably no BEGIN IMMEDIATE elsewhere)
3. **Who called it:** `place_order_wrapper()` at line 95
4. **Which tool:** `dispatch_tool("place_order", ...)` at line 225
5. **Which command:** `run_agent()` called at line 150

**Fix:** Check if another place_order is running without closing properly.

---

## How It Works

**Bug Hunt Workflow:**

```
1. Test fails or production bug reported
   → "Orders sometimes oversell"

2. Identify which of 5 bugs it probably is
   → "Race condition (Bug 2)"

3. Add breakpoint to suspicious code
   → breakpoint() at stock check

4. Run test with debugger
   → pytest tests/test_orders.py
   → At breakpoint, inspect variables

5. Write test that reproduces bug
   → def test_concurrent_orders_race()

6. Fix the code
   → Add BEGIN IMMEDIATE

7. Verify test passes
   → pytest tests/test_orders.py
```

---

## Common Pitfalls

### ✗ Mistake 1: Debugging with print() Only

**Wrong:** Scattered print() everywhere, hard to follow  
**Right:** Use pdb breakpoint() + debugger, cleaner output

### ✗ Mistake 2: Not Writing Test for Bug

**Wrong:** Fix code, but no test to catch it if regresses  
**Right:** Write test first, watch it fail, fix, watch it pass

### ✗ Mistake 3: Mocking Your Own Code

**Wrong:** Test passes even though logic is broken  
**Right:** Mock only at I/O boundaries

---

## Exercises

### Exercise 1: Find Bug in Code (5 min)

```python
def place_order(user_id, product_id, quantity):
    conn = sqlite3.connect(DB_PATH)
    stock = conn.execute("SELECT stock FROM products WHERE id=?").fetchone()[0]
    if stock >= quantity:
        conn.execute("UPDATE products SET stock = stock - ? WHERE id=?", 
                     (quantity, product_id))
        conn.execute("INSERT INTO orders (...) VALUES (...)")
    conn.commit()
    conn.close()
```

**Bugs:**
1. Missing `BEGIN IMMEDIATE` (race condition)
2. No `try/except/finally` (connection leak if exception)

### Exercise 2: Write Test to Catch Bug (5 min)

```python
def test_concurrent_orders_prevent_oversell():
    # Simulate 2 threads ordering simultaneously
    # Should prevent oversell (one should fail)
```

---

## Success Criteria

- [ ] Identify 5 common ShopBot bugs
- [ ] Use pdb to inspect variable values
- [ ] Read stack traces bottom-to-top
- [ ] Write test to reproduce bug
- [ ] Fix code, verify test passes

**If checked → You can debug like a pro**

---

## Takeaways

**3 things:**

1. **Top 5 bugs are patterns** → No session validation, race conditions, missing rollback, connection leaks, wrong mocking
2. **Use breakpoint() + debugger** → More powerful than print(), cleaner workflow
3. **Write test first, then fix** → Test catches regression, ensures fix is correct

**Next:** Beginner Path complete. Ready for Intermediate Path (advanced topics)

⏱️ **Time: 45 min**
