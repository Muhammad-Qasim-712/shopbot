# Lesson 2.3: Third-Party Libraries

**Module:** 2 — Technology Stack  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 2.1, 2.2  
**Learning Outcomes:**
- Know ShopBot's key third-party libraries and why each is used
- Understand bcrypt, pydantic, openai SDK, click
- Evaluate when to add new dependencies

**Source Files:** `shopbot/auth.py`, `shopbot/models.py`, `shopbot/agent.py`, `shopbot/main.py`

---

## Context & Prerequisites

### Why This Matters

Third-party libraries solve common problems (password hashing, validation, HTTP, CLI). Choosing the right library saves weeks of work. Understanding ShopBot's choices teaches you how to evaluate libraries.

### What You Should Know First

- Lesson 2.1: Python 3.12 features
- Lesson 2.2: pip and virtual environments

### Where This Fits in ShopBot

ShopBot uses 4 core libraries: bcrypt, pydantic, openai, click. Each solves one specific problem well.

---

## Key Concepts

### Concept 1: bcrypt — Secure Password Hashing

**Problem:** Never store passwords in plaintext. MD5 is crackable. Need slow hashing that resists GPU attacks.

**File:** `shopbot/auth.py` (lines 162–168)

```python
import bcrypt

# Hashing (at registration)
password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12))

# Verifying (at login)
if bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
    return {"success": True}
```

**Why bcrypt?**
- Slow to compute (resistant to brute-force/GPU attacks)
- Cost factor (12 = current industry standard)
- Automatically handles salt generation

---

### Concept 2: pydantic — Input Validation

**Problem:** LLM output is unreliable. Need to validate and fail fast at boundaries.

**File:** `shopbot/models.py` (lines 45–60)

```python
from pydantic import BaseModel, validator

class OrderInput(BaseModel):
    product_id: int
    quantity: int
    
    @validator('quantity')
    def quantity_positive(cls, v):
        if v < 1:
            raise ValueError("quantity must be >= 1")
        return v

# Usage:
try:
    data = OrderInput(product_id=7, quantity=-1)
except ValueError as e:
    return {"success": False, "error": str(e)}
```

**Why pydantic?**
- Automatic type coercion (`"7"` → `7`)
- Custom validators (enforce business rules)
- Serialization to JSON (model.dict())
- Clear error messages

---

### Concept 3: openai SDK — LLM API Client

**Problem:** Need to call OpenAI/OpenRouter API for LLM. Managing HTTP requests manually is verbose.

**File:** `shopbot/agent.py` (lines 1–20)

```python
from openai import OpenAI
from shopbot.config import OPENROUTER_API_KEY, OPENAI_BASE_URL, LLM_MODEL

client = OpenAI(
    api_key=OPENROUTER_API_KEY,
    base_url=OPENAI_BASE_URL,  # OpenRouter endpoint
)

response = client.chat.completions.create(
    model=LLM_MODEL,
    max_tokens=1024,
    tools=TOOL_DEFINITIONS,
    messages=messages,
)
```

**Why openai SDK?**
- Drop-in client for OpenAI-compatible APIs (OpenRouter, Anthropic, local Ollama)
- Handles streaming, retries, error codes
- Works with tool calling (structured output)

---

### Concept 4: click — CLI Framework

**Problem:** Building CLIs manually requires parsing sys.argv, handling help text, validating flags.

**File:** `shopbot/main.py` (lines 1–20)

```python
import click

@click.command()
@click.option("--token", default=None, help="Session token for chat")
def chat(token):
    """Start an interactive chat session."""
    if token is None:
        # Load from file or prompt for login
        token = _get_or_create_session()
    
    # Start chat loop
    _run_chat_loop(token)

if __name__ == "__main__":
    chat()
```

**Why click?**
- Decorator-based (minimal boilerplate)
- Automatic help text (`--help` flag)
- Type checking for arguments
- Composable commands (subcommands, groups)

---

