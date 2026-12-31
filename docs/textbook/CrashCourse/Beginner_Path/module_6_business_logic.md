# Module 6: Business Logic & Order Management (60 minutes)

**Module:** 6 — Business Logic (Service Layer)  
**Duration:** 60 minutes (5 lessons compressed)  
**Difficulty:** Intermediate  
**Prerequisites:** Module 0 (Setup), Module 1 (Architecture), Module 4 (Database), Module 5 (Authentication)  
**Learning Outcomes:**
- Can design pure business logic functions (no I/O)
- Can implement order placement with stock validation
- Can use dependency injection for testability
- Can design service functions for reuse across interfaces
- Can handle errors and return consistent error dicts

**Source Files:** `shopbot/tools.py` (lines 1-150), `shopbot/auth.py` (service functions), CLAUDE.md (Section 3.2)

---

## Core Concepts

### Concept 1: Service Functions - Pure Logic, No I/O

**What it is:** A service function contains business logic only. It takes data as parameters, executes logic, returns a result dict. No I/O operations (database, files, network).

**Why it matters:** Pure functions are testable without mocks. Same function works for CLI and Web API because it doesn't know where data comes from or where results go.

**Visual - Separation of Concerns:**

```
CLI (Layer 5)
  ↓ Get user input
Agent (Layer 4)
  ↓ Route to tool
Tool Wrapper (Layer 3a - I/O)
  ↓ Read from database (Layer 2)
Service Function (Layer 3b - Pure Logic)
  ├─ Validate input
  ├─ Check business rules
  ├─ Calculate result
  └─ Return error dict OR success dict
  ↑ Result dict returned
Tool Wrapper
  ↑ Return to Agent
Agent
  ↑ Return to CLI
CLI
  ↑ Display to user

Key: Service function has NO database access
     Tool wrapper handles database
     Service only receives data + returns dict
```

**Real Code:**

```python
# File: shopbot/tools.py (lines 30-80)
# This is Layer 3b: PURE LOGIC, no I/O

def place_order_service(user_id: int, product_id: int, quantity: int, 
                       fetch_product_fn, create_order_fn) -> dict:
    """Place order using dependency injection.
    
    Args:
        user_id: Validated user ID (from session)
        product_id: Product to order
        quantity: Number of units
        fetch_product_fn: Function to fetch product (allows testing with mock)
        create_order_fn: Function to create order (allows testing with mock)
    
    Returns:
        {"success": True, "order_id": 42} or
        {"success": False, "error": "..."}
    """
    
    # Validate input (business logic)
    if quantity <= 0 or quantity > 1000:
        return {"success": False, "error": "quantity must be 1-1000"}
    
    # Get product using injected function (could be real DB or mock)
    product = fetch_product_fn(product_id)
    if not product:
        return {"success": False, "error": "product not found"}
    
    # Check business rule: stock availability
    if product["stock_quantity"] < quantity:
        return {"success": False, "error": "insufficient stock"}
    
    # Create order using injected function
    result = create_order_fn(user_id, product_id, quantity)
    return result  # Already a dict from layer below


# File: shopbot/tools.py (lines 85-120)
# This is Layer 3a: I/O WRAPPER, calls pure logic

def place_order_tool(user_id: int, product_id: int, quantity: int) -> dict:
    """Tool wrapper: Handles I/O, calls service."""
    
    # Get real database connection (Layer 2 I/O)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("BEGIN IMMEDIATE")
        
        # Define I/O functions for service
        def fetch_product(pid):
            cursor = conn.execute(
                "SELECT id, name, stock_quantity, price FROM products WHERE id = ?",
                (pid,)
            )
            row = cursor.fetchone()
            return {
                "id": row[0],
                "name": row[1],
                "stock_quantity": row[2],
                "price": row[3]
            } if row else None
        
        def create_order(uid, pid, qty):
            cursor = conn.execute(
                "INSERT INTO orders (user_id, product_id, quantity) VALUES (?, ?, ?)",
                (uid, pid, qty)
            )
            conn.execute(
                "UPDATE products SET stock_quantity = stock_quantity - ? WHERE id = ?",
                (qty, pid)
            )
            conn.commit()
            return {"success": True, "order_id": cursor.lastrowid}
        
        # Call pure service logic (no I/O inside)
        result = place_order_service(user_id, product_id, quantity,
                                     fetch_product_fn=fetch_product,
                                     create_order_fn=create_order)
        return result
    
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return {"success": False, "error": str(e)}
    finally:
        conn.close()
```

