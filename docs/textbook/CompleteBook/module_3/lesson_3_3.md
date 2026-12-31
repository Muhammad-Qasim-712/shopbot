# Lesson 3.3: Secrets Management

**Module:** 3 — Configuration Management  
**Difficulty:** Advanced  
**Time:** 20 minutes  
**Prerequisites:** Lesson 3.1-3.2 (Environment & config.py)  
**Learning Outcomes:**
- Understand how to handle secrets securely
- Know what's a secret vs. regular configuration
- Recognize common mistakes

**Source Files:** `shopbot/config.py`, `CLAUDE.md` (Section 5)

---

## Context & Prerequisites

### Why This Matters

Secrets (API keys, database passwords) are not configuration—they're credentials. Leaking them enables attackers to impersonate your app. Handling secrets carelessly is how startups get breached.

### What You Should Know First

- Lesson 3.1: Environment variables
- Lesson 3.2: config.py pattern

### Where This Fits in ShopBot

ShopBot stores `OPENROUTER_API_KEY` as environment variable (never in code). Understanding the pattern prevents accidents.

---

## Key Concepts

### Concept 1: What's a Secret?

**Secrets (never commit):**
- API keys (OpenRouter, OpenAI)
- Database passwords
- Auth tokens
- Private encryption keys

**Configuration (OK to commit):**
- Database host/port (if not password)
- LLM model name
- Log level
- Feature flags
- Security constants (bcrypt cost, timeout)

**Rule:** If someone else can impersonate your service with it, it's a secret.

---

### Concept 2: Secure Secret Storage

**Bad:**
```python
# ✗ WRONG: Secret in code
API_KEY = "sk-or-v1-abc123..."
```

**Bad:**
```python
# ✗ WRONG: Secret in requirements.txt or config.py
OPENROUTER_API_KEY = "sk-or-v1-abc123..."
```

**Good:**
```python
# ✓ RIGHT: Secret in environment (via .env, not committed)
import os
API_KEY = os.environ["OPENROUTER_API_KEY"]  # Loaded from .env
```

**Best:**
```bash
# Production: Use OS secrets manager (AWS Secrets Manager, HashiCorp Vault)
# Development: .env file (never commit)
```

---

### Concept 3: .gitignore Secrets

**File:** `.gitignore` (must include .env)

```
# Secrets
.env
.env.local
*.key
*.pem
*.p12

# IDE/OS
.DS_Store
__pycache__/
.vscode/
.venv/
```

**Verify:**
```bash
git check-ignore .env  # Should output: .env (means it's ignored)
```

---

## Hands-On: What To Do

### Exercise 1: Check .gitignore

**Goal:** Verify secrets won't be committed.

**Steps:**

1. **Open .gitignore:**
   ```bash
   cat .gitignore
   ```

2. **Look for `.env`:** Should be listed

3. **Test:**
   ```bash
   echo "FAKE_SECRET=abc123" > .env
   git status  # Should NOT show .env
   ```

**Check Your Understanding:**
- Is `.env` in `.gitignore`? (Hint: yes)
- What happens if you forget to add it? (Hint: secret committed to public repo forever)

---

### Exercise 2: Recognize Leaks

**Goal:** Spot secret-handling mistakes.

**Bad examples:**

```python
# ✗ Secret in code
API_KEY = "sk-or-v1-abc123"

# ✗ Secret in requirements.txt
# openrouter-api-key==sk-or-v1-abc123

# ✗ Secret in .env (committed to git)
# OPENROUTER_API_KEY=sk-or-v1-abc123

# ✗ Secret in logging
logger.info(f"Using key: {API_KEY}")

# ✗ Secret in error message
except APIError as e:
    raise Exception(f"API error with key {API_KEY}: {e}")
```

**What's wrong?** All leave secret in searchable/loggable form.

**Good example:**
```python
# ✓ Secret in environment only
API_KEY = os.environ["OPENROUTER_API_KEY"]
logger.info("Using OpenRouter API")  # No key in log
```

---

### Exercise 3: Rotate Secrets

**Goal:** Understand what to do if secret leaks.

**Steps:**

1. **If you accidentally commit a secret:**
   ```bash
   # 1. IMMEDIATELY revoke the secret (regenerate API key in OpenRouter)
   # 2. Remove from git history (use git-filter-repo or similar)
   # 3. Never push until cleaned
   ```

2. **Prevention:**
   - Use git pre-commit hooks to scan for secrets
   - Use `detect-secrets` tool: `pip install detect-secrets`
   - Scan before pushing: `detect-secrets scan`

---

## Takeaways

**Remember:**
- Never commit secrets (API keys, passwords, tokens)
- Use environment variables for secrets (set via .env locally, OS manager in production)
- Add `.env` and `*.key` to `.gitignore`
- Never log or error-message secrets
- If leaked, revoke immediately and remove from git history

**Avoid:**
- Secrets in code, requirements.txt, or config.py
- Logging secrets
- Committing .env to git
- Reusing leaked secrets (regenerate)

**Next:** [Lesson 4.1: SQLite Basics & Schema Design](../module_4/lesson_4_1.md) (Module 4)

---

**Meta:** Secrets management is where paranoia meets engineering. One leaked key enables account takeover. Worth being extra careful.

---

## Module 3 Complete ✅

You now understand:
- ✓ Environment variables & .env files
- ✓ config.py as single source of truth
- ✓ Secrets management & protection

**Ready for:** Module 4 (Database Layer) or any module in LESSON_INDEX.md
