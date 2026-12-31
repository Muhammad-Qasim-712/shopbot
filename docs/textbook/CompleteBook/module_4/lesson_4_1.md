# Lesson 4.1: SQLite Basics & Schema Design

**Module:** 4 — Database Layer  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 0.2 (Environment Setup), Lesson 3.2 (config.py)  
**Learning Outcomes:**
- Understand SQLite and when to use it
- Design relational schemas (tables, columns, constraints)
- Recognize ShopBot's schema design

**Source Files:** `shopbot/db.py` (lines 156–250), `shopbot/config.py`

---

## Context & Prerequisites

### Why This Matters

SQLite is a full SQL database in a single file. Understanding schema design (tables, columns, primary/foreign keys, constraints) teaches relational database fundamentals.

### What You Should Know First

- Lesson 0.2: Environment setup
- Lesson 3.2: config.py

### Where This Fits in ShopBot

ShopBot uses SQLite for user accounts, products, orders, sessions. Schema design enables consistent data and prevents invalid states.

---

## Key Concepts

### Concept 1: SQLite (Not PostgreSQL)

**When to use SQLite:**
- Single-user or low-concurrency (dev, testing, small prod)
- No server setup needed
- Single file (easy to backup, move)
- Sufficient for <1M rows

**When to switch to PostgreSQL:**
- Multi-process concurrent writes
- High availability needs
- >10M rows (performance)
- Team collaboration

**ShopBot's choice:** SQLite (educational, no setup burden, teaches real SQL).

---

### Concept 2: Tables & Columns

**File:** `shopbot/db.py` (lines 156–200)

```python
def init_db(path=None):
    """Initialize database with schema."""
    db_path = path or DB_PATH
    conn = sqlite3.connect(str(db_path))
    c = conn.cursor()
    
    # Users table
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Products table
    c.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            price REAL NOT NULL,
            stock_quantity INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Orders table
    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)
    
    conn.commit()
    conn.close()
```

**Key features:**
- `PRIMARY KEY AUTOINCREMENT`: Unique ID per row
- `UNIQUE NOT NULL`: No duplicates, required field
- `DEFAULT`: Auto-fill if not provided
- `FOREIGN KEY`: Enforces referential integrity

---

### Concept 3: Constraints Prevent Invalid Data

**Without constraints:**
```sql
INSERT INTO orders (user_id, product_id, quantity)
VALUES (999, 999, -1);  -- Invalid! User/product don't exist, negative qty
```

**With constraints:**
```sql
-- FOREIGN KEY: user_id must reference real user
-- FOREIGN KEY: product_id must reference real product
-- CHECK (quantity > 0): Quantity must be positive (if added)

INSERT INTO orders (user_id, product_id, quantity)
VALUES (999, 999, -1);  -- ERROR: Constraint violation!
```

**Benefit:** Database prevents invalid states, not app logic.

---

## Hands-On: What To Do

### Exercise 1: Inspect ShopBot Schema

**Goal:** See actual schema.

**Steps:**

1. **Open SQLite shell:**
   ```bash
   sqlite3 ~/.shopbot/shopbot.db
   ```

2. **List tables:**
   ```sql
   .tables
   ```

3. **Inspect users table:**
   ```sql
   .schema users
   ```

4. **Exit:**
   ```sql
   .exit
   ```

**Check Your Understanding:**
- What columns does `users` table have? (Hint: id, username, password_hash, created_at)
- Which columns are required? (Hint: all except created_at has DEFAULT)

---

### Exercise 2: Add a Constraint (Practice)

**Goal:** Understand constraints in action.

**Scenario:** Add `CHECK (quantity > 0)` to orders table.

**Steps:**

1. **Create test DB:**
   ```bash
   sqlite3 test.db
   ```

2. **Create table WITH constraint:**
   ```sql
   CREATE TABLE test_orders (
       id INTEGER PRIMARY KEY,
       quantity INTEGER NOT NULL CHECK (quantity > 0)
   );
   ```

3. **Try valid insert:**
   ```sql
   INSERT INTO test_orders (quantity) VALUES (5);  -- Works
   ```

4. **Try invalid insert:**
   ```sql
   INSERT INTO test_orders (quantity) VALUES (-1);  -- ERROR
   ```

5. **Exit:**
   ```sql
   .exit
   ```

**Check Your Understanding:**
- Did constraint prevent negative quantity? (Hint: yes)
- Where is the check enforced? (Hint: database, not application code)

---

### Exercise 3: Design Schema for New Feature

**Goal:** Practice schema design.

**Scenario:** Add "product ratings" feature.

**Think through:**
- What table(s) needed?
- What columns?
- What constraints?
- Foreign keys?

**Solution:**
```sql
CREATE TABLE ratings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id),
    UNIQUE (user_id, product_id)  -- One rating per user per product
);
```

---

## Takeaways

**Remember:**
- SQLite: single file, no server, good for dev/test/small prod
- Tables organize data; columns define structure
- PRIMARY KEY: unique ID per row
- FOREIGN KEY: enforces referential integrity
- UNIQUE/NOT NULL/DEFAULT: constraints prevent invalid data
- Design schema to make invalid states impossible

**Avoid:**
- Missing FOREIGN KEY constraints (orphan rows)
- No CHECK constraints (invalid data enters DB)
- Nullable columns for required fields (NULL handling is messy)

**Next:** [Lesson 4.2: Connection Management & WAL Mode](lesson_4_2.md)

---

**Meta:** Good schema design makes the app easier to test and debug. Bad schema leads to data corruption and cascading bugs.
