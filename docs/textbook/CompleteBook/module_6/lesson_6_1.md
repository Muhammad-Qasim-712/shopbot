# Lesson 6.1: Business Logic Overview

**Module:** 6 — Business Logic  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 1.3 (Separation of Concerns), Lesson 4.1 (SQLite Basics)  
**Learning Outcomes:**
- Understand business logic layer responsibilities
- Know how to structure service functions
- Recognize ShopBot's business rules

**Source Files:** `shopbot/orders.py`, `shopbot/products.py`, `CLAUDE.md` (Section 3.1-3.2)

---

## Context & Prerequisites

### Why This Matters

Business logic is the "rules engine" of your app. It enforces business constraints (can't sell more than stock, orders have lifecycle states). Understanding business logic separately from I/O and data layers makes code testable and maintainable.

### What You Should Know First

- Lesson 1.3: Separation of concerns
- Lesson 4.1: SQLite basics

### Where This Fits in ShopBot

Service layer (orders.py, products.py) contains all business rules. No I/O, no LLM coupling, pure logic.

---

## Key Concepts

### Concept 1: Business Logic vs. Data Access

**Data access (db.py):** Raw SQL
```python
def fetch_product(product_id: int) -> dict:
    """Fetch row from products table."""
    c.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    return dict(c.fetchone())
```

**Business logic (orders.py):** Decision-making
```python
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Place order (check stock, create order, update inventory)."""
    product = fetch_product(product_id)  # Call db layer
    
    # Business rule: Check stock
    if product["stock_quantity"] < quantity:
        return {"success": False, "error": "insufficient_stock"}
    
    # Business rule: Create order + update stock (atomic)
    order_id = insert_order(user_id, product_id, quantity)
    update_stock(product_id, -quantity)
    
    return {"success": True, "order_id": order_id}
```

**Key:** Business logic calls data access, not vice versa.

---

### Concept 2: ShopBot's Business Rules

**Rule 1: Stock Management**
```
Can't sell more than available quantity
Can't have negative stock
```

**Rule 2: Order Lifecycle**
```
Order created → pending (awaiting fulfillment)
Order fulfilled → can't cancel
Order cancelled → can't undo (idempotent)
```

**Rule 3: User Sessions**
```
Must be logged in to place order
Session expires after 24 hours
```

**Rule 4: Product Catalog**
```
Product name must be unique
Price must be positive
Stock can't be negative
```

---

### Concept 3: Service Layer Architecture

**File:** `shopbot/orders.py` (lines 1–20)

```python
from shopbot.db import (
    get_connection,
    fetch_product,
    insert_order,
    update_stock,
)
from shopbot.config import SOME_CONSTANT

class OrderService:
    """Service for order management (no I/O, no LLM)."""
    
    def place_order(
        self,
        user_id: int,
        product_id: int,
        quantity: int
    ) -> dict[str, object]:
        """
        Place order for user.
        
        - Validates product exists
        - Checks stock availability
        - Creates order atomically
        - Updates inventory
        
        Returns: {"success": bool, "order_id": int | "error": str}
        """
        # Implementation (see Lesson 6.3)
        pass
```

**Key properties:**
- **Pure logic:** No print, no HTTP, no LLM
- **Testable:** Can test with in-memory DB
- **Reusable:** CLI, Web, batch jobs all use same logic
- **Typed:** Clear input/output contracts

---

## Hands-On: What To Do

### Exercise 1: Identify Business Rules

**Goal:** Understand what counts as business logic.

**Scenario:** Building an e-commerce site. Which lines are business logic vs. data access?

```python
# Line 1: Business Logic or Data Access?
product = fetch_product(product_id)  # Data access (DB)

# Line 2: Business Logic or Data Access?
if product["stock_quantity"] < quantity:  # Business logic (rule check)
    return {"error": "insufficient_stock"}

# Line 3: Business Logic or Data Access?
order_id = insert_order(user_id, product_id, quantity)  # Data access (DB)

# Line 4: Business Logic or Data Access?
update_stock(product_id, -quantity)  # Data access (DB)

# Line 5: Business Logic or Data Access?
send_email(user, f"Order {order_id} confirmed")  # I/O (email)

# Line 6: Business Logic or Data Access?
return {"success": True, "order_id": order_id}  # Business logic (response)
```

**Answers:**
- Line 1: Data access
- Line 2: Business logic (stock rule)
- Line 3: Data access
- Line 4: Data access
- Line 5: I/O (belongs in main.py, not here)
- Line 6: Business logic (response format)

**Check Your Understanding:**
- Should business logic access the database? (Hint: yes, via db layer)
- Should business logic send emails? (Hint: no, defer to I/O layer)

---

### Exercise 2: List Business Rules

**Goal:** Extract business logic from ShopBot code.

**Steps:**

1. **Open orders.py:**
   ```bash
   grep -n "if " shopbot/orders.py | head -10
   ```

2. **List the rules:**
   - "stock_quantity < quantity" → Can't oversell
   - "order.status != 'pending'" → Can't cancel fulfilled order
   - Others?

3. **Ask:** Are these rules enforced anywhere else?
   ```bash
   grep -n "stock_quantity" shopbot/*.py
   # Should find only in orders.py (single place)
   ```

**Check Your Understanding:**
- Where are business rules enforced? (Hint: service layer only)
- Could you accidentally bypass a rule? (Hint: no, if calling service layer)

---

### Exercise 3: Design Service Layer for New Feature

**Goal:** Practice business logic thinking.

**Scenario:** Add "product ratings" feature.

**Business rules:**
- Users can rate products 1-5 stars
- Each user can only rate each product once
- Can update/delete own rating
- Admins can moderate ratings

**Design (service layer):**
```python
def submit_rating(user_id: int, product_id: int, rating: int) -> dict:
    """
    Submit or update rating.
    
    Business rules:
    - rating must be 1-5
    - user can only have one rating per product (update if exists)
    """
    if not 1 <= rating <= 5:
        return {"error": "rating_out_of_range"}
    
    # Check if product exists
    product = fetch_product(product_id)
    if product is None:
        return {"error": "product_not_found"}
    
    # Upsert rating (update if exists, insert if not)
    rating_id = upsert_rating(user_id, product_id, rating)
    
    return {"success": True, "rating_id": rating_id}

def delete_rating(user_id: int, product_id: int) -> dict:
    """
    Delete user's rating (idempotent).
    
    Business rule:
    - Users can only delete own ratings
    - Idempotent (deleting twice succeeds both times)
    """
    delete_user_rating(user_id, product_id)
    return {"success": True}
```

**Check Your Understanding:**
- Where do business rules live? (Hint: service functions)
- Is rating validation here or in DB? (Hint: both—service first, DB CHECK constraint backs it up)

---

## Takeaways

**Remember:**
- Business logic: Rules engine (stock checks, order lifecycle, uniqueness)
- Service layer: No I/O, no LLM, pure Python
- Calls down to data layer (db.py)
- Called from I/O layer (main.py, api.py, tools.py)
- Testable without mocking HTTP/LLM

**Avoid:**
- Business logic in I/O layer (makes reuse hard)
- Business logic in data layer (DB shouldn't enforce business rules)
- Scattering rules across files (single source of truth)

**Next:** [Lesson 6.2: Service Functions & Dependency Injection](lesson_6_2.md)

---

**Meta:** Business logic is where domain expertise lives. A well-organized service layer makes your domain rules explicit and verifiable.
