# Module 1: Architecture & 5-Layer Model (45 minutes)

**Module:** 1 — Architecture & Mental Models  
**Duration:** 45 minutes (compressed from 5 detailed lessons)  
**Difficulty:** Intermediate  
**Prerequisites:** Module 0 (Setup complete)  
**Learning Outcomes:**
- Can draw and explain the 5-layer architecture
- Can apply the "never import upward" rule
- Can trace data flow from user input → database → response
- Can explain why each layer exists and cannot be combined

**Source Files:** `shopbot/main.py`, `shopbot/agent.py`, `shopbot/tools.py`, `shopbot/auth.py`, `shopbot/db.py`, `CLAUDE.md` (Section 3.1)

---

## Core Concepts

### Concept 1: The Five Layers - Strict Separation of Concerns

**What it is:** ShopBot is divided into exactly 5 layers. Each layer handles ONE responsibility. Data flows downward only; no layer imports from layers above it.

**Why it matters:** This single rule prevents 90% of architectural bugs. It enables testing services without mocking the UI, deploying the same service via CLI and Web API, and debugging by isolating problems to specific layers.

**Visual:**

```
┌──────────────────────────────────────────────────┐
│ Layer 5: IO (User Interaction)                   │ main.py, api.py
│ "What does the user see/hear?"                   │
└────────────┬─────────────────────────────────────┘
             ↓ (only downward)
┌──────────────────────────────────────────────────┐
│ Layer 4: Controller (Orchestration)              │ agent.py
│ "Route input, call tools, build response"        │
└────────────┬─────────────────────────────────────┘
             ↓
┌──────────────────────────────────────────────────┐
│ Layer 3: Service (Business Logic + Tools)        │ tools.py, auth.py
│ "Validate input, execute business rules"         │
└────────────┬─────────────────────────────────────┘
             ↓
┌──────────────────────────────────────────────────┐
│ Layer 2: Data (Raw Database)                     │ db.py
│ "Execute SQL, return results"                    │
└────────────┬─────────────────────────────────────┘
             ↓
┌──────────────────────────────────────────────────┐
│ Layer 1: Configuration                           │ config.py
│ "Constants, environment variables"               │
└──────────────────────────────────────────────────┘
```

**The Golden Rule:** `db.py` has NO IDEA `main.py` exists. `main.py` only knows about `agent.py`. Each layer only calls the layer directly below it.

**Key Points:**
- Violating downward-only flow creates circular dependencies (code becomes fragile)
- Same services (Layer 3) work for CLI (Layer 5) and Web API (Layer 5) because services don't know which interface called them
- Testing Layer 3 requires no mocks because I/O is in Layer 2, passed as parameters

---

### Concept 2: Each Layer Has ONE Responsibility

**What it is:** Every layer has a specific job. Mixing responsibilities across layers creates tightly-coupled, hard-to-test code.

**Why it matters:** When one responsibility fails, you know exactly which layer to debug. When requirements change, you know exactly which file to edit.

**Layer Breakdown:**

| Layer | File(s) | Responsibility | Input | Output | Rule |
|-------|---------|-----------------|-------|--------|------|
| 5 (IO) | `main.py` | Parse user input, display response | Terminal input | Terminal output | Never touches database directly |
| 4 (Controller) | `agent.py` | Route to tools, manage message history | User input, tool results | LLM response | Never contains business logic |
| 3 (Service) | `auth.py`, `tools.py` | Business rules, validation | Parameters | Dict with success/error | Never does I/O (file/network/DB) |
| 2 (Data) | `db.py` | Execute SQL, manage transactions | SQL query, parameters | Raw results | Pure SQL, no validation |
| 1 (Config) | `config.py` | Constants, secrets | Environment | Config dict | Read-only, no logic |

**Real Code Examples:**

```python
# File: shopbot/main.py (Layer 5)
# ONLY: Parse CLI input, display output
@click.command()
def chat():
    """Chat with ShopBot."""
    user_input = click.prompt("You")
    response = run_agent(user_input)  # Call Layer 4
    click.echo(f"ShopBot: {response}")
    # No database access! No business logic! Just I/O.
```

```python
# File: shopbot/agent.py (Layer 4)
# ONLY: Route to tools, manage LLM
def run_agent(user_input: str) -> str:
    """Orchestrate agent loop."""
    messages = [{"role": "user", "content": user_input}]
    while True:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            tools=TOOL_DEFINITIONS  # Layer 3
        )
        # Dispatch tools, accumulate results
        # No database queries! Just routing.
```

