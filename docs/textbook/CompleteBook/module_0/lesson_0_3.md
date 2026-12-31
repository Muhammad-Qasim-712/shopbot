# Lesson 0.3: Project Directory Structure

**Module:** 0 — Foundations & Prerequisites  
**Difficulty:** Beginner  
**Time:** 15 minutes  
**Prerequisites:** Lesson 0.2 (Environment Setup)  
**Learning Outcomes:**
- Understand ShopBot's directory layout
- Know what each major folder/file does
- Navigate the codebase confidently

**Source Files:** All repository structure

---

## Context & Prerequisites

### Why This Matters

A well-organized project makes it easy to find code. Before diving into lessons, you need to know where things live: where tests are, where database code is, where CLI code is.

### What You Should Know First

- Basic Linux/Mac filesystem navigation (cd, ls, find)
- What `__init__.py` does in Python
- Basic understanding of what tests and documentation are

### Where This Fits in ShopBot

This is an orientation lesson. No coding yet—just navigation.

---

## Key Concepts

### Concept 1: Layered Structure Mirrors Architecture

ShopBot's directories reflect its architecture (IO → Controller → Service → Data):

```
shopbot/
├── config.py          ← Configuration (read first)
├── db.py              ← Data layer
├── auth.py            ← Service layer (authentication)
├── orders.py          ← Service layer (orders & products)
├── tools.py           ← Service layer (LLM tool wrappers)
├── agent.py           ← Controller layer (LLM loop)
├── main.py            ← IO layer (CLI)
├── api.py             ← IO layer (Web API)
└── seed.py            ← Utilities (seed database)
```

**In ShopBot:** When you need to fix a bug in password hashing, you go to `auth.py` (service layer). When adding a CLI command, you go to `main.py` (IO layer). Clear separation.

**Why it matters:** Files are easy to find; changes stay localized.

---

### Concept 2: Tests Mirror Source Structure

For every source file, there's a test file:

```
tests/
├── conftest.py        ← Pytest fixtures (shared setup)
├── test_config.py     ← Tests for config.py
├── test_db.py         ← Tests for db.py
├── test_auth.py       ← Tests for auth.py
├── test_orders.py     ← Tests for orders.py
├── test_tools.py      ← Tests for tools.py
├── test_agent.py      ← Tests for agent.py
├── test_main.py       ← Tests for main.py (CLI)
├── test_api.py        ← Tests for api.py (Web)
└── test_seed.py       ← Tests for seed.py
```

**In ShopBot:** When you modify `auth.py`, you check `test_auth.py` to see if existing tests still pass, and add new tests for new features.

**Why it matters:** Every change is testable; regressions get caught immediately.

---

### Concept 3: Documentation Organizes Knowledge

```
docs/
├── architecture_spec.md        ← High-level design
├── specs/
│   ├── Layer_0.md              ← Configuration & Scaffolding
│   ├── Layer_1.md              ← Database
│   ├── Layer_2.md              ← Auth & Orders
│   ├── Layer_3.md              ← Tools & Agent
│   ├── Layer_4.md              ← CLI
│   ├── Layer_5.md              ← Data & Seed
│   └── Layer_6.md              ← Web API & Frontend
└── textbook/                   ← This curriculum (where you are now)
    ├── architecture.md         ← Module structure
    ├── spec.md                 ← Lesson writing rules
    └── module_X/
        └── lesson_X_Y.md       ← Individual lessons
```

**In ShopBot:** Layers are documented at a high level in `docs/specs/`. Lessons dive deeper.

**Why it matters:** You know where to look for different types of information.

---

## Code in Context

### Repository Root Structure

**File:** Project root (`ls -la` output)

```
.
├── .git/                       ← Git history
├── .gitignore                  ← Patterns to exclude from git
├── .venv/                      ← Virtual environment (ignored by git)
├── shopbot/                    ← Source code package
├── tests/                      ← Test suite
├── docs/                       ← Documentation
├── pyproject.toml              ← Project metadata & dependencies
├── CLAUDE.md                   ← Engineering constitution
├── README.md                   ← Quick start guide
└── FEATURES_BACKLOG.md         ← Feature roadmap
```

**Why it matters:**
- `.gitignore` explicitly excludes `.venv/` and `__pycache__/` (never commit these)
- `pyproject.toml` tells Python where the package is and what it depends on
- `CLAUDE.md` documents all engineering decisions (this is your guide)

---

### shopbot/ Package Structure

**File:** `shopbot/` directory

