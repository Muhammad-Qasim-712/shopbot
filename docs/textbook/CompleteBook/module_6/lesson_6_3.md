# Lesson 6.3: Order Management Flow

**Module:** 6 — Business Logic  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 6.2 (Service Functions & DI)  
**Learning Outcomes:**
- Understand order lifecycle and state machine
- Know how to implement check order status
- Recognize concurrency issues in order workflows

**Source Files:** `shopbot/orders.py`, `shopbot/db.py` (orders table)

---

## Context & Prerequisites

### Why This Matters

Orders have a lifecycle (pending → fulfilled). Understanding state transitions prevents invalid operations (e.g., cancelling already-fulfilled orders). State machines make business rules explicit.

### What You Should Know First

- Lesson 6.2: Service functions & DI

### Where This Fits in ShopBot

Orders progress through states. Business logic enforces valid transitions.

---

## Key Concepts

### Concept 1: Order State Machine

**States:**
```
pending  → fulfilled  → (terminal: can't change)
        ↘ cancelled   → (terminal: can't change)
```

**Valid transitions:**
- pending → fulfilled (fulfillment complete)
- pending → cancelled (user cancels before fulfillment)
- fulfilled → ✗ (can't change)
- cancelled → ✗ (can't change)

**File:** `shopbot/orders.py` (lines 200–240)

```python
def check_order_status(order_id: int, conn=None) -> dict[str, object]:
    """Check order status."""
    owned_conn = conn is None
    if conn is None:
        conn = get_connection()
    
    try:
        order = fetch_order(order_id, conn=conn)
        if order is None:
            return {"success": False, "error": "order_not_found"}
        
        return {
            "success": True,
            "order_id": order["id"],
            "status": order["status"],
            "created_at": order["created_at"],
        }
    finally:
        if owned_conn:
            conn.close()

def cancel_order(order_id: int, conn=None) -> dict[str, object]:
    """Cancel pending order (idempotent)."""
    owned_conn = conn is None
    if conn is None:
        conn = get_connection()
    
    try:
        conn.execute("BEGIN IMMEDIATE")
        
        order = fetch_order(order_id, conn=conn)
        if order is None:
            conn.rollback()
            return {"success": False, "error": "order_not_found"}
        
        # Can't cancel if already fulfilled
        if order["status"] != "pending":
            conn.rollback()
            return {"success": False, "error": "order_not_cancellable"}
        
        # Mark as cancelled
        conn.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            ("cancelled", order_id)
        )
        
        # Refund stock
        conn.execute(
            "UPDATE products SET stock_quantity = stock_quantity + ? WHERE id = ?",
            (order["quantity"], order["product_id"])
        )
        
        conn.commit()
        return {"success": True}
    
    except sqlite3.Error:
        conn.rollback()
        return {"success": False, "error": "cancel_failed"}
    
    finally:
        if owned_conn:
            conn.close()
```

---

### Concept 2: Idempotent Cancellation

**Problem:** User tries to cancel twice.

**Solution: Idempotent logic**

```python
# First cancel
cancel_order(order_id=7)
# order status: pending → cancelled ✓

# Second cancel (already cancelled)
cancel_order(order_id=7)
# order status: cancelled (no change)
# Should fail gracefully (or succeed idempotently)
```

**Pattern:**
```python
# Idempotent approach (fails silently)
if order["status"] != "pending":
    conn.rollback()
    return {"success": False, "error": "order_not_cancellable"}

# Alternative: Idempotent success
if order["status"] == "cancelled":
    return {"success": True}  # Already cancelled, return success
if order["status"] != "pending":
    return {"success": False, "error": "order_not_cancellable"}
```

---

### Concept 3: Race Conditions in State Transitions

**Problem (unsafe):**
```
Thread 1: Check order status = pending
Thread 2: Mark order as fulfilled
Thread 1: Cancel order (already fulfilled!) ✗
```

**Solution: Transactions**

```python
def cancel_order(order_id, conn=None):
    conn.execute("BEGIN IMMEDIATE")  # Lock row immediately
    
    order = fetch_order(order_id, conn=conn)  # Locked now
    
    if order["status"] != "pending":  # Check while locked
        conn.rollback()
        return {"error": "not_cancellable"}
    
    # Update while locked (no other thread can change status)
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", ("cancelled", order_id))
    
    conn.commit()  # Release lock
    return {"success": True}
```

---

## Hands-On: What To Do

### Exercise 1: Trace Order Lifecycle

**Goal:** Understand state transitions.

**Scenario:** User places order, then cancels it.

**Steps:**

1. **Place order:**
   ```python
   from shopbot.orders import place_order, check_order_status
   
   result = place_order(user_id=1, product_id=7, quantity=2)
   order_id = result["order_id"]
   
   # Check status
   status = check_order_status(order_id)
   print(f"Status after placement: {status['status']}")  # "pending"
   ```

2. **Cancel order:**
   ```python
   from shopbot.orders import cancel_order
   
   result = cancel_order(order_id)
   print(f"Cancel result: {result}")  # {"success": True}
   
   # Check status again
   status = check_order_status(order_id)
   print(f"Status after cancel: {status['status']}")  # "cancelled"
   ```

3. **Try to cancel again:**
   ```python
   result = cancel_order(order_id)
   print(f"Second cancel: {result}")  # {"success": False, "error": "order_not_cancellable"}
   ```

**Check Your Understanding:**
- Can you cancel pending order? (Hint: yes)
- Can you cancel cancelled order? (Hint: no, error)

---

### Exercise 2: Test Refund Logic

**Goal:** Verify stock is refunded on cancellation.

**Steps:**

1. **Check initial stock:**
   ```python
   from shopbot.db import get_connection
   
   conn = get_connection()
   c = conn.cursor()
   product = c.execute("SELECT stock_quantity FROM products WHERE id = 7").fetchone()
   initial_stock = product["stock_quantity"]
   print(f"Initial stock: {initial_stock}")
   ```

2. **Place order (decrements stock):**
   ```python
   from shopbot.orders import place_order
   
   place_order(user_id=1, product_id=7, quantity=2)
   
   product = c.execute("SELECT stock_quantity FROM products WHERE id = 7").fetchone()
   after_order = product["stock_quantity"]
   print(f"Stock after order: {after_order}")  # Should be initial - 2
   ```

3. **Cancel order (refunds stock):**
   ```python
   from shopbot.orders import cancel_order
   
   cancel_order(order_id=1)
   
   product = c.execute("SELECT stock_quantity FROM products WHERE id = 7").fetchone()
   after_cancel = product["stock_quantity"]
   print(f"Stock after cancel: {after_cancel}")  # Should equal initial
   ```

**Check Your Understanding:**
- Does cancellation refund stock? (Hint: yes)
- Is refund atomic with status change? (Hint: yes, same transaction)

---

### Exercise 3: Design State Machine for Shipment

**Goal:** Practice state machine thinking.

**Scenario:** Add shipment tracking.

**States:**
```
pending → processing → shipped → delivered
       ↘ cancelled
```

**Transitions:**
- pending → processing (start packing)
- processing → shipped (ship out)
- shipped → delivered (customer receives)
- any state → cancelled (only if not shipped)

**Rules to enforce:**
- Can't skip states (can't go pending → shipped directly)
- Can't go backwards (can't unship)
- Can cancel before shipped (after shipped, too late)

**Implementation:**
```python
def start_processing_order(order_id):
    """Transition pending → processing."""
    order = fetch_order(order_id)
    if order["status"] != "pending":
        return {"error": "order_not_in_pending_state"}
    
    # Transition
    update_order_status(order_id, "processing")
    return {"success": True}
```

---

## Takeaways

**Remember:**
- State machine: Explicit states + valid transitions
- Idempotent operations: Safe to call multiple times
- Transactions: Enforce state transitions atomically
- Refunds: Undo inventory changes on cancellation
- Timestamps: Track when state changes

**Avoid:**
- Unclear state transitions (document them!)
- Non-idempotent operations (cancelling twice fails)
- State changes without transactions (race conditions)
- Forgetting to refund inventory (loses stock)

**Next:** [Lesson 6.4: Product Catalog & Inventory](lesson_6_4.md)

---

**Meta:** State machines make business logic explicit. A few states + clear rules prevent subtle bugs and improve testability.
