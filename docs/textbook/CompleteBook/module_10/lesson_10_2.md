# Lesson 10.2: Structural Patterns (Decorator, Adapter)

**Module:** 10 — Design Patterns  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 10.1 (Creational Patterns)  
**Learning Outcomes:**
- Understand Decorator and Adapter patterns
- Know how to add behavior without modifying existing code
- Recognize ShopBot's implicit use of these patterns

**Source Files:** `shopbot/tools.py`, `shopbot/agent.py`, `shopbot/main.py`

---

## Context & Prerequisites

### Why This Matters

Structural patterns solve the problem of "how do I combine objects/classes to form larger structures?" They enable adding behavior without modifying existing code, which is essential for open/closed principle.

### What You Should Know First

- Lesson 10.1: Creational patterns

### Where This Fits in ShopBot

ShopBot uses Decorator (tools wrapping services) and Adapter (CLI/Web adapting services) implicitly.

---

## Key Concepts

### Concept 1: Decorator Pattern

**Problem:** Add functionality to objects without modifying them.

**Pattern:** Wrap object, add behavior, delegate to wrapped object.

**File:** `shopbot/tools.py` (lines 80–110)

```python
# Service (core functionality)
def _place_order(user_id, product_id, quantity) -> dict:
    """Place order (pure business logic)."""
    # Check stock, insert, update
    return {"success": True, "order_id": 42}

# Decorator (wraps service, adds validation)
def place_order(product_id: int, quantity: int, user_id: int) -> dict:
    """Place order (decorator with LLM input validation)."""
    
    # Step 1: Validate input (NEW BEHAVIOR)
    try:
        input_data = OrderInput(product_id=product_id, quantity=quantity)
    except ValidationError as e:
        return {"error": "validation_error"}
    
    # Step 2: Delegate to service (ORIGINAL BEHAVIOR)
    return _place_order(user_id, input_data.product_id, input_data.quantity)
```

**Benefits:**
- Service stays pure (no validation logic)
- Tool adds validation without modifying service
- Can reuse service with different decorators

**Real-world decorator:**

```python
# Decorator with logging
def place_order_with_logging(product_id, quantity, user_id):
    logger.info(f"Placing order: user={user_id}, product={product_id}, qty={quantity}")
    result = place_order(product_id, quantity, user_id)
    logger.info(f"Order result: {result}")
    return result
```

---

### Concept 2: Adapter Pattern

**Problem:** Make incompatible interfaces work together.

**Pattern:** Adapt one interface to another.

**File:** `shopbot/main.py` (CLI adapter)

```python
# Service: Returns dict
def login_user(username, password) -> dict:
    return {"success": True, "token": "..."}

# Adapter: Click to dict
@cli.command()
@click.option("--username", prompt=True)
@click.option("--password", prompt=True, hide_input=True)
def login(username, password):
    """Login (adapter: Click → service)."""
    
    # Adapt: Get input from Click, call service
    result = login_user(username, password)
    
    # Adapt: Format output for Click
    if result["success"]:
        click.echo(f"✓ Logged in")
    else:
        click.echo(f"✗ {result['error']}")
```

**File:** `shopbot/api.py` (Web adapter)

```python
# Service: Returns dict (same)
def login_user(username, password) -> dict:
    return {"success": True, "token": "..."}

# Adapter: HTTP to dict
@app.post("/auth/login")
def api_login(request: LoginRequest):
    """Login (adapter: HTTP → service)."""
    
    # Adapt: Get input from HTTP, call service
    result = login_user(request.username, request.password)
    
    # Adapt: Format output for HTTP
    return LoginResponse(
        success=result["success"],
        token=result.get("token")
    )
```

**Benefit:** Same service, different adapters (CLI, Web, etc.)

---

### Concept 3: Decorator vs. Adapter

**Decorator:** Adds behavior to existing object
```python
# Tool decorator adds validation, then calls service
place_order (decorator) → _place_order (service)
```

