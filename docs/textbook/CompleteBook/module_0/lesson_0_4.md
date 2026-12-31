# Lesson 0.4: Running the Application

**Module:** 0 — Foundations & Prerequisites  
**Difficulty:** Beginner  
**Time:** 20 minutes  
**Prerequisites:** Lesson 0.2 (Environment Setup)  
**Learning Outcomes:**
- Run ShopBot's CLI
- Run ShopBot's web server
- Understand the flow: register → login → chat

**Source Files:** `shopbot/main.py`, `shopbot/api.py`, `README.md`

---

## Context & Prerequisites

### Why This Matters

Before reading code, try using it. This hands-on experience shows you what the system does, making later architectural lessons concrete instead of abstract.

### What You Should Know First

- Virtual environment activated (Lesson 0.2)
- API key configured (Lesson 0.2)
- Basic terminal navigation

### Where This Fits in ShopBot

This is the last orientation lesson before diving into code. After this, you'll understand ShopBot by using it.

---

## Key Concepts

### Concept 1: CLI and Web Are the Same Underneath

Both interfaces call the same service functions:

```
CLI (main.py)                    Web (api.py)
     ↓                                 ↓
  auth.py, orders.py, agent.py (service layer)
     ↓
   db.py (data layer)
```

**In ShopBot:** CLI uses Click for interaction; Web uses FastAPI for HTTP. But both call `register_user()`, `place_order()`, `process_message()` from the service layer.

**Why it matters:** You don't duplicate logic. Different interfaces, same business logic.

---

### Concept 2: Workflow is Register → Login → Chat

ShopBot enforces a simple flow:
1. **Register:** Create account with username/password
2. **Login:** Authenticate, receive session token
3. **Chat:** Use token to access LLM conversation

Each step validates input and returns structured responses.

**In ShopBot:** The CLI guides you through these steps. The Web API exposes them as endpoints. Both use the same validation.

**Why it matters:** Clear workflow prevents bugs; consistent across interfaces.

---

### Concept 3: Session Tokens Enable Stateless Architecture

After login, you receive a UUID4 token. Every chat message includes this token.

Server doesn't track state per user—it validates the token on each request.

**In ShopBot:** Token lives in `~/.shopbot/session.txt` (CLI) or localStorage (Web). Server reads it from the request and validates in `validate_session()`.

**Why it matters:** Stateless servers scale; tokens can be revoked instantly.

---

## Code in Context

### CLI Entry Points

**File:** `shopbot/main.py` (lines 13–19)

```python
@click.group()
def main() -> None:
    """ShopBot — AI Shopping Assistant CLI.

    Register a new account, log in, or start an interactive shopping session.
    """
    pass
```

Three subcommands:
- `register` — Create account
- `login` — Authenticate
- `chat` — Start conversation

---

### Web API Entry Points

**File:** `shopbot/api.py` (lines 196–250)

```python
@app.post("/api/register")
def register(body: RegisterRequest) -> JSONResponse:
    """Register a new user; delegates entirely to auth.register_user."""
    result = register_user(body.username, body.password)
    if result["success"]:
        return JSONResponse(status_code=200, content=result)
    return _error_response(result, {...})

@app.post("/api/login")
def login(body: LoginRequest) -> JSONResponse:
    """Authenticate and create a session; delegates to auth.login_user."""
    result = login_user(body.username, body.password)
    if result["success"]:
        return JSONResponse(status_code=200, content=result)
    return _error_response(result, {"invalid_credentials": 401})

@app.post("/api/chat")
def chat(body: ChatRequest) -> JSONResponse:
    """Process a chat message; delegates to agent.process_message."""
    result = process_message(body.message, body.token)
    if result["success"]:
        return JSONResponse(status_code=200, content=result)
    return _error_response(result, {...})
```

**Explanation:** Both CLI and Web call the same service functions (`register_user`, `login_user`, `process_message`). Only the I/O handling differs.

---

## Hands-On: What To Do

### Exercise 1: Run CLI Workflow

