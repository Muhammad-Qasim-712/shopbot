# Layer 5: Data & Operations Specification

**Features Covered:** FEAT-017 (Seed Data Script)

**Layer Dependencies:** FEAT-003 (Database Layer)

---

## 1. Goal

Layer 5 provides **operational tooling** to bootstrap and maintain ShopBot's data layer. The seed script (FEAT-017) initializes the products table with realistic sample data in an **idempotent** manner, allowing developers and testers to run it multiple times without duplication. This enables end-to-end testing of the shopping flow without manual database population.

---

## 2. Functional Requirements

### 2.1 Seed Script Overview

**File:** `shopbot/seed.py`  
**Entry point:** `python -m shopbot.seed`  
**Runtime:** Standalone Python script (no CLI framework required)  
**Output:** Logging to stdout  

---

### 2.2 Data Population

#### 2.2.1 Sample Products Dataset

The script inserts 6–10 products with these attributes:

| Attribute | Type | Constraints | Example |
|---|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-generated (not provided) | 1, 2, 3, ... |
| `name` | TEXT UNIQUE | 3–50 chars, alphanumeric + spaces/hyphens | "Wireless Mouse" |
| `price` | REAL | 0.00–9999.99 (non-negative, 2 decimals) | 0.00, 29.99, 149.50 |
| `stock_quantity` | INTEGER | 0–1000 | 10, 50, 0 |
| `description` | TEXT | 10–500 chars, human-readable | "Lightweight ergonomic mouse with..." |

#### 2.2.2 Sample Product List

The script must include **at least** these 8 products (may add more):

1. **Wireless Mouse** — price: 29.99, stock: 50
   - Description: "Lightweight ergonomic wireless mouse with 2.4GHz receiver, 18-month battery life."

2. **USB-C Hub** — price: 49.99, stock: 30
   - Description: "7-in-1 USB-C hub with HDMI, USB 3.0, SD card reader, and power delivery up to 100W."

3. **Mechanical Keyboard** — price: 149.99, stock: 15
   - Description: "Cherry MX mechanical keyboard with aluminum frame and RGB backlight."

4. **USB-C Cable** — price: 12.99, stock: 100
   - Description: "2-meter braided USB-C to USB-C cable, rated for 240W power delivery."

5. **Laptop Stand** — price: 39.99, stock: 0
   - Description: "Adjustable aluminum laptop stand compatible with laptops 11–17 inches."

6. **Wireless Charger** — price: 34.99, stock: 45
   - Description: "Fast-charge wireless charging pad, Qi certified, works with all phones."

7. **HDMI Cable** — price: 9.99, stock: 200
   - Description: "High-speed HDMI 2.1 cable, 3 meters, supports 4K@60Hz and HDR."

8. **Monitor Arm** — price: 89.99, stock: 8
   - Description: "Single monitor arm with full articulation, VESA 75/100mm."

Additional products (optional, up to 10 total):
- External SSD (500GB) — price: 69.99, stock: 12
- USB-A to USB-C Adapter — price: 8.99, stock: 150

#### 2.2.3 Data Diversity

The dataset intentionally includes:
- **Price range:** Low (< $20), Medium ($20–$100), High (> $100)
- **Stock levels:** Empty (0), Low (< 20), Medium (20–60), High (> 60)
- **Product types:** Cables, peripherals, stands, hubs, storage (no duplication)

---

### 2.3 Idempotency

**Key requirement:** The script is **safe to run multiple times** on the same database.

#### 2.3.1 Database Lock Retry Strategy

**Scope:** Retry logic applies **only to product insert operations**, not to index creation or database initialization.

**Why:** Index creation and `init_db()` are one-time setup operations. If they fail due to a lock, it signals a fundamental contention issue (another process is actively modifying the DB), and retrying is unlikely to help. Product inserts are in a loop, so transient locks during bulk operations benefit from retry logic.

**Product insert retry logic:**

