# Lesson 9.1: CLI User Interface (Click)

**Module:** 9 — User Interfaces  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 2.4 (CLI Framework), Lesson 6.5 (Error Handling in Services)  
**Learning Outcomes:**
- Understand Click command structure
- Know how to build interactive CLI apps
- Recognize CLI best practices

**Source Files:** `shopbot/main.py`, `CLAUDE.md` (Section 3.1)

---

## Context & Prerequisites

### Why This Matters

CLI is ShopBot's primary interface. Understanding how Click decorators map to commands, handle I/O, and delegate to services teaches interface design patterns applicable to web, mobile, and APIs.

### What You Should Know First

- Lesson 2.4: CLI frameworks (Click vs. argparse)
- Lesson 6.5: Error handling in services

### Where This Fits in ShopBot

Main.py implements the CLI. It reads user input, calls services, and displays results.

---

## Key Concepts

### Concept 1: Click Command Structure

**File:** `shopbot/main.py` (lines 1–50)

```python
import click
from shopbot.auth import login_user, register_user
from shopbot.agent import process_message

@click.group()
def cli():
    """ShopBot CLI - AI shopping assistant."""
    pass

@cli.command()
@click.option("--username", prompt="Username", help="Your username")
@click.option("--password", prompt=True, hide_input=True, help="Your password")
def login(username, password):
    """Login to ShopBot."""
    result = login_user(username, password)
    
    if result["success"]:
        click.echo(f"✓ Logged in as {username}")
        click.echo(f"Your session token: {result['token']}")
        # Save token to file
        session_file = Path.home() / ".shopbot" / "session.txt"
        session_file.write_text(result["token"])
    else:
        click.echo(f"✗ Login failed: {result['error']}")

@cli.command()
@click.option("--username", prompt="Username", help="New username")
@click.option("--password", prompt=True, hide_input=True, help="Your password")
def register(username, password):
    """Register new account."""
    result = register_user(username, password)
    
    if result["success"]:
        click.echo("✓ Registration successful! Now login with your credentials.")
    else:
        click.echo(f"✗ Registration failed: {result['error']}")

@cli.command()
@click.option("--token", default=None, help="Session token")
def chat(token):
    """Start interactive chat session."""
    if token is None:
        # Try to load saved token
        session_file = Path.home() / ".shopbot" / "session.txt"
        if session_file.exists():
            token = session_file.read_text().strip()
        else:
            click.echo("✗ Not logged in. Use 'shopbot login' first.")
            return
    
    # Chat loop
    while True:
        try:
            user_input = click.prompt("You")
        except (EOFError, KeyboardInterrupt):
            click.echo("\nGoodbye!")
            break
        
        # Call service
        result = process_message(user_input, token)
        
        if result["success"]:
            click.echo(f"Assistant: {result['response']}\n")
        else:
            click.echo(f"✗ Error: {result['error']}\n")

if __name__ == "__main__":
    cli()
```

**Key elements:**
- `@click.group()`: Main CLI (multiple subcommands)
- `@cli.command()`: Subcommand (login, register, chat)
- `@click.option()`: Parameter with help text
- `click.echo()`: Print to stdout
- `click.prompt()`: Read user input

---

### Concept 2: CLI vs. Service Layer Separation

**Bad (mixing layers):**
```python
def place_order_cli(product_id, quantity):
    # Business logic here (WRONG!)
    product = fetch_product(product_id)
    if product["stock"] < quantity:
        click.echo("Out of stock")
        return
    # ... create order ...
    click.echo("Order placed")
```

**Good (separation):**
```python
# Service layer (orders.py)
def place_order(user_id, product_id, quantity) -> dict:
    """Place order (pure logic, no I/O)."""
    # Business logic only
    return {"success": True, "order_id": 42}

# CLI layer (main.py)
@cli.command()
@click.option("--product-id", type=int)
@click.option("--quantity", type=int)
def order(product_id, quantity):
    """Place an order."""
    # Call service
    result = place_order(user_id, product_id, quantity)
    
    # Display result
    if result["success"]:
        click.echo(f"✓ Order placed: {result['order_id']}")
    else:
        click.echo(f"✗ Error: {result['error']}")
```

**Key:** Service knows nothing about CLI. CLI only handles I/O.

---

