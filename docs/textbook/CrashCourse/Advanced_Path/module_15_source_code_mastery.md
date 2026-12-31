# Module 15: Source Code Mastery (240 minutes)

**Module:** 15 — Deep Codebase Analysis  
**Duration:** 4 hours (240 min)  
**Difficulty:** Expert  
**Prerequisites:** Modules 0-14 (all prior)  
**Learning Outcomes:**
- Can read and understand every line of ShopBot
- Can trace execution flow for any operation
- Can identify design patterns and code quality

**Source Files:** All shopbot/*.py files, ~2000 lines total

---

## Core Concepts

### Concept 1: Codebase Structure - File-by-File Walkthrough

**What it is:** Understanding the purpose and flow of each module.

| File | Lines | Purpose | Key Concepts |
|---|---|---|---|
| `config.py` | 30 | Environment config, API keys | env vars, os.environ |
| `db.py` | 150 | Schema init, query helpers | SQLite3, parameterized queries |
| `auth.py` | 120 | Registration, login, sessions | bcrypt, UUID4, datetime |
| `tools.py` | 200 | Tool definitions, wrappers | Pydantic, JSON schema, validation |
| `agent.py` | 150 | Agentic loop, tool dispatch | Message accumulation, finish_reason |
| `main.py` | 100 | CLI entry point | Click, argparse, command groups |
| `api.py` | 100 | FastAPI endpoints | HTTP routes, Pydantic models |

**Total:** ~850 lines of production code

---

### Concept 2: Tracing Order Placement - End-to-End

**What it is:** Following one request through all layers.

**User types:** "I want 3 widgets"

```
main.py (line 42)
  → chat(token="...")
  ↓
agent.py (line 51)
  → run_agent(token, "I want 3 widgets")
  ├─ validate_session(token) [auth.py:108]
  │  ├─ Query sessions table
  │  └─ Check expiry
  ├─ messages = [{"role": "user", "content": "..."}]
  ├─ OpenRouter API call (mock)
  │  → LLM returns: "call place_order(product_id=1, qty=3)"
  ├─ choice.finish_reason == "tool_calls"
  ├─ tool_call.function.name = "place_order"
  ├─ tool_args = {"product_id": 1, "quantity": 3}
  ↓
tools.py (line 95)
  → dispatch_tool("place_order", args, user_id=5)
  ├─ PlaceOrderInput validates (Pydantic)
  │  → quantity <= 1000? ✓
  ├─ place_order_wrapper(1, 3, user_id=5)
  ├─ conn.execute("BEGIN IMMEDIATE")
  ↓
tools.py (line 130)
  → place_order_service(user_id=5, product_id=1, qty=3)
  ├─ Validate: qty > 0? ✓
  ├─ fetch_product_fn(1) → {"stock": 10}
  ├─ Check: stock >= qty? 10 >= 3? ✓
  ├─ create_order_fn(5, 1, 3)
  │  → INSERT into orders
  │  → UPDATE products SET stock = 10 - 3
  ├─ conn.commit()
  ↓
Return: {"success": True, "order_id": 42}

agent.py (line 201)
  ← Add to messages: {"role": "tool", "content": "...order_id..."}

agent.py (line 170) [Loop again]
  ← LLM reads result in messages
  ← LLM responds: "Your order #42 for 3 widgets confirmed!"
  ← finish_reason == "end_turn"

main.py (line 45)
  ← Print: "ShopBot: Your order #42 for 3 widgets confirmed!"
```

---

### Concept 3: Code Quality Indicators - What Makes Good Code

**What it is:** Patterns that indicate well-designed code.

✓ **Good indicators:**
- Type hints on all functions
- Docstrings on public functions
- Parameterized SQL (no string concat)
- Error handling (try/except/finally)
- Consistent naming (snake_case)
- No magic numbers (use constants)
- Tests for critical paths

✗ **Red flags:**
- No type hints
- No tests
- F-strings in SQL
- No error handling
- Inconsistent naming
- Very long functions (> 50 lines)
- Circular imports

---

## How It Works

### Code Reading Workflow

```
1. Start at entry point: main.py
2. Understand CLI commands
3. Follow one happy path (order placement)
4. Then follow error paths
5. Read test files (see expected behavior)
6. Measure coverage (identify gaps)
```

---

## Exercises

### Exercise 1: Trace a Flow (30 min)

Pick a different operation (e.g., "cancel order"):
1. Find entry point in CLI
2. Trace through agent.py
3. Identify tool dispatch
4. Trace to service layer
5. Trace database query

### Exercise 2: Code Quality Audit (30 min)

Review one module (e.g., `tools.py`):
- Are all functions typed?
- Are all public functions documented?
- Are there any SQL injection risks?
- Is error handling complete?

---

## Success Criteria

- [ ] Can trace order flow start to finish
- [ ] Can explain each file's purpose
- [ ] Can identify 3 code quality indicators
- [ ] Can spot 5 design patterns

**If checked → You master the codebase**

---

## Takeaways

**3 things:**

1. **Codebase is ~850 lines** → Understand every line. Not a large project.
2. **Layered design pays off** → Easy to trace flow through layers.
3. **Tests are documentation** → Read tests to see expected behavior.

⏱️ **Time: 240 min**
