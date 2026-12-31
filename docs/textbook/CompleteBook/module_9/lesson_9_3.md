# Lesson 9.3: Shared Business Logic Across Interfaces

**Module:** 9 — User Interfaces  
**Difficulty:** Advanced  
**Time:** 25 minutes  
**Prerequisites:** Lesson 9.1-9.2 (CLI and Web interfaces)  
**Learning Outcomes:**
- Understand multi-interface architecture
- Know how to avoid duplication across interfaces
- Recognize the dependency graph (I/O → Service → Data)

**Source Files:** `shopbot/main.py`, `shopbot/api.py`, `shopbot/orders.py`, `CLAUDE.md` (Section 3.1)

---

## Context & Prerequisites

### Why This Matters

The power of good architecture is that you can support unlimited interfaces (CLI, Web, mobile, batch jobs, webhooks) without duplicating business logic. Understanding this architecture pattern is essential for scalable systems.

### What You Should Know First

- Lesson 9.1: CLI interface
- Lesson 9.2: Web interface

### Where This Fits in ShopBot

ShopBot's layered architecture enables both CLI and Web API to use identical business logic.

---

## Key Concepts

### Concept 1: The Dependency Flow

**Layered architecture:**
```
┌─────────────┐     ┌─────────────┐
│  CLI (main) │     │ Web (api)   │  ← I/O Layer
├─────────────┼─────┴─────────────┤
│      Agent (process_message)     │  ← Controller Layer
├──────────────────────────────────┤
│ Services (orders, products, auth)│  ← Service Layer
├──────────────────────────────────┤
│   Database (db.py, SQLite)       │  ← Data Layer
└──────────────────────────────────┘
```

**Key rule:** Dependencies flow down only. CLI and Web never directly access services; they go through Agent. Agent never imports I/O. Services never import Agent.

---

### Concept 2: Zero Duplication Example

**Scenario: Place an order**

**CLI path:**
```python
# main.py
result = process_message("Buy 2 keyboards", token)
click.echo(f"Order: {result['response']}")

# agent.py
def process_message(msg, token):
    # ... LLM loop ...
    # LLM calls place_order tool
    # Tool delegates to service
    
# tools.py
def place_order(product_id, quantity, user_id):
    return _place_order(user_id, product_id, quantity)

# orders.py (service)
def _place_order(user_id, product_id, quantity):
    # Business logic (check stock, insert, update)
```

**Web path:**
```python
# api.py
@app.post("/orders")
def create_order(request: OrderRequest):
    result = place_order(user_id, request.product_id, request.quantity)
    return OrderResponse(success=result["success"], order_id=result["order_id"])

# Direct service call (no agent/LLM needed)
# orders.py (same service as above)
def place_order(user_id, product_id, quantity):
    # Identical business logic
```

**Duplication:** ZERO

**Key:** `place_order()` logic exists once, called from multiple interfaces.

---

### Concept 3: Interface Variations

**CLI + Web both support:**
- Place order
- Check status
- Cancel order
- List products

**But each implements differently:**

| Feature | CLI | Web | Service |
|---------|-----|-----|---------|
| Input | `click.prompt()` | HTTP JSON | Function params |
| Validation | Click | Pydantic | Python |
| Business logic | None (in service) | None (in service) | Here! |
| Output | `click.echo()` | HTTP JSON | Dict |

**Service is shared; I/O is not.**

---

### Concept 4: Adding New Interfaces Without Duplication

**To add GraphQL API:**
```python
# graphql_schema.py (new file, ~50 lines)
from shopbot.orders import place_order  # Import service, not agent

@graphql.mutation
def place_order(product_id, quantity, user_id):
    result = place_order(product_id, quantity, user_id)  # Same service
    return OrderMutation(success=result["success"])
```

**No business logic change. Just different I/O layer.**

**To add mobile API (same pattern):**
```python
# mobile_api.py (new file, ~50 lines)
def handle_order_request(body):
    result = place_order(body["product_id"], body["quantity"], user_id)
    return json_response(result)
```

**Same service. Different I/O.**