When inserting a product fails with "database locked", use an **active retry loop**:

```python
import time
import sqlite3

for attempt in range(5):  # Up to 5 attempts (0, 1, 2, 3, 4)
    try:
        conn = get_connection()
        conn.execute("BEGIN")
        # INSERT OR IGNORE the product
        conn.commit()
        break
    except sqlite3.OperationalError as e:
        if "locked" in str(e).lower() and attempt < 4:
            time.sleep(1)  # Wait 1 second before retry
        else:
            # Final attempt, or non-lock error: log [ERROR] and continue
            conn.rollback()
            raise
    finally:
        conn.close()
```

**Behavior:**
- Attempts: 1st, 2nd after 1s, 3rd after 2s, 4th after 3s, 5th after 4s
- Total wait: up to 4 seconds across retries
- If still locked after 5 attempts: log `[ERROR] {product}: Database locked after retries`, increment `error_count`, continue with next product, exit 1 at end
- If a different error occurs: log `[ERROR]`, continue, exit 1 at end

**Index creation and init_db():**
- Do NOT retry; if these fail, print error message and exit 1 immediately

#### 2.3.2 Uniqueness Constraint

Before attempting inserts, the script **must ensure a UNIQUE constraint** exists on the `products.name` column. Use:

```sql
-- Create a unique index if it doesn't already exist
CREATE UNIQUE INDEX IF NOT EXISTS idx_products_name ON products(name);
```

**Rationale:** The `INSERT OR IGNORE` mechanism relies on UNIQUE constraint violations to skip duplicates. Without this index, `INSERT OR IGNORE` will succeed even if the name already exists, violating idempotency.

#### 2.3.2 Transaction Boundaries

Wrap **each product individually** in its own transaction:

```python
for product in SAMPLE_PRODUCTS:
    conn = get_connection()
    try:
        conn.execute("BEGIN")
        # existence check
        # INSERT OR IGNORE
        conn.commit()
    except Exception as e:
        conn.rollback()
        # log error and continue to next product
    finally:
        conn.close()
```

**Rationale:**
- Idempotent: each product is independent; one failure doesn't rollback others
- Allows partial success: if product A fails, product B can still insert
- Each INSERT is atomic (all-or-nothing at the product level)
- Aligns with "continue on error" philosophy

**Note:** The UNIQUE index creation (section 2.3.1) happens once at script start, outside the product loop, in its own transaction.

#### 2.3.3 Idempotency Key

Products are uniquely identified by **name**. The script skips insertion only if a product with the same name exists (enforced by the UNIQUE constraint on `name`).

---

### 2.4 Logging & Output

#### 2.4.1 Output Streams

- **stdout:** Banner, "Inserting sample products...", `[INSERT]` lines, `[SKIP]` lines, and the summary.
- **stderr:** Error messages only (database locked, corrupt, unrecoverable errors, etc.).

This follows Unix convention: normal output to stdout, errors to stderr. Allows users to redirect or pipe the streams separately.

#### 2.4.2 Logging Format (Real-Time Streaming)

The script prints output **as it processes each product**, providing real-time feedback:

```
ShopBot Seed Script
===================

Inserting sample products...

[INSERT] Wireless Mouse (ID: 1, $29.99, 50 in stock)
[INSERT] USB-C Hub (ID: 2, $49.99, 30 in stock)
[SKIP]   Mechanical Keyboard (already exists)
[INSERT] USB-C Cable (ID: 3, $12.99, 100 in stock)
...

Summary:
--------
Inserted: 6 products
Skipped:  2 products (already exist)
Total:    8 products in database
```

**Logging behavior:**
- Print banner and "Inserting sample products..." at the start (before processing loop) → **stdout**.
- For each product, **immediately print one line** as it completes (after processing, before moving to next) → **stdout**.
- Maintain running counters (`inserted_count`, `skipped_count`, `error_count`) throughout the loop.
- At the end, print the summary using the accumulated counts → **stdout**.
- **Important:** Do not buffer product lines; each `[INSERT]`, `[SKIP]`, or `[ERROR]` should appear as soon as the product is processed.

