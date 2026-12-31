# Lesson 6.2: Service Functions & Dependency Injection

**Module:** 6 — Business Logic  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 6.1 (Business Logic Overview)  
**Learning Outcomes:**
- Understand function-based service architecture
- Know dependency injection pattern for testing
- Recognize how to decouple services from DB

**Source Files:** `shopbot/orders.py`, `shopbot/db.py`, `tests/test_orders.py`

---

## Context & Prerequisites

### Why This Matters

Services need to be testable without hitting the real database. Dependency injection allows you to pass different DB implementations (real vs. mock) without changing service code.

### What You Should Know First

- Lesson 6.1: Business logic overview

### Where This Fits in ShopBot

Service functions accept optional connections. If provided (from test), use it. If not, create new connection. This enables both real and test usage.

---

## Key Concepts

### Concept 1: Function-Based Services

**File:** `shopbot/orders.py` (lines 25–80)

```python
def place_order(
    user_id: int,
    product_id: int,
    quantity: int,
    conn=None  # Optional: dependency injection
) -> dict[str, object]:
    """
    Place order (atomic: check stock + insert + update).
    
    Args:
        user_id: User placing order
        product_id: Product to order
        quantity: Number of units
        conn: Optional DB connection (for testing)
    
    Returns:
        {"success": True, "order_id": id} or
        {"success": False, "error": "reason"}
    """
    
    # Step 1: Get connection (use provided or create new)
    owned_conn = conn is None
    if conn is None:
        conn = get_connection()
    
    try:
        # Step 2: Begin transaction
        conn.execute("BEGIN IMMEDIATE")
        
        # Step 3: Fetch product
        product = fetch_product(product_id, conn=conn)
        
        # Step 4: Check stock
        if product["stock_quantity"] < quantity:
            conn.rollback()
            return {"success": False, "error": "insufficient_stock"}
        
        # Step 5: Create order + update stock
        order_id = insert_order(user_id, product_id, quantity, conn=conn)
        update_stock(product_id, -quantity, conn=conn)
        
        # Step 6: Commit
        conn.commit()
        return {"success": True, "order_id": order_id}
    
    except sqlite3.Error as e:
        conn.rollback()
        return {"success": False, "error": "order_failed"}
    
    finally:
        if owned_conn:
            conn.close()
```

