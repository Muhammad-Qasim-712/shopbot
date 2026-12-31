# Lesson 3.2: config.py as Single Source of Truth

**Module:** 3 — Configuration Management  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 3.1 (Environment Variables & .env Files)  
**Learning Outcomes:**
- Understand centralized configuration pattern
- Know what belongs in config.py vs. environment
- Recognize when to add new configuration

**Source Files:** `shopbot/config.py`, `CLAUDE.md` (Section 3.5)

---

## Context & Prerequisites

### Why This Matters

Scattering configuration across modules makes it hard to find, change, and test. A single `config.py` module creates one dependency all others share—the "single source of truth" pattern.

### What You Should Know First

- Lesson 3.1: Environment variables & .env files

### Where This Fits in ShopBot

`config.py` is at the bottom of the dependency graph. Every other module imports from it, but `config.py` imports nothing from ShopBot.

---

## Key Concepts

### Concept 1: What Goes in config.py?

**Should be in config.py:**
- API keys (from environment)
- Database path
- LLM model name
- Security constants (bcrypt cost, session timeout)
- Feature flags
- Port numbers

**Should NOT be in config.py:**
- Business logic (belongs in service modules)
- UI strings (belongs in main.py or templates)
- Database schema (belongs in db.py)
- Tool definitions (belongs in tools.py)

**File:** `shopbot/config.py` (full file)

```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ✓ GOOD: Configuration from environment
OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]
OPENAI_BASE_URL = "https://openrouter.ai/api/v1"
LLM_MODEL = os.environ.get("LLM_MODEL", "openai/gpt-4o")

# ✓ GOOD: Paths and constants
DB_PATH = Path.home() / ".shopbot" / "shopbot.db"
SESSIONS_DIR = Path.home() / ".shopbot" / "sessions"
BCRYPT_COST = 12
SESSION_MAX_AGE_HOURS = 24

# ✗ BAD (don't do this): Business logic
# def validate_password(pw): ...  # This belongs in auth.py

# ✗ BAD (don't do this): UI strings
# GREETING_MSG = "Welcome to ShopBot"  # This belongs in main.py
```

---

### Concept 2: Dependency Rule

**Rule:** All modules can import config.py. Config.py imports ONLY stdlib/third-party.

```
auth.py ──┐
db.py     ├──> config.py ──> stdlib + dotenv
tools.py  ├──> (nothing from ShopBot)
agent.py ─┘
```

**Consequence:** config.py never changes, so all modules using it don't cascade changes.

**Bad pattern (circular dependency):**
```python
# ✗ WRONG
# config.py imports from auth.py
from shopbot.auth import validate_password
DEFAULT_PASSWORD_COST = validate_password_cost()
```

This creates a cycle: auth.py → config.py → auth.py (broken import).

---

### Concept 3: Type Hints in config.py

**Best practice:** Add type hints to config constants.

```python
import os
from pathlib import Path

OPENROUTER_API_KEY: str = os.environ["OPENROUTER_API_KEY"]
DB_PATH: Path = Path.home() / ".shopbot" / "shopbot.db"
BCRYPT_COST: int = 12
SESSION_MAX_AGE_HOURS: int = 24
```

**Benefits:**
- Type checker (mypy) verifies config is used correctly
- IDE autocomplete knows type of BCRYPT_COST
- Readers know what type each config is

---

## Code in Context

### Real config.py Pattern

**File:** `shopbot/config.py` (complete)

```python
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file (if it exists)
load_dotenv()

# API Configuration (from environment)
OPENROUTER_API_KEY: str = os.environ["OPENROUTER_API_KEY"]
OPENAI_BASE_URL: str = "https://openrouter.ai/api/v1"
LLM_MODEL: str = os.environ.get("LLM_MODEL", "openai/gpt-4o")

# Database (local path)
DB_PATH: Path = Path.home() / ".shopbot" / "shopbot.db"
SESSIONS_DIR: Path = Path.home() / ".shopbot" / "sessions"

# Security
BCRYPT_COST: int = 12
SESSION_MAX_AGE_HOURS: int = 24
```