#### 2.4.3 Log Lines

Each product action prints **one line, immediately after processing** → **stdout**:
- **Insert:** `[INSERT] {name} (ID: {id}, ${price}, {stock} in stock)`
- **Skip:** `[SKIP]   {name} (already exists)`
- **Error (rare):** `[ERROR]  {name}: {error message}` (but continue processing) → **stdout**

**Note:** `[ERROR]` for individual product failures (e.g., lock after retries) goes to stdout as part of the product log sequence. System-level errors (database corrupt, init_db failed) go to stderr.

**ID retrieval:** After inserting a product, immediately query `SELECT id FROM products WHERE name = ?` to retrieve the auto-generated ID for logging. This query is guaranteed to succeed because the UNIQUE constraint ensures the name was just inserted.

**Distinguishing INSERT vs SKIP:** To determine whether a product was inserted or skipped, check existence **before** the INSERT:
1. Query: `SELECT id FROM products WHERE name = ?`
2. If found: increment `skipped_count`, log `[SKIP]`, do not insert
3. If not found: INSERT, re-query to get ID, increment `inserted_count`, log `[INSERT]`

#### 2.4.4 Final Summary

After processing all products, print a summary with:
- **Inserted:** count of successfully inserted products
- **Skipped:** count of products that already exist (idempotent)
- **Errors:** count of products that failed (only if > 0)
- **Total:** count of products now in the database

**Example with no errors:**
```
Summary:
--------
Inserted: 6 products
Skipped:  2 products (already exist)
Total:    8 products in database
```

**Example with errors:**
```
Summary:
--------
Inserted: 6 products
Skipped:  1 product (already exists)
Errors:   1 product (disk full)
Total:    7 products in database
```

**Rules:**
- Inserted + Skipped + Errors = number of products processed
- Total = current row count in products table (may be > 8 if external inserts occurred)
- Errors line is **omitted if error count is 0**

#### 2.4.5 Signal Handling (Ctrl+C)

If the user presses **Ctrl+C** during the seed process, the script must:

1. Catch `KeyboardInterrupt`.
2. Print a blank line (visual separation).
3. Print a summary of what was inserted/skipped before interruption (using the accumulated counts at that point).
4. Exit with code 0 (since partial success is acceptable for an idempotent operation).

**Example output on Ctrl+C:**

```
[INSERT] Wireless Mouse (ID: 1, $29.99, 50 in stock)
[INSERT] USB-C Hub (ID: 2, $49.99, 30 in stock)
^C

Summary (interrupted):
--------
Inserted: 2 products
Skipped:  0 products (already exist)
Total:    2 products in database
```

**Rationale:** Since the seed script is idempotent, partial completion is safe. The user can interrupt, check the database, and re-run if needed.

---

### 2.5 Entry Point & Invocation

**File structure:** Single file (`shopbot/seed.py`) with `if __name__ == "__main__"` guard.

```python
import sys

def main() -> int:
    """Populate products table with sample data. Idempotent.
    
    Returns:
        0 on success (all products processed).
        1 on error (DB locked, corrupt, or unrecoverable failure).
    """
    ...

if __name__ == "__main__":
    sys.exit(main())
```

**Critical:** Use `sys.exit(main())` to properly propagate the exit code to the shell. Without explicit `sys.exit()`, the return value is discarded and the script always exits with code 0, breaking the exit code contract in section 5.4.

**Command line:**

```bash
python -m shopbot.seed
```

The script takes no command-line arguments; all configuration is hardcoded or sourced from `shopbot.config` and `shopbot.db`.

---

## 3. Edge Cases & Rules

