# Crash Course Module Specification (spec.md)

**Version:** 1.0  
**Status:** Active  
**Last Updated:** 2026-07-14  
**Purpose:** Define standards for creating compact, intensive module summaries from CompleteBook lessons

---

## Overview

Each Crash Course module condenses multiple CompleteBook lessons (2-8 lessons) into **ONE compact markdown file**. This specification ensures consistency, quality, and pedagogical effectiveness across all modules.

**Goal:** Create modules that are:
- ✅ Intensive (40-90 minutes of focused learning)
- ✅ Practical (heavy emphasis on "show don't tell")
- ✅ Grounded (all concepts traced to actual repository code)
- ✅ Actionable (every concept has hands-on exercise)
- ✅ Intermediate-appropriate (assumes 1+ years Python experience)

---

## Part 1: Mandatory 6-Section Template

Every Crash Course module MUST follow this structure:

### Section 1: Module Header
**Purpose:** Metadata and context setting (5 minutes reading)

```markdown
# Module X: [Module Title] ([Time Duration])

**Module:** X — [Full Module Name]  
**Duration:** X hours (X lessons combined)  
**Difficulty:** Intermediate  
**Prerequisites:** [List previous modules or concepts]  
**Learning Outcomes:**
- [Outcome 1: Can explain concept A]
- [Outcome 2: Can implement pattern B]
- [Outcome 3: Can trace flow C]

**Source Files:** `shopbot/file_1.py`, `shopbot/file_2.py` (with line numbers)

---
```

**Rules:**
- Keep header concise (5 lines max metadata)
- Learning outcomes are testable (can = can explain/implement/trace)
- Source files show EXACTLY which files contain core concepts
- Difficulty must be "Intermediate" (target audience)
- Duration should be: 30 min (small), 45 min, 60 min, 90 min, 120 min

**Example:**
```markdown
# Module 4: Database & Transactions (90 minutes)

**Module:** 4 — Database Layer  
**Duration:** 90 minutes (6 lessons compressed)  
**Difficulty:** Intermediate  
**Prerequisites:** Module 0 (Setup), Module 1 (Architecture)  
**Learning Outcomes:**
- Can explain SQLite schema design and constraints
- Can write parameterized queries and prevent SQL injection
- Can design and execute transactions with BEGIN IMMEDIATE
- Can handle database errors and rollback safely

**Source Files:** `shopbot/db.py` (lines 30-150), `shopbot/config.py`
```

---

### Section 2: Core Concepts (Main Content)
**Purpose:** Teach the essential ideas (60-70% of module time)

**Structure:**
```markdown
## Core Concepts

### Concept 1: [Concept Name] (Clear, specific)

**What it is:** 1-2 sentence definition  
**Why it matters:** 1-2 sentence rationale  

**Visual (if applicable):**
```diagram or ASCII art showing relationships```

**Code Example (from actual ShopBot):**
```python
# File: shopbot/db.py (lines X-Y)
# Description: What this code does and why
```

**Key Points:**
- Bullet 1: Specific, actionable takeaway
- Bullet 2: Common mistake or edge case
- Bullet 3: Connection to larger system

---

### Concept 2: [Second Core Concept]
(Repeat above structure)

---

### Concept 3: [Optional if module is large]
(Repeat above structure)
```

**Rules for Section 2:**

1. **Concepts, not lessons** - Combine 2-8 lessons into 3-5 core concepts
2. **Each concept ~200-400 words** - Not too short (no depth), not too long (loses focus)
3. **Hierarchy:** Concept → What → Why → Code → Key Points
4. **Code always grounded** - EVERY code example has file path and line numbers
5. **No pseudo-code** - Only real, working ShopBot code
6. **Tangibility** - Show the actual pattern used in production

**Concept Density Per Module:**
- Small (30-45 min): 2-3 concepts
- Medium (60 min): 3-4 concepts
- Large (90+ min): 4-5 concepts

---

