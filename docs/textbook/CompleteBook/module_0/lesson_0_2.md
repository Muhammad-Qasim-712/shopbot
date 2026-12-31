# Lesson 0.2: Environment Setup

**Module:** 0 — Foundations & Prerequisites  
**Difficulty:** Beginner  
**Time:** 20 minutes  
**Prerequisites:** Lesson 0.1 (Project Overview)  
**Learning Outcomes:**
- Create a Python virtual environment
- Install ShopBot and its dependencies
- Configure the OpenRouter API key
- Verify installation works

**Source Files:** `pyproject.toml`, `README.md`, `.gitignore`

---

## Context & Prerequisites

### Why This Matters

A proper development environment ensures consistency, prevents dependency conflicts, and makes it easy to switch between projects. These setup steps are non-negotiable for professional development.

### What You Should Know First

- Command line basics (cd, ls, export, python)
- Python 3.12 installed on your system
- Git installed (to clone the repo)
- A text editor or IDE

### Where This Fits in ShopBot

Before writing any code or reading technical lessons, you need a working environment. This lesson gets you there.

---

## Key Concepts

### Concept 1: Virtual Environments Isolate Dependencies

Python projects often have different dependency versions. Without isolation, installing `library-v1.0` for Project A breaks Project B which needs `library-v2.0`.

Virtual environments solve this: each project has its own `site-packages/` directory, isolated from the system Python and other projects.

**In ShopBot:**
```bash
python -m venv .venv  # Create isolated environment
source .venv/bin/activate  # Activate it (Linux/Mac)
# Now pip install writes to .venv/lib/python3.12/site-packages/
```

**Why it matters:** You can safely experiment without breaking your system Python.

---

### Concept 2: pyproject.toml Declares Dependencies

Instead of a sprawling `requirements.txt`, modern Python projects use `pyproject.toml` to declare what the package needs.

**In ShopBot:**
```toml
[project]
name = "shopbot"
dependencies = [
    "openai>=1.0",
    "bcrypt>=4.0",
    "click>=8.0",
    "pydantic>=2.0",
    "fastapi>=0.100",
    "uvicorn>=0.23",
]
```

**Why it matters:** `pip install -e .` installs ShopBot + all dependencies automatically. No manual `pip install openai bcrypt...`.

---

### Concept 3: Environment Variables Hold Secrets

API keys, database URLs, and other secrets must *never* be committed to git. Instead, they're read from environment variables at runtime.

**In ShopBot:**
```bash
export OPENROUTER_API_KEY=sk-or-v1-...
python -m shopbot chat  # Reads the environment variable
```

The code never contains the key:
```python
OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]  # Reads from env
```

**Why it matters:** Secrets stay secure; the repository stays clean.

---

## Code in Context

### pyproject.toml: Dependency Declaration

**File:** `pyproject.toml` (lines 1–40)

```toml
[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "shopbot"
version = "0.1.0"
description = "AI shopping assistant"
requires-python = ">=3.12"

dependencies = [
    "openai>=1.0",
    "bcrypt>=4.0",
    "click>=8.0",
    "pydantic>=2.0",
    "fastapi>=0.100",
    "uvicorn>=0.23",
]

[project.optional-dependencies]
dev = [
    "black>=23.0",
    "flake8>=6.0",
    "mypy>=1.0",
    "pytest>=7.0",
    "pytest-cov>=4.0",
]

[tool.black]
line-length = 88

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
```

**Explanation:**
- **Lines 6–9:** Core metadata (name, version, Python version requirement)
- **Lines 11–17:** Runtime dependencies (what users need)
- **Lines 19–25:** Dev dependencies (what developers need for testing/formatting)
- **Lines 27–28:** Black formatter config (88-character line length)

---

### config.py: Reading Environment Variables

**File:** `shopbot/config.py` (lines 40–44)

```python
OPENROUTER_API_KEY: str = _get_required(
    "OPENROUTER_API_KEY",
    "Set it via 'export OPENROUTER_API_KEY=sk-or-v1-...'",
)
```

**Explanation:**
- **Line 41:** `_get_required()` reads an environment variable
- **Line 42–43:** If missing, shows a helpful error message
- **Never committed:** The actual key is not in the file; it's in your shell environment

---

## Hands-On: What To Do

### Exercise 1: Set Up Your Development Environment