**Key Points:**
- Service function receives data as parameters
- Service function returns a dict (never raises exceptions)
- No database, file, or network calls inside service
- Testing: Pass mock functions instead of real ones
- Reuse: Same service works for CLI, Web API, tests

---

### Concept 2: Error Handling with Result Dicts

**What it is:** Instead of raising exceptions, return dicts with success/error fields. This makes errors explicit and easy to handle.

**Why it matters:** Exceptions propagate up through layers, creating coupling. Dicts are explicit—caller can see what failed and why.

**Pattern - Result Dict:**

```python
# Success case
return {
    "success": True,
    "order_id": 42,
    "total_price": 149.99
}

# Error case
return {
    "success": False,
    "error": "insufficient stock"
}

# Caller's responsibility: Check success field first
result = place_order_service(...)
if result["success"]:
    order_id = result["order_id"]
    # Handle success
else:
    error_msg = result["error"]
    # Handle error
```

**Why, not Exceptions:**

```python
# WRONG - Exception-based error handling
def place_order_bad(user_id, product_id, quantity):
    product = fetch_product(product_id)
    if not product:
        raise ProductNotFound("Product {} not found".format(product_id))
    if product["stock"] < quantity:
        raise InsufficientStock("Need {}, have {}".format(quantity, product["stock"]))
    # ...

# Caller must handle exceptions:
try:
    place_order(...)
except ProductNotFound:
    # Handle
except InsufficientStock:
    # Handle
except Exception:
    # Handle

# Problem: Exceptions couple service to caller
# Problem: Every call needs try/except


# RIGHT - Dict-based error handling
def place_order(user_id, product_id, quantity):
    product = fetch_product(product_id)
    if not product:
        return {"success": False, "error": "product not found"}
    if product["stock"] < quantity:
        return {"success": False, "error": "insufficient stock"}
    # ...

# Caller checks success flag:
result = place_order(...)
if result["success"]:
    # Use result["order_id"]
else:
    # Use result["error"]

# Benefit: Service returns data, caller decides what to do
# Benefit: No exception handling needed
# Benefit: LLM can see errors as strings
```

**Key Points:**
- Always return dicts for errors, not exceptions
- Include "success" boolean as first check
- Include "error" string describing what failed
- Include relevant data on success (order_id, etc.)

---

### Concept 3: Dependency Injection - Making Pure Logic Testable

**What it is:** Instead of calling database functions directly, pass them as parameters. This lets tests pass mock functions.

**Why it matters:** Pure logic shouldn't know about the database. By injecting dependencies, you decouple logic from I/O. Testing becomes trivial (no mocks needed—just pass test data).

**Without DI (Coupled):**

```python
# WRONG - Service directly calls database
def place_order(user_id, product_id, quantity):
    product = db.fetch_product(product_id)  # ← Direct database call
    if not product:
        return {"success": False}
    # ...

# Testing requires mocking db:
from unittest.mock import patch

with patch('db.fetch_product') as mock_fetch:
    mock_fetch.return_value = {"id": 1, "stock": 10}
    result = place_order(user_id=1, product_id=1, quantity=5)
    assert result["success"]
```

**With DI (Decoupled):**

```python
# RIGHT - Service receives dependency as parameter
def place_order(user_id, product_id, quantity,
                fetch_product_fn,  # ← Injected
                create_order_fn):  # ← Injected
    product = fetch_product_fn(product_id)  # ← Call injected function
    if not product:
        return {"success": False}
    # ...

# Testing: Just pass test functions
def test_place_order_insufficient_stock():
    # Mock functions: no database needed
    def mock_fetch(pid):
        return {"id": pid, "stock": 5}  # Low stock
    
    def mock_create(uid, pid, qty):
        return {"success": True, "order_id": 99}
    
    result = place_order(
        user_id=1, product_id=1, quantity=10,
        fetch_product_fn=mock_fetch,
        create_order_fn=mock_create
    )
    assert result["success"] is False  # Should fail: insufficient stock
    assert "insufficient" in result["error"]
```

