# Lesson 12.1: Test Coverage & Strategies

**Module:** 12 — Testing Strategies  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 9.4 (Interface Testing), Lesson 6.5 (Error Handling in Services)  
**Learning Outcomes:**
- Understand test coverage metrics and targets
- Know different testing strategies (unit, integration, E2E)
- Recognize ShopBot's testing approach

**Source Files:** `tests/`, `CLAUDE.md` (Section 4)

---

## Context & Prerequisites

### Why This Matters

Testing is an investment in confidence. Good test coverage catches regressions, prevents bugs, and enables safe refactoring. Understanding coverage metrics and strategies helps you test smart, not just more.

### What You Should Know First

- Lesson 9.4: Interface testing
- Lesson 6.5: Error handling in services

### Where This Fits in ShopBot

ShopBot targets 80% coverage minimum, 100% for critical paths. Understanding why shapes testing decisions.

---

## Key Concepts

### Concept 1: Coverage Targets

**File:** `CLAUDE.md` (Section 4 — Testing Mandates)

```python
# Coverage target: ≥80% overall
# Coverage requirement: 100% on critical paths

# Critical paths (must be 100%):
#  - Auth flow (register, login, session validation)
#  - Stock check + order (prevent oversell race conditions)
#  - Error handling (service errors return dicts, don't crash)

# Nice-to-have (≥80%, not critical):
#  - CLI formatting (tested, but less critical)
#  - Web API responses (tested, but less critical)
#  - Edge cases (covered, but not every permutation)
```

**Why these targets?**
- 80% overall: Catches most bugs, practical to achieve
- 100% critical: Prevents catastrophic failures
- Not 100% overall: Diminishing returns (last 10% takes 50% effort)

---

### Concept 2: Testing Pyramid

**Layers (bottom to top, wide to narrow):**

```
        ▲
       ╱ ╲        E2E Tests (10%)
      ╱───╲       User interactions, full system
     ╱─────╲
    ╱       ╲     Integration Tests (30%)
   ╱─────────╲    Multiple components, real DB
  ╱───────────╲
 ╱─────────────╲  Unit Tests (60%)
╱───────────────╲ Single function, mocked deps
───────────────────
```

**ShopBot's breakdown:**
- **60% Unit:** Test auth.py, orders.py, etc. with mocked DB
- **30% Integration:** Test service + real in-memory DB
- **10% E2E:** Test CLI/API + real agent loop (expensive)

---

### Concept 3: Coverage Metrics

**Lines covered:**
```python
# 80 / 100 lines tested → 80% coverage
# Run: pytest --cov=src/ --cov-report=term-missing
```

**Branch coverage (more strict):**
```python
def place_order(qty):
    if qty < 0:          # ← Branch 1: qty < 0
        return error
    if stock < qty:      # ← Branch 2: stock < qty
        return error
    return success       # ← Success case
```

**Lines 1-3 might be tested, but not all branches.**  
→ Use `--cov-branch` for stricter measurement.

---

### Concept 4: Testing Pyramid vs. Reality

**Ideal pyramid (fast tests):**
- 60% unit (fast, run in ms)
- 30% integration (medium, run in seconds)
- 10% E2E (slow, run in minutes)

**Common mistake (inverted pyramid):**
- 10% unit
- 30% integration
- 60% E2E
→ Tests run for hours, developers stop running them.

**ShopBot's approach (ideal pyramid):**
- Unit tests run in <1 second
- Integration tests run in <10 seconds
- E2E tests run in <30 seconds (if at all)
→ Developers run tests every change.

---

## Hands-On: What To Do

### Exercise 1: Run ShopBot Test Coverage

**Goal:** See current coverage.

**Steps:**

```bash
# Run with coverage report
pytest --cov=shopbot --cov-report=term-missing tests/

# Output shows:
# Name              Stmts   Miss  Cover   Missing
# shopbot/auth.py      95      5    95%    45-47
# shopbot/db.py       120     15    87%    63-70, 92
# shopbot/orders.py    60      2    96%    45
# ...
# TOTAL               500     30    94%
```

**Interpret:**
- 94% overall coverage (exceeds 80% target)
- auth.py: 95% (5 lines uncovered, lines 45-47)
- db.py: 87% (missing error handling)
- orders.py: 96% (nearly perfect)

**Check Your Understanding:**
- Is 94% good? (Hint: yes, exceeds 80% target)
- What's missing? (Hint: error paths, edge cases)

---

### Exercise 2: Identify Untested Paths

**Goal:** Recognize what's not covered.

**Scenario:** Lines 45-47 uncovered in auth.py

```python
def register_user(username, password):
    if len(username) < 3:
        return error  # Line 45 (might be untested)
    if len(password) < 8:
        return error  # Line 46 (might be untested)
    # ... rest ...  # Line 47
```

**To test it:**
```python
def test_register_user_short_username():
    result = register_user("ab", "ValidPass123!")  # Hit line 45
    assert result["success"] is False

def test_register_user_short_password():
    result = register_user("alice", "short")  # Hit line 46
    assert result["success"] is False
```

**Check Your Understanding:**
- Why test both branches? (Hint: each returns different error)
- Does 100% coverage = bug-free? (Hint: no, only means code executed)

---

### Exercise 3: Plan Test Coverage for Feature

**Goal:** Use pyramid thinking.

**Feature: Product ratings**

**Unit tests (60%):**
- `test_submit_rating_valid()` — Happy path
- `test_submit_rating_invalid_rating()` — Out of range
- `test_submit_rating_product_not_found()` — Nonexistent product
- `test_submit_rating_already_rated()` — Duplicate rating

**Integration tests (30%):**
- `test_submit_rating_updates_average()` — Rating affects product average
- `test_concurrent_ratings_consistent()` — Multiple users rating same product
- `test_delete_rating_updates_average()` — Deleting rating recalculates

**E2E tests (10%):**
- `test_rating_flow_via_api()` — Full request → response

**Coverage target:** 95% + (100% on critical paths like update_average)

---

## Takeaways

**Remember:**
- 80% coverage target: Catches most bugs, practical
- 100% on critical paths: Prevents catastrophic failures
- Testing pyramid: 60% unit, 30% integration, 10% E2E
- Fast tests: Developers run them every change
- Coverage is necessary, not sufficient (code executed ≠ correct)

**Avoid:**
- Only E2E tests (slow, fragile, expensive)
- Ignoring edge cases (that's where bugs hide)
- Assuming 100% coverage = bug-free
- Untested error paths (errors are bugs too)

**Next:** [Lesson 12.2: Unit Testing Patterns](lesson_12_2.md)

---

**Meta:** Good test coverage is insurance. You pay a little upfront to avoid catastrophic losses later.
