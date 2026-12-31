# Lesson 0.5: Development Tools Overview

**Module:** 0 — Foundations & Prerequisites  
**Difficulty:** Beginner  
**Time:** 15 minutes  
**Prerequisites:** Lesson 0.2 (Environment Setup)  
**Learning Outcomes:**
- Understand Black, Flake8, Mypy, Pytest
- Know when to run each tool
- Fix common violations

**Source Files:** `pyproject.toml`

---

## Context & Prerequisites

### Why This Matters

Professional Python projects use automated tools to catch bugs and enforce style *before* code review. These tools are non-negotiable in real work.

### What You Should Know First

- Virtual environment set up (Lesson 0.2)
- Basic Python syntax and types

### Where This Fits in ShopBot

Before submitting any code to lessons, you'll use these tools to verify correctness.

---

## Key Concepts

### Concept 1: Black Formats Code Automatically

Black ensures consistency: 88-character lines, double quotes, specific spacing. No debates about style—Black decides.

**In ShopBot:**
```bash
black shopbot/ tests/  # Reformats all code
```

**Why it matters:** Team doesn't waste time on style reviews. Code looks uniform.

---

### Concept 2: Flake8 Lints for PEP 8 Violations

Flake8 catches:
- Unused imports: `import os` but never use it
- Undefined names: typos in variable names
- Line too long: > 88 characters
- Unused variables: `x = 5` but never use x

**In ShopBot:**
```bash
flake8 shopbot/ tests/  # Lists all violations
```

**Why it matters:** Catches obvious mistakes automatically.

---

### Concept 3: Mypy Type-Checks at Static Time

Mypy reads type hints and catches errors *before* running code:

```python
def add(a: int, b: int) -> int:
    return a + b

result: int = add("5", 10)  # Mypy error: str is not int
```

**In ShopBot:**
```bash
mypy shopbot/  # Checks types without running code
```

**Why it matters:** Finds type bugs before users do.

---

### Concept 4: Pytest Runs Automated Tests

Tests execute code paths and verify behavior. Running tests catches regressions.

**In ShopBot:**
```bash
pytest tests/  # Runs all tests
pytest tests/test_auth.py -v  # Verbose output for one file
pytest --cov=shopbot/ --cov-report=term-missing  # Coverage report
```

**Why it matters:** Regression detection; confidence in changes.

---

## Code in Context

### pyproject.toml Tool Configuration

**File:** `pyproject.toml` (lines 27–40)

```toml
[tool.black]
line-length = 88

[tool.mypy]
python_version = "3.12"
strict = true

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
addopts = "--strict-markers"
```

**Explanation:**
- **Black:** 88-character lines (ShopBot standard)
- **Mypy:** Strict mode (no `Any` by default)
- **Pytest:** Look for tests in `tests/`, files named `test_*.py`

---

## Hands-On: What To Do

### Exercise 1: Run Black

**Goal:** Auto-format code.

**Steps:**

1. **Check what Black would change (dry run):**
   ```bash
   black --check shopbot/
   ```
   If nothing printed: code is already formatted.

2. **Apply Black formatting:**
   ```bash
   black shopbot/ tests/
   ```

3. **Verify:**
   ```bash
   git diff  # Shows any changes Black made
   ```

**Check Your Understanding:**
- Why does Black care about line length? (Hint: readability, fits on most screens)
- What's the difference between `black --check` and `black`? (Hint: check is dry-run, black actually modifies)

---

### Exercise 2: Run Flake8

**Goal:** Lint for PEP 8 violations.

**Steps:**

1. **Run flake8:**
   ```bash
   flake8 shopbot/ tests/
   ```

2. **If violations appear:**
   ```bash
   flake8 shopbot/ --show-source  # Shows the problematic lines
   ```

3. **Fix common violations:**
   - **Unused import:** Remove the `import` line
   - **Line too long:** Break it across multiple lines
   - **Undefined name:** Fix the typo

**Check Your Understanding:**
- Why does Flake8 complain about unused imports? (Hint: they clutter the code, might be leftover from refactoring)
- Can you ignore a Flake8 violation? (Hint: yes, with `# noqa` comment, but sparingly)

---

### Exercise 3: Run Mypy Type Checker

**Goal:** Catch type errors statically.

**Steps:**

1. **Run mypy:**
   ```bash
   mypy shopbot/
   ```

2. **If errors appear:**
   ```bash
   mypy shopbot/ --show-error-codes  # Shows error type
   ```

3. **Understanding common errors:**
   - **Incompatible types:** Variable declared as int, assigned str
   - **Missing return type:** Function has return statement but no `-> Type` hint
   - **Argument type mismatch:** Function expects str, you pass int

**Check Your Understanding:**
- Why does ShopBot use `strict = true` in Mypy config? (Hint: catches more errors, no lazy `Any`)
- Can you pass `None` to a function expecting `str`? (Hint: no, unless declared `Optional[str]`)

---

### Exercise 4: Run Pytest

**Goal:** Execute automated tests.

**Steps:**

1. **Run all tests:**
   ```bash
   pytest tests/
   ```
   Output: Should show passed/failed counts.

2. **Run one test file:**
   ```bash
   pytest tests/test_auth.py -v
   ```
   Verbose output shows each test.

3. **Run with coverage:**
   ```bash
   pytest --cov=shopbot/ --cov-report=term-missing tests/
   ```
   Shows which lines are untested.

4. **Run one specific test:**
   ```bash
   pytest tests/test_auth.py::test_register_user_success -v
   ```

**Check Your Understanding:**
- What does a passing test look like in output? (Hint: green dot or "PASSED")
- What does coverage % mean? (Hint: percentage of lines executed by tests)
- Why aim for 80% coverage, not 100%? (Hint: diminishing returns; some paths are hard to test)

---

## Takeaways

**Remember:**
- `black` auto-formats (no style debates)
- `flake8` lints for common mistakes
- `mypy` catches type errors statically
- `pytest` runs automated tests and measures coverage

**Avoid:**
- Manually formatting code (Black does it)
- Committing code that flake8/mypy reject
- Skipping tests (they catch regressions)
- Aiming for 100% coverage (80% is target)

**Next:** Read [Lesson 0.6: Reading the Codebase](lesson_0_6.md) to understand how to navigate code.

---

**Meta:** These tools are your safety net. Run them before asking for review.
