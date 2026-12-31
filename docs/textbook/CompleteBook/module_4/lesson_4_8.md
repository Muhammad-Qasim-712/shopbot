# Lesson 4.8: Data Migration Patterns

**Module:** 4 — Database Layer  
**Difficulty:** Advanced  
**Time:** 25 minutes  
**Prerequisites:** Lesson 4.1-4.7 (All prior database lessons)  
**Learning Outcomes:**
- Understand schema changes and migrations
- Know how to add/remove columns safely
- Recognize when migrations are needed

**Source Files:** `shopbot/db.py`, `shopbot/seed.py`

---

## Context & Prerequisites

### Why This Matters

As features evolve, schemas change (add columns, add tables, drop old columns). Migrations ensure schema changes work without data loss or downtime.

### What You Should Know First

- Lessons 4.1-4.7: All prior database topics

### Where This Fits in ShopBot

ShopBot's seed.py includes migration logic (idempotent schema initialization).

---

## Key Concepts

### Concept 1: Schema Evolution

**Example: Add ratings feature**

Old schema:
```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT,
    price REAL,
    stock_quantity INTEGER
);
```

New schema:
```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT,
    price REAL,
    stock_quantity INTEGER,
    average_rating REAL DEFAULT 0.0  -- NEW COLUMN
);

CREATE TABLE ratings (  -- NEW TABLE
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    product_id INTEGER,
    rating INTEGER
);
```

---

### Concept 2: Safe Migration Pattern

**Pattern: Add column with DEFAULT**

```python
def migrate_add_ratings(conn):
    """Add ratings feature (idempotent)."""
    c = conn.cursor()
    
    try:
        # Add column if it doesn't exist (will fail silently if already exists)
        c.execute("""
            ALTER TABLE products
            ADD COLUMN average_rating REAL DEFAULT 0.0
        """)
        print("✓ Added average_rating column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("✓ Column already exists (idempotent)")
        else:
            raise
    
    try:
        # Create ratings table if it doesn't exist
        c.execute("""
            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (product_id) REFERENCES products(id),
                UNIQUE (user_id, product_id)
            )
        """)
        print("✓ Created ratings table")
    except sqlite3.OperationalError as e:
        if "already exists" in str(e):
            print("✓ Table already exists (idempotent)")
        else:
            raise
    
    conn.commit()
```

**Key:**
- `DEFAULT` clause: Existing rows get default value
- `CREATE TABLE IF NOT EXISTS`: Idempotent (safe to run multiple times)
- `ALTER TABLE ADD COLUMN`: Fails if column exists (catch error)

---

### Concept 3: Idempotent Migrations

**Definition:** Safe to run multiple times (same result).

**Good (idempotent):**
```python
c.execute("CREATE TABLE IF NOT EXISTS users (...)")  # Run 100x, same result
c.execute("CREATE INDEX IF NOT EXISTS idx_name ON table(col)")  # Idempotent
```

**Bad (not idempotent):**
```python
c.execute("DROP TABLE users")  # Run twice, 2nd fails
c.execute("ALTER TABLE users ADD COLUMN age INT")  # Run twice, 2nd fails
```

**File:** `shopbot/db.py` (lines 156–250)

```python
def init_db(path=None):
    """Initialize database (idempotent)."""
    # Uses CREATE TABLE IF NOT EXISTS for all tables
    # Uses CREATE INDEX IF NOT EXISTS for all indexes
    # Can run multiple times without errors
```

---

## Hands-On: What To Do

### Exercise 1: Add Column Safely

**Goal:** Practice schema evolution.

**Steps:**

1. **Create initial schema:**
   ```python
   import sqlite3
   
   conn = sqlite3.connect("test.db")
   c = conn.cursor()
   c.execute("CREATE TABLE products (id INT, name TEXT)")
   c.execute("INSERT INTO products VALUES (1, 'Keyboard')")
   conn.commit()
   ```