```python
# File: shopbot/tools.py (Layer 3)
# ONLY: Validate input, call service, return result
def place_order_tool(user_id: int, product_id: int, quantity: int) -> dict:
    """Validate order parameters, call service."""
    if quantity < 1 or quantity > 1000:
        return {"success": False, "error": "quantity must be 1-1000"}
    
    result = db.place_order(user_id, product_id, quantity)  # Call Layer 2
    return result
    # No I/O! No SQL! Just validation and delegation.
```

```python
# File: shopbot/db.py (Layer 2)
# ONLY: Execute SQL, return results
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Execute order placement transaction."""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute("SELECT stock_quantity FROM products WHERE id = ?", (product_id,))
        stock = cursor.fetchone()[0]
        
        conn.execute("UPDATE products SET stock_quantity = ? WHERE id = ?",
                    (stock - quantity, product_id))
        conn.execute("INSERT INTO orders (...) VALUES (...)")
        conn.commit()
        return {"success": True}
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return {"success": False, "error": str(e)}
    finally:
        conn.close()
    # Just SQL! No business logic (that's Layer 3's job).
```

**Key Points:**
- Layer 3 checks "is quantity valid?" (business rule)
- Layer 2 checks "does product exist?" (database constraint)
- This separation means: testing quantity validation doesn't need a database

---

### Concept 3: Data Flow Through Layers (The Complete Path)

**What it is:** A user message travels down through all layers, executes, and comes back up as a response.

**Why it matters:** Understanding the complete path helps you debug. When something breaks, you can trace which layer failed.

**Real Scenario: User Orders 3 Widgets**

```
START: User at terminal types "I want 3 widgets"
  ↓
Layer 5 (IO): main.py
  └─ Captures: "I want 3 widgets"
  └─ Passes to: agent.py

Layer 4 (Controller): agent.py
  └─ Sends to LLM: "I want 3 widgets" + TOOL_DEFINITIONS
  └─ LLM reads tool schema: "place_order needs: product_id, quantity"
  └─ LLM responds: "I'll call place_order(product_id=1, quantity=3)"

Layer 3 (Service): tools.py
  └─ Receives: product_id=1, quantity=3
  └─ Validates: quantity is 1-1000? ✓
  └─ Calls: db.place_order(user_id=1, product_id=1, quantity=3)

Layer 2 (Data): db.py
  └─ Receives SQL execution request
  └─ Executes: BEGIN IMMEDIATE (lock database)
  └─ SELECT stock FROM products WHERE id=1 → 10 units available
  └─ UPDATE products SET stock = 7 WHERE id=1
  └─ INSERT INTO orders (...) → order_id=42
  └─ COMMIT (all-or-nothing transaction)
  └─ Returns: {"success": True, "order_id": 42}

Layer 3 (Service): tools.py (continues)
  └─ Receives: success=True, order_id=42
  └─ Returns to Layer 4: {"success": True, "order_id": 42}

Layer 4 (Controller): agent.py (continues)
  └─ Sees tool result: order_id=42
  └─ Builds message: "Tool returned: order created #42"
  └─ Sends to LLM for final response
  └─ LLM reads result, generates: "Order #42 created for 3 widgets!"
  └─ Returns to Layer 5: "Order #42 created for 3 widgets!"

Layer 5 (IO): main.py (continues)
  └─ Receives: "Order #42 created for 3 widgets!"
  └─ Displays to user: "ShopBot: Order #42 created for 3 widgets!"

END: User sees confirmation
```

**Key Points:**
- Each layer only knows about the layer below it
- Request flows down (5→4→3→2→1), response flows up (1→2→3→4→5)
- If something breaks at Layer 2 (database error), it returns an error dict
- Layer 3 receives the error, returns it up
- Layer 4 sees the error, tells LLM "order failed"
- LLM generates response explaining failure
- User sees: "Sorry, order failed: insufficient stock"

---

## How It Works in ShopBot

### Pattern 1: Same Service, Different Interfaces

**Scenario:** We want both CLI and Web API to use identical business logic

