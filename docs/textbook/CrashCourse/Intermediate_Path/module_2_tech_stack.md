# Module 2: Technology Stack Deep Dive (60 minutes)

**Module:** 2 — Technology Stack  
**Duration:** 60 minutes  
**Difficulty:** Intermediate  
**Prerequisites:** Module 0 (Setup)  
**Learning Outcomes:**
- Can explain why each tool was chosen
- Can compare alternatives and their tradeoffs
- Can understand when to switch technologies

**Source Files:** `shopbot/`, CLAUDE.md (Section 1)

---

## Core Concepts

### Concept 1: Stack Philosophy - Minimal & Educational

**What it is:** ShopBot uses minimal stack intentionally. Each technology teaches something essential.

| Tech | Why | Alternative | When to Switch |
|---|---|---|---|
| Python 3.12 | Readable, AI-friendly, type hints | Java, Go | Need performance |
| SQLite3 | See transactions clearly, no setup | PostgreSQL | Need horizontal scaling |
| Raw SQL | Understand what's happening | ORM (SQLAlchemy) | Need productivity, not learning |
| bcrypt (cost=12) | Slow by design, safe from brute force | scrypt, Argon2 | Rare - bcrypt is proven |
| Click | Simple decorators, automatic help | argparse, typer | Need advanced CLI features |
| FastAPI | Type hints, auto OpenAPI docs | Flask, Django | Already know Django well |
| Pydantic | Built for LLM integration | dataclasses, marshmallow | Need max performance |
| Manual agent loop | Understand LLM reasoning | LangChain | Need production speed |
| pytest | Fixtures, plugins, rich output | unittest, nose | None - pytest is best |

**Philosophy:** Learn with simplicity. Understand every line. No black boxes.

---

### Concept 2: sqlite3 vs PostgreSQL - Why Educational, Not Production

**What it is:** SQLite is single-threaded (BEGIN IMMEDIATE). PostgreSQL allows true parallelism.

```python
# SQLite - Serial writes (educational clarity)
conn.execute("BEGIN IMMEDIATE")  # ← Blocks all other writes
conn.execute("UPDATE products SET stock = stock - 1 WHERE id=1")
conn.commit()  # ← Other threads can now write

# PostgreSQL - Parallel writes (production)
conn.execute("BEGIN")  # Row-level locks, others can write different rows
conn.execute("UPDATE products SET stock = stock - 1 WHERE id=1")
conn.commit()  # ← Multiple writers can operate in parallel
```

**Tradeoff:**

| SQLite | PostgreSQL |
|---|---|
| ✓ Single file, no setup | ✓ Scales to millions |
| ✓ ACID guaranteed | ✓ True parallelism |
| ✓ Transactions crystal clear | ✗ Complex to understand |
| ✗ Single writer (serialized) | ✗ Distributed complexity |

**ShopBot:** SQLite is perfect for learning (you see serialization). At scale, use PostgreSQL.

---

### Concept 3: Raw SQL vs ORM - Transparency vs Productivity

**What it is:** ORM abstracts database. Raw SQL shows exactly what happens.

```python
# ORM hides transaction details
order = Order.objects.filter(id=42).update(status="shipped")
# What lock type? When does it commit? You don't know!

# Raw SQL is explicit
conn.execute("BEGIN IMMEDIATE")
conn.execute("UPDATE orders SET status = ? WHERE id = ?", ("shipped", 42))
conn.commit()
# You see: lock type (IMMEDIATE), query (UPDATE), commit
```

**Tradeoff:**

| Raw SQL | ORM |
|---|---|
| ✓ See what's happening | ✓ Less boilerplate |
| ✓ Understand performance | ✓ Schema migrations automatic |
| ✗ More code | ✗ Hide race conditions |
| ✗ Manual schema management | ✗ N+1 problems (hidden) |

**ShopBot:** Raw SQL for learning. In production, ORM can be fine if you understand its limits.

---

## How It Works

### Stack in Action - Order Placement

```
User input (CLI)
  ↓ Click framework parses
CLI Layer (shopbot/main.py)
  ↓ Calls agent
Agent Layer (shopbot/agent.py)
  ↓ Uses openai SDK (routed via OpenRouter)
LLM API (OpenAI or other)
  ↓ Returns tool call
Tool Wrapper (shopbot/tools.py)
  ↓ Pydantic validates input
Service Logic (pure Python)
  ↓ No I/O
Database Layer (shopbot/db.py)
  ↓ Raw SQL, parameterized
SQLite3 File
  ↓ ACID transactions, BEGIN IMMEDIATE
Disk (persistent)
```

---

## Common Pitfalls

### ✗ Mistake 1: Using ORM to Hide Complexity

**Wrong:** "ORM makes it easier"  
**Right:** Understand transactions first, then consider ORM

### ✗ Mistake 2: Skipping Type Hints

**Wrong:** `def place_order(user_id, qty): ...`  
**Right:** `def place_order(user_id: int, qty: int) -> dict: ...`

### ✗ Mistake 3: Using Async When Not Needed

**Wrong:** AsyncIO, await, async functions everywhere  
**Right:** Single-threaded code first. Add async only if profiling shows bottleneck

---

## Exercises

### Exercise 1: Compare Databases (3 min)

For a system with 1M orders/day:
- SQLite: Would it work? Why/why not?
- PostgreSQL: What's the advantage?

### Exercise 2: Explain Technology Choice (2 min)

"Why does ShopBot use manual agent loop instead of LangChain?"
- What would you lose?
- What would you gain?

---

## Success Criteria

- [ ] Explain why each technology was chosen
- [ ] Understand SQLite vs PostgreSQL tradeoff
- [ ] Understand raw SQL vs ORM tradeoff
- [ ] Know when to switch each technology
- [ ] Understand "minimal stack" philosophy

**If checked → You understand stack philosophy**

---

## Takeaways

**3 things:**

1. **Minimal stack teaches** → SQLite (serial writes), raw SQL (transaction clarity), manual loop (reasoning)
2. **Transparency over productivity** → You see every SQL statement, every lock, every transaction
3. **Switch when needed** → Learn with SQLite, deploy with PostgreSQL. Learn raw SQL, use ORM in production if it fits.

**Next:** Module 3 (Configuration) teaches environment variables and secrets

⏱️ **Time: 60 min**