| # | Scenario | Handling |
|---|----------|----------|
| **Setup** | | |
| 1 | Database file does not exist | `init_db()` is called first automatically; if it fails, print error and exit 1 |
| 2 | Database locked by another process during index creation or init | Fail immediately (no retry); print "Database locked" error and exit 1 |
| 2b | Database locked during product insert | Retry up to 5 times with 1-second delays between attempts (total ~4 seconds wait); log `[ERROR]`, increment error count, continue to next product; exit 1 at end |
| 3 | Database file exists but is corrupt | Attempt `init_db()`, if it fails, exit 1 with error details |
| **Insertion** | | |
| 4 | Product name already exists | Skip silently (idempotent); log "[SKIP]" |
| 5 | Product insert fails — UNIQUE constraint violation | Log "[SKIP]" (product name already exists); treat as idempotent success; continue with next product; exit 0 at end |
| 5b | Product insert fails — other error (disk full, permission denied, etc.) | Log "[ERROR]", continue with next product; exit 1 at end (indicates unrecoverable problem) |
| 6 | Price is 0 (minimum allowed) | Allow; some products may be free samples |
| 7 | Stock is 0 (no inventory) | Allow; some products may be out of stock for demo |
| 8 | Description is empty string | Reject; use a default placeholder description or skip the product |
| 9 | Product name has special characters (e.g., "USB-C") | Allow; `name` column accepts alphanumeric, spaces, hyphens, apostrophes |
| **Database State** | | |
| 10 | Seed script runs on database with 5 products already | Insert missing products, skip the 5 existing ones |
| 11 | Seed script runs on full database (all 8+ products exist) | Print summary "All products already exist; no insertions" and exit 0 |
| 12 | One product fails to insert midway — UNIQUE constraint | Log as [SKIP] (already exists); treat as idempotent; continue; exit 0 at end |
| 12b | One product fails to insert midway — other error | Log as [ERROR]; continue with remaining; exit 1 at end (indicates unrecoverable problem) |
| **Concurrency** | | |
| 13 | Another user/process modifies the database during seed | Seed operation may see a mix of new and existing products; final state is consistent |
| 14 | Two seed processes run simultaneously | Database locking prevents race conditions; one succeeds, the other waits or fails gracefully |
| **Signal handling** | | |
| 14b | User presses Ctrl+C during seed | Catch `KeyboardInterrupt`, print partial summary of inserted/skipped so far, exit 0 |
| **Output** | | |
| 15 | Seed runs with no errors | Print summary with "Inserted: X, Skipped: Y" |
| 16 | Seed produces no insertions (all exist) | Print summary "Inserted: 0, Skipped: 8" |

---

## 4. User Scenarios

### 4.1 Fresh Database Setup

1. Developer clones the repository.
2. Developer runs `python -m shopbot.seed`.
3. Script initializes the database (calls `init_db()` implicitly).
4. Script inserts all 8 products.
5. Stdout shows: `[INSERT]` for each product, summary "Inserted: 8, Skipped: 0".
6. Exit code: 0.
7. Developer can now run the app and chat about products.

---

### 4.2 Idempotent Re-run

1. Developer has already run `python -m shopbot.seed` once (all 8 products inserted).
2. Developer runs `python -m shopbot.seed` again.
3. Script checks database, finds all 8 products exist.
4. Script logs `[SKIP]` for each product.
5. Stdout shows: `[SKIP]` for each product, summary "Inserted: 0, Skipped: 8".
6. Exit code: 0.
7. No duplicate products in database.

---

### 4.3 Partial Existing Data

1. Developer manually deletes 3 products from the database (e.g., "Wireless Mouse", "USB-C Hub", "Mechanical Keyboard").
2. Developer runs `python -m shopbot.seed`.
3. Script finds 5 products exist, 3 are missing.
4. Script logs `[SKIP]` for the 5 existing, `[INSERT]` for the 3 missing.
5. Stdout shows: `[INSERT]` for 3, `[SKIP]` for 5, summary "Inserted: 3, Skipped: 5".
6. Exit code: 0.
7. All 8 products are now in the database again.