**Goal:** Get ShopBot running locally with all dependencies installed.

**Steps:**

1. **Clone the repository:**
   ```bash
   git clone https://github.com/anthropics/shopbot.git
   cd shopbot
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv .venv
   ```

3. **Activate the environment:**
   - **Linux/Mac:**
     ```bash
     source .venv/bin/activate
     ```
   - **Windows:**
     ```bash
     .venv\Scripts\activate
     ```

4. **Verify activation** (your prompt should show `(.venv)`):
   ```bash
   which python  # Linux/Mac: should show .venv/bin/python
   python --version  # Should be 3.12+
   ```

5. **Install ShopBot with all dependencies:**
   ```bash
   pip install -e .
   ```

6. **Install dev tools** (for testing, formatting, type-checking):
   ```bash
   pip install -e ".[dev]"
   ```

7. **Verify installation:**
   ```bash
   python -c "import shopbot; print('✓ ShopBot installed')"
   python -c "import openai; print('✓ OpenAI SDK installed')"
   python -c "import click; print('✓ Click installed')"
   ```

**Check Your Understanding:**
- What directory does `.venv` create? (Hint: ls .venv/)
- Why does `.venv/bin/activate` exist on Linux/Mac but `.venv\Scripts\activate` on Windows? (Hint: different path conventions)
- What does `pip install -e .` do differently than `pip install .`? (Hint: "e" is for "editable")

---

### Exercise 2: Configure the OpenRouter API Key

**Goal:** Set up authentication so you can call the LLM API.

**Steps:**

1. **Get an OpenRouter API key:**
   - Go to https://openrouter.ai/
   - Sign up or log in
   - Go to Keys / API Keys
   - Copy your API key (starts with `sk-or-v1-`)

2. **Set the environment variable** (Linux/Mac):
   ```bash
   export OPENROUTER_API_KEY=sk-or-v1-your-actual-key-here
   ```

   **Or (Windows PowerShell):**
   ```powershell
   $env:OPENROUTER_API_KEY="sk-or-v1-your-actual-key-here"
   ```

3. **Verify it's set:**
   ```bash
   echo $OPENROUTER_API_KEY  # Should print your key (Linux/Mac)
   echo $env:OPENROUTER_API_KEY  # Should print your key (Windows)
   ```

4. **Test the connection:**
   ```bash
   python -c "from shopbot.config import OPENROUTER_API_KEY; print('✓ API key configured')"
   ```

**Check Your Understanding:**
- What happens if you don't set `OPENROUTER_API_KEY` and try to run ShopBot? (Hint: look at `config.py` line 41)
- Why is the key not in `config.py` itself? (Hint: security, git history)
- Will `export OPENROUTER_API_KEY=...` persist after you close the terminal? (Hint: no, which is why developers often use `.env` files)

---

### Exercise 3: Explore pyproject.toml

**Goal:** Understand how ShopBot declares its dependencies.

**Steps:**

1. **Open pyproject.toml** in your editor

2. **Find the dependencies section** (around line 11)

3. **Count how many runtime dependencies** there are (should be ~6)

4. **Find the dev dependencies** (around line 19)

5. **Check the Black configuration** (should say line-length = 88)

6. **Verify:** Run black on the codebase:
   ```bash
   black --check shopbot/  # Should pass (no violations)
   ```

**Check Your Understanding:**
- Why is `pytest` in dev dependencies but `openai` in runtime dependencies?
- What would happen if you ran `pip install shopbot` (without `-e .`)? (Hint: it would install the package from PyPI, not your local files)
- Where does setuptools know to look for Python files? (Hint: standard is `src/` or root directory with `shopbot/`)

---

## Takeaways

**Remember:**
- Virtual environments isolate dependencies (use `.venv/`)
- `pip install -e .` installs the project in editable mode (changes take effect immediately)
- API keys come from environment variables, never from code
- `pyproject.toml` declares all dependencies in one place

**Avoid:**
- Installing packages to system Python (always use venv)
- Committing `.venv/` to git (it's in `.gitignore`)
- Hardcoding API keys or passwords in the code
- Forgetting to activate the virtual environment

**Next:** Read [Lesson 0.3: Project Directory Structure](lesson_0_3.md) to understand how ShopBot's files are organized.

---

**Meta:** Your environment is now ready. You can run ShopBot, modify code, and see changes immediately.