```
shopbot/
├── __init__.py                 ← Package marker (allows import shopbot)
├── __main__.py                 ← Entry point (python -m shopbot)
├── config.py                   ← Configuration constants (87 lines)
├── db.py                       ← Database layer (548 lines)
├── auth.py                     ← Auth & sessions (318 lines)
├── orders.py                   ← Orders & products (306 lines)
├── models.py                   ← Pydantic validation models (69 lines)
├── tools.py                    ← LLM tool definitions (284 lines)
├── schemas.py                  ← Request/response schemas (for API)
├── agent.py                    ← LLM agentic loop (292 lines)
├── main.py                     ← CLI interface (223 lines)
├── api.py                      ← FastAPI web server (261 lines)
└── seed.py                     ← Database seeding utility
```

Each file has a clear responsibility. No "God objects."

---

## Hands-On: What To Do

### Exercise 1: Explore the Directory Tree

**Goal:** Get familiar with navigating ShopBot's structure.

**Steps:**

1. **List the root directory:**
   ```bash
   cd shopbot && ls -la
   ```
   You should see: `.git/`, `.gitignore`, `.venv/`, `shopbot/`, `tests/`, `docs/`, `pyproject.toml`, etc.

2. **List the shopbot/ package:**
   ```bash
   ls shopbot/*.py | head -20
   ```
   You should see: `config.py`, `db.py`, `auth.py`, etc.

3. **Count the test files:**
   ```bash
   ls tests/test_*.py | wc -l
   ```
   Should be around 11 (one per major module)

4. **Look at .gitignore:**
   ```bash
   cat .gitignore | grep -E "\.venv|__pycache__|\.pyc"
   ```
   Verify that `.venv/` is ignored (it shouldn't be committed)

**Check Your Understanding:**
- Why is `__init__.py` in `shopbot/` but not in `tests/`? (Hint: `shopbot/` is a package you import; `tests/` is not)
- What would happen if you deleted `shopbot/__main__.py`? (Hint: `python -m shopbot` wouldn't work)
- Why is `seed.py` in `shopbot/` and not `tests/`? (Hint: it's a utility the app uses, not just a test helper)

---

### Exercise 2: Understand Layering in the File List

**Goal:** See how files map to the architecture layers.

**Steps:**

1. **Open this list in your terminal:**
   ```bash
   ls -1 shopbot/*.py | sort
   ```

2. **Categorize each file mentally:**
   - **Configuration:** config.py
   - **Data Layer:** db.py
   - **Service Layer:** auth.py, orders.py, models.py, tools.py
   - **Controller Layer:** agent.py
   - **IO Layer:** main.py (CLI), api.py (Web)
   - **Utilities:** seed.py, schemas.py

3. **Check:** Does any service layer file import from main.py or api.py?
   ```bash
   grep -l "from shopbot.main\|from shopbot.api" shopbot/*.py
   ```
   Should return nothing (good layering!)

**Check Your Understanding:**
- Why doesn't `auth.py` import from `main.py`? (Hint: layering rule #1)
- If `agent.py` needs authentication, does it call functions from `auth.py` or `main.py`? (Hint: `auth.py`)

---

### Exercise 3: Read CLAUDE.md's File Structure Section

**Goal:** Understand why each file exists.

**Steps:**

1. **Open CLAUDE.md** in your editor

2. **Find Section 2.2: "File Structure"** (around line 50)

3. **Read the table** showing each file's purpose

4. **Match it to the actual files** in `shopbot/`:
   ```bash
   ls shopbot/*.py | xargs -I {} basename {} | sort
   ```

**Check Your Understanding:**
- What does `models.py` export? (Hint: Pydantic models like UserCreate, OrderInput)
- Which file should contain password validation logic? (Hint: auth.py, not main.py)
- If you were adding a new order status (e.g., "refunded"), which files would you touch? (Hint: db.py for schema, orders.py for logic, tests/test_orders.py for tests)

---

## Takeaways

**Remember:**
- Layering mirrors directories: config → data → service → controller → IO
- Tests mirror source: `test_auth.py` tests `auth.py`
- Each file has one responsibility (single responsibility principle)
- `.gitignore` excludes `.venv/` and `__pycache__/` (never commit these)

**Avoid:**
- Looking for database code in `main.py` (it's in `db.py`)
- Putting CLI logic in `auth.py` (it goes in `main.py`)
- Thinking `__pycache__/` should be committed (it's generated, ignored)

**Next:** Read [Lesson 0.4: Running the Application](lesson_0_4.md) to see ShopBot in action.

---

**Meta:** You now know where everything lives. Navigation will get faster as you build familiarity.