### Section 3: Patterns in Context (How It's Used)
**Purpose:** Show how concepts work together in real system (15-20% of time)

**Structure:**
```markdown
## How It Works in ShopBot

### Pattern 1: [Pattern Name from Repository]

**Scenario:** [Real user flow or system scenario]

**Step-by-step:**
```
User types input
  ↓
[Layer calls next layer]
  ↓
[Code example showing pattern]
  ↓
Database transaction completes
```

**Real code walkthrough (20-30 lines max):**
```python
# From shopbot/file.py
# Annotated to show pattern in action
```

---

### Pattern 2: [Second Pattern]
(Repeat)
```

**Rules for Section 3:**

1. **Real workflows only** - Trace actual user interactions (order placement, login, etc.)
2. **3-5 step flows** - Clear, understandable progression
3. **Annotate code** - Add inline comments explaining pattern
4. **No abstraction** - Show EXACTLY how code flows, not theoretical

---

### Section 4: Common Mistakes & Pitfalls (Practical Wisdom)
**Purpose:** Prevent reader from making 80% of common errors (10-15% of time)

**Structure:**
```markdown
## Common Pitfalls to Avoid

### ✗ Mistake 1: [Common Error]

**What happens:** 
- When: Scenario where this occurs
- Result: What breaks or fails
- Why: Root cause of the issue

**The wrong way:**
```python
# WRONG - Shows the actual bad pattern
```

**The right way:**
```python
# RIGHT - Shows the fix
```

**Why it matters:** [Explain consequence and connection to larger system]

---

### ✗ Mistake 2: [Second Common Error]
(Repeat)
```

**Rules for Section 4:**

1. **Three mistakes minimum** - Less than this isn't enough coverage
2. **Real from codebase** - Based on actual bugs we've seen
3. **Mistake-fix pairs** - Always show ✗ WRONG and ✓ RIGHT side-by-side
4. **Why it matters** - Explain impact, not just "this is bad"

---

### Section 5: Hands-On Exercises
**Purpose:** Make learning stick through practice (20-25% of time)

**Structure:**
```markdown
## Hands-On Exercises

### Exercise 1: [Specific, Actionable Task]

**Goal:** [What you'll learn by doing this]

**Setup:**
```bash
# If needed: database setup, environment, etc.
```

**Task:**
1. [Step 1: Open file X]
2. [Step 2: Find pattern Y]
3. [Step 3: Trace through code]
4. [Step 4: Write your own version]
5. [Step 5: Test it]

**Expected output:**
```
Terminal output or success criteria
```

**Verify your understanding:**
- [ ] Can you explain what happens at each step?
- [ ] Can you modify the code to do X instead?
- [ ] Can you trace this pattern in another part of ShopBot?

---

### Exercise 2: [Second Exercise - More Complex]
(Repeat, can be harder)
```

**Rules for Section 5:**

1. **2-3 exercises per module** - Progression from simple to complex
2. **5-10 minute time commitment** - Not hours of work
3. **Real code** - Use actual ShopBot files, not toys
4. **Testable** - Can verify success (tests pass, output matches, etc.)
5. **Checkpoint questions** - Verify understanding, not just completion

---

### Section 6: Success Criteria & Takeaways
**Purpose:** Summarize, verify understanding, preview next module (5% of time)

**Structure:**
```markdown
## Success Criteria

After this module, you should be able to:

- [ ] Explain [Concept 1] and why it matters
- [ ] Trace [Concept 2] through ShopBot code
- [ ] Implement [Concept 3] in your own code
- [ ] Identify [Pitfall 1] in code review
- [ ] Solve [Exercise 1] without looking at solution

**If you can check all boxes → You've mastered this module.**

---

## Takeaways

**Remember these 3 things:**
1. **Key insight 1** → Where it appears in system
2. **Key insight 2** → Why it matters for next module
3. **Key insight 3** → Common mistake to avoid

**Next module builds on:** [How this connects forward]

⏱️ **Time: [X hours]**
```

