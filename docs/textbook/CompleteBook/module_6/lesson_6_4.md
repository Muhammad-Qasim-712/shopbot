# Lesson 6.4: Product Catalog & Inventory

**Module:** 6 — Business Logic  
**Difficulty:** Beginner  
**Time:** 20 minutes  
**Prerequisites:** Lesson 6.1 (Business Logic Overview)  
**Learning Outcomes:**
- Understand product catalog operations
- Know inventory management rules
- Recognize stock validation patterns

**Source Files:** `shopbot/products.py`, `shopbot/db.py` (products table)

---

## Context & Prerequisites

### Why This Matters

Product management is core to e-commerce. Understanding inventory rules (can't sell more than available, stock can't go negative) prevents overselling and data corruption.

### What You Should Know First

- Lesson 6.1: Business logic overview

### Where This Fits in ShopBot

Products service manages catalog queries and stock updates. Always validates before changing stock.

---

## Key Concepts

### Concept 1: Product Lookup

**File:** `shopbot/products.py` (lines 1–40)

```python
def fetch_product(product_id: int, conn=None) -> dict | None:
    """Fetch product by ID."""
    owned_conn = conn is None
    if conn is None:
        conn = get_connection()
    
    try:
        row = conn.execute(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        if owned_conn:
            conn.close()

def list_products(conn=None) -> list[dict]:
    """List all products."""
    owned_conn = conn is None
    if conn is None:
        conn = get_connection()
    
    try:
        rows = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
        return [dict(row) for row in rows]
    finally:
        if owned_conn:
            conn.close()
```

---

### Concept 2: Inventory Rules

**Rule 1: Can't sell more than available**
```python
if product["stock_quantity"] < quantity:
    return {"error": "insufficient_stock"}
```

**Rule 2: Stock can't go negative**
```python
new_stock = product["stock_quantity"] + delta  # delta is negative for sales
if new_stock < 0:
    return {"error": "stock_would_go_negative"}
```

**Rule 3: Can't order negative quantity**
```python
if quantity <= 0:
    return {"error": "quantity_must_be_positive"}
```

**File:** `shopbot/products.py` (lines 60–90)

```python
def update_stock(product_id: int, delta: int, conn=None) -> dict:
    """
    Update product stock (delta can be negative for sales).
    
    Business rules:
    - delta must not result in negative stock
    - atomic: all or nothing
    """
    owned_conn = conn is None
    if conn is None:
        conn = get_connection()
    
    try:
        conn.execute("BEGIN IMMEDIATE")
        
        # Fetch current stock
        product = fetch_product(product_id, conn=conn)
        if product is None:
            conn.rollback()
            return {"error": "product_not_found"}
        
        # Check would-be stock
        new_stock = product["stock_quantity"] + delta
        if new_stock < 0:
            conn.rollback()
            return {"error": "insufficient_stock"}
        
        # Update
        conn.execute(
            "UPDATE products SET stock_quantity = ? WHERE id = ?",
            (new_stock, product_id)
        )
        
        conn.commit()
        return {"success": True, "new_stock": new_stock}
    
    except sqlite3.Error:
        conn.rollback()
        return {"error": "update_failed"}
    
    finally:
        if owned_conn:
            conn.close()
```

---

### Concept 3: Stock Validation at Multiple Layers

**Layer 1: Database constraints**
```sql
CREATE TABLE products (
    stock_quantity INTEGER NOT NULL DEFAULT 0 CHECK (stock_quantity >= 0)
);
```

**Layer 2: Service layer validation**
```python
if new_stock < 0:
    return {"error": "insufficient_stock"}
```

**Layer 3: Tool layer validation (LLM boundary)**
```python
def place_order(product_id, quantity, user_id):
    # Validate quantity
    if not isinstance(quantity, int) or quantity <= 0:
        return {"error": "invalid_quantity"}
    # Delegate to service
    return _place_order(user_id, product_id, quantity)
```

**Why multiple layers?** Defense in depth—catch errors at each boundary.

---

## Hands-On: What To Do

### Exercise 1: Query Product Catalog

**Goal:** Test product lookup.

**Steps:**

1. **List products:**
   ```python
   from shopbot.products import list_products
   
   products = list_products()
   for p in products:
       print(f"{p['name']}: ${p['price']} (stock: {p['stock_quantity']})")
   ```

2. **Fetch specific product:**
   ```python
   from shopbot.products import fetch_product
   
   product = fetch_product(7)
   print(f"Product 7: {product}")
   ```

3. **Try non-existent product:**
   ```python
   product = fetch_product(999)
   print(f"Product 999: {product}")  # None
   ```

**Check Your Understanding:**
- Can you list all products? (Hint: yes)
- Can you fetch by ID? (Hint: yes)
- Does non-existent product return None? (Hint: yes)

---

### Exercise 2: Test Stock Validation

**Goal:** Verify inventory rules.

**Steps:**

1. **Check current stock:**
   ```python
   from shopbot.products import fetch_product
   
   product = fetch_product(7)
   print(f"Current stock: {product['stock_quantity']}")  # e.g., 10
   ```

2. **Sell some units:**
   ```python
   from shopbot.products import update_stock
   
   result = update_stock(7, delta=-3)  # Sell 3
   print(f"After sale: {result['new_stock']}")  # 7
   ```

3. **Try to oversell:**
   ```python
   result = update_stock(7, delta=-10)  # Try to sell 10 (only 7 left)
   print(f"Oversell result: {result}")  # {"error": "insufficient_stock"}
   ```

4. **Try negative delta:**
   ```python
   result = update_stock(7, delta=-50)  # Way too much
   print(f"Negative stock prevented: {result}")  # Error
   ```

**Check Your Understanding:**
- Can you decrease stock? (Hint: yes, with negative delta)
- Does stock prevent going negative? (Hint: yes, validation)
- Is update atomic? (Hint: yes, BEGIN IMMEDIATE)

---

### Exercise 3: Test Concurrent Stock Access

**Goal:** Understand race conditions in inventory.

**Scenario:** Two users try to buy last keyboard simultaneously.

**Steps:**

1. **Set up scenario:**
   ```python
   from shopbot.products import update_stock
   
   # Reduce stock to 1
   update_stock(7, delta=-9)  # Leave 1 keyboard
   ```

2. **Simulate concurrent access (sequential for testing):**
   ```python
   # User 1: Buy 1 keyboard (succeeds)
   result1 = update_stock(7, delta=-1)
   print(f"User 1: {result1}")  # {"success": True, "new_stock": 0}
   
   # User 2: Buy 1 keyboard (fails - already sold)
   result2 = update_stock(7, delta=-1)
   print(f"User 2: {result2}")  # {"error": "insufficient_stock"}
   ```

**Check Your Understanding:**
- Does first purchase succeed? (Hint: yes)
- Does second purchase fail? (Hint: yes, no stock left)
- Would transactions prevent overselling? (Hint: yes, BEGIN IMMEDIATE)

---

## Takeaways

**Remember:**
- Product lookup: By ID or list all
- Stock validation: Can't go negative, can't oversell
- Atomic updates: BEGIN IMMEDIATE prevents race conditions
- Defense in depth: DB constraints + service layer + tool validation
- Inventory is precious: Check before any stock change

**Avoid:**
- Trusting stock without checking (always validate)
- Updating stock without transactions (race conditions)
- Allowing negative stock (corrupts data)
- Skipping validation at multiple layers (one might fail)

**Next:** [Lesson 6.5: Error Handling in Services](lesson_6_5.md)

---

**Meta:** Inventory management is where business logic meets data integrity. Get it right once, and it works reliably forever.