**Goal:** Complete the register → login → chat flow via terminal.

**Steps:**

1. **Seed the database** (creates sample products):
   ```bash
   python -m shopbot.seed
   ```
   Output: Should list products being inserted.

2. **Register a new user:**
   ```bash
   python -m shopbot register
   ```
   Prompts: `Username: ` and `Password: `
   - Username: `learner`
   - Password: `LearnShopBot123!`

3. **Log in:**
   ```bash
   python -m shopbot login
   ```
   Prompts: Same as above
   Output: "✓ Logged in. Session token saved."

4. **Start chatting:**
   ```bash
   python -m shopbot chat
   ```
   A REPL appears: `You: `

5. **Try commands:**
   ```
   You: What products do you have?
   You: Show me wireless mice
   You: Buy 2 wireless mice
   You: What's my order status?
   You: quit
   ```

**Check Your Understanding:**
- Where is the session token saved? (Hint: `~/.shopbot/session.txt`)
- What happens if you try `chat` without logging in? (Hint: checks for session.txt)
- Can two users chat with different tokens simultaneously? (Hint: yes, each has their own session)

---

### Exercise 2: Run Web Server

**Goal:** Experience ShopBot via HTTP API + web interface.

**Steps:**

1. **Start the web server:**
   ```bash
   python -m uvicorn shopbot.api:app --host 127.0.0.1 --port 8000 --reload
   ```
   Output: "Uvicorn running on http://127.0.0.1:8000"

2. **Open http://127.0.0.1:8000 in your browser**
   - You see a login form

3. **Register:**
   - Click "Register"
   - Username: `webuser`
   - Password: `WebShopBot123!`
   - Click "Register"

4. **Log in:**
   - Username: `webuser`
   - Password: `WebShopBot123!`
   - Click "Log in"

5. **Chat:**
   - Type: "What products do you have?"
   - Hit Enter
   - Wait for response

6. **Try ordering:**
   - Type: "Buy 2 keyboards"
   - Confirm when prompted
   - Check order status

**Check Your Understanding:**
- How does the token flow in the web UI? (Hint: localStorage, sent in POST body)
- Why does the API endpoint `/api/chat` not need a `login` step per request? (Hint: token is passed in request body)
- Can you have both CLI and Web logged in with different accounts? (Hint: yes, different sessions)

---

### Exercise 3: Compare CLI vs Web Flow

**Goal:** See how different I/O layers use the same logic.

**Steps:**

1. **Have two terminals open**

2. **Terminal 1: Run CLI:**
   ```bash
   python -m shopbot chat
   ```

3. **Terminal 2: Run Web:**
   ```bash
   python -m uvicorn shopbot.api:app --host 127.0.0.1 --port 8000 --reload
   ```

4. **In CLI, type:**
   ```
   You: Buy 2 mice
   ```

5. **In Web browser, type:**
   ```
   Buy 2 keyboards
   ```

6. **In CLI terminal, type:**
   ```
   You: What are my orders?
   ```

7. **In Web browser:**
   ```
   What are my orders?
   ```

**Check Your Understanding:**
- Both users (CLI and Web) are the same person (logged in with same credentials)?
- Can you see each other's orders? (Hint: no, each user sees only their own)
- What's the underlying function both CLI and Web call when you chat? (Hint: `process_message()` in `agent.py`)

---

## Takeaways

**Remember:**
- CLI and Web both use the same service layer (no duplicate logic)
- Workflow: Register → Login → Chat (this pattern repeats in lessons)
- Session tokens enable stateless architecture
- Seed data makes testing easier

**Avoid:**
- Thinking CLI and Web are separate systems (they're the same logic, different I/O)
- Running CLI and Web simultaneously on the same user account (they'll conflict over session)
- Forgetting to seed the database (no products will appear)

**Next:** Read [Lesson 1.1: Layered Architecture Overview](../module_1/lesson_1_1.md) to dive into the architectural principles that make both interfaces work.

---

**Meta:** You've now seen ShopBot in action. The next module explains how it works underneath.