**Rules for Section 6:**

1. **3-5 testable criteria** - Can be verified (not vague)
2. **3 top takeaways** - Memorizable core truths
3. **Forward connection** - How this enables next module
4. **Time reminder** - Consistency check for scheduling

---

## Part 2: Code Grounding Rules

Every code example MUST follow these rules:

### Rule 1: Always Include File Path and Line Numbers

❌ **WRONG:**
```python
def login_user(username, password):
    # code
```

✅ **RIGHT:**
```python
# File: shopbot/auth.py (lines 139-155)
def login_user(username: str, password: str) -> dict:
    """Authenticate user and create session token."""
    # code
```

### Rule 2: Real Code Only (No Pseudo-Code)

❌ **WRONG:**
```python
# Conceptual example (not real code)
def search(query):
    # find things
    # return results
```

✅ **RIGHT:**
```python
# From shopbot/services.py (lines 42-65)
def search_products(query: str, max_results: int = 10) -> dict:
    """Search products by name or description."""
    if not query or len(query) == 0:
        return {"success": False, "error": "query cannot be empty"}
    
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.execute(
            "SELECT id, name, price FROM products WHERE LOWER(name) LIKE LOWER(?) LIMIT ?",
            (f"%{query}%", max_results)
        )
        # ... actual implementation
```

### Rule 3: Snippet Context

Each code example should:
1. **Show actual line count** - 10-40 lines max (not 100+)
2. **Include comments** - Explain WHAT and WHY, not HOW
3. **Start with signature** - Function/class definition visible
4. **End cleanly** - Don't cut off mid-thought

### Rule 4: Syntax Highlighting

Use proper markdown code fences:

```markdown
# Python
\`\`\`python
# Python code here
\`\`\`

# SQL
\`\`\`sql
SELECT * FROM products;
\`\`\`

# Bash
\`\`\`bash
$ pytest tests/test_auth.py
\`\`\`

# JSON (for configs/schemas)
\`\`\`json
{"key": "value"}
\`\`\`
```

### Rule 5: Pattern Annotations

When showing a pattern, annotate the key parts:

```python
# File: shopbot/db.py (lines 100-120)

conn = sqlite3.connect(DB_PATH)
try:
    conn.execute("BEGIN IMMEDIATE")  # ← CRITICAL: Lock database
    
    # Business logic here
    cursor = conn.execute("SELECT ...")
    data = cursor.fetchone()
    
    # Modify
    conn.execute("UPDATE ...")
    
    conn.commit()  # ← All-or-nothing
except sqlite3.IntegrityError as e:
    conn.rollback()  # ← Undo on error
    return {"error": str(e)}
finally:
    conn.close()  # ← ALWAYS cleanup
```

---

## Part 3: Tone & Educational Style

### Target Audience: Intermediate Python Developer

**Assumed Knowledge:**
- 1+ years professional Python
- Familiar with functions, classes, dictionaries
- Basic SQL (SELECT, WHERE)
- Understands version control and testing basics

**NOT assumed:**
- Knowledge of ShopBot (first time learning)
- Advanced Python (metaclasses, async/await, etc.)
- System design or architecture concepts

### Tone Guidelines

#### ✅ DO:

1. **Be Direct** - "This is important because..." not "One might argue..."
2. **Use Active Voice** - "You validate input" not "Input should be validated"
3. **Name Real Mistakes** - "Developers often forget X" not "One might forget X"
4. **Show Trade-offs** - "SQLite is simple but slower than PostgreSQL for..."
5. **Use Analogies** - "BEGIN IMMEDIATE is like locking a door..." (relate to known concepts)

#### ❌ DON'T:

1. Over-explain basics - Don't explain what a dictionary is
2. Use jargon without definition - Define terms on first use
3. Be condescending - "As you probably know" is annoying
4. Tangents - Stay focused on the module goal
5. Hypotheticals - Use real ShopBot examples, not "imagine..."

