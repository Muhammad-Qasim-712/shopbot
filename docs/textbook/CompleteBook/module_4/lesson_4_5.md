# Lesson 4.5: Concurrent Access & Locks

**Module:** 4 — Database Layer  
**Difficulty:** Advanced  
**Time:** 25 minutes  
**Prerequisites:** Lesson 4.4 (Transactions & ACID)  
**Learning Outcomes:**
- Understand SQLite's locking model
- Know why concurrent writes are limited
- Recognize when to upgrade to PostgreSQL

**Source Files:** `shopbot/db.py`, `CLAUDE.md` (Section 3.1)

---

## Context & Prerequisites

### Why This Matters

SQLite's locking is simple: one writer at a time. Understanding this limitation helps you recognize when you've outgrown SQLite.

### What You Should Know First

- Lesson 4.4: Transactions & ACID

### Where This Fits in ShopBot

ShopBot's traffic is low (educational), so SQLite's one-writer limitation doesn't matter. But you should know the constraint.

---

## Key Concepts

### Concept 1: SQLite's Locking Model

**Lock types:**
- **SHARED:** Multiple readers allowed (readers lock is released at transaction end)
- **RESERVED:** Reader wants to write next (prevents other writes)
- **EXCLUSIVE:** Only me reading/writing (no other access)

**Timeline:**
```
Transaction 1: BEGIN IMMEDIATE → EXCLUSIVE lock (acquired immediately)
Transaction 2: BEGIN IMMEDIATE → Waits for lock (blocked)
Transaction 1: COMMIT → Lock released
Transaction 2: Gets lock, proceeds
```

**Result:** Writers serialize (one at a time).

---

### Concept 2: WAL Mode Improves Concurrency

**Without WAL:**
```
Writer: EXCLUSIVE lock (blocks all reads)
Readers: Blocked (wait for lock)
Writer: COMMIT, lock released
Readers: Proceed
```

**With WAL:**
```
Writer: Lock on log only (doesn't block readers)
Readers: Read main DB (proceed immediately)
Writer: COMMIT (atomic)
Readers: See new version on next query
```

**Benefit:** Readers don't wait for writers.

---

### Concept 3: When to Upgrade

**SQLite sufficient:**
- Single-user (dev/test)
- Low-concurrency (few users)
- <10K requests/sec
- No HA (high availability) needed

**Switch to PostgreSQL when:**
- Multiple writers concurrently
- >100 requests/sec
- 24/7 uptime required
- Team collaboration (better conflict resolution)

**File:** `CLAUDE.md` (Section 3.5)

```python
# ShopBot chose SQLite because:
# - Educational context (no setup overhead)
# - Low concurrency (one user at a time)
# - Single file (easy to backup/move)
# - Teaches real SQL patterns
```

---

## Hands-On: What To Do

### Exercise 1: Observe Lock Contention

**Goal:** See how locks block access.

**Steps:**

1. **Terminal 1 (writer):**
   ```python
   import sqlite3
   import time
   
   conn = sqlite3.connect("test.db")
   conn.execute("CREATE TABLE IF NOT EXISTS data (id INT)")
   conn.execute("BEGIN IMMEDIATE")
   print("Writer: Acquired lock")
   time.sleep(5)  # Hold lock for 5 seconds
   conn.commit()
   print("Writer: Released lock")
   ```

2. **Terminal 2 (reader, run while Terminal 1 is locked):**
   ```python
   import sqlite3
   import time
   
   start = time.time()
   conn = sqlite3.connect("test.db")
   result = conn.execute("SELECT COUNT(*) FROM data").fetchone()
   elapsed = time.time() - start
   print(f"Reader: Query took {elapsed:.1f}s (waited for writer)")
   ```

**Observe:** Reader waits 5 seconds (lock contention).

---

### Exercise 2: Test WAL Mode Benefits

**Goal:** See concurrent reads with WAL.

**Steps:**

1. **Enable WAL:**
   ```bash
   sqlite3 test.db "PRAGMA journal_mode = WAL;"
   ```

2. **Run Terminal 1 (writer with WAL):** Same as before

3. **Run Terminal 2 (reader with WAL):** Same as before

**Observe:** Reader completes quickly (doesn't wait for writer).

---

### Exercise 3: Plan Upgrade Strategy

**Goal:** Recognize when you'd upgrade to PostgreSQL.

**Scenario:** ShopBot grows to support 1000 concurrent users.

**Current state (SQLite):**
- Single writer at a time
- Multiple PENDING orders would queue (writer lock)
- Performance degrades

**Upgrade path:**
1. Add PostgreSQL (parallel to SQLite)
2. Migrate data (script)
3. Update db.py to use PostgreSQL driver
4. Test thoroughly
5. Switch traffic

**Effort:** ~2 days

---

## Takeaways

**Remember:**
- SQLite: One writer at a time (EXCLUSIVE lock)
- WAL mode: Readers proceed while writer works
- SQLite great for dev/test/low-concurrency
- PostgreSQL for high-concurrency production
- Upgrade path: Use same SQL patterns (minimal code change)

**Avoid:**
- Assuming SQLite scales indefinitely
- Long transactions (hold locks longer)
- Polling in loops (use transactions instead)

**Next:** [Lesson 4.6: Indexes & Query Optimization](lesson_4_6.md)

---

**Meta:** SQLite's simplicity is a feature, not a bug. Know its limits and upgrade when you hit them. Most apps never need to.