**Adapter:** Makes incompatible interfaces compatible
```python
# CLI adapter converts Click → dict → Click
click input → login_user() → click output
```

**In ShopBot:**
- Decorators: Tools (add validation)
- Adapters: CLI/Web (convert I/O)

---

### Concept 4: Facade Pattern (Related)

**Problem:** Provide unified interface to complex subsystem.

**Pattern:** Single entry point to multiple components.

```python
# Facade: Agent provides single entry to complex flow
def process_message(user_message, session_token):
    """Facade: Single entry to validate → LLM loop → tool dispatch → history management."""
    
    # Clients just call this
    # Agent handles:
    # - Session validation
    # - Message history loading
    # - LLM loop orchestration
    # - Tool dispatch
    # - History persistence
    
    return {"success": True, "response": "..."}
```

**Benefit:** Clients don't need to know about LLM, tools, history, etc.

---

## Hands-On: What To Do

### Exercise 1: Observe Decorator in Action

**Goal:** See tool decorator wrapping service.

**Steps:**

1. **Call service directly (no validation):**
   ```python
   from shopbot.orders import _place_order
   
   # Service doesn't validate, just trusts
   result = _place_order(user_id=1, product_id="bad", quantity=2)
   # Might crash!
   ```

2. **Call decorator (with validation):**
   ```python
   from shopbot.tools import place_order
   
   # Decorator validates first
   result = place_order(product_id="bad", quantity=2, user_id=1)
   # Returns error dict (safe)
   ```

3. **Observe:**
   - Decorator adds validation layer
   - Service is unchanged
   - Same business logic, different interfaces

**Check Your Understanding:**
- Does decorator modify service? (Hint: no)
- Does decorator add behavior? (Hint: yes, validation)

---

### Exercise 2: Design Adapter for New Interface

**Goal:** Practice adapter pattern.

**Scenario:** Add batch job interface (admin tool).

**Design:**

```python
# Service (unchanged)
def place_order(user_id, product_id, quantity) -> dict:
    return {"success": True, "order_id": 42}

# Adapter: CSV to dict
def process_batch_orders(csv_file):
    """Adapter: CSV → service."""
    
    for row in csv.DictReader(csv_file):
        # Adapt: Parse CSV
        order = {
            "user_id": int(row["user_id"]),
            "product_id": int(row["product_id"]),
            "quantity": int(row["quantity"])
        }
        
        # Delegate: Call service
        result = place_order(**order)
        
        # Adapt: Format for CSV output
        print(f"Order {order['product_id']}: {'SUCCESS' if result['success'] else 'FAILED'}")
```

**Benefit:** No service changes, just new adapter.

---

### Exercise 3: Identify Pattern in Codebase

**Goal:** Spot patterns in ShopBot.

**Steps:**

1. **Find decorators:**
   ```bash
   grep -n "def [a-z_]*(" shopbot/tools.py | head -10
   # Each tool is a decorator
   ```

2. **Find adapters:**
   ```bash
   grep -n "@cli.command\|@app.post" shopbot/main.py shopbot/api.py
   # Each is an adapter
   ```

3. **Find facade:**
   ```bash
   grep -n "def process_message" shopbot/agent.py
   # Single entry point to complex flow
   ```

**Check Your Understanding:**
- How many decorators? (Hint: one per tool)
- How many adapters? (Hint: CLI + Web)

---

## Takeaways

**Remember:**
- Decorator: Adds behavior, wraps original
- Adapter: Makes incompatible interfaces compatible
- Facade: Hides complexity, provides single entry
- Benefits: Extensibility, reusability, flexibility
- ShopBot uses all three (implicitly)

**Avoid:**
- Decorators that change behavior (wrap and delegate)
- Adapters that duplicate logic (just translate)
- Facades that hide too much (simple operations stay simple)

**Next:** [Lesson 10.3: Behavioral Patterns (Observer, Strategy)](lesson_10_3.md)

---

**Meta:** Structural patterns are about composition—how objects fit together. The best code composes cleanly.
