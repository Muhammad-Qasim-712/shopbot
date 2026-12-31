# Module 4: Database & Transactions (90 minutes)

**Module:** 4 — Database Layer  
**Duration:** 90 minutes (6 lessons compressed)  
**Difficulty:** Intermediate  
**Prerequisites:** Module 0 (Setup), Module 1 (Architecture)  
**Learning Outcomes:**
- Can design SQLite schema with constraints and foreign keys
- Can write parameterized queries to prevent SQL injection
- Can implement transactions with BEGIN IMMEDIATE
- Can explain how ACID guarantees prevent race conditions
- Can handle database errors and rollback safely

**Source Files:** `shopbot/db.py` (lines 30-250), `shopbot/config.py` (DB_PATH), CLAUDE.md (Section 3.4-3.5)

---

## Core Concepts

### Concept 1: SQLite Schema Design - Tables, Columns, Constraints

**What it is:** A schema defines the structure of your database—what tables exist, what columns they have, what data types are allowed, and what constraints enforce data validity.

**Why it matters:** A good schema prevents invalid data from ever entering the database. Constraints catch errors at the database layer, not in application code.

**Visual - ShopBot's Schema:**

```
┌─────────────────────────────────┐
│ users table                     │
├─────────────────────────────────┤
│ id (PRIMARY KEY)                │ Unique identifier, auto-increment
│ username (TEXT UNIQUE NOT NULL) │ Must be unique, cannot be empty
│ password_hash (TEXT NOT NULL)   │ Never plain password!
│ created_at (TIMESTAMP)          │ When user registered
└─────────────────────────────────┘
         ↓ Foreign Key
┌─────────────────────────────────┐
│ sessions table                  │
├─────────────────────────────────┤
│ token (TEXT PRIMARY KEY)        │ UUID4 session identifier
│ user_id (INTEGER NOT NULL)      │ References users.id
│ created_at (TIMESTAMP)          │ Session start time
│ expires_at (TIMESTAMP)          │ Session end time
└─────────────────────────────────┘

┌─────────────────────────────────┐
│ products table                  │
├─────────────────────────────────┤
│ id (PRIMARY KEY)                │ Unique product ID
│ name (TEXT NOT NULL)            │ Product name
│ price (REAL NOT NULL)           │ Product price
│ stock_quantity (INTEGER ≥ 0)    │ CHECK constraint ensures valid stock
│ created_at (TIMESTAMP)          │ When product added
└─────────────────────────────────┘
         ↓ Foreign Key
┌─────────────────────────────────┐
│ orders table                    │
├─────────────────────────────────┤
│ id (PRIMARY KEY)                │ Unique order ID
│ user_id (FOREIGN KEY)           │ References users.id
│ product_id (FOREIGN KEY)        │ References products.id
│ quantity (INTEGER > 0)          │ CHECK constraint (min 1)
│ created_at (TIMESTAMP)          │ When order placed
└─────────────────────────────────┘
```

**Real Schema Code:**

```python
# File: shopbot/db.py (lines 30-120)
def init_db(path=None):
    """Initialize SQLite database with schema."""
    db_path = path or DB_PATH
    conn = sqlite3.connect(str(db_path))
    c = conn.cursor()
    
    # Users table - CONSTRAINT: username must be unique
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Products table - CONSTRAINT: stock cannot be negative
    c.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            stock_quantity INTEGER NOT NULL DEFAULT 0 CHECK (stock_quantity >= 0),
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Orders table - CONSTRAINTS: quantity > 0, foreign keys
    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)
    
    conn.commit()
    conn.close()
```

