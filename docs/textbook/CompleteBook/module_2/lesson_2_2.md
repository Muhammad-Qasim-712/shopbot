# Lesson 2.2: Package Management & pip

**Module:** 2 — Technology Stack  
**Difficulty:** Beginner  
**Time:** 20 minutes  
**Prerequisites:** Lesson 0.2 (Environment Setup)  
**Learning Outcomes:**
- Understand pip and virtual environments
- Know why ShopBot doesn't use requirements.txt yet
- Install and manage dependencies

**Source Files:** `setup.py`, `CLAUDE.md` (Section 1)

---

## Context & Prerequisites

### Why This Matters

pip is Python's package manager. Virtual environments isolate dependencies per project. Understanding both prevents "it works on my machine" disasters.

### What You Should Know First

- Lesson 0.2: Environment setup

### Where This Fits in ShopBot

ShopBot uses pip for dependency installation. No requirements.txt yet (install individually or via `pip install -e .`).

---

## Key Concepts

### Concept 1: Virtual Environments Isolate Dependencies

Without venv: All projects share system Python packages (conflicts!)  
With venv: Each project has isolated packages (clean separation)

**Example:**
```bash
# Create virtual environment
python -m venv .venv

# Activate it
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows

# Now pip installs to .venv/lib/python3.12/site-packages
pip install bcrypt
```

**Why:** Project A needs bcrypt==3.4, Project B needs bcrypt==4.0. venv prevents conflicts.

---

### Concept 2: pip Installs Packages

`pip install <package>` downloads from PyPI (Python Package Index) and installs.

**ShopBot dependencies (from CLAUDE.md Section 1):**
```bash
pip install black flake8 mypy pytest pytest-cov bcrypt openai click pydantic
```

**Breakdown:**
- **black:** Code formatter (dev-time only)
- **flake8:** Linter (dev-time only)
- **mypy:** Type checker (dev-time only)
- **pytest, pytest-cov:** Testing (dev-time only)
- **bcrypt:** Password hashing (runtime)
- **openai:** LLM SDK (runtime)
- **click:** CLI framework (runtime)
- **pydantic:** Input validation (runtime)

---

### Concept 3: Development vs. Runtime Dependencies

**Runtime:** Code needs these to run (bcrypt, openai, click, pydantic)  
**Development:** Only needed for testing/formatting/linting (black, flake8, mypy, pytest)

**Best practice:** List separately in requirements-dev.txt or pyproject.toml.

---

## Code in Context

### No requirements.txt Yet

**Why?** ShopBot is educational. Small enough to install individually:

```bash
pip install -e .  # Install ShopBot + development dependencies
```

**When to add requirements.txt:**
- Production deployment (lock versions)
- Team collaboration (reproducible installs)
- ~10+ dependencies (easier to version-control)

---

## Hands-On: What To Do

### Exercise 1: Create and Activate venv

**Goal:** Set up isolated environment.

**Steps:**

1. **Create venv:**
   ```bash
   python -m venv .venv
   ```

2. **Activate:**
   ```bash
   source .venv/bin/activate  # macOS/Linux
   # or
   .venv\Scripts\activate     # Windows
   ```

3. **Verify:** Your terminal prompt should show `(.venv)` prefix

4. **Install ShopBot dependencies:**
   ```bash
   pip install bcrypt openai click pydantic
   ```

5. **Check installation:**
   ```bash
   pip list | grep bcrypt
   ```

**Check Your Understanding:**
- Why create venv instead of installing to system Python? (Hint: isolation, no conflicts)
- What does `pip install -e .` do? (Hint: installs current package in development mode)

---

### Exercise 2: List and Inspect Dependencies

**Goal:** Understand what's installed and why.

**Steps:**

1. **List all packages:**
   ```bash
   pip list
   ```

2. **Show package details:**
   ```bash
   pip show bcrypt
   ```

3. **Check which packages ShopBot needs:**
   ```bash
   python -c "import bcrypt; import openai; import click; import pydantic; print('All imports OK')"
   ```

**Check Your Understanding:**
- Which packages are runtime (needed for `python -m shopbot`)? (Hint: bcrypt, openai, click, pydantic)
- Which are development-only (needed for testing)? (Hint: pytest, black, flake8, mypy)

---

### Exercise 3: Compare Versions

**Goal:** Understand semantic versioning.

**Steps:**

1. **Check bcrypt version:**
   ```bash
   pip show bcrypt | grep Version
   ```

2. **View available versions:**
   ```bash
   pip index versions bcrypt  # Shows all versions on PyPI
   ```

3. **Upgrade to latest:**
   ```bash
   pip install --upgrade bcrypt
   ```

**Check Your Understanding:**
- Why lock versions in requirements.txt? (Hint: reproducibility, avoid breaking changes)
- When would you upgrade? (Hint: bug fixes, new features, security patches)

---

## Takeaways

**Remember:**
- Virtual environments isolate per-project (use `python -m venv .venv`)
- Activate before installing (`source .venv/bin/activate`)
- Runtime vs. development dependencies (separate in pyproject.toml)
- pip install from PyPI (PyPI.org); lock versions for production

**Avoid:**
- Installing to system Python (breaks other projects)
- Forgetting to activate venv (installs to wrong location)
- Mixing requirements.txt with pyproject.toml (pick one)

**Next:** [Lesson 2.3: Third-Party Libraries](lesson_2_3.md)

---

**Meta:** pip and venv are low-level infrastructure. Mastering them prevents hours of debugging environment issues.