---

### 4.4 Production/CI Environment

1. CI/CD pipeline runs `python -m shopbot.seed` after deploying the app.
2. If the database is fresh, all products are inserted.
3. If the database already has products (previous deployment), they are skipped.
4. Exit code 0 in either case.
5. Tests and end-to-end flows can proceed with consistent product data.

---

### 4.5 Error Recovery

1. Developer has a corrupted database or insufficient permissions.
2. Developer runs `python -m shopbot.seed`.
3. Script attempts `init_db()`, which fails with a permission error.
4. Script prints: `[ERROR]  Failed to initialize database: Permission denied` and exits 1.
5. Developer fixes the permissions and runs `python -m shopbot.seed` again; it succeeds.

---

## 5. Boundary Rules

### 5.1 Input Validation (None at CLI Level)

The seed script takes no command-line arguments or stdin. All data is hardcoded in the script.

### 5.2 Database Initialization

| Boundary | Rule |
|---|---|
| **DB not initialized** | Script calls `shopbot.db.init_db()` before inserting; if it fails, exit with error |
| **DB already initialized** | Script proceeds normally; `init_db()` is idempotent (CREATE TABLE IF NOT EXISTS) |
| **Products table missing** | `init_db()` recreates it; re-run script |

### 5.3 Data Constraints

| Field | Min | Max | Format |
|---|---|---|---|
| `name` | 3 chars | 50 chars | Alphanumeric, spaces, hyphens, apostrophes |
| `price` | 0.00 | 9999.99 | Non-negative float, up to 2 decimal places |
| `stock_quantity` | 0 | 1000 | Non-negative integer |
| `description` | 10 chars | 500 chars | UTF-8 text |

### 5.4 Exit Codes

| Exit Code | Scenario |
|---|---|
| 0 | All products processed successfully (inserted, skipped, or duplicates ignored); no unrecoverable errors |
| 1 | Database initialization failed, database locked after retries, or unrecoverable error (e.g., disk full, permission denied) occurred during insert |

**Error classification:**
- **Idempotent (exit 0):** UNIQUE constraint violation on `name` — treat as [SKIP], product already exists
- **Unrecoverable (exit 1):** Disk full, permission denied, data type mismatch, or other non-constraint errors

---

## 6. Acceptance Criteria

### 6.1 Script Execution (MUST PASS)

| # | Scenario | Expected Result | Verification |
|---|----------|---|---|
| 1 | Run on fresh database | All 8 products inserted, exit code 0 | `python -m shopbot.seed` → [INSERT] × 8, "Inserted: 8, Skipped: 0, Total: 8", exit 0 |
| 2 | Run on database with all products | All skipped, exit code 0 | `python -m shopbot.seed` → [SKIP] × 8, "Inserted: 0, Skipped: 8, Total: 8", exit 0 |
| 3 | Run on database with 4 products | 4 inserted, 4 skipped, exit 0 | Insert count = 4, skip count = 4, total = 8, exit 0 |
| 4 | Run with database locked | Exit with error message, exit code 1 | Error message printed, exit code 1 |
| 5 | Run on corrupted database | Exit with error, exit code 1 | `init_db()` fails, error message printed |

### 6.2 Data Integrity (MUST PASS)

| # | Scenario | Expected Result | Verification |
|---|---|---|---|
| 1 | All 8 products inserted | Exactly 8 rows in products table | `SELECT COUNT(*) FROM products` = 8 |
| 2 | No duplicate products | Each product name is unique | `SELECT COUNT(DISTINCT name) FROM products` = 8 |
| 3 | All fields populated | No NULL values in required fields | `SELECT * FROM products WHERE name IS NULL OR price IS NULL OR stock_quantity IS NULL OR description IS NULL` = 0 rows |
| 4 | Price format valid | All prices are floats with max 2 decimals | `SELECT price FROM products` all match regex `^\d+\.\d{2}$` |
| 5 | Stock is non-negative | All stock values ≥ 0 | `SELECT MIN(stock_quantity) FROM products` ≥ 0 |

