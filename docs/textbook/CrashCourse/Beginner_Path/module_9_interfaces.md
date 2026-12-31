# Module 9: User Interfaces (45 minutes)

**Module:** 9 — Interfaces (CLI & Web)  
**Duration:** 45 minutes (4 lessons)  
**Difficulty:** Intermediate  
**Prerequisites:** Modules 0-8  
**Learning Outcomes:**
- Can implement CLI with Click framework
- Can implement Web API with FastAPI
- Can reuse same business logic across interfaces
- Can handle authentication per interface

**Source Files:** `shopbot/main.py`, `shopbot/api.py` (if exists), CLAUDE.md (Section 3.1)

---

## Core Concepts

### Concept 1: Same Logic, Different Interfaces

**What it is:** The same service layer (Layer 3) is called from multiple interfaces (Layer 5). CLI and Web API both use the same business logic.

**Why it matters:** DRY principle—logic in one place. Adding a new interface doesn't require rewriting business logic, just adding a new entry point.

**Visual:**

```
CLI (main.py)        Web API (api.py)        Mobile App (future)
     ↓                      ↓                         ↓
   Layer 5              Layer 5                    Layer 5
(Parse Click)      (Parse HTTP JSON)         (Parse API request)
     ↓                      ↓                         ↓
   Layer 4               Layer 4                    Layer 4
(Agent Loop)       (Agent Loop)            (Agent Loop)
     ↓                      ↓                         ↓
   Layer 3 (Same Business Logic for All!)
  tools.py, auth.py, services.py
     ↓                      ↓                         ↓
   Layer 2
   (Database)
```

**Real Code:**

```python
# File: shopbot/main.py (Layer 5 - CLI)
import click
from shopbot.agent import run_agent
from shopbot.auth import login_user

@click.command()
@click.option('--token', help='Session token')
def chat(token):
    """Start CLI chat."""
    # Interface-specific: Parse CLI input
    if not token:
        username = click.prompt('Username')
        password = click.prompt('Password', hide_input=True)
        result = login_user(username, password)
        if not result["success"]:
            click.echo(f"Error: {result['error']}")
            return
        token = result["token"]
    
    # Reuse: Call same agent for CLI
    while True:
        user_input = click.prompt('You')
        response = run_agent(user_token=token, user_input=user_input)
        click.echo(f"Bot: {response}")

# File: shopbot/api.py (Layer 5 - Web API)
from fastapi import FastAPI, HTTPException
from shopbot.agent import run_agent
from shopbot.auth import login_user

app = FastAPI()

@app.post("/login")
async def api_login(request: LoginRequest):
    """Login via API."""
    # Interface-specific: Parse JSON request
    result = login_user(request.username, request.password)
    if not result["success"]:
        raise HTTPException(status_code=401, detail=result["error"])
    return {"token": result["token"]}

@app.post("/chat")
async def api_chat(request: ChatRequest):
    """Chat via API."""
    # Reuse: Call same agent for Web API
    response = run_agent(user_token=request.token, user_input=request.message)
    return {"response": response}
```

**Key Points:**
- CLI and Web API call `run_agent()` (Layer 4)
- Same agent logic for both
- Interface layer only handles parsing input/output format
- No business logic duplication

---

### Concept 2: Click Framework - CLI Command Parsing

**What it is:** Click is a Python library that turns functions into CLI commands. Decorators (`@click.command()`) define commands and options.

**Why it matters:** Click handles all CLI parsing—you just define what options exist and what function to call.

**Real Code:**

```python
# File: shopbot/main.py (lines 1-60)
import click
import os
from pathlib import Path

@click.group()
def cli():
    """ShopBot - AI Shopping Assistant"""
    pass

@cli.command()
@click.option('--username', prompt='Username', help='Your username')
def register(username):
    """Register a new user."""
    password = click.prompt('Password', hide_input=True, confirmation_prompt=True)
    result = register_user(username, password)
    if result["success"]:
        click.echo(f"✓ Registered! User ID: {result['user_id']}")
    else:
        click.echo(f"✗ Error: {result['error']}")

@cli.command()
@click.option('--token', default=None, help='Session token (optional)')
def chat(token):
    """Start chatting with ShopBot."""
    if not token:
        # No token provided, do login
        username = click.prompt('Username')
        password = click.prompt('Password', hide_input=True)
        result = login_user(username, password)
        if not result["success"]:
            click.echo(f"✗ Login failed: {result['error']}")
            return
        token = result["token"]
        click.echo(f"✓ Logged in!")
    
    # Chat loop
    click.echo("Type 'quit' to exit")
    while True:
        user_input = click.prompt('You')
        if user_input.lower() == 'quit':
            break
        response = run_agent(user_token=token, user_input=user_input)
        click.echo(f"Bot: {response}")

if __name__ == '__main__':
    cli()
```

