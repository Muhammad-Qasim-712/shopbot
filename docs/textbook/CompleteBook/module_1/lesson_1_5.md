# Lesson 1.5: Design Decision Rationale

**Module:** 1 — Architecture & Mental Models  
**Difficulty:** Advanced  
**Time:** 20 minutes  
**Prerequisites:** Lesson 1.1-1.4  
**Learning Outcomes:**
- Understand why ShopBot chose 5-layer architecture over alternatives
- Evaluate trade-offs between architecture styles
- Make similar decisions in your own projects

**Source Files:** `CLAUDE.md` (Section 3.1-3.6)

---

## Context & Prerequisites

### Why This Matters

Architecture isn't accident. Every choice has trade-offs. Understanding *why* ShopBot chose 5-layer architecture helps you recognize when to adopt it (or choose something different).

### What You Should Know First

- Lesson 1.1-1.4: Architecture, rules, separation, data flow

### Where This Fits in ShopBot

This is a capstone: understanding the rationale behind core design.

---

## Key Concepts

### Concept 1: Why Not Monolithic (Everything in One File)?

**Trade-off:** Simplicity vs. Maintainability

**Monolithic approach:**
```python
# Everything in main.py
def register_user(username, password):
    # Validation
    # Hash password
    # Insert into DB
    # Print output
    # Log to API
```

**Problem:** As features grow, one file becomes 10,000 lines. Changes to password validation require editing the same file as CLI display code.

**ShopBot chose:** Layered architecture because feature growth is inevitable, and separated concerns prevent cascading changes.

---

### Concept 2: Why Not MVC (Model-View-Controller)?

**Trade-off:** Web-centric design vs. CLI needs

**MVC architecture:**
- Model: Database
- View: HTML templates (assumes web output)
- Controller: HTTP handler

**Problem:** ShopBot has CLI (not web). MVC assumes rendering for display. An LLM agentic loop doesn't fit MVC's assumptions.

**ShopBot chose:** Generic layering (IO → Controller → Service → Data) because it works for CLI, Web, and batch jobs equally well.

---

### Concept 3: Why SQLite (Not PostgreSQL)?

**Trade-off:** Simplicity vs. Scale

**PostgreSQL:**
- Multi-process safe by design
- Full ACID + constraints at DB level
- Better for 1M+ rows

**SQLite:**
- Single-file, no server setup
- Lightweight for learning
- Concurrency limited to one writer

**ShopBot chose:** SQLite because this is an *educational* project. Setup friction discourages learners. SQLite is good enough for 10K rows and teaches real SQL patterns (transactions, constraints, indexes).

---

### Concept 4: Why OpenRouter (Not Direct OpenAI)?

**Trade-off:** Flexibility vs. API stability

**Direct OpenAI:**
- Official SDK, no middleman
- Consistent pricing
- One model provider

**OpenRouter:**
- Drop-in OpenAI SDK replacement (easier to learn)
- Supports 100+ models (compare costs)
- Free tier for education

**ShopBot chose:** OpenRouter because learners can experiment with models without paying. The `openai` SDK compatibility means no code change if you switch providers later.

---

### Concept 5: Why bcrypt (Not Plaintext / MD5 / Scrypt)?

**Trade-off:** Simplicity vs. Security

**Plaintext:** Disastrous if DB leaked  
**MD5:** Fast to crack (GPU attacks)  
**bcrypt:** Slow to compute, resistant to GPU attacks  
**scrypt/argon2:** Even better, but bcrypt is standard & easier to teach

**ShopBot chose:** bcrypt with `BCRYPT_COST=12` (standard for new systems) because it's well-understood, resistant to known attacks, and doesn't require a dependency upgrade every 2 years.

---

### Concept 6: Why Pydantic (Not JSON.loads)?

**Trade-off:** Safety vs. Simplicity

**JSON.loads:**
```python
data = json.loads(user_input)  # Assumes well-formed JSON
# data["product_id"] could be str, None, negative, etc.
```

**Pydantic:**
```python
data = OrderInput(product_id=int, quantity=int > 0)  # Validates & fails fast
```