**Without Layers (coupled code):**
```python
# WRONG - CLI code directly calls database
def cli_login(username, password):
    # Database query
    user = sqlite3.execute("SELECT * FROM users WHERE username = ?")
    # Display result
    print(f"Logged in: {user['id']}")

# Now we need Web API. Copy-paste?
def api_login(username, password):
    # Same database query
    user = sqlite3.execute("SELECT * FROM users WHERE username = ?")
    # Different display (JSON)
    return {"user_id": user['id']}
    
# Problem: Business logic duplicated. Both need to change if bcrypt changes.
```

**With Layers (separated concerns):**
```python
# File: shopbot/auth.py (Layer 3 - one service)
def login_user(username: str, password: str) -> dict:
    """One implementation used by all interfaces."""
    user = db.fetch_user_by_username(username)
    if not user:
        return {"success": False, "error": "user not found"}
    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return {"success": False, "error": "invalid password"}
    token = str(uuid.uuid4())
    db.insert_session(token, user["id"])
    return {"success": True, "token": token}

# File: shopbot/main.py (Layer 5 - CLI)
def cli_login():
    username = click.prompt("Username")
    password = click.prompt("Password", hide_input=True)
    result = login_user(username, password)  # Call Layer 3 service
    if result["success"]:
        click.echo(f"Logged in! Token: {result['token']}")
    else:
        click.echo(f"Login failed: {result['error']}")

# File: shopbot/api.py (Layer 5 - Web API)
@app.post("/login")
def api_login(request: LoginRequest):
    result = login_user(request.username, request.password)  # Same service
    return {"success": result["success"], "token": result.get("token")}
    
# Benefit: Business logic in ONE place (Layer 3). Both CLI and API use it.
```

---

## Common Pitfalls to Avoid

### ✗ Mistake 1: Importing Upward (Breaking the Rule)

**What happens:**
- When: You write `db.py` and add `from shopbot.main import ...` (importing from Layer above)
- Result: Circular import, code fragile, tests require mocks
- Why: Violates "never import upward" rule

**The wrong way:**
```python
# File: shopbot/db.py (Layer 2)
# WRONG - Imports from Layer 5
from shopbot.main import get_user_input  # ← Breaking the rule

def place_order(user_id, product_id, quantity):
    # Ask user for confirmation
    confirmed = get_user_input("Confirm order? y/n")  # ← I/O in data layer!
    if not confirmed:
        return {"cancelled": True}
    # ...
    
# Problem 1: db.py now depends on main.py
# Problem 2: Can't test db.place_order without mocking main.py
# Problem 3: db.py is no longer reusable (it's coupled to CLI)
```

**The right way:**
```python
# File: shopbot/db.py (Layer 2)
# RIGHT - No upward imports
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """Execute order in database."""
    conn = sqlite3.connect(DB_PATH)
    # ... just SQL ...
    return {"success": True, "order_id": 42}
    # No I/O! No user prompts!

# File: shopbot/tools.py (Layer 3)
def place_order_tool(...) -> dict:
    """Validate, ask for confirmation, call service."""
    # Ask for confirmation here (Layer 3, not Layer 2)
    # Then call db.place_order(...)
```

**Why it matters:** Without downward-only flow, you create a tangled mess. With it, each layer is independently testable.

---

### ✗ Mistake 2: Putting Business Logic in the Wrong Layer

**What happens:**
- When: You put validation in db.py or I/O in auth.py
- Result: Logic is in wrong place, tests become complicated
- Why: Layers have clear responsibilities

**The wrong way:**
```python
# File: shopbot/db.py (Layer 2)
# WRONG - Business logic in data layer
def place_order(user_id, product_id, quantity):
    # Validation (this is business logic, Layer 3's job)
    if quantity < 1 or quantity > 100:
        return {"error": "Invalid quantity"}
    if not product_exists(product_id):
        return {"error": "Product not found"}
    # ... SQL ...
    
# Problem: Can't test validation without database
# Problem: Multiple places need quantity validation, but it's trapped in db.py
```

**The right way:**
```python
# File: shopbot/tools.py (Layer 3)
def place_order_tool(product_id: int, quantity: int) -> dict:
    """Validation is Layer 3's job."""
    if quantity < 1 or quantity > 100:
        return {"success": False, "error": "quantity must be 1-100"}
    if not product_exists(product_id):  # Call db to check
        return {"success": False, "error": "product not found"}
    
    # Business logic passes, call service
    result = db.place_order(user_id, product_id, quantity)
    return result

# File: shopbot/db.py (Layer 2)
def place_order(user_id: int, product_id: int, quantity: int) -> dict:
    """No validation, just SQL."""
    # Assume input is valid (validation happened in Layer 3)
    # ... execute transaction ...
    
# Benefit: Validation is testable without database
```