---

## Hands-On: What To Do

### Exercise 1: Trace One Operation Through All Layers

**Goal:** See how layers interact.

**Scenario:** User places order via both CLI and Web.

**CLI path:**
```
1. CLI: click.prompt("Buy 2 keyboards")
   ↓
2. Agent: process_message(message, token)
   ↓
3. Agent: _run_agentic_loop() → LLM calls place_order tool
   ↓
4. Tool: place_order(product_id=7, quantity=2, user_id=1)
   ↓
5. Service: _place_order(user_id=1, product_id=7, quantity=2)
   ↓
6. Data: fetch_product(7), insert_order(...), update_stock(...)
   ↓
7. Back up: {"success": True, "order_id": 42}
   ↓
8. CLI: click.echo("Order placed!")
```

**Web path:**
```
1. Web: POST /orders {"product_id": 7, "quantity": 2}
   ↓
2. API: api_create_order(request)
   ↓
3. Service: place_order(user_id=1, product_id=7, quantity=2)  ← SAME SERVICE
   ↓
4. Data: fetch_product(7), insert_order(...), update_stock(...)
   ↓
5. Back up: {"success": True, "order_id": 42}
   ↓
6. Web: HTTP 201 {"order_id": 42}
```

**Observation:** Both paths call identical service. Different I/O.

**Check Your Understanding:**
- Does service know about CLI or Web? (Hint: no, pure logic)
- Could you add GraphQL without changing service? (Hint: yes)

---

### Exercise 2: Verify No Duplication

**Goal:** Confirm business logic isn't duplicated.

**Steps:**

1. **Search for `place_order` definition:**
   ```bash
   grep -n "^def place_order" shopbot/*.py
   # Should find: orders.py (only once!)
   ```

2. **Search for `place_order` usage:**
   ```bash
   grep -n "place_order" shopbot/*.py
   # Should find:
   # - tools.py: wraps it
   # - api.py: calls it
   # - cli via agent.py (indirectly via tool call)
   ```

3. **Verify no copypaste:**
   ```bash
   # Try searching for similar code in multiple files
   # You shouldn't find duplication
   ```

**Check Your Understanding:**
- Is logic defined once? (Hint: yes, in orders.py)
- Is it called from multiple places? (Hint: yes, via tool/API)

---

### Exercise 3: Design New Interface

**Goal:** Practice adding interfaces without duplication.

**Scenario:** Add batch job interface (for admin tasks).

**Design:**

```python
# batch_jobs.py (new file)
from shopbot.orders import place_order  # Import service

def process_batch_orders(csv_file):
    """Batch place orders from CSV file."""
    with open(csv_file) as f:
        for row in csv.DictReader(f):
            result = place_order(
                user_id=row["user_id"],
                product_id=int(row["product_id"]),
                quantity=int(row["quantity"])
            )
            print(f"Order {row['order_id']}: {result['success']}")

# Usage:
# python -m shopbot.batch_jobs orders.csv
```

**Analysis:**
- Lines of new code: ~10 (just I/O handling)
- Duplicated business logic: 0
- Changes to services: 0
- Test coverage improvement: High (now have 3 interfaces testing same logic)

**Check Your Understanding:**
- Do you need to change service? (Hint: no)
- Can batch job reuse service? (Hint: yes)

---

## Takeaways

**Remember:**
- Services are interface-agnostic (CLI, Web, batch, webhooks all use same code)
- I/O layer is thin (just read input, call service, format output)
- Dependency graph flows down (I/O → Service → Data)
- Adding interfaces is cheap (just new I/O layer)
- Business logic defined once, used everywhere

**Avoid:**
- Duplicating logic across interfaces (violates DRY)
- Services knowing about interfaces (couples code)
- Complex I/O logic (keep it simple, format only)
- Different behavior per interface (same service = consistent behavior)

**Next:** [Lesson 9.4: Interface Testing Patterns](lesson_9_4.md)

---

**Meta:** The true test of architecture is whether you can add new interfaces without touching services. If you can't, the layers are tangled.
