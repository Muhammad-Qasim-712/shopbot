# Lesson 4.2: Connection Management & WAL Mode

**Module:** 4 — Database Layer  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 4.1 (SQLite Basics)  
**Learning Outcomes:**
- Understand SQLite connections and lifecycle
- Know what WAL mode is and why ShopBot uses it
- Recognize connection pooling patterns

**Source Files:** `shopbot/db.py` (lines 1–60)

---

## Context & Prerequisites

### Why This Matters

Connection management affects concurrency, performance, and resource usage. WAL (Write-Ahead Logging) mode enables better concurrency than default SQLite.

### What You Should Know First

- Lesson 4.1: SQLite basics

### Where This Fits in ShopBot

ShopBot opens/closes connections per operation. WAL mode prevents "database is locked" errors.

---

## Key Concepts

### Concept 1: SQLite Connections

**Connection lifecycle:**
```python
conn = sqlite3.connect("db.db")  # Open connection
c = conn.cursor()                # Create cursor
c.execute("SELECT ...")          # Execute query
result = c.fetchall()            # Get result
conn.commit()                     # Commit transaction
conn.close()                      # Close connection
```

**Key points:**
- Each connection is independent
- Cursor executes queries
- Transaction groups operations (all-or-nothing)
- Must close to free resources

---

### Concept 2: WAL Mode (Write-Ahead Logging)

**Default mode:** SQLite locks DB during writes (no reads while writing).

**WAL mode:** Separate log file enables concurrent reads + writes.

**File:** `shopbot/db.py` (lines 40–50)

```python
def _enable_wal_mode(conn):
    """Enable WAL mode for better concurrency."""
    conn.execute("PRAGMA journal_mode = WAL")
```

**Why?**
- Readers don't block writers
- Writers don't block readers
- Only one writer at a time (acceptable for ShopBot)

**Trade-off:** Extra files (.db-wal, .db-shm), slightly slower for single-user.

---

### Concept 3: Connection Pooling Pattern

**File:** `shopbot/db.py` (lines 63–85)

```python
def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Get SQLite connection."""
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row  # Return dicts not tuples
    _enable_wal_mode(conn)
    return conn

def _ensure_conn(conn=None) -> tuple[sqlite3.Cursor, bool]:
    """Get or create connection. Returns (cursor, is_owned)."""
    if conn is None:
        conn = get_connection()
        owned = True
    else:
        owned = False
    return conn, owned
```

**Pattern:**
- If caller provides connection: use it, don't close
- If caller doesn't: create new, must close

**Benefit:** Functions work with external transactions or standalone.

---

## Hands-On: What To Do

### Exercise 1: Enable WAL Mode

**Goal:** See WAL in action.

**Steps:**

1. **Create test DB:**
   ```bash
   sqlite3 test.db "PRAGMA journal_mode = WAL;"
   ```

2. **List files:**
   ```bash
   ls -la test.db*
   ```
   (Should show: test.db, test.db-wal, test.db-shm)

3. **Query in Python:**
   ```python
   import sqlite3
   conn = sqlite3.connect("test.db")
   mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
   print(f"Journal mode: {mode}")  # Should be: wal
   ```

**Check Your Understanding:**
- What does WAL stand for? (Hint: Write-Ahead Logging)
- Why are there 3 files? (Hint: db, log, shared memory)

---

### Exercise 2: Test Connection Lifecycle

**Goal:** See open/close pattern.

**Steps:**

1. **Create test script:**
   ```python
   import sqlite3
   
   conn = sqlite3.connect("test.db")
   c = conn.cursor()
   c.execute("CREATE TABLE IF NOT EXISTS test (id INTEGER)")
   c.execute("INSERT INTO test VALUES (1)")
   conn.commit()
   conn.close()
   
   print("✓ Connection opened, used, closed")
   ```

2. **Run it:**
   ```bash
   python test_conn.py
   ```

**Check Your Understanding:**
- When is data written? (Hint: on commit())
- What happens if you forget close()? (Hint: resource leak)

---

## Takeaways

**Remember:**
- Connection: Open → Execute → Commit/Rollback → Close
- WAL mode: Enables concurrent reads + writes
- Connection pattern: Create if needed, pass as parameter for reuse
- row_factory=sqlite3.Row: Return dicts not tuples

**Avoid:**
- Forgetting to close connections
- Not committing transactions
- Sharing connections across threads (not thread-safe)

**Next:** [Lesson 4.3: Raw SQL Queries & Parameterization](lesson_4_3.md)

---

**Meta:** SQLite connections are lightweight compared to PostgreSQL. Open a new one per operation; don't pool. This simplicity is why SQLite is great for learning.