**Key Points:**
- `@click.group()` creates command group
- `@cli.command()` adds subcommand
- `@click.option()` defines CLI flags/prompts
- `hide_input=True` hides password
- Click handles all parsing and help text

---

### Concept 3: FastAPI Framework - Web API

**What it is:** FastAPI creates HTTP endpoints that receive JSON and return JSON. Each route maps HTTP method + path to a Python function.

**Why it matters:** FastAPI handles request parsing, validation, and response formatting automatically. Same business logic works for Web API as CLI.

**Real Code:**

```python
# File: shopbot/api.py (lines 1-80)
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel
from shopbot.agent import run_agent
from shopbot.auth import login_user, validate_session

app = FastAPI()

# Request/response models (Pydantic automatically validates)
class LoginRequest(BaseModel):
    username: str
    password: str

class ChatRequest(BaseModel):
    message: str

class LoginResponse(BaseModel):
    token: str

class ChatResponse(BaseModel):
    response: str

@app.post("/login", response_model=LoginResponse)
async def api_login(request: LoginRequest):
    """Authenticate user, return session token."""
    result = login_user(request.username, request.password)
    if not result["success"]:
        raise HTTPException(status_code=401, detail=result["error"])
    return LoginResponse(token=result["token"])

@app.post("/chat", response_model=ChatResponse)
async def api_chat(request: ChatRequest, authorization: str = Header(None)):
    """Chat with agent."""
    # Extract token from header
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    
    token = authorization[7:]  # Remove "Bearer "
    
    # Validate session
    session = validate_session(token)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Call same agent as CLI
    response = run_agent(user_token=token, user_input=request.message)
    return ChatResponse(response=response)

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}
```

**Key Points:**
- `@app.post()` creates HTTP POST endpoint
- `response_model` automatically validates return value
- Pydantic models validate request input
- Same `run_agent()` called (reuse logic)
- Header extraction for authorization

---

## How It Works in ShopBot

### Pattern 1: CLI Chat Flow

```
$ python shopbot/main.py chat
Username: alice
Password: (hidden)
✓ Logged in!
Type 'quit' to exit
You: I want 3 widgets
Bot: I'll place an order for 3 widgets...
```

### Pattern 2: Web API Chat Flow

```bash
$ curl -X POST http://localhost:8000/login \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"secret"}'

{"token":"550e8400-e29b-41d4-a716-446655440000"}

$ curl -X POST http://localhost:8000/chat \
  -H "Authorization: Bearer 550e8400-e29b-41d4-a716-446655440000" \
  -H "Content-Type: application/json" \
  -d '{"message":"I want 3 widgets"}'

{"response":"I'll place an order for 3 widgets..."}
```

---

## Common Pitfalls

### ✗ Mistake 1: Duplicating Logic Between Interfaces

**Wrong:** Same validation in both CLI and API  
**Right:** Validation in service layer (Layer 3), both interfaces call it

### ✗ Mistake 2: CLI/API Layer Accessing Database Directly

**Wrong:** `api.py` calls `db.execute()` directly  
**Right:** `api.py` calls service layer, service calls database

### ✗ Mistake 3: Mixing Interface Logic with Business Logic

**Wrong:** Order validation in `main.py`  
**Right:** Order validation in `tools.py` (Layer 3)

---

## Hands-On Exercises

### Exercise 1: Add CLI Command (5 min)

Add `status` command: `python shopbot/main.py status --order-id 42`

### Exercise 2: Test API Locally (5 min)

```bash
# Start server
uvicorn shopbot.api:app --reload

# In another terminal
curl -X POST http://localhost:8000/login \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"secret"}'
```

---

## Success Criteria

- [ ] Explain why same logic works for CLI and Web API
- [ ] Implement a Click CLI command
- [ ] Implement a FastAPI endpoint
- [ ] Both call same service layer

**If checked → You understand interface patterns**

---

## Takeaways

**3 things:**

1. **Same logic, different interfaces** → Service layer (Layer 3) is called by CLI (Layer 5a) and Web API (Layer 5b)
2. **Click for CLI, FastAPI for Web** → Each handles input/output parsing for its format
3. **No duplication** → Business logic in one place, interfaces just route requests

**Next:** Module 11 (Security) teaches how to protect these interfaces

⏱️ **Time: 45 min**