## Hands-On: What To Do

### Exercise 1: Hash a Password

**Goal:** Understand bcrypt hashing and verification.

**Steps:**

1. **Create test script:**
   ```python
   import bcrypt
   
   password = "MyPassword123!"
   
   # Hash
   hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12))
   print(f"Hashed: {hashed}")
   
   # Verify correct password
   if bcrypt.checkpw(password.encode(), hashed):
       print("✓ Correct password")
   
   # Verify wrong password
   if not bcrypt.checkpw("WrongPassword".encode(), hashed):
       print("✗ Wrong password rejected")
   ```

2. **Run it:** `python test_bcrypt.py`

3. **Observe:** Hash looks different each run (random salt), but verification works

**Check Your Understanding:**
- Why does hash differ each time? (Hint: random salt)
- Can you reverse the hash to get password? (Hint: no, intentionally one-way)
- Why use bcrypt.gensalt() instead of hardcoded salt? (Hint: random salt adds security)

---

### Exercise 2: Validate Input with Pydantic

**Goal:** Understand input validation at boundaries.

**Steps:**

1. **Create test script:**
   ```python
   from pydantic import BaseModel, validator
   
   class OrderInput(BaseModel):
       product_id: int
       quantity: int
       
       @validator('quantity')
       def quantity_positive(cls, v):
           if v < 1:
               raise ValueError("quantity must be >= 1")
           return v
   
   # Valid input
   try:
       order = OrderInput(product_id="7", quantity=2)  # "7" auto-coerces to 7
       print(f"✓ Valid: {order}")
   except ValueError as e:
       print(f"✗ Error: {e}")
   
   # Invalid input (negative quantity)
   try:
       order = OrderInput(product_id=7, quantity=-1)
   except ValueError as e:
       print(f"✗ Caught: {e}")
   ```

2. **Run it:** `python test_pydantic.py`

3. **Observe:** Invalid input fails with clear error message

**Check Your Understanding:**
- Why validate at boundary? (Hint: fail fast, don't let bad data propagate)
- Can pydantic auto-coerce types? (Hint: yes, "7" → 7)
- What happens if you pass `product_id="not_a_number"`? (Hint: validation error)

---

### Exercise 3: Write a Simple CLI with Click

**Goal:** Build a CLI command using click.

**Steps:**

1. **Create test script:**
   ```python
   import click
   
   @click.command()
   @click.option("--name", prompt="Your name", help="Name to greet")
   @click.option("--count", type=int, default=1, help="Number of greetings")
   def greet(name, count):
       """Greet someone by name."""
       for _ in range(count):
           click.echo(f"Hello, {name}!")
   
   if __name__ == "__main__":
       greet()
   ```

2. **Run it:**
   ```bash
   python test_click.py --name Alice --count 3
   # Output: Hello, Alice! (x3)
   ```

3. **Try help:**
   ```bash
   python test_click.py --help
   ```

**Check Your Understanding:**
- How does click handle argument parsing? (Hint: decorators specify options/arguments)
- How does `--help` work? (Hint: click generates from docstring + option definitions)
- Can you make options required? (Hint: `required=True` in @click.option)

---

## Takeaways

**Remember:**
- **bcrypt:** Password hashing with configurable cost (12 = standard)
- **pydantic:** Input validation at boundaries (fail fast)
- **openai SDK:** LLM client compatible with OpenRouter
- **click:** CLI framework (minimal boilerplate)
- Evaluate libraries by: single responsibility, maturity, community, performance

**Avoid:**
- Rolling your own password hashing (security risks)
- Trusting LLM output without validation (use pydantic)
- Parsing CLI args manually (use click or argparse)
- Adding dependencies lightly (maintenance burden)

**Next:** [Lesson 2.4: CLI Framework (Click vs. argparse)](lesson_2_4.md)

---

**Meta:** Good libraries solve one problem really well. ShopBot's stack is intentionally minimal—every dependency earns its place.
