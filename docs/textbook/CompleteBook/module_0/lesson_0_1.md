# Lesson 0.1: Project Overview & Goals

**Module:** 0 — Foundations & Prerequisites  
**Difficulty:** Beginner  
**Time:** 25 minutes  
**Prerequisites:** None (start here)  
**Learning Outcomes:**
- Understand what ShopBot is and its core capabilities
- Recognize the key engineering concepts demonstrated by the project
- Know the technology stack at a high level
- Set realistic learning expectations

**Source Files:** `README.md`, `CLAUDE.md`, `FEATURES_BACKLOG.md`

---

## Context & Prerequisites

### Why This Matters

ShopBot is not just a shopping app—it's an educational project designed to teach professional software engineering patterns. Understanding the project's scope and goals first prevents confusion later and helps you see how individual lessons fit into the bigger picture.

### What You Should Know First

- Basic Python (functions, classes, imports)
- Command line comfort (cd, ls, python)
- Familiarity with Git (clone, commit, push)
- General understanding of databases and APIs (not deep knowledge)

### Where This Fits in ShopBot

This is Module 0: Everyone starts here. This lesson orients you before diving into technical layers, setup, and code.

---

## Key Concepts

### Concept 1: ShopBot Is an AI Shopping Assistant

ShopBot is a conversational system where users can browse products, place orders, check status, cancel orders, and modify orders—all through natural language chat.

**In ShopBot:**
- Users can chat with an AI (powered by OpenAI via OpenRouter)
- The AI understands natural language: *"Buy 2 wireless mice"* → calls `place_order(product_id=7, quantity=2)`
- Responses include product info and order confirmations
- Sessions persist across messages (conversation history)

**Why it matters:** This demonstrates the full stack: from user input through language understanding to database persistence.

---

### Concept 2: ShopBot Teaches Layered Architecture

Many projects mix concerns (authentication logic lives next to HTTP handlers, both next to SQL queries). ShopBot strictly separates them:

- **IO Layer** (`main.py`, `api.py`): User input/output only (CLI prompts, HTTP responses)
- **Controller Layer** (`agent.py`): Orchestrates LLM loop, not business logic
- **Service Layer** (`auth.py`, `orders.py`): Business logic, no I/O
- **Data Layer** (`db.py`): Raw SQL, no business rules
- **Configuration** (`config.py`): Centralized settings

**In ShopBot:** You'll see that `auth.py` has zero imports from Click or FastAPI. It's pure logic. This enables testing without mocking HTTP, and reusing auth logic in CLI and Web API simultaneously.

**Why it matters:** This architecture pattern scales to real projects and prevents cascading bugs when requirements change.

---

### Concept 3: ShopBot Integrates LLMs Safely

Modern apps need AI, but LLMs can be unpredictable. ShopBot shows how to:

- **Use tool calling** — Instead of letting the LLM run free, give it a defined set of tools (place_order, cancel_order, etc.)
- **Validate input** — LLM proposes parameters; we validate them with Pydantic before execution
- **Inject secrets** — Session tokens and user IDs come from the server, not the LLM's suggestions
- **Manage conversation** — History is persisted and truncated to prevent unbounded memory use

**In ShopBot:** The LLM can't read arbitrary files or drain your account—it can only call the tools you define, with parameters you validate.

**Why it matters:** This is the pattern for safe LLM integration in production systems.

---

### Concept 4: Database Safety Matters

Distributed systems, concurrent users, and complex state changes create subtle bugs. ShopBot demonstrates:

- **Race condition prevention** — Two users buying the last item simultaneously; transactions prevent oversell
- **Parameterized queries** — SQL injection protection via `?` placeholders
- **Atomic transactions** — Multiple database operations succeed or fail together
- **Schema constraints** — Database enforces rules (UNIQUE usernames, valid order status values)

**In ShopBot:** You'll see `BEGIN IMMEDIATE` locks, parameterized queries, and CHECK constraints throughout.

**Why it matters:** These patterns prevent data corruption and security breaches in production.

---

## Code in Context

### ShopBot's Core Flow

Here's how a user's message flows through layers:

**File:** `shopbot/main.py` (lines 142–176)