**Key Points:**
- `PRIMARY KEY` = unique identifier, used for lookups
- `UNIQUE` = only one row can have this value
- `NOT NULL` = value is required (can't be empty)
- `CHECK (stock >= 0)` = database enforces minimum value
- `FOREIGN KEY` = links to another table, ensures referential integrity

---

### Concept 2: Parameterized Queries - Preventing SQL Injection

**What it is:** A parameterized query separates SQL code from data. You provide a query template with placeholders, then supply data separately.

**Why it matters:** SQL injection is a critical security vulnerability. Parameterized queries make injection impossible because data is never concatenated into SQL strings.

**The Vulnerability - SQL Injection:**

```python
# File: VULNERABLE CODE (DO NOT USE)

# Attacker-controlled input
username = "admin' --"  # Two dashes comment out rest of query

# WRONG: String concatenation
query = f"SELECT * FROM users WHERE username = '{username}'"
# Becomes: SELECT * FROM users WHERE username = 'admin' --'
#          ↑ This selects admin without checking password!

cursor.execute(query)
# Result: Attacker logs in as admin without password
```

**The Fix - Parameterized Queries:**

```python
# File: shopbot/db.py (lines 150-180)

# SAFE: Parameterized query
username = "admin' --"  # Attacker's input

cursor.execute(
    "SELECT * FROM users WHERE username = ?",
    (username,)  # Data supplied separately
)
# SQLite treats username as DATA, not SQL code
# Becomes: SELECT * FROM users WHERE username = ?
#          with parameter: "admin' --"
# Result: No match found (attacker blocked)
```

**Real Code Examples:**

```python
# WRONG - String concatenation (SQL injection)
user_id = 1
cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")

# RIGHT - Parameterized query
user_id = 1
cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))

# WRONG - Multiple values with f-string
product_id = 5
quantity = 10
cursor.execute(f"UPDATE products SET stock = stock - {quantity} WHERE id = {product_id}")

# RIGHT - Multiple parameters
product_id = 5
quantity = 10
cursor.execute(
    "UPDATE products SET stock_quantity = stock_quantity - ? WHERE id = ?",
    (quantity, product_id)
)
```

**Key Points:**
- Always use `?` as placeholder for values
- Pass data as tuple: `(value1, value2, ...)`
- SQLite treats data as data, never as SQL code
- This is the ONLY safe way to query with user input

---

### Concept 3: Transactions with BEGIN IMMEDIATE - Preventing Race Conditions

**What it is:** A transaction groups multiple SQL statements into an atomic unit: either ALL execute and commit, or NONE execute (all rollback).

**Why it matters:** Without transactions, concurrent operations can see inconsistent data. With `BEGIN IMMEDIATE`, only one transaction can execute at a time, preventing race conditions like overselling inventory.

**The Race Condition Problem:**

```
WITHOUT BEGIN IMMEDIATE:

Timeline:
10:00:00.001  Thread 1: SELECT stock FROM products WHERE id=1
              Result: stock = 10 units
10:00:00.002  Thread 2: SELECT stock FROM products WHERE id=1
              Result: stock = 10 units  ← BOTH see same value!
10:00:00.003  Thread 1: UPDATE products SET stock = 10 - 5 WHERE id=1
              New stock = 5
10:00:00.004  Thread 2: UPDATE products SET stock = 10 - 8 WHERE id=1
              New stock = 2  ← WRONG! Should be 2-5=-3 (invalid!)

Problem: Both threads read old value before either wrote new value
Result: Stock oversold (can't fulfill orders)
```

**The Solution - BEGIN IMMEDIATE:**

```
WITH BEGIN IMMEDIATE:

Timeline:
10:00:00.001  Thread 1: BEGIN IMMEDIATE
              Database locked for Thread 1 only
10:00:00.002  Thread 1: SELECT stock FROM products WHERE id=1
              Result: stock = 10 units
10:00:00.003  Thread 1: UPDATE products SET stock = 10 - 5 WHERE id=1
              New stock = 5
10:00:00.004  Thread 1: COMMIT
              Lock released
10:00:00.005  Thread 2: BEGIN IMMEDIATE
              (Was waiting, now gets lock)
10:00:00.006  Thread 2: SELECT stock FROM products WHERE id=1
              Result: stock = 5  ← Sees updated value!
10:00:00.007  Thread 2: UPDATE products SET stock = 5 - 8 WHERE id=1
              Would be negative... hits CHECK constraint
10:00:00.008  Thread 2: ROLLBACK
              Transaction failed, stock unchanged

Result: Second order correctly rejected (stock = 5, need 8)
```

**Real Transaction Code:**

```python
# File: shopbot/db.py (lines 200-240)
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Place order with transaction safety."""
    conn = sqlite3.connect(DB_PATH)
    try:
        # Step 1: Lock database (no other transactions can execute)
        conn.execute("BEGIN IMMEDIATE")
        
        # Step 2: Check stock (under lock)
        cursor = conn.execute(
            "SELECT stock_quantity FROM products WHERE id = ?",
            (product_id,)
        )
        row = cursor.fetchone()
        if not row:
            return {"success": False, "error": "product not found"}
        
        stock = row[0]
        if stock < quantity:
            return {"success": False, "error": "insufficient stock"}
        
        # Step 3: Execute writes (under lock)
        conn.execute(
            "UPDATE products SET stock_quantity = stock_quantity - ? WHERE id = ?",
            (quantity, product_id)
        )
        conn.execute(
            "INSERT INTO orders (user_id, product_id, quantity) VALUES (?, ?, ?)",
            (user_id, product_id, quantity)
        )
        
        # Step 4: Commit (all changes or none)
        conn.commit()
        return {"success": True}
    
    except sqlite3.IntegrityError as e:
        # Database constraint violated (e.g., invalid product_id)
        conn.rollback()  # Undo all changes
        return {"success": False, "error": f"database constraint: {e}"}
    
    finally:
        conn.close()  # Always cleanup, even if error
```

**Key Points:**
- `BEGIN IMMEDIATE` = lock database immediately
- All reads and writes happen under the lock
- `COMMIT` = save all changes (atomic)
- `ROLLBACK` = undo all changes if error
- `finally: conn.close()` = cleanup even if exception

---

## How It Works in ShopBot

### Pattern 1: Safe Query Execution

**Scenario:** User tries to log in. Fetch their password hash safely.

```python
# File: shopbot/db.py (lines 140-160)
def fetch_user_by_username(username: str) -> dict | None:
    """Fetch user safely using parameterized query."""
    conn = sqlite3.connect(DB_PATH)
    try:
        # Parameterized: username is DATA, not SQL
        cursor = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,)  # Separate parameter
        )
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "id": row[0],
            "username": row[1],
            "password_hash": row[2]
        }
    finally:
        conn.close()

# Usage in Layer 3 (auth.py):
# File: shopbot/auth.py (lines 50-70)
def login_user(username: str, password: str) -> dict:
    """Authenticate user."""
    user = fetch_user_by_username(username)  # Safe query
    if not user:
        return {"success": False, "error": "invalid credentials"}
    
    # bcrypt checks password against hash
    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return {"success": False, "error": "invalid credentials"}
    
    # Create session
    token = str(uuid.uuid4())
    insert_session(token, user["id"])
    return {"success": True, "token": token}
```

---

### Pattern 2: Race Condition Prevention

**Scenario:** Two users try to buy the last widget simultaneously.

```python
# File: shopbot/db.py (lines 200-250)
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Place order safely under transaction lock."""
    conn = sqlite3.connect(DB_PATH)
    try:
        # Lock: only one transaction can run
        conn.execute("BEGIN IMMEDIATE")
        
        # Read and validate under lock
        cursor = conn.execute(
            "SELECT stock_quantity FROM products WHERE id = ?",
            (product_id,)
        )
        stock = cursor.fetchone()[0]
        
        if stock < quantity:
            # Still under lock, prevents other reads
            return {"success": False, "error": "insufficient stock"}
        
        # Write updates under lock
        conn.execute(
            "UPDATE products SET stock_quantity = stock_quantity - ? WHERE id = ?",
            (quantity, product_id)
        )
        conn.execute(
            "INSERT INTO orders (user_id, product_id, quantity, status) VALUES (?, ?, ?, 'pending')",
            (user_id, product_id, quantity)
        )
        
        # Commit: all changes persist
        conn.commit()
        
        return {"success": True, "order_id": cursor.lastrowid}
    
    except sqlite3.IntegrityError:
        # Foreign key failed or constraint violated
        conn.rollback()
        return {"success": False, "error": "order failed"}
    
    finally:
        conn.close()

# Result: No overselling possible
# Thread 1: Gets lock, reads stock=10, order qty=5, stock becomes 5
# Thread 2: Waits for lock, then reads stock=5, order qty=8 → fails (insufficient)
```

---

## Common Pitfalls to Avoid

### ✗ Mistake 1: Using String Concatenation (SQL Injection)

**What happens:**
- When: You build queries with f-strings or `+` operators
- Result: Attacker can inject SQL code
- Why: SQL code and data are mixed, attacker can provide `' OR 1=1` as username

**The wrong way:**
```python
# WRONG - SQL Injection vulnerability
username = input("Username: ")  # User enters: admin' --
query = f"SELECT * FROM users WHERE username = '{username}'"
# Becomes: SELECT * FROM users WHERE username = 'admin' --'
# The -- comments out rest of query! Login succeeds without password!
cursor.execute(query)
```

**The right way:**
```python
# RIGHT - Parameterized query (safe)
username = input("Username: ")  # User enters: admin' --
cursor.execute(
    "SELECT * FROM users WHERE username = ?",
    (username,)  # Treated as data, not code
)
# Attacker's input is harmless data, not executed as SQL
```

**Why it matters:** SQL injection can expose entire database. It's in OWASP Top 10 for a reason.

---

### ✗ Mistake 2: Forgetting BEGIN IMMEDIATE (Race Conditions)

**What happens:**
- When: You check stock then update without locking
- Result: Two users can buy from same stock (oversell)
- Why: No lock means operations aren't atomic

**The wrong way:**
```python
# WRONG - No transaction, race condition possible
def place_order_bad(user_id, product_id, quantity):
    cursor.execute("SELECT stock_quantity FROM products WHERE id = ?", (product_id,))
    stock = cursor.fetchone()[0]
    
    # ← VULNERABILITY: Another thread can modify stock here!
    
    if stock < quantity:
        return {"success": False}
    
    # ← Stock might have changed! Could oversell!
    cursor.execute("UPDATE products SET stock_quantity = stock_quantity - ? WHERE id = ?",
                  (quantity, product_id))
    conn.commit()
```

**The right way:**
```python
# RIGHT - BEGIN IMMEDIATE ensures atomicity
def place_order_safe(user_id, product_id, quantity):
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("BEGIN IMMEDIATE")  # Lock first!
        
        cursor = conn.execute("SELECT stock_quantity FROM products WHERE id = ?", (product_id,))
        stock = cursor.fetchone()[0]
        
        # Now we have lock, no other thread can modify
        
        if stock < quantity:
            conn.rollback()
            return {"success": False}
        
        # Update under lock - atomic
        cursor.execute("UPDATE products SET stock_quantity = stock_quantity - ? WHERE id = ?",
                      (quantity, product_id))
        conn.commit()
```

**Why it matters:** Overselling breaks the business. Inventory becomes negative, can't fulfill orders.

---

### ✗ Mistake 3: Forgetting to Close Connection (Resource Leak)

**What happens:**
- When: You don't call `conn.close()` or use `finally`
- Result: Connections pile up, database gets locked
- Why: SQLite connections are limited resources

**The wrong way:**
```python
# WRONG - No cleanup
def get_user(user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    return user
    # conn.close() is MISSING! Connection stays open!

# Call this 1000 times → database becomes unresponsive
for i in range(1000):
    get_user(i)  # Leaks 1000 connections
```

**The right way:**
```python
# RIGHT - Always close in finally
def get_user(user_id):
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = cursor.fetchone()
        return user
    finally:
        conn.close()  # Guaranteed cleanup, even if exception

# Or use context manager (if using newer Python):
def get_user_modern(user_id):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return cursor.fetchone()
    # conn closes automatically
```

**Why it matters:** Resource leaks slowly degrade the system until it stops working.

---

## Hands-On Exercises

### Exercise 1: Write a Parameterized Query (5 minutes)

**Goal:** Practice safe database queries

**Task:**
1. Open `shopbot/db.py`
2. Find a function that uses `cursor.execute()`
3. Check: Does it use `?` placeholders or f-strings?
4. If it uses f-strings, rewrite it with parameterized query
5. Run `pytest tests/test_db.py` to verify it still works

**Example:** Rewrite this query:
```python
# WRONG
cursor.execute(f"SELECT * FROM orders WHERE user_id = {user_id}")

# RIGHT
cursor.execute("SELECT * FROM orders WHERE user_id = ?", (user_id,))
```

**Verify your understanding:**
- [ ] Can you explain why `?` is safer than f-strings?
- [ ] Can you identify SQL injection attempts?
- [ ] Can you rewrite any f-string query as parameterized?

---

### Exercise 2: Implement a Safe Transaction (5 minutes)

**Goal:** Practice transaction safety

**Task:**
1. Write a function `transfer_inventory(from_product_id, to_product_id, quantity)`
2. Must move quantity from one product to another atomically
3. Must use `BEGIN IMMEDIATE` to prevent race conditions
4. Must handle errors with rollback
5. Test with: `from_product_id=1, to_product_id=2, quantity=5`

**Expected behavior:**
```
Before: product 1 stock = 10, product 2 stock = 20
Call: transfer_inventory(1, 2, 5)
After: product 1 stock = 5, product 2 stock = 25
```

**Verify your understanding:**
- [ ] Did you use `BEGIN IMMEDIATE`?
- [ ] Did you use `try/except/finally` for cleanup?
- [ ] Did you rollback on error?
- [ ] Does test pass without overselling?

---

## Success Criteria

After this module, you should be able to:

- [ ] Design a schema with tables, columns, constraints, foreign keys
- [ ] Write parameterized queries (never SQL injection)
- [ ] Implement transactions with BEGIN IMMEDIATE
- [ ] Explain why transactions prevent race conditions
- [ ] Handle database errors and rollback safely
- [ ] Always close connections (finally block or context manager)

**If you can check all boxes → You can write safe database code.**

---

## Takeaways

**Remember these 3 things:**

1. **Parameterized queries are non-negotiable** → Always use `?` placeholders. String concatenation = SQL injection vulnerability.

2. **BEGIN IMMEDIATE prevents overselling** → Without the lock, two concurrent orders can both read old stock and both succeed. With the lock, only one transaction executes at a time.

3. **Transactions are atomic (all or nothing)** → If ANY statement fails, rollback undoes everything. This prevents partial orders that corrupt inventory.

**Next module builds on:** Module 5 (Authentication) uses these database functions to safely store and retrieve user credentials.

⏱️ **Time: 90 min**