### Example Tone Comparison

❌ **Wrong (too academic):**
> The phenomenon of concurrent access to shared resources necessitates the implementation of locking mechanisms to ensure atomicity of transactions and prevent race conditions.

✅ **Right (direct, intermediate):**
> When two users place orders at the same time, they might both read "stock=10" before either updates it. Result: both orders succeed, stock goes negative. `BEGIN IMMEDIATE` solves this by locking the database—only one order can execute at a time.

### Pedagogical Principles

1. **Show → Explain → Trace**
   - Show working code first
   - Explain what it does
   - Trace it through ShopBot

2. **Concrete → Abstract**
   - Start with real example from ShopBot
   - Extract the pattern
   - Generalize principle (if needed)

3. **Do → Reflect → Connect**
   - Exercise (hands-on)
   - Reflection (why did that work?)
   - Connection (where else do we see this?)

4. **Prevention > Cure**
   - Teach mistakes early (Section 4)
   - Show how to recognize them
   - Make them memorable

---

## Part 4: Syntax Highlighting & Code Hygiene

### Code Quality Standards

Every code example must meet:

1. **Black-formatted** - If showing real code from repo, it follows Black style
2. **No secrets** - Never show API keys, passwords, tokens
3. **Comments on why, not what** - Code is self-documenting, comments explain intent
4. **Line count: 10-40 max** - Long examples lose reader
5. **Meaningful variable names** - `user_id` not `uid`, `product_quantity` not `pq`

### Syntax Highlighting Best Practices

```markdown
# DO: Use language identifier for clarity
\`\`\`python
def login_user(username: str, password: str) -> dict:
    pass
\`\`\`

# DO: Use SQL for database queries
\`\`\`sql
SELECT id, name FROM products WHERE price < ?;
\`\`\`

# DO: Use bash for terminal commands
\`\`\`bash
$ pytest tests/test_auth.py -v
$ python -c "import shopbot; print('OK')"
\`\`\`

# DO NOT: Mix languages in one block
\`\`\`python
# DON'T: Don't include shell prompt inside code
$ python shopbot/main.py
\`\`\`

# DO NOT: Use generic "text" for code
\`\`\`text
# Bad - no syntax highlighting
def func(): pass
\`\`\`
```

### Comments in Code Examples

```python
# DO: Explain the "why"
conn.execute("BEGIN IMMEDIATE")  # Lock database to prevent race condition
result = fetch_user(user_id)
if not result:  # User not found
    return error

# DO NOT: Explain the "what" (code already shows this)
user_id = 1  # Set user_id to 1
users = fetch_all_users()  # Fetch all users

# DO NOT: Over-comment
# Increment i
i = i + 1
```

---

## Part 5: Conversion Rules (CompleteBook → Crash Course)

When converting CompleteBook lessons to Crash Course module:

### Step 1: Read All Lessons in Module (30 min)
- Read every lesson in the module (e.g., lessons 4.1-4.8)
- Identify core concepts that appear across lessons
- Note real code examples and their locations
- Track prerequisites and learning outcomes

### Step 2: Distill to Core Concepts (30 min)
- Extract 3-5 central ideas (not every detail)
- Group related lessons together
- Identify which concepts are essential vs. optional
- Plan how to show each concept with code from ShopBot

### Step 3: Design Hands-On Exercises (30 min)
- Think of 2-3 exercises that practice core concepts
- Make sure exercises use real ShopBot code, not toys
- Ensure exercises are solvable in <10 minutes each
- Plan verification (how to check if exercise works)

### Step 4: Write Sections in Order (120-180 min)
1. **Header** - Metadata (5 min)
2. **Core Concepts** - 3-5 core concepts with code (60-90 min)
3. **Patterns** - 2-3 real workflows (30 min)
4. **Pitfalls** - 3 common mistakes (30 min)
5. **Exercises** - 2-3 hands-on tasks (30 min)
6. **Success** - Criteria + takeaways (10 min)