```python
def _chat_repl(session_token: str, user_id: int) -> None:
    """Interactive REPL loop for multi-turn chat."""
    click.echo("\nShopBot — Type 'help' for commands or 'quit' to exit.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            click.echo("\nGoodbye!")
            return

        if not user_input:
            continue

        # IO Layer calls Controller Layer
        response = process_message(user_input, session_token)

        if response.get("success"):
            click.echo(f"\nAssistant: {response['response']}\n")
            continue

        # Handle errors
        should_exit = _handle_repl_error(
            response.get("error", "unknown_error"), response.get("details", "")
        )
        if should_exit:
            return
```

**Explanation:**
- **Line 158 (IO → Controller):** `process_message()` is the boundary between user I/O and business logic
- **Line 161 (structured response):** The controller returns `{"success": True, "response": "..."}` or `{"success": False, "error": "..."}`
- **Lines 167–171 (error handling):** IO layer decides whether to exit the REPL based on error type

---

### Technology Stack at a Glance

**File:** `pyproject.toml` (lines 1–50)

Key dependencies:
- `openai` — LLM API client (via OpenRouter)
- `sqlite3` — Database (stdlib, no server needed)
- `bcrypt` — Password hashing
- `pydantic` — Input validation
- `click` — CLI framework
- `fastapi` — Web server
- `pytest` — Testing

---

## Hands-On: What To Do

### Exercise 1: Clone and Run ShopBot

**Goal:** Get the project running locally to see it in action.

**Steps:**

1. Clone the repository:
   ```bash
   git clone https://github.com/anthropics/shopbot.git
   cd shopbot
   ```

2. Create a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -e .
   ```

4. Set your API key:
   ```bash
   export OPENROUTER_API_KEY=sk-or-v1-your-key-here
   ```

5. Seed the database:
   ```bash
   python -m shopbot.seed
   ```

6. Register a user:
   ```bash
   python -m shopbot register --username testuser --password TestPass123!
   ```

7. Log in:
   ```bash
   python -m shopbot login --username testuser --password TestPass123!
   ```

8. Start chatting:
   ```bash
   python -m shopbot chat
   ```

9. Try commands:
   ```
   You: What products do you have?
   You: Buy 2 wireless mice
   You: What's the status of my orders?
   You: quit
   ```

**Check Your Understanding:**
- Can you navigate to the CLI and complete a purchase flow?
- Where does the session token get stored? (Hint: `~/.shopbot/`)
- What does "seed the database" mean? (Hint: look at `shopbot/seed.py`)

---

### Exercise 2: Explore the Directory Structure

**Goal:** Understand how the project is organized.

**Steps:**

1. List the top-level directories:
   ```bash
   ls -la shopbot/
   ```

2. Look at the main module files:
   ```bash
   ls -la shopbot/*.py
   ```

3. Open `CLAUDE.md` in your editor and read the "File Structure" section (around line 50)

4. Count how many files are in `tests/`:
   ```bash
   ls tests/*.py | wc -l
   ```

**Check Your Understanding:**
- What does `shopbot/config.py` do? (Hint: it reads environment variables)
- Why is there a `tests/conftest.py`? (Hint: it provides shared fixtures for pytest)
- Which file handles the LLM conversation loop? (Hint: look for "agent" in file names)

---

### Exercise 3: Read the Engineering Constitution

**Goal:** Understand the project's design principles before diving deeper.

**Steps:**

1. Open `CLAUDE.md` in your editor

2. Read Section 3: "Architecture Patterns" (around lines 80–150)

3. Look for the "Five Absolute Rules" in the layering section

4. Find one example of why each rule matters (the "why" sections)

**Check Your Understanding:**
- Why doesn't `db.py` import from `auth.py`? (Hint: think about what happens if you want to swap auth implementations)
- Why is `agent.py` the only LLM-coupled module? (Hint: what if you want to switch from OpenRouter to direct OpenAI?)

---

## Takeaways

**Remember:**
- ShopBot is a full-stack project: AI → orchestration → business logic → database
- Layered architecture prevents bugs and enables testing
- LLM integration requires validation and controlled tool calling
- Database transactions and parameterized queries are non-negotiable

**Avoid:**
- Thinking ShopBot is just a shopping app (it's an educational architecture demo)
- Mixing concerns in one file (follow the layer rules)
- Trusting LLM output directly (always validate at boundaries)

**Next:** Read [Lesson 0.2: Environment Setup](lesson_0_2.md) to ensure your development environment is ready, then move to [Lesson 1.1: Layered Architecture Overview](../module_1/lesson_1_1.md) to dive into the core mental model.

---

**Meta:** This lesson is self-contained. You now understand what you're building and why ShopBot's patterns matter.
