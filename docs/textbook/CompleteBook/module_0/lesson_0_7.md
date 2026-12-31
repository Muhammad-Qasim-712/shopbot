# Lesson 0.7: Getting Help & Documentation

**Module:** 0 — Foundations & Prerequisites  
**Difficulty:** Beginner  
**Time:** 10 minutes  
**Prerequisites:** Lesson 0.6 (Reading the Codebase)  
**Learning Outcomes:**
- Know where to find answers
- Understand documentation hierarchy
- Use inline comments effectively

**Source Files:** `README.md`, `CLAUDE.md`, `FEATURES_BACKLOG.md`, `docs/specs/`

---

## Context & Prerequisites

### Why This Matters

As you work through this textbook, you'll have questions. Knowing where to look prevents frustration and teaches you professional patterns (documentation matters).

### What You Should Know First

- You've completed Lessons 0.1–0.6

### Where This Fits in ShopBot

This is Module 0's final lesson. You're ready for deep technical content.

---

## Key Concepts

### Concept 1: Documentation Hierarchy

**Level 1 (Quick Start):** `README.md`
- 30-second overview
- Quick install steps
- First commands to run

**Level 2 (Architecture):** `CLAUDE.md`
- Design principles
- Code conventions
- Testing mandate
- Security rules

**Level 3 (Detailed Design):** `docs/specs/Layer_X.md`
- Feature breakdown per layer
- Implementation details
- Trade-offs explained

**Level 4 (Deep Dive):** This textbook (module_X/lesson_X_Y.md)
- Concept explanations
- Real code examples
- Hands-on exercises

**Level 5 (Exploration):** Source code (`shopbot/filename.py`)
- Implementation details
- Edge cases
- Integration points

**In ShopBot:** Start at README (overview) → CLAUDE.md (rules) → Specs (design) → Textbook (learning) → Code (deep dive)

---

### Concept 2: Inline Comments Explain the Why

**File:** `shopbot/db.py` (lines 157–177)

```python
def insert_user(
    username: str,
    password_hash: str,
    conn: sqlite3.Connection | None = None,
) -> int:
    """Insert a new user. Returns the new user's id."""
    c, owned = _ensure_conn(conn)  # Get conn; track whether we created it
    try:
        c.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash),
        )
        if owned:  # Only commit if we own the connection
            c.commit()
        return int(c.execute("SELECT last_insert_rowid()").fetchone()[0])
    except sqlite3.IntegrityError:
        if owned:  # Only rollback if we own the connection
            c.rollback()
        raise
    finally:
        _close_if_owned(c, owned)  # Only close if we own it
```

**Why inline comments matter:**
- Code shows *what* (`c.execute(INSERT...)`)
- Comments show *why* (`Only commit if we own the connection`)
- They help future readers (and future you) understand intent

---

### Concept 3: Error Messages Guide You

**In ShopBot** (`config.py`, lines 41–44):

```python
OPENROUTER_API_KEY: str = _get_required(
    "OPENROUTER_API_KEY",
    "Set it via 'export OPENROUTER_API_KEY=sk-or-v1-...'",
)
```

If `OPENROUTER_API_KEY` isn't set, you get:
```
ConfigurationError: OPENROUTER_API_KEY is not set. Set it via 'export OPENROUTER_API_KEY=sk-or-v1-...'
```

The error message *tells you the fix*. Good error messages prevent frustration.

---

## Code in Context

### README.md Structure

**File:** `README.md` (top of file)

```markdown
# ShopBot

AI Shopping Assistant — a CLI-based conversational agent powered by the OpenAI API via OpenRouter.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
export OPENROUTER_API_KEY=sk-or-v1-...
python -m shopbot register
python -m shopbot login
python -m shopbot chat
```

## Project Status

Under active development. See `docs/specs/` for the layered feature specification.
```

**Explanation:** New developers go here first. It's a 2-minute read with working commands.

---

### CLAUDE.md Sections

**File:** `CLAUDE.md` (table of contents)

```
1. Build & Test Commands
2. Code Style & Conventions
3. Architecture Patterns
4. Testing Mandates
5. Security & Operational Rules
```

When you need to know "how should I name this?" → Section 2. "What's the architecture?" → Section 3.

---

## Hands-On: What To Do

### Exercise 1: Use README as Entry Point

**Goal:** Answer first-time questions using README.

**Steps:**

1. **Open README.md**

2. **Find answers to:**
   - How do I install ShopBot? (Section: Quick Start)
   - What can ShopBot do? (Section: Features)
   - How do I run the web server? (Section: Running the Web App)

3. **Practice:** Explain to someone else what ShopBot is, using only README

**Check Your Understanding:**
- Is README comprehensive or just an entry point? (Hint: entry point; directs to deeper docs)
- Who is the README written for? (Hint: new developers)

---

### Exercise 2: Navigate CLAUDE.md

**Goal:** Use CLAUDE.md as a reference guide.

**Steps:**

1. **You're writing a function. Question: How should I name it?**
   - Open CLAUDE.md, Section 2.1: "Naming"
   - Answer: snake_case for functions

2. **You're writing a database query. Question: How do I prevent SQL injection?**
   - Open CLAUDE.md, Section 5: "Security Rules"
   - Answer: Use `?` placeholders, never string interpolation

3. **You're adding a test. Question: What's the coverage target?**
   - Open CLAUDE.md, Section 4: "Testing Mandates"
   - Answer: ≥80% overall, 100% on critical paths

**Check Your Understanding:**
- Is CLAUDE.md comprehensive or reference-based? (Hint: reference; you look up specific topics)
- Who wrote CLAUDE.md? (Hint: the project's lead engineers)

---

### Exercise 3: Find Specs for Your Layer

**Goal:** Understand the detailed design for a specific component.

**Steps:**

1. **You're working on authentication. Question: What's the full feature list?**
   - Open `docs/specs/Layer_1.md` (Authentication & Session Management)
   - Read FEAT-004 through FEAT-006

2. **You're working on orders. Question: What are all the order states?**
   - Open `docs/specs/Layer_2.md` (Products & Orders)
   - Look for order status transitions

3. **You're working on the CLI. Question: What commands should exist?**
   - Open `docs/specs/Layer_4.md` (CLI Interface)
   - Read FEAT-015, FEAT-016

**Check Your Understanding:**
- Are specs detailed or high-level? (Hint: detailed; they drive implementation)
- Who uses specs? (Hint: engineers during implementation, to verify completeness)

---

## Takeaways

**Remember:**
- README is for getting started
- CLAUDE.md is for reference during development
- Specs are for understanding feature requirements
- This textbook is for learning deeply
- Source code is for seeing implementation

**Avoid:**
- Not reading CLAUDE.md (answers are there)
- Asking in Slack what README answers
- Guessing at conventions (they're documented)

**Next:** You're ready for [Module 1: Architecture & Mental Models](../module_1/lesson_1_1.md). No more prerequisites—this is the deep dive.

---

**Meta:** Module 0 is complete. You now have the foundations to learn professional software engineering patterns through ShopBot.