**Explanation:**
- Lines 1-6: Imports + load .env
- Lines 8-10: API config (required key must exist)
- Line 11: Optional LLM model (default to gpt-4o)
- Lines 13-14: Database paths
- Lines 16-17: Security constants

**Usage in other modules:**
```python
# In auth.py
from shopbot.config import BCRYPT_COST
hashed = bcrypt.hashpw(pw.encode(), bcrypt.gensalt(rounds=BCRYPT_COST))

# In db.py
from shopbot.config import DB_PATH
conn = sqlite3.connect(DB_PATH)

# In agent.py
from shopbot.config import OPENROUTER_API_KEY, OPENAI_BASE_URL, LLM_MODEL
client = OpenAI(api_key=OPENROUTER_API_KEY, base_url=OPENAI_BASE_URL)
```

---

## Hands-On: What To Do

### Exercise 1: Audit config.py Dependencies

**Goal:** Verify config.py follows the rule.

**Steps:**

1. **Check what config.py imports:**
   ```bash
   head -10 shopbot/config.py
   ```

2. **Verify no ShopBot imports:**
   ```bash
   grep "from shopbot" shopbot/config.py
   ```
   (Should find nothing)

3. **Verify others import config.py:**
   ```bash
   grep "from shopbot.config import" shopbot/*.py
   ```
   (Should find many)

**Check Your Understanding:**
- Does config.py import from auth.py, db.py, or agent.py? (Hint: no)
- Do those modules import from config.py? (Hint: yes)
- Why is this direction important? (Hint: prevents circular dependencies)

---

### Exercise 2: Add New Configuration

**Goal:** See how to add a new config without touching other modules.

**Scenario:** Add `MAX_MESSAGE_HISTORY_SIZE` to limit conversation memory.

**Steps:**

1. **Edit config.py:**
   ```python
   MAX_MESSAGE_HISTORY_SIZE: int = 50  # Keep last 50 messages
   ```

2. **Use in agent.py:**
   ```python
   from shopbot.config import MAX_MESSAGE_HISTORY_SIZE
   
   if len(messages) > MAX_MESSAGE_HISTORY_SIZE:
       messages = messages[-MAX_MESSAGE_HISTORY_SIZE:]
   ```

3. **Test:** `python -m shopbot chat` (should work without changes to other files)

**Check Your Understanding:**
- How many files did you need to edit? (Hint: 2 — config.py and agent.py)
- Could you change the value without editing agent.py? (Hint: yes, set environment variable)

---

### Exercise 3: Recognize Anti-Pattern

**Goal:** Spot when configuration is in the wrong place.

**Bad example:**
```python
# ✗ WRONG: Config scattered in multiple files
# auth.py
BCRYPT_COST = 12

# db.py
DB_PATH = Path.home() / ".shopbot" / "shopbot.db"

# agent.py
LLM_MODEL = "openai/gpt-4o"
```

**Problems:**
- Where's BCRYPT_COST? Search all files!
- Change LLM model? Edit agent.py (but what if CLI also uses it?)
- Consistency? Hard to verify all modules use same config

**Good example (centralized):**
```python
# config.py
BCRYPT_COST = 12
DB_PATH = Path.home() / ".shopbot" / "shopbot.db"
LLM_MODEL = "openai/gpt-4o"

# All modules import from config.py
```

**Check Your Understanding:**
- Why is centralization better? (Hint: single source of truth, easy to find, easy to change)

---

## Takeaways

**Remember:**
- config.py is single source of truth for all configuration
- Read configuration from environment, not hardcoded
- Type hints on config constants (helps mypy and IDE)
- config.py imports ONLY stdlib/third-party (no circular dependencies)
- All modules import FROM config.py (never the reverse)

**Avoid:**
- Scattering configuration across modules
- Hardcoding values in service/data layers
- Importing from config.py into config.py (circular)
- Putting business logic in config.py

**Next:** [Lesson 3.3: Secrets Management](lesson_3_3.md)

---

**Meta:** A well-designed config.py is boring—it just sits at the bottom of your dependency graph, stable and unchanging. That's exactly what you want.

---

## Module 3 Progress: 2/3 Complete

Next: Lesson 3.3 (Secrets Management)