### Concept 3: Error Handling in CLI

**Pattern:**
```python
# Service returns error dict
result = place_order(user_id, product_id, quantity)

# CLI checks success field
if result["success"]:
    # Display success
    click.echo(f"✓ Success: {result['message']}")
else:
    # Display error
    click.echo(f"✗ Error: {result['error']}")
```

**Key:** Never let exceptions bubble up. Services return dicts, CLI handles them gracefully.

---

## Hands-On: What To Do

### Exercise 1: Test CLI Commands

**Goal:** See CLI in action.

**Steps:**

1. **Register:**
   ```bash
   python -m shopbot register
   # Prompts: Username, Password
   # Output: ✓ Registration successful!
   ```

2. **Login:**
   ```bash
   python -m shopbot login
   # Prompts: Username, Password
   # Output: ✓ Logged in as alice
   ```

3. **Chat:**
   ```bash
   python -m shopbot chat
   # Interactive loop:
   # You: Buy 2 keyboards
   # Assistant: Order placed! ...
   # You: Check my status
   # Assistant: Your order is pending...
   ```

4. **Exit chat:**
   ```bash
   # Press Ctrl+D (EOF) or Ctrl+C
   # Output: Goodbye!
   ```

**Check Your Understanding:**
- Can you run multiple commands? (Hint: yes, `shopbot login`, `shopbot register`, `shopbot chat`)
- Does input validation happen? (Hint: yes, in service layer)

---

### Exercise 2: Trace I/O Through Layers

**Goal:** See where I/O happens.

**Scenario:** User types "Buy 2 keyboards"

**Flow:**

1. **I/O Layer (main.py):**
   ```python
   user_input = click.prompt("You")  # Read from terminal
   # user_input = "Buy 2 keyboards"
   ```

2. **Controller Layer (agent.py):**
   ```python
   result = process_message(user_input, token)
   # result = {"success": True, "response": "Order placed..."}
   ```

3. **Service Layer (orders.py):**
   ```python
   # No I/O here, pure logic
   place_order(user_id, product_id, quantity)
   ```

4. **Data Layer (db.py):**
   ```python
   # No I/O except SQL
   insert_order(user_id, product_id, quantity)
   ```

5. **Back to I/O Layer (main.py):**
   ```python
   click.echo(f"Assistant: {result['response']}")  # Write to terminal
   ```

**Check Your Understanding:**
- Where does I/O happen? (Hint: main.py only)
- Can services run without CLI? (Hint: yes, pure logic)

---

### Exercise 3: Add New CLI Command

**Goal:** Extend CLI with new feature.

**Scenario:** Add "list-products" command.

**Steps:**

1. **Implement service (products.py):**
   ```python
   def list_products_simple() -> dict:
       """List all products (simplified for CLI)."""
       products = list_products()
       return {"success": True, "products": products}
   ```

2. **Add CLI command (main.py):**
   ```python
   @cli.command()
   def list_products_cmd():
       """List all available products."""
       result = list_products_simple()
       
       if result["success"]:
           for product in result["products"]:
               click.echo(f"{product['name']}: ${product['price']} (stock: {product['stock_quantity']})")
       else:
           click.echo(f"✗ Error: {result['error']}")
   ```

3. **Test:**
   ```bash
   python -m shopbot list-products
   # Output:
   # Keyboard: $99.99 (stock: 10)
   # Mouse: $29.99 (stock: 25)
   # ...
   ```

**Check Your Understanding:**
- Can you add commands without changing service? (Hint: yes)
- Does service know about CLI? (Hint: no, pure logic)

---

## Takeaways

**Remember:**
- CLI: Read input, call service, display result
- Separation: Service has no I/O, CLI has no business logic
- Click: Decorators for commands and options
- Error handling: Services return dicts, CLI checks "success" field
- Extensions: Add commands by adding decorated functions

**Avoid:**
- Business logic in CLI (goes in service)
- Exceptions in service (return error dicts)
- Assuming CLI is the only interface (design for reuse)
- Complex I/O logic (keep simple)

**Next:** [Lesson 9.2: Web User Interface (FastAPI)](lesson_9_2.md)

---

**Meta:** CLI is often the first interface. Good CLI design teaches separation of concerns that scales to web, mobile, and APIs.