2. **Add column:**
   ```python
   # First time: succeeds
   try:
       c.execute("ALTER TABLE products ADD COLUMN price REAL DEFAULT 0.0")
       conn.commit()
       print("✓ Added price column")
   except sqlite3.OperationalError as e:
       print(f"✗ Error: {e}")
   
   # Second time: fails (column exists)
   try:
       c.execute("ALTER TABLE products ADD COLUMN price REAL DEFAULT 0.0")
       conn.commit()
       print("✓ Added price column")
   except sqlite3.OperationalError as e:
       if "duplicate column" in str(e):
           print("✓ Column already exists (expected)")
       else:
           raise
   ```

3. **Verify:**
   ```python
   # Query should include new column
   result = c.execute("SELECT * FROM products").fetchone()
   print(f"Product: {result}")  # Should have id, name, price
   ```

**Check Your Understanding:**
- Did existing row get default price? (Hint: yes, 0.0)
- What error occurs adding same column twice? (Hint: "duplicate column name")

---

### Exercise 2: Write Idempotent Migration

**Goal:** Create a safe migration function.

**Steps:**

1. **Write migration:**
   ```python
   def add_column_safely(conn, table, column, definition):
       """Add column if it doesn't exist."""
       c = conn.cursor()
       try:
           c.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
           print(f"✓ Added {column} to {table}")
           conn.commit()
           return True
       except sqlite3.OperationalError as e:
           if "duplicate column" in str(e):
               print(f"✓ Column {column} already exists")
               return True
           else:
               print(f"✗ Error: {e}")
               return False
   ```

2. **Test:**
   ```python
   conn = sqlite3.connect("test.db")
   add_column_safely(conn, "products", "rating", "REAL DEFAULT 0.0")
   add_column_safely(conn, "products", "rating", "REAL DEFAULT 0.0")  # Run twice
   # Both should succeed
   ```

**Check Your Understanding:**
- Why parameterize table/column names? (Hint: reuse for any table/column)
- Is this production-safe? (Hint: yes, handles duplicate column)

---

### Exercise 3: Audit ShopBot Migrations

**Goal:** Verify seed.py is idempotent.

**Steps:**

1. **Run seed multiple times:**
   ```bash
   python -m shopbot.seed
   python -m shopbot.seed
   python -m shopbot.seed
   # All three should succeed with "already exists" messages
   ```

2. **Check data:**
   ```bash
   sqlite3 ~/.shopbot/shopbot.db "SELECT COUNT(*) FROM products;"
   # Should be same count each time (no duplicates)
   ```

**Check Your Understanding:**
- Is seed.py idempotent? (Hint: yes, uses CREATE TABLE IF NOT EXISTS)
- Can you run it multiple times? (Hint: yes, safe)

---

## Takeaways

**Remember:**
- Migration: Schema change (add table, column, index)
- Idempotent: Safe to run multiple times (same result)
- Pattern: Use IF NOT EXISTS, catch duplicate errors
- Default values: Protect existing rows from NULL
- Incremental: Small migrations easier to debug than massive rewrites

**Avoid:**
- Migrations without defaults (leaves NULL values)
- Non-idempotent migrations (break on re-run)
- Dropping columns without backup (data loss)
- Large migrations (hard to debug, risky)

**Next:** [Lesson 5.1: User Registration & Password Hashing](../module_5/lesson_5_1.md) (Module 5)

---

**Meta:** Migrations are invisible infrastructure until you need them. When you do, having idempotent, well-tested migrations saves hours of debugging.

---

## Module 4 Complete ✅

You now understand:
- ✓ SQLite basics & schema design
- ✓ Connection management & WAL mode
- ✓ Raw SQL & parameterization
- ✓ Transactions & ACID
- ✓ Concurrent access & locks
- ✓ Indexes & optimization
- ✓ Error handling & rollback
- ✓ Data migrations

**Ready for:** Module 5 (Authentication & Sessions) or any other module