**Key Points:**
- Pass I/O functions as parameters
- Service receives data, not connections
- Tests inject mock functions (no database setup)
- Real code injects real database functions

---

## How It Works in ShopBot

### Pattern 1: Complete Order Flow Through Layers

**Scenario:** User says "I want 3 widgets"

```
Layer 5 (IO): main.py
  ├─ Captures: "I want 3 widgets"
  └─ Passes to: agent.py

Layer 4 (Controller): agent.py
  ├─ Reads token from file
  ├─ Calls validate_session(token) → user_id=5
  ├─ Sends to LLM: "I want 3 widgets"
  ├─ LLM responds: "call place_order(product_id=1, quantity=3)"
  └─ Calls: tools.dispatch_tool(name="place_order", args={...}, user_id=5)

Layer 3a (Tool Wrapper): tools.py
  ├─ Receives: product_id=1, quantity=3, user_id=5
  ├─ Gets database connection
  ├─ Defines inject functions for service
  └─ Calls: place_order_service(user_id=5, product_id=1, quantity=3,
                                 fetch_product_fn=..., create_order_fn=...)

Layer 3b (Pure Logic): tools.py
  ├─ Validates: quantity 1-1000? ✓
  ├─ Calls: fetch_product_fn(1) → {"stock": 10}
  ├─ Checks: 10 >= 3? ✓
  ├─ Calls: create_order_fn(5, 1, 3) → {"order_id": 42}
  └─ Returns: {"success": True, "order_id": 42}

Layer 3a (Tool Wrapper): tools.py
  └─ Returns: {"success": True, "order_id": 42}

Layer 4 (Controller): agent.py
  ├─ Gets result: {"success": True, "order_id": 42}
  ├─ Builds message: "Order #42 placed"
  ├─ Sends to LLM
  └─ Returns: "Your order #42 for 3 widgets has been placed!"

Layer 5 (IO): main.py
  └─ Displays: "ShopBot: Your order #42 for 3 widgets has been placed!"
```

---

## Common Pitfalls to Avoid

### ✗ Mistake 1: Business Logic in Database Layer

**What happens:**
- When: You put validation in db.py
- Result: Can't test validation without database
- Why: Each layer has one responsibility

**The wrong way:**
```python
# WRONG - Validation in Layer 2 (database layer)
# File: shopbot/db.py
def place_order(user_id, product_id, quantity):
    # Validation here (wrong layer!)
    if quantity < 1 or quantity > 100:
        return {"error": "invalid quantity"}
    if quantity > MAX_ORDER_SIZE:
        return {"error": "order too large"}
    # ... SQL ...

# Problem: Tests need database to test validation
# Problem: Validation logic mixed with SQL
```

**The right way:**
```python
# RIGHT - Validation in Layer 3 (service layer)
# File: shopbot/tools.py (Layer 3b - pure logic)
def place_order_service(user_id, product_id, quantity, ...):
    # Validation here (correct layer!)
    if quantity < 1 or quantity > 100:
        return {"success": False, "error": "quantity must be 1-100"}
    if quantity > MAX_ORDER_SIZE:
        return {"success": False, "error": "order exceeds maximum"}
    # ... no SQL, just logic ...

# Benefit: Test validation without database
```

**Why it matters:** Layering enables easy testing and reuse.

---

### ✗ Mistake 2: Raising Exceptions Instead of Returning Dicts

**What happens:**
- When: You raise ProductNotFound() in service
- Result: Caller must use try/except
- Why: Exceptions couple service to caller

**The wrong way:**
```python
# WRONG - Raising exceptions
def place_order(user_id, product_id, quantity):
    product = fetch_product(product_id)
    if not product:
        raise ProductNotFound()  # ← Exception (couples layers)
    if product["stock"] < quantity:
        raise InsufficientStock()

# Caller:
try:
    result = place_order(...)
except ProductNotFound:
    error = "product not found"
except InsufficientStock:
    error = "insufficient stock"
```