**Why it matters:** Clear separation means tests are simpler and focused.

---

### ✗ Mistake 3: Skipping a Layer

**What happens:**
- When: Layer 5 directly calls Layer 2 (skipping layers 4, 3)
- Result: CLI is tightly coupled to database, tests are fragile
- Why: Layers exist for a reason (separation of concerns)

**The wrong way:**
```python
# File: shopbot/main.py (Layer 5)
# WRONG - Directly calls Layer 2
def cli_order():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO orders ...")  # ← Skipping layers 4, 3
    
# Problem: main.py now depends on database schema
# Problem: Can't test CLI without database
# Problem: Database changes break CLI
```

**The right way:**
```python
# File: shopbot/main.py (Layer 5)
# RIGHT - Uses all layers
def cli_order():
    user_input = "I want 3 widgets"
    response = run_agent(user_input)  # Layer 4
    # Layer 4 calls Layer 3 (tools) → Layer 2 (db)
    
# All layers involved, clean separation of concerns
```

**Why it matters:** Skipping layers defeats the purpose of having them.

---

## Hands-On Exercises

### Exercise 1: Trace a Complete Flow (5 minutes)

**Goal:** Understand how data flows through all 5 layers

**Task:**
1. Imagine a user types: "What products do you have?"
2. On paper or terminal, write down:
   - What Layer 5 does (main.py)
   - What Layer 4 does (agent.py)
   - What Layer 3 does (tools.py)
   - What Layer 2 does (db.py)
3. For each layer, write:
   - Input: What does it receive?
   - Output: What does it return?
   - Responsibility: What is its ONE job?

**Expected flow:**
```
Layer 5: Capture "What products do you have?"
Layer 4: Send to LLM with tool definitions
Layer 3: LLM calls get_products() tool
Layer 2: Execute: SELECT * FROM products
Layer 2: Return results
Layer 3: Return results to Layer 4
Layer 4: LLM reads results, generates response
Layer 5: Display response to user
```

**Verify your understanding:**
- [ ] Can you name what each layer does?
- [ ] Can you explain why db.py doesn't know about main.py?
- [ ] Can you say which layer handles "validation"?

---

### Exercise 2: Identify Layer Violations (5 minutes)

**Goal:** Spot when layers are crossing (a common bug)

**Scenario:** Here's broken code. Find the layer violation.

```python
# File: shopbot/db.py
def fetch_products():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("SELECT * FROM products")
    
    # ← VIOLATION: I/O in database layer
    print("Found products!")  # This is Layer 5's job!
    
    products = cursor.fetchall()
    conn.close()
    return products
```

**Question:** Which layer is being violated?  
**Answer:** Layer 5 (I/O). db.py should never print.

**Fix it:**
```python
# File: shopbot/db.py
def fetch_products():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("SELECT * FROM products")
    products = cursor.fetchall()
    conn.close()
    return products  # Only return data

# File: shopbot/main.py (Layer 5)
def cli_products():
    products = fetch_products()  # Call through layers
    print(f"Found {len(products)} products!")  # I/O in Layer 5
```

**Verify your understanding:**
- [ ] Can you spot layer violations in code?
- [ ] Can you fix them?
- [ ] Can you explain why the violation was a problem?

---

## Success Criteria

After this module, you should be able to:

- [ ] Draw the 5-layer architecture from memory
- [ ] Explain the "never import upward" rule
- [ ] Trace a complete user request through all layers
- [ ] Name which layer handles: business logic, I/O, SQL, validation, LLM
- [ ] Identify layer violations in code

**If you can check all boxes → You understand ShopBot's architecture.**

---

## Takeaways

**Remember these 3 things:**

1. **Layers = Separation of Concerns** → Each layer has ONE job. When something breaks, you know which layer to debug.

2. **Downward-only flow enables reusability** → The same services (Layer 3) work for CLI (Layer 5) and Web API (Layer 5) because services don't know which interface called them.

3. **Testing is simple with layers** → To test Layer 3 (business logic), you don't mock Layer 2 (database). Layer 3 takes database functions as parameters, so tests pass in mock data directly.

**Next module builds on:** Module 2 dives into database (Layer 2). You'll see HOW transactions and queries are implemented.

⏱️ **Time: 45 min**
