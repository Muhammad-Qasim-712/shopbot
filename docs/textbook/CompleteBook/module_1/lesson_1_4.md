# Lesson 1.4: Data Flow Through Layers

**Module:** 1 — Architecture & Mental Models  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 1.1-1.3  
**Learning Outcomes:**
- Trace a user action through all 5 layers
- Understand request-response patterns
- See error handling at each layer

**Source Files:** All shopbot/*.py files

---

## Context & Prerequisites

### Why This Matters

Understanding data flow makes architecture concrete. When you see how a user's action flows down through layers and back up, the architecture becomes less abstract.

### What You Should Know First

- Lesson 1.1-1.3: Architecture, rules, separation

### Where This Fits in ShopBot

This lesson is a capstone: tracing one complete interaction end-to-end.

---

## Key Concepts

### Concept 1: Complete Request Flow

Input enters at IO → Controller orchestrates → Service executes logic → Data layer persists → Response bubbles back up.

**Example:** User says "Buy 2 keyboards"

1. **IO (main.py):** Reads input from terminal
2. **Controller (agent.py):** Routes to LLM, orchestrates tool calls
3. **Service (orders.py):** Checks stock, creates order, updates inventory
4. **Data (db.py):** Executes SQL INSERT, UPDATE
5. **Response (back up):** "Order placed!"

### Concept 2: Error Handling is Distributed

Each layer handles errors and returns structured dicts (never throws uncaught exceptions).

### Concept 3: Transactions Span Multiple Calls

Service layer wraps multiple DB calls in `BEGIN IMMEDIATE`/`COMMIT` to ensure atomicity.

---

## Code in Context

**File:** `shopbot/orders.py` (lines 77–123) — Service orchestrates transactions

```python
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")  # Start transaction
        product = fetch_product(product_id, conn=conn)  # Data layer call 1
        if product["stock_quantity"] < quantity:
            conn.rollback()
            return {"success": False, "error": "insufficient_stock"}
        order_id = insert_order(user_id, product_id, quantity, conn=conn)  # Data layer call 2
        update_stock(product_id, -quantity, conn=conn)  # Data layer call 3
        conn.commit()  # All-or-nothing
        return {"success": True, "order_id": order_id}
    except sqlite3.Error:
        conn.rollback()
        return {"success": False, "error": "order_failed"}
    finally:
        conn.close()
```

---

## Hands-On: What To Do

### Exercise 1: Trace a Request End-to-End

Open all 5 files and follow `"Buy 2 keyboards"`:
- main.py: lines 142–176 (user input)
- agent.py: lines 177–211 (orchestration)
- tools.py: lines 59–70 (validation + delegation)
- orders.py: lines 77–123 (business logic)
- db.py: lines 378–405 (SQL)

**Check:** At which layer does each operation happen? (Input read, stock check, DB insert, user display)

### Exercise 2: Modify and Trace

Add a print statement to each layer and run `python -m shopbot chat`.

Type: `Buy 1 keyboard`

**See:** The flow cascade through all 5 layers in order.

---

## Takeaways

**Remember:**
- Flow: IO → Controller → Service → Data → back up to IO
- Each layer handles its responsibility only
- Errors surface as structured dicts, not exceptions
- Transactions wrap multi-layer DB operations

**Next:** Lesson 1.5

---

**Meta:** This is where abstraction becomes concrete.