**The right way:**
```python
# RIGHT - Returning error dicts
def place_order(user_id, product_id, quantity):
    product = fetch_product(product_id)
    if not product:
        return {"success": False, "error": "product not found"}  # ← Dict
    if product["stock"] < quantity:
        return {"success": False, "error": "insufficient stock"}

# Caller:
result = place_order(...)
if result["success"]:
    # Handle success
else:
    error = result["error"]  # Simple, no try/except
```

**Why it matters:** Dicts make errors explicit and decouple layers.

---

### ✗ Mistake 3: Forgetting Dependency Injection (Hard to Test)

**What happens:**
- When: Service directly calls database functions
- Result: Tests must mock database
- Why: Dependencies are embedded, not injected

**The wrong way:**
```python
# WRONG - No dependency injection
def place_order(user_id, product_id, quantity):
    product = db.fetch_product(product_id)  # ← Direct call (not injected)
    # ...

# Testing requires complex mocking:
with patch('db.fetch_product') as mock:
    mock.return_value = {"stock": 10}
    result = place_order(1, 1, 5)
```

**The right way:**
```python
# RIGHT - Dependency injection
def place_order(user_id, product_id, quantity,
                fetch_product_fn):  # ← Injected as parameter
    product = fetch_product_fn(product_id)  # ← Use injected
    # ...

# Testing: Just pass test function
def mock_fetch(pid):
    return {"stock": 10}

result = place_order(1, 1, 5, fetch_product_fn=mock_fetch)  # ← Pass mock
```

**Why it matters:** DI makes testing trivial (no mock library needed).

---

## Hands-On Exercises

### Exercise 1: Design a Service Function (5 minutes)

**Goal:** Practice pure business logic

**Task:**
1. Design a service function: `cancel_order(order_id: int, user_id: int) -> dict`
2. Business rules to check:
   - Order exists
   - Order belongs to this user (no canceling someone else's order)
   - Order status is "pending" (can't cancel fulfilled orders)
3. Return: `{"success": True}` or `{"success": False, "error": "..."}`
4. NO database calls (use injected functions)

**Expected behavior:**
```python
cancel_order(order_id=42, user_id=5,
             fetch_order_fn=...,
             update_order_fn=...)

# Valid cancellation
→ {"success": True}

# Order belongs to different user
→ {"success": False, "error": "order not found"}

# Order already fulfilled
→ {"success": False, "error": "cannot cancel fulfilled order"}
```

---

### Exercise 2: Test Service Function with Dependency Injection (5 minutes)

**Goal:** Test without database

**Task:**
1. Define mock functions:
   - `mock_fetch_order(oid)` → returns test order dict
   - `mock_update_order(oid, status)` → returns success dict
2. Call your `cancel_order` function with mock functions
3. Verify:
   - Order exists case passes
   - Order belongs to wrong user case fails
   - Order is fulfilled case fails

**Example:**
```python
def mock_fetch_order(oid):
    return {"id": 42, "user_id": 5, "status": "pending"}

def mock_update_order(oid, status):
    return {"success": True}

result = cancel_order(order_id=42, user_id=5,
                     fetch_order_fn=mock_fetch_order,
                     update_order_fn=mock_update_order)
assert result["success"] is True
```

---

## Success Criteria

After this module, you should be able to:

- [ ] Design pure service functions (no I/O)
- [ ] Return error dicts instead of raising exceptions
- [ ] Use dependency injection for testability
- [ ] Implement order placement with validation
- [ ] Explain why layers separate business logic from I/O

**If you can check all boxes → You understand the service layer.**

---

## Takeaways

**Remember these 3 things:**

1. **Services are pure logic** → No database, files, or network inside. Everything comes as parameters, everything returns as dicts.

2. **Return dicts, not exceptions** → Error dicts are explicit, don't couple layers, and the LLM can read them as strings.

3. **Dependency injection enables testing** → Pass database functions as parameters. Tests inject mock functions, no setup needed.

**Next module builds on:** Module 7 (Tools) wraps services with JSON schema validation and LLM integration.

⏱️ **Time: 60 min**