### Step 5: Review & Refine (60 min)
- Check: Is every code example from real ShopBot?
- Check: Are all 6 sections present?
- Check: Can an intermediate dev follow this?
- Check: Does it fit the time budget (45-90 min)?
- Check: Are mistakes from this module specifically called out?

### Step 6: Peer Review (Before Publishing)
- Does a colleague who's new to ShopBot understand it?
- Are the exercises solvable?
- Is the tone appropriate (not condescending)?
- Are code examples up-to-date with repo?

---

## Part 6: Quality Checklist

Before submitting any module, verify:

### Content
- [ ] All 6 sections present and complete
- [ ] 3-5 core concepts clearly identified
- [ ] 2-3 real workflows shown (not hypothetical)
- [ ] 3+ common mistakes called out
- [ ] 2-3 hands-on exercises (solvable in <10 min each)
- [ ] Success criteria are testable (uses ✓ checkboxes)

### Code
- [ ] EVERY code example has file path + line numbers
- [ ] No pseudo-code (only real ShopBot code)
- [ ] Code is formatted consistently (Black style)
- [ ] No secrets (keys, passwords, tokens)
- [ ] Comments explain "why", not "what"
- [ ] Code snippets are 10-40 lines max
- [ ] Proper markdown syntax highlighting (language identifier)

### Tone
- [ ] Direct language ("X happens because...") not academic
- [ ] Active voice ("You validate input") not passive
- [ ] Real examples from ShopBot, not hypotheticals
- [ ] No condescension ("As you know", "Obviously")
- [ ] Trade-offs explained where relevant
- [ ] Mistakes are named and memorable

### Structure
- [ ] Title includes duration (X hours)
- [ ] Header has learning outcomes
- [ ] Concepts flow logically (basic → advanced)
- [ ] Patterns show real workflows from ShopBot
- [ ] Pitfalls are specific (not generic "be careful")
- [ ] Exercises build on concepts from module
- [ ] Takeaways connect to next module

### Completeness
- [ ] Module fits target time budget (45-90 min)
- [ ] Can be completed in one focused session
- [ ] Prerequisite modules make sense
- [ ] No references to modules not yet completed
- [ ] Self-contained (doesn't assume knowledge outside prerequisites)

---

## Part 7: Module-Specific Guidance

### Small Module (30-45 minutes)
- 2-3 core concepts max
- 1-2 patterns shown
- 2 exercises
- Must be densely useful (every minute counts)
- Examples: Module 0, 13, 15

### Medium Module (60 minutes)
- 3-4 core concepts
- 2-3 patterns shown
- 2-3 exercises
- Typical crash course module
- Examples: Module 2, 3, 5

### Large Module (90+ minutes)
- 4-5 core concepts (complex topics)
- 3 patterns shown
- 3 exercises (building complexity)
- Most hands-on content
- Examples: Module 4, 7-8, 16

---

## Part 8: Example Module (Reference)

See `Beginner_Path/module_4_database.md` or `Intermediate_Path/module_17_performance_optimization.md` for full examples following this spec.

---

## Summary: The Perfect Crash Course Module

✅ **Is:**
- Dense (every word counts)
- Practical (lots of code from ShopBot)
- Actionable (reader can immediately apply)
- Intermediate-targeted (assumes 1+ years Python)
- Grounded (everything tied to real code)
- Well-structured (6-section template)
- Mistake-focused (calls out pitfalls early)
- Exercise-rich (hands-on practice)

❌ **Is NOT:**
- Theory-heavy (minimize background)
- Academic (conversational, direct)
- Hypothetical (all real examples)
- Generic (ShopBot-specific)
- Condescending (trusts reader's intelligence)
- Wall-of-text (visual, scannable)
- Unsupported claims (every claim traced to code)
- Time-vague (specific duration, time budget per section)

---

**This spec is the north star. When in doubt, refer back here.**

Good luck creating amazing crash course modules! 🚀