**Key pattern:**
- Optional `conn` parameter (None → create new)
- Track whether we created connection (`owned_conn`)
- Pass connection to all DB calls
- Only close if we created it (respect caller's ownership)

---

### Concept 2: Dependency Injection Pattern

**Without DI (tightly coupled):**
```python
def place_order(user_id, product_id, quantity):
    conn = sqlite3.connect("db.db")  # Hard-coded DB
    # Can only test against real DB!
```

**With DI (loosely coupled):**
```python
def place_order(user_id, product_id, quantity, conn=None):
    if conn is None:
        conn = get_connection()  # Default: real DB
    # Can pass mock connection for testing!
```

**Testing example:**
```python
def test_place_order_insufficient_stock(in_memory_db):
    # in_memory_db is a mock connection
    result = place_order(
        user_id=1,
        product_id=7,
        quantity=100,
        conn=in_memory_db  # Use test DB, not real one
    )
    assert result["success"] is False
    assert result["error"] == "insufficient_stock"
```

---

### Concept 3: Connection Ownership

**Problem:** Who's responsible for closing connections?

**Solution: Ownership flag**

```python
def fetch_user(user_id: int, conn=None):
    """Fetch user (flexible connection handling)."""
    owned_conn = conn is None  # Track ownership
    
    if conn is None:
        conn = get_connection()
    
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None
    finally:
        if owned_conn:  # Only close if we created it
            conn.close()
```

**Usage 1: Standalone**
```python
user = fetch_user(1)  # Creates connection, closes it
```

**Usage 2: Within transaction**
```python
conn = get_connection()
conn.execute("BEGIN")
user = fetch_user(1, conn=conn)  # Uses provided connection, doesn't close
# Caller is responsible for closing
conn.commit()
conn.close()
```

---

## Hands-On: What To Do

### Exercise 1: Test With Dependency Injection

**Goal:** See how DI enables testing.

**Steps:**

1. **Set up test DB:**
   ```python
   import sqlite3
   
   # Create in-memory test DB
   test_conn = sqlite3.connect(":memory:")
   test_conn.row_factory = sqlite3.Row
   
   # Initialize schema
   from shopbot.db import init_db
   init_db_in_connection(test_conn)  # Initialize tables in test DB
   
   # Add test data
   test_conn.execute(
       "INSERT INTO products (name, price, stock_quantity) VALUES (?, ?, ?)",
       ("Keyboard", 99.99, 10)
   )
   test_conn.commit()
   ```

2. **Test place_order with test DB:**
   ```python
   from shopbot.orders import place_order
   
   result = place_order(
       user_id=1,
       product_id=1,
       quantity=3,
       conn=test_conn  # Use test DB, not real one!
   )
   
   print(f"Result: {result}")  # Should succeed
   assert result["success"] is True
   ```

3. **Verify data in test DB:**
   ```python
   # Check order was created
   order = test_conn.execute("SELECT * FROM orders WHERE id = ?", (result["order_id"],)).fetchone()
   print(f"Order: {dict(order)}")  # Should exist
   
   # Check stock was updated
   product = test_conn.execute("SELECT stock_quantity FROM products WHERE id = 1").fetchone()
   print(f"Stock after order: {product['stock_quantity']}")  # Should be 7 (10 - 3)
   ```

**Check Your Understanding:**
- Can you test without touching real database? (Hint: yes, pass test_conn)
- Does DI make testing easier? (Hint: yes, no mocking needed)

---

### Exercise 2: Trace Connection Ownership

**Goal:** Understand ownership pattern.

**Scenario:** Call place_order from two contexts.

**Context 1: Standalone**
```python
from shopbot.orders import place_order

# No connection provided
result = place_order(user_id=1, product_id=7, quantity=2)
# Inside place_order:
#   owned_conn = True (no connection provided)
#   Creates connection
#   Closes connection in finally
```

**Context 2: Within transaction**
```python
from shopbot.db import get_connection
from shopbot.orders import place_order

conn = get_connection()
conn.execute("BEGIN IMMEDIATE")

# Connection provided
result = place_order(user_id=1, product_id=7, quantity=2, conn=conn)
# Inside place_order:
#   owned_conn = False (connection provided)
#   Uses provided connection
#   Does NOT close (caller owns it)

conn.commit()
conn.close()  # Caller closes
```

**Check Your Understanding:**
- Who closes connection in Context 1? (Hint: place_order)
- Who closes connection in Context 2? (Hint: caller)

---

### Exercise 3: Refactor Without DI (Anti-pattern)

**Goal:** See why DI matters.

**Bad (without DI):**
```python
def place_order_no_di(user_id, product_id, quantity):
    conn = get_connection()  # Hard-coded!
    try:
        # ... business logic ...
        conn.commit()
        return {"success": True}
    except:
        conn.rollback()
    finally:
        conn.close()

# To test: MUST use real DB! (No way to inject test DB)
result = place_order_no_di(1, 7, 2)  # Hits real database
```

**Good (with DI):**
```python
def place_order(user_id, product_id, quantity, conn=None):
    owned_conn = conn is None
    if conn is None:
        conn = get_connection()  # Default
    try:
        # ... business logic ...
        conn.commit()
        return {"success": True}
    except:
        conn.rollback()
    finally:
        if owned_conn:
            conn.close()

# Production
result = place_order(1, 7, 2)  # Uses real DB

# Testing
result = place_order(1, 7, 2, conn=test_db)  # Uses test DB!
```

---

## Takeaways

**Remember:**
- Optional `conn` parameter enables DI
- Track ownership: `owned_conn = conn is None`
- Only close connections you created
- Pass connection to all downstream calls
- DI makes services testable without mocks

**Avoid:**
- Hard-coded database access (get_connection() inside service)
- Closing connections you didn't create (breaks transaction)
- Forcing all services to be classes (functions are fine!)

**Next:** [Lesson 6.3: Order Management Flow](lesson_6_3.md)

---

**Meta:** Dependency injection is simple: make it a parameter. This one pattern unlocks testability without complex frameworks.
