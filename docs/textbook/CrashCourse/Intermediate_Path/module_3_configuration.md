# Module 3: Configuration & Secrets Management (45 minutes)

**Module:** 3 — Configuration  
**Duration:** 45 minutes  
**Difficulty:** Intermediate  
**Prerequisites:** Modules 0-2  
**Learning Outcomes:**
- Can manage environment variables safely
- Can separate config from code
- Can handle secrets without committing them

**Source Files:** `shopbot/config.py`, `.gitignore`, CLAUDE.md (Section 3.5, 5)

---

## Core Concepts

### Concept 1: Config Hierarchy - Code → Environment → Defaults

**What it is:** Configuration flows from most specific to most general.

```python
# File: shopbot/config.py (order of priority)

# 1. HIGHEST PRIORITY: Environment variables (override everything)
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")

# 2. MEDIUM: Environment-specific (dev/staging/prod)
if os.environ.get("ENV") == "production":
    DB_PATH = "/var/lib/shopbot/shopbot.db"
else:
    DB_PATH = Path.home() / ".shopbot" / "shopbot.db"

# 3. LOWEST PRIORITY: Defaults (fallback)
LLM_MODEL = os.environ.get("LLM_MODEL", "openai/gpt-4o-mini")
BCRYPT_COST = int(os.environ.get("BCRYPT_COST", "12"))
```

**Usage:**

```bash
# Override default model
LLM_MODEL=openai/gpt-4o python shopbot/main.py

# Override everything for production
ENV=production OPENROUTER_API_KEY=sk-or-... python shopbot/main.py
```

---

### Concept 2: Secrets vs Config - Never Hardcode Secrets

**What it is:** Secrets (API keys, passwords) must NEVER appear in code.

**WRONG:**

```python
# ✗ HARDCODED - If you push this, everyone sees your key!
OPENROUTER_API_KEY = "sk-or-v1-abc123..."  # ← EXPOSED!
```

**RIGHT:**

```python
# ✓ FROM ENVIRONMENT - Key never in code
OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]

# ✓ ERROR if missing - Fail fast
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY not set")
```

**Real-world workflow:**

```bash
# 1. Developer gets key from OpenRouter
# 2. Developer sets locally (never commits)
export OPENROUTER_API_KEY=sk-or-v1-...

# 3. Run app
python shopbot/main.py

# 4. In CI/CD, set via secrets (GitHub Actions, GitLab CI)
# CI provides OPENROUTER_API_KEY at runtime (not in files)
```

---

### Concept 3: .gitignore - Prevent Accidental Commits

**What it is:** `.gitignore` tells git which files to never track.

```bash
# File: .gitignore

# Secrets (never commit)
.env
.env.local
.env.*.local
OPENROUTER_API_KEY

# User data (personalized, not shared)
~/.shopbot/
.shopbot/

# Generated files (can recreate)
__pycache__/
*.pyc
.pytest_cache/
.coverage
build/
dist/

# IDE files (personal settings)
.vscode/
.idea/
*.swp
```

**Verification:**

```bash
# Check if .gitignore is correct
git status
# Should NOT list .env or ~/.shopbot/

# Or explicitly check
git check-ignore -v .env
# Output: .env    .gitignore    (means: covered by rule in .gitignore)
```

---

## How It Works

### Layered Config Example - Three Environments

```python
# shopbot/config.py

import os
from pathlib import Path

# Environment detection
ENV = os.environ.get("ENV", "development")

# API Configuration
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY not set")

OPENAI_BASE_URL = "https://openrouter.ai/api/v1"

# Database path (different per environment)
if ENV == "production":
    DB_PATH = Path("/var/lib/shopbot/shopbot.db")
elif ENV == "testing":
    DB_PATH = ":memory:"  # In-memory for tests
else:
    DB_PATH = Path.home() / ".shopbot" / "shopbot.db"

# Model selection (cheaper for dev/test)
if ENV == "production":
    LLM_MODEL = "openai/gpt-4o"  # Best quality
elif ENV == "testing":
    LLM_MODEL = "openai/gpt-4o-mini"  # Cheaper
else:
    LLM_MODEL = os.environ.get("LLM_MODEL", "meta-llama/llama-3-8b")  # Free

# Authentication
BCRYPT_COST = int(os.environ.get("BCRYPT_COST", "12"))
MAX_SESSION_AGE_HOURS = int(os.environ.get("MAX_SESSION_AGE_HOURS", "24"))
```

**Deployment:**

```bash
# Development
ENV=development python shopbot/main.py

# Testing
ENV=testing OPENROUTER_API_KEY=test-key pytest

# Production (CI/CD sets variables)
ENV=production \
  OPENROUTER_API_KEY=$SECRET_API_KEY \
  python shopbot/main.py
```

---

## Common Pitfalls

### ✗ Mistake 1: Committing .env File

**Wrong:** `git add .env && git commit`  
**Right:** Add `.env` to `.gitignore` + set in deployment

### ✗ Mistake 2: Logging Secrets

**Wrong:** `logger.info(f"API Key: {OPENROUTER_API_KEY}")`  
**Right:** Never log secrets, even for debugging

### ✗ Mistake 3: Hardcoding Config for Production

**Wrong:** `if ENV == "prod": COST = 4  # Too low!`  
**Right:** Use environment variables, no code changes for different envs

---

## Exercises

### Exercise 1: Spot Secret Leak (3 min)

```python
def login():
    token = os.environ["JWT_SECRET"]
    logger.info(f"Using secret: {token}")  # ← BUG!
```

**Fix:** Never log secrets.

### Exercise 2: Setup .gitignore (2 min)

Create `.gitignore` for ShopBot that excludes:
- `.env` files
- `~/.shopbot/`
- Cache files

---

## Success Criteria

- [ ] Explain config hierarchy (env vars > defaults)
- [ ] Show how to handle secrets safely
- [ ] Write correct `.gitignore`
- [ ] Can set config per environment (dev/test/prod)

**If checked → You can manage secrets safely**

---

## Takeaways

**3 things:**

1. **Never hardcode secrets** → Use environment variables. If it's in code, don't push it.
2. **Config hierarchy** → Environment variables override defaults. OPENROUTER_API_KEY from env, LLM_MODEL defaults to gpt-4o-mini.
3. **.gitignore prevents accidents** → Always commit `.gitignore`. It prevents accidental secret leaks.

**Next:** Advanced modules dive into patterns

⏱️ **Time: 45 min**