### 6.3 Idempotency (MUST PASS)

| # | Test | Expected Result | Verification |
|---|---|---|---|
| 1 | Run script twice, back-to-back | 1st run: 8 inserted, 2nd run: 0 inserted | Count rows after each run; 1st = 8, 2nd still = 8 |
| 2 | Run script, delete 3 products, run again | Only the 3 missing are inserted | Count inserted in 2nd run = 3 |
| 3 | Run script 10 times (loop) | All 8 products exist after first run; no new inserts after | Total rows = 8 after any run |

### 6.4 Output & Logging (MUST PASS)

| # | Scenario | Expected Output | Verification |
|---|---|---|---|
| 1 | First run (all inserted) | 8 `[INSERT]` lines, "Inserted: 8, Skipped: 0" | Grep stdout for `[INSERT]` count = 8 |
| 2 | Second run (all skipped) | 8 `[SKIP]` lines, "Inserted: 0, Skipped: 8" | Grep stdout for `[SKIP]` count = 8 |
| 3 | Product name in output | Each product name appears in log | "Wireless Mouse" and 7 others appear in stdout |
| 4 | Price in output | Product price appears in output | "$29.99" and other prices appear |
| 5 | Stock in output | Stock quantity in output | "50 in stock", "100 in stock", "0 in stock" all appear |
| 6 | Summary always printed | Final count summary printed | Summary lines always present, regardless of outcome |

### 6.5 Error Handling (MUST PASS)

| # | Scenario | Expected Result | Verification |
|---|---|---|---|
| 1 | Database locked | Error message, exit code 1 | Stderr/stdout contains "locked", exit code = 1 |
| 2 | Database corrupt | Error message, exit code 1 | Error message contains "database" or "corrupt", exit code = 1 |
| 3 | Insert on one product fails | Continue with others; final summary includes error count | Remaining products inserted, error logged for failed product |

### 6.6 Code Quality (MUST PASS)

| # | Requirement | Verification |
|---|---|---|
| 1 | No hardcoded DB path | Use `shopbot.config.DB_PATH` or `shopbot.db` module |
| 2 | Uses parameterized queries | No string interpolation in SQL; use `?` placeholders |
| 3 | Calls `shopbot.db` functions | Use `get_connection()`, `init_db()`, not direct SQLite |
| 4 | Idempotent (INSERT OR IGNORE or EXISTS check) | Confirm via 6.3 tests |
| 5 | Black formatted | `black shopbot/seed.py` produces no changes |
| 6 | Flake8 compliant | `flake8 shopbot/seed.py` returns exit code 0 |
| 7 | Type hints | `def main() -> int:` or similar; mypy clean |

---

## 7. Out of Scope

The following are **explicitly excluded** from FEAT-017 and belong to future features or higher layers:

| Feature | Reason | Future Layer |
|---|---|---|
| User account seeding | Not required for MVP; users are created via `register` CLI | Layer 5+ |
| Order seeding | Historical data; not needed for demonstration | Layer 5+ |
| Category/tag seeding | Product classification; future enhancement | Layer 5+ |
| CSV/JSON import | Flexible data loading; complex for MVP | Layer 5+ |
| Partial seed (selective products) | All-or-nothing seeding is simpler; filtering adds complexity | Layer 5+ |
| Database backup before seeding | Idempotency removes the need | Layer 5+ |
| Seed configuration file | Hardcoded data is simple; config adds I/O | Layer 5+ |
| Seeding from external URL | Requires network access; not suitable for offline setup | Layer 5+ |
| Progress bar | Unnecessary for 8 products; logging is sufficient | Layer 5+ |
| Rollback on error | Idempotent design; errors don't corrupt data | Layer 5+ |
| Product image seeding | No image column in DB; future feature | Layer 6+ |
| Pricing tiers / discount codes | Not in MVP product model | Layer 5+ |

