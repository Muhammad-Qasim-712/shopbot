# Lesson 1.3: Separation of Concerns

**Module:** 1 — Architecture & Mental Models  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 1.1, 1.2  
**Learning Outcomes:**
- Understand how ShopBot separates concerns (IO, orchestration, business logic, data)
- See testability benefit of separation
- See reusability benefit of separation
- See maintainability benefit of separation

**Source Files:** `CLAUDE.md`, all shopbot/*.py files

---

## Context & Prerequisites

### Why This Matters

Separation of concerns is the principle that enables ShopBot's architecture. Without it, you get "God objects"—files that do everything and are hard to test. With it, you get small, focused modules that are easy to test and reuse.

### What You Should Know First

- Lesson 1.1: Layered architecture
- Lesson 1.2: Five layering rules

### Where This Fits in ShopBot

This lesson explains *why* the rules matter by showing real benefits.

---

## Key Concepts

### Concept 1: Testing Benefit — Test Without Mocking HTTP

**Without separation:**
```python
# ✗ BAD: auth.py knows about Click
def login_user(username, password):
    from shopbot.main import click
    client = OpenAI(...)  # Also knows about LLM
    result = client.chat.completions.create(...)  # Fragile!
```

To test `login_user()`, you'd need:
- Click library installed
- OpenAI SDK installed and mocked
- OpenRouter API key

**With separation:**
```python
# ✓ GOOD: auth.py is pure logic
def login_user(username, password):
    # Fetch user, verify password, create session
    # No imports from main.py, api.py, or openai
    return {"success": True, "token": "..."}
```

To test `login_user()`, you only need:
- Database fixture
- Sample user data
- That's it!

**Testability benefit:** Services are testable in isolation. No mocking HTTP or LLM.

---

### Concept 2: Reusability Benefit — Both CLI and Web Use Same Logic

**Without separation:**
```python
# ✗ BAD: CLI-specific logic
# main.py
def login_cli():
    username = click.prompt("Username")  # CLI-specific
    password = click.prompt("Password", hide_input=True)  # CLI-specific
    result = verify_credentials(username, password)
    click.echo(f"Logged in as {username}")  # CLI-specific

# api.py (Web)
def login_api(body):
    # Can't reuse login_cli() — it's full of Click!
    # Duplicate the entire function for Web
    result = verify_credentials(body.username, body.password)
    return JSONResponse({"success": True, "token": result["token"]})
```

Code duplication! Every feature gets implemented twice.

**With separation:**
```python
# ✓ GOOD: service layer is generic
# auth.py
def login_user(username, password):
    return {"success": True, "token": "..."}

# main.py (CLI)
username = click.prompt("Username")
result = login_user(username, password)  # Reuse!
click.echo(f"Logged in")

# api.py (Web)
result = login_user(body.username, body.password)  # Same function!
return JSONResponse(result)
```

No duplication. Both interfaces call the same function.

**Reusability benefit:** One implementation, many interfaces. Add new interfaces (CLI, Web, gRPC) without duplicating business logic.

---

### Concept 3: Maintainability Benefit — Changes Affect One Layer

**Without separation:**
```python
# ✗ BAD: Auth logic scattered
# main.py: Password validation
# api.py: Different password validation
# db.py: Yet another password validation
# agent.py: LLM-based validation

# To change password rules, edit 4 files!
# Risk: forget one, have inconsistent behavior.
```

**With separation:**
```python
# ✓ GOOD: Auth logic in one place
# auth.py: _validate_password() — single source of truth

# main.py (CLI) — calls register_user()
# api.py (Web) — calls register_user()
# agent.py (LLM) — tool wraps register_user()

# Change password rules? Edit auth.py once.
# All interfaces automatically get the change.
```

**Maintainability benefit:** Changes localize to their layer. Bug fixes aren't scattered across files.

---

## Code in Context

### Reusability in Action: Login Flow

**File:** `shopbot/auth.py` (lines 139–193)

```python
def login_user(username: str, password: str) -> dict[str, object]:
    """Authenticate user and create a session token."""
    # NO IO (no Click, no FastAPI)
    # NO LLM (no OpenAI)
    # Just: verify credentials, create session
    user = fetch_user_by_username(username)
    if user is None:
        return {"success": False, "error": "invalid_credentials"}
    
    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return {"success": False, "error": "invalid_credentials"}
    
    token = str(uuid.uuid4())
    insert_session(token, user["id"])
    
    return {"success": True, "token": token}
```

**Reused by CLI** (`shopbot/main.py`, line 75):
```python
result = login_user(username, password)
if result["success"]:
    # CLI-specific: save token to file
    session_file.write_text(result["token"])
```

**Reused by Web** (`shopbot/api.py`, line 215):
```python
result = login_user(body.username, body.password)
if result["success"]:
    # Web-specific: return JSON
    return JSONResponse({"success": True, "token": result["token"]})
```

**Same function. Different interfaces. No duplication.**

---

### Testability in Action: Pure Logic

**File:** `tests/test_auth.py`

```python
def test_login_user_success(in_memory_db, sample_user):
    # Arrange: user already exists in DB (fixture)
    username = "testuser"
    password = "TestPass123!"  # Matches sample_user's password
    
    # Act: call service function (no mocking needed)
    result = login_user(username, password)
    
    # Assert: check result
    assert result["success"] is True
    assert "token" in result
    assert len(result["token"]) > 0
```

**No Click mock. No OpenAI mock. No HTTP mock.**

Why? Because `login_user()` has no dependencies on those layers. It only needs:
- Database connection (provided by fixture)
- Bcrypt (third-party library)
- UUID (stdlib)

**Pure service logic is testable without mocks.**

---

## Hands-On: What To Do

### Exercise 1: Trace Reusability

**Goal:** See the same service function work across two interfaces.

**Steps:**

1. **Find the place_order service function:**
   ```bash
   grep -n "^def place_order" shopbot/orders.py
   ```

2. **Find where CLI calls it:**
   ```bash
   grep -n "place_order" shopbot/main.py
   ```
   (It doesn't—CLI uses agent.py instead)

3. **Find where tools.py wraps it:**
   ```bash
   grep -n "place_order" shopbot/tools.py
   ```

4. **Find where agent.py dispatches it:**
   ```bash
   grep -n "place_order" shopbot/agent.py
   ```
   (Dispatches via tools.py)

**Check Your Understanding:**
- Does the same `place_order()` function get called from multiple paths? (Hint: yes—via tools.py)
- Could you implement place_order differently for CLI vs. Web? (Hint: no, and that's good—consistent behavior)

---

### Exercise 2: Test Without Mocking

**Goal:** Run a real test that doesn't mock anything.

**Steps:**

1. **Run auth tests:**
   ```bash
   pytest tests/test_auth.py::test_register_user_success -v
   ```

2. **Check what it mocked:**
   ```bash
   grep "mock\|patch" tests/test_auth.py
   ```
   (Should find very few—maybe none)

3. **Compare to a test that DOES mock:**
   ```bash
   grep "mock\|patch" tests/test_agent.py
   ```
   (Should find many—because agent.py talks to OpenAI)

**Check Your Understanding:**
- Why do auth tests need fewer mocks? (Hint: auth.py is pure logic, no external I/O)
- Why do agent tests need mocks? (Hint: agent.py calls OpenAI API)

---

### Exercise 3: Imagine Breaking Separation

**Goal:** See what breaks when concerns mix.

**Scenario:** Add database logging to `auth.py`:

```python
# ✗ WRONG: Mixing concerns
def login_user(username, password):
    import logging
    logging.log(f"User {username} logging in")  # IO in service!
    # ... auth logic ...
```

**Questions:**
1. Can you test this without logging setup? (Hint: no, it requires logging configured)
2. Can you use this in a non-logging context? (Hint: no, logging is hard-coded)
3. If you want to change logging format, where do you edit? (Hint: mixed with business logic)

**Better approach:**
```python
# ✓ RIGHT: Separation
def login_user(username, password):
    # Pure logic, no I/O
    return {"success": True, "token": "..."}

# In main.py (CLI layer)
result = login_user(username, password)
logger.info(f"User {username} logged in")  # I/O in IO layer
```

---

## Takeaways

**Remember:**
- Services with no external dependencies are testable without mocks
- Service functions usable by multiple interfaces (CLI, Web, batch) eliminate duplication
- Changes to business logic affect one module (auth.py) not many (main.py, api.py, agent.py)
- Separation enables growth: add new interfaces without changing services

**Avoid:**
- Mixing I/O with logic (makes testing hard)
- Duplicating logic across interfaces (causes inconsistency)
- Scattering a feature across layers (hard to maintain)

**Next:** Read [Lesson 1.4: Data Flow Through Layers](lesson_1_4.md) to trace a complete user action end-to-end.

---

**Meta:** Separation of concerns is a lagging indicator—you feel its benefits when tests are fast, code is reusable, and changes localize.
