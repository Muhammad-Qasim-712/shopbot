# Lesson 3.1: Environment Variables & .env Files

**Module:** 3 — Configuration Management  
**Difficulty:** Beginner  
**Time:** 20 minutes  
**Prerequisites:** Lesson 0.2 (Environment Setup), Lesson 2.2 (Package Management)  
**Learning Outcomes:**
- Understand environment variables and their purpose
- Know how to set and read environment variables
- Understand .env files and python-dotenv

**Source Files:** `shopbot/config.py`, `CLAUDE.md` (Section 3.5)

---

## Context & Prerequisites

### Why This Matters

Configuration shouldn't be hardcoded. API keys, database paths, model names vary per environment (dev, test, prod). Environment variables keep secrets safe and enable easy environment switching.

### What You Should Know First

- Lesson 0.2: Environment setup
- Lesson 2.2: pip and dependencies

### Where This Fits in ShopBot

ShopBot reads `OPENROUTER_API_KEY` from environment. All configuration flows through `config.py`.

---

## Key Concepts

### Concept 1: Environment Variables

**Definition:** Key-value pairs stored in shell environment, accessible to all processes.

**Set environment variable:**
```bash
# macOS/Linux
export OPENROUTER_API_KEY=sk-or-v1-abc123...

# Windows PowerShell
$env:OPENROUTER_API_KEY="sk-or-v1-abc123..."

# Windows CMD
set OPENROUTER_API_KEY=sk-or-v1-abc123...
```

**Read in Python:**
```python
import os
api_key = os.environ["OPENROUTER_API_KEY"]  # Raises KeyError if missing
api_key = os.environ.get("OPENROUTER_API_KEY", "default")  # Safe default
```

**Why:** Secrets never appear in code or git history.

---

### Concept 2: .env Files (Local Development)

**Problem:** Setting environment variables manually every session is tedious.

**Solution:** `.env` file in project root:
```
OPENROUTER_API_KEY=sk-or-v1-abc123...
DB_PATH=~/.shopbot/shopbot.db
LLM_MODEL=openai/gpt-4o
```

**Load in Python:**
```python
from dotenv import load_dotenv
load_dotenv()  # Reads .env and loads into os.environ

api_key = os.environ["OPENROUTER_API_KEY"]
```

**Important:** Add `.env` to `.gitignore` (never commit secrets).

---

### Concept 3: config.py as Single Source of Truth

**File:** `shopbot/config.py` (lines 1–30)

```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()  # Load .env file

# API Configuration
OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]
OPENAI_BASE_URL = "https://openrouter.ai/api/v1"
LLM_MODEL = "openai/gpt-4o"

# Database
DB_PATH = Path.home() / ".shopbot" / "shopbot.db"

# Security
BCRYPT_COST = 12
SESSION_MAX_AGE_HOURS = 24
```

**Why single source?**
- One place to read all configuration
- Easy to override for testing (mock config.py or environment)
- All modules import from config, not os.environ

---

## Code in Context

### Reading API Key Safely

**File:** `shopbot/config.py` (lines 8–10)

```python
OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]
```

**Why KeyError is OK:** Fails loudly if key missing (better than silent None).

**Better for optional config:**
```python
OPTIONAL_FEATURE = os.environ.get("FEATURE_FLAG", "disabled")
```

---

## Hands-On: What To Do

### Exercise 1: Create .env File

**Goal:** Set up local environment variables.

**Steps:**

1. **Create `.env` in ShopBot root:**
   ```bash
   echo 'OPENROUTER_API_KEY=sk-or-v1-your-key-here' > .env
   ```

2. **Verify it's in .gitignore:**
   ```bash
   cat .gitignore | grep ".env"
   ```
   (Should show `.env`)

3. **Load and test in Python:**
   ```python
   from dotenv import load_dotenv
   load_dotenv()
   import os
   print(os.environ.get("OPENROUTER_API_KEY"))
   ```

**Check Your Understanding:**
- Why add `.env` to `.gitignore`? (Hint: prevent committing secrets)
- What happens if you don't call `load_dotenv()`? (Hint: .env values ignored)

---

### Exercise 2: Read config.py

**Goal:** See how ShopBot centralizes configuration.

**Steps:**

1. **Open config.py:**
   ```bash
   cat shopbot/config.py
   ```

2. **See all environment reads in one place**

3. **Test importing:**
   ```python
   from shopbot.config import OPENROUTER_API_KEY, LLM_MODEL, DB_PATH
   print(f"Model: {LLM_MODEL}")
   ```

**Check Your Understanding:**
- Does config.py import from other modules? (Hint: no, it's at bottom of dependency graph)
- Can you change LLM model without editing code? (Hint: yes, set environment variable)

---

### Exercise 3: Override Config for Testing

**Goal:** See how testing can mock configuration.

**Steps:**

1. **Create test script:**
   ```python
   import os
   os.environ["LLM_MODEL"] = "openai/gpt-4o-mini"  # Set BEFORE importing config
   
   from shopbot.config import LLM_MODEL
   print(f"Model in test: {LLM_MODEL}")  # Should be gpt-4o-mini
   ```

2. **Run it:**
   ```bash
   python test_config.py
   ```

3. **Observe:** Environment variable override works before config import

**Check Your Understanding:**
- When should you set environment variables? (Hint: before importing config module)
- Why is this useful for testing? (Hint: test with different models/databases without editing code)

---

## Takeaways

**Remember:**
- Environment variables keep secrets safe (never in code or git)
- `.env` file for local development (add to .gitignore)
- `config.py` as single source of truth (all modules import from it)
- Use `os.environ["KEY"]` for required config (fail fast if missing)
- Use `os.environ.get("KEY", default)` for optional config

**Avoid:**
- Hardcoding secrets in code
- Reading `os.environ` from service modules (read in config.py only)
- Committing `.env` to git
- Using different config approaches in different modules

**Next:** [Lesson 3.2: config.py as Single Source of Truth](lesson_3_2.md)

---

**Meta:** Environment variables are the boundary between code and deployment. They enable the same codebase to run everywhere (dev, test, prod) with different secrets and settings.
