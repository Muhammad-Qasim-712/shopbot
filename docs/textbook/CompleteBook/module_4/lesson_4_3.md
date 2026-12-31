# Lesson 4.3: Raw SQL Queries & Parameterization

**Module:** 4 — Database Layer  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 4.1-4.2 (SQLite Basics, Connection Management)  
**Learning Outcomes:**
- Write raw SQL queries in Python
- Understand SQL injection and parameterized queries
- Recognize unsafe vs. safe SQL patterns

**Source Files:** `shopbot/db.py` (lines 100–200)

---

## Context & Prerequisites

### Why This Matters

Raw SQL is powerful but dangerous. SQL injection (embedding untrusted input in queries) enables attackers to read/modify/delete data. Parameterized queries prevent this.

### What You Should Know First

- Lesson 4.1: SQLite basics
- Lesson 4.2: Connection management

### Where This Fits in ShopBot

Every database operation uses parameterized queries to prevent injection.

---

## Key Concepts

### Concept 1: SQL Injection Vulnerability

**Unsafe (WRONG):**
```python
# ✗ DANGEROUS: String concatenation
username = input("Enter username: ")  # User enters: admin' OR '1'='1
query = f"SELECT * FROM users WHERE username = '{username}'"
# Actual query: SELECT * FROM users WHERE username = 'admin' OR '1'='1'
# Returns ALL users (not just the one requested)!
```

**Safe (RIGHT):**
```python
# ✓ SAFE: Parameterized query
username = input("Enter username: ")
query = "SELECT * FROM users WHERE username = ?"
c.execute(query, (username,))  # SQL treats input as literal string, not code
# Even if username = "admin' OR '1'='1'", it's searched as a literal
```

---

### Concept 2: Parameterized Queries

**Pattern:**
```python
# Use ? placeholders for values
query = "SELECT * FROM users WHERE username = ? AND created_at > ?"
c.execute(query, (username, cutoff_date))

# Multiple rows
query = "INSERT INTO products (name, price) VALUES (?, ?)"
products = [("Keyboard", 99.99), ("Mouse", 29.99)]
c.executemany(query, products)

# Get results
rows = c.fetchall()
row = c.fetchone()
```

**Key:** Separate SQL structure from data.

---

### Concept 3: ShopBot Query Examples

**File:** `shopbot/db.py` (lines 130–180)

```python
def fetch_user_by_username(username: str) -> dict | None:
    """Fetch user by username."""
    c = get_connection().cursor()
    row = c.execute(
        "SELECT * FROM users WHERE username = ?",  # Placeholder
        (username,)  # Parameter (tuple!)
    ).fetchone()
    return dict(row) if row else None

def insert_order(user_id: int, product_id: int, quantity: int) -> int:
    """Insert order and return order_id."""
    c = get_connection().cursor()
    c.execute(
        "INSERT INTO orders (user_id, product_id, quantity) VALUES (?, ?, ?)",
        (user_id, product_id, quantity)
    )
    conn.commit()
    return c.lastrowid

def update_stock(product_id: int, delta: int) -> None:
    """Update product stock by delta (negative = sold)."""
    c = get_connection().cursor()
    c.execute(
        "UPDATE products SET stock_quantity = stock_quantity + ? WHERE id = ?",
        (delta, product_id)
    )
    conn.commit()
```

**Key points:**
- Always use `?` for placeholders
- Parameters as tuple: `(value,)` not just `value`
- No string concatenation ever

---

## Hands-On: What To Do

### Exercise 1: Exploit Unsafe SQL

**Goal:** See how SQL injection works.

**Steps:**

1. **Create unsafe function:**
   ```python
   import sqlite3
   conn = sqlite3.connect(":memory:")
   c = conn.cursor()
   c.execute("CREATE TABLE users (id INT, username TEXT)")
   c.execute("INSERT INTO users VALUES (1, 'alice')")
   conn.commit()
   
   # Unsafe query
   username = "alice' OR '1'='1"
   query = f"SELECT * FROM users WHERE username = '{username}'"
   print(f"Query: {query}")
   
   result = c.execute(query).fetchall()
   print(f"Result: {result}")  # Returns all users!
   ```

2. **Run it:** See how `'1'='1'` bypasses authentication

3. **Fix with parameterization:**
   ```python
   # Safe query
   query = "SELECT * FROM users WHERE username = ?"
   result = c.execute(query, (username,)).fetchall()
   print(f"Result: {result}")  # Returns nothing (username is literal)
   ```

**Check Your Understanding:**
- How did injection work? (Hint: `'1'='1'` made condition always true)
- Why does parameterization prevent it? (Hint: input treated as data, not SQL code)

---

### Exercise 2: Use Parameterized Queries

**Goal:** Practice safe SQL.

**Steps:**

1. **Write safe insert:**
   ```python
   import sqlite3
   conn = sqlite3.connect(":memory:")
   c = conn.cursor()
   c.execute("CREATE TABLE products (id INT, name TEXT, price REAL)")
   
   # Safe: Use parameters
   products = [
       ("Keyboard", 99.99),
       ("Mouse", 29.99),
       ("Monitor", 299.99)
   ]
   c.executemany(
       "INSERT INTO products (name, price) VALUES (?, ?)",
       products
   )
   conn.commit()
   
   # Query
   results = c.execute("SELECT * FROM products WHERE price > ?", (50,)).fetchall()
   print(f"Expensive products: {results}")
   ```

2. **Run it:** Observe parameterized inserts work

**Check Your Understanding:**
- What does `executemany` do? (Hint: insert multiple rows with same query)
- How many parameters for products? (Hint: 2 per product)

---

### Exercise 3: Audit ShopBot Queries

**Goal:** Verify all queries are safe.

**Steps:**

1. **Search for unsafe patterns:**
   ```bash
   grep -n "f\"SELECT\|f'SELECT\|format.*SELECT" shopbot/db.py
   ```
   (Should find nothing—all queries safe)

2. **Verify parameterization:**
   ```bash
   grep -n "execute.*?" shopbot/db.py | head -5
   ```
   (Should find `?` placeholders)

**Check Your Understanding:**
- Are all ShopBot queries parameterized? (Hint: yes)
- Could you add unsafe queries by accident? (Hint: yes, watch for f-strings and .format())

---

## Takeaways

**Remember:**
- Always use parameterized queries (`?` placeholders)
- Never concatenate user input into SQL
- Parameters as tuples: `(value,)` not `value`
- SQL injection is real; parameterization is the defense

**Avoid:**
- F-strings in SQL: `f"WHERE id = {user_id}"` ✗
- .format() in SQL: `"WHERE id = {}".format(id)` ✗
- String concatenation: `"WHERE id = " + str(id)` ✗

**Next:** [Lesson 4.4: Transactions & ACID](lesson_4_4.md)

---

**Meta:** Parameterized queries are non-negotiable. Every SQL call must use them. This is one area where paranoia is justified.