---

## 8. Implementation Notes

### 8.1 File Structure

```
shopbot/
├── seed.py              # Main seed script (single file)
```

The seed script is a single file module, not a package.

### 8.2 Imports

```python
from shopbot.db import get_connection, init_db
from shopbot.config import DB_PATH
import sys
```

### 8.3 Main Function Signature

```python
def main() -> int:
    """Populate products table with sample data. Idempotent.
    
    Returns:
        0 on success (all products processed).
        1 on error (DB locked, corrupt, or unrecoverable failure).
    """
```

### 8.4 Product Data Structure & Loop

Store sample products as a list of dicts:

```python
SAMPLE_PRODUCTS = [
    {
        "name": "Wireless Mouse",
        "price": 29.99,
        "stock_quantity": 50,
        "description": "Lightweight ergonomic wireless mouse with 2.4GHz receiver, 18-month battery life.",
    },
    # ... 7 more products (from section 2.2.2) ...
]

def main() -> int:
    """Seed products table. Returns 0 on success, 1 on unrecoverable error."""
    # 1. init_db() — initialize schema
    # 2. Create UNIQUE index on products.name
    # 3. For each product in SAMPLE_PRODUCTS:
    #    - Check existence: SELECT id FROM products WHERE name = ?
    #    - If found: log [SKIP]
    #    - If not found: INSERT, retrieve ID, log [INSERT]
    #    - Wrap each in BEGIN/COMMIT transaction
    #    - Catch errors: UNIQUE constraint → [SKIP], other → [ERROR] + exit 1
    # 4. Print summary
    # 5. Return exit code
```

### 8.5 Idempotency Implementation

```python
conn = get_connection()
try:
    conn.execute("BEGIN IMMEDIATE")
    for product in SAMPLE_PRODUCTS:
        conn.execute(
            "INSERT OR IGNORE INTO products (name, price, stock_quantity, description) "
            "VALUES (?, ?, ?, ?)",
            (product["name"], product["price"], product["stock_quantity"], product["description"]),
        )
    conn.commit()
except sqlite3.OperationalError as e:
    if "locked" in str(e).lower():
        return 1  # Exit with error
    raise
```

### 8.6 Logging

```python
# Log insertion
print(f"[INSERT] {name} (ID: {product_id}, ${price}, {stock} in stock)")

# Log skip
print(f"[SKIP]   {name} (already exists)")

# Summary
print(f"\nInserted: {inserted_count} products")
print(f"Skipped:  {skipped_count} products (already exist)")
print(f"Total:    {inserted_count + skipped_count} products in database")
```

---

## 9. Dependencies

### 9.1 Internal Modules

- `shopbot.db` — `get_connection()`, `init_db()`
- `shopbot.config` — `DB_PATH`

### 9.2 External Packages

- None (uses stdlib `sqlite3`)

---

## 10. Acceptance Criteria Summary

By end of FEAT-017 implementation, all of the following must be verifiable:

1. **`python -m shopbot.seed` runs** without error on a fresh database and inserts all 8 products.
2. **Idempotency verified** — running the script twice inserts products only on the first run; second run skips all.
3. **Partial data handling** — if some products exist, only missing ones are inserted.
4. **Output format correct** — `[INSERT]` and `[SKIP]` lines printed with product names, prices, stock.
5. **Exit codes correct** — 0 on success, 1 on error (DB locked, corrupt, etc.).
6. **No duplicates** — product names are unique in the database (uniqueness constraint or explicit check prevents duplicates).
7. **Data integrity** — all 8 products have valid prices (> 0, 2 decimals), stock (≥ 0), and descriptions (10+ chars).
8. **Code quality** — Black/flake8/mypy clean, uses parameterized queries, calls `shopbot.db` functions.

---

*End of Layer 5 Specification*