**ShopBot chose:** Pydantic at the LLM boundary because LLM output is unreliable. Fail fast with clear error messages instead of silent type errors downstream.

---

## Code in Context

**File:** `CLAUDE.md` (Section 3.5 — Configuration)

```python
# config.py
OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]
OPENAI_BASE_URL = "https://openrouter.ai/api/v1"
DB_PATH = Path.home() / ".shopbot" / "shopbot.db"
LLM_MODEL = "openai/gpt-4o"  # Easy to switch to gpt-4o-mini or llama-3
BCRYPT_COST = 12              # Industry standard
```

**Explanation:**
- **Line 1:** OpenRouter API key (no hardcoding)
- **Line 2:** OpenRouter endpoint (drop-in OpenAI replacement)
- **Line 3:** SQLite path (single file, home directory)
- **Line 4:** Model string (easy to swap providers)
- **Line 5:** bcrypt cost (high enough to resist attacks, low enough to not timeout)

---

## Hands-On: What To Do

### Exercise 1: Debate Architecture Choices

**Scenario:** You're building a new shopping bot and must choose between:

**Option A:** Monolithic (single file)  
**Option B:** Layered (5 layers)  
**Option C:** Microservices (separate services)

**For each, evaluate:**
- Initial setup time
- Time to add a new feature (e.g., "product reviews")
- Time to test a single function
- Time to change password validation
- Difficulty onboarding new developers

**What ShopBot chose:** Option B (layered)

**Why?** Faster than monolithic to change; simpler than microservices to learn; enough structure to prevent chaos.

---

### Exercise 2: Database Trade-off Analysis

**Scenario:** You're choosing between SQLite, PostgreSQL, MongoDB.

**Criteria:**
- Single-file setup? (SQLite ✓)
- Multi-process concurrency? (PostgreSQL ✓)
- Flexible schema? (MongoDB ✓)
- ACID guarantees? (SQLite, PostgreSQL ✓)
- Learning curve? (SQLite < PostgreSQL < MongoDB)

**What ShopBot chose:** SQLite

**Why?** Educational context. Users need to focus on patterns, not DB setup. SQLite teaches real SQL without infrastructure overhead.

---

### Exercise 3: Authentication Decision

**Scenario:** You're choosing password hashing:

**Criteria:**
- Fast to compute? (plaintext ✓, but insecure)
- Resistant to GPU attacks? (bcrypt ✓, scrypt ✓)
- Standard industry practice? (bcrypt ✓)
- Library support? (bcrypt ✓)

**What ShopBot chose:** bcrypt with cost=12

**Why?** Industry standard, well-understood, sufficient for educational context. Overkill to use argon2 for a learning project.

---

## Takeaways

**Remember:**
- Architecture is a series of trade-offs, not an objective truth
- Choose the simplest option that solves your *current* problem
- Layered architecture scales to feature growth without cascading changes
- SQLite is perfect for learning; graduate to PostgreSQL when you hit concurrency limits
- Invest in security at boundaries (bcrypt for passwords, Pydantic for LLM input)

**Avoid:**
- Over-engineering for hypothetical problems (microservices for a toy project)
- Underestimating educational value of simplicity (SQLite isn't a limitation, it's a feature)
- Treating trade-offs as final decisions (easy to swap OpenRouter ↔ OpenAI; bcrypt ↔ argon2)

**Next:** Proceed to Module 2 (Technology Stack) or explore Modules 3-14 based on your interests. See [LESSON_INDEX.md](../LESSON_INDEX.md) for all available lessons.

---

**Meta:** The best architecture is the one that gets out of your way. ShopBot's 5-layer design is purposefully boring—it lets you focus on ShopBot logic, not boilerplate.

---

## Module 1 Complete ✅

You now understand:
- ✓ Layered architecture (5 layers)
- ✓ Absolute layering rules (5 rules)
- ✓ Separation of concerns (testability, reusability, maintainability)
- ✓ Data flow through layers (end-to-end)
- ✓ Design rationale (why these choices)

**Ready for:** Module 2 (Technology Stack), Module 4 (Database Layer), or Module 5 (Authentication)
