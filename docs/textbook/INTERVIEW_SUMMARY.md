# Technical Editor Interview: Decision Summary

**Date:** 2026-07-13  
**Purpose:** Document editorial decisions made on behalf of the user to solidify lesson writing requirements.  
**Authority:** Decisions made based on best practices, intermediate developer audience, and ShopBot's layered architecture.

---

## OVERVIEW

The spec had 13 ambiguous questions spanning:
- Depth of technical explanations (4 questions)
- Cross-references between lessons (4 questions)
- Code snippet scope (5 questions)
- Specificity & edge cases (2 questions)

**All decisions** align with:
1. **Intermediate developer audience** (1+ years Python, familiar with SQL/HTTP/git)
2. **ShopBot's layered architecture** (clear separation of concerns)
3. **Educational best practices** (scaffolding, progressive complexity, grounding in real code)

---

## SECTION 1: DEPTH OF TECHNICAL EXPLANATIONS

### Decision 1.a: Library Implementation Detail

**Question:** Should we explain WAL mode's full implementation (memory-mapped I/O, checkpoints, crash recovery)?

**Decision:** **B) Include "how it works" if it helps judgment calls**

**Rationale:**
- Intermediate devs need to *understand* when WAL is beneficial (shared cache in tests, multi-process CLI)
- Explaining "separate log file lets readers access main DB" enables judgment
- Full implementation details (checkpoint algorithms) distract from the lesson goal
- **Result:** Teach enough for judgment calls; don't teach cryptography-level detail

**Rule Added to Spec:**
> Rule 5.2: Explain the *why* of configuration choices, not complete implementation

---

### Decision 1.b: Bcrypt Depth

**Question:** Should we explain Bcrypt's algorithm (Blowfish, salt, iterations)?

**Decision:** **B) Time complexity trade-offs (why rounds=12 is a sweet spot)**

**Rationale:**
- The algorithm itself (Blowfish cipher) is background; intermediate devs trust bcrypt
- The *choice* of rounds=12 matters: why not 8? Why not 16? This enables judgment
- Choosing rounds for different security levels is a production decision, out of MVP scope
- **Result:** Explain "rounds=12 means ~100ms, makes brute-force take years" not "Blowfish cipher..."

**Rule Added to Spec:**
> Rule 5.2: Configuration Trade-Offs Over Implementation

---

### Decision 1.c: Library Scope (Pydantic, FastAPI)

**Question:** Should we teach the full library or just what ShopBot uses?

**Decision:** **A) Explain only what ShopBot uses (minimal, targeted)**

**Rationale:**
- ShopBot uses Pydantic for input validation at boundaries, not model-layer validation
- ShopBot uses FastAPI as an HTTP server, not WebSockets, streaming, or other capabilities
- Readers become ShopBot experts, not Pydantic/FastAPI experts
- Official docs are sufficient for readers wanting to explore beyond ShopBot
- **Result:** "In ShopBot, Pydantic validates at the boundary via Field(..., gt=0)" not full Pydantic tutorial

**Rule Added to Spec:**
> Rule 5.1: Library Scope — ShopBot Use Only

---

### Decision 1.d: Error Handling Coverage

**Question:** Include only ShopBot's error strategies, or full exception hierarchy?

**Decision:** **C) Only what ShopBot implements**

**Rationale:**
- ShopBot has specific strategies: rate limit backoff, timeout retry, fail-fast auth errors
- Full exception hierarchy (all possible Python exceptions) is unnecessary
- Edge cases ShopBot doesn't handle (connection pooling, deadlocks) distract
- **Result:** Rate limit + timeout + auth errors, not connection pool failures or deadlock detection

**Rule Added to Spec:**
> Rule 5.3: ShopBot Patterns Only

---

## SECTION 2: CROSS-REFERENCES BETWEEN LESSONS

### Decision 2.a: Cross-Reference Strategy

**Question:** When Lesson 4.1 mentions transactions (taught in 4.8), how much detail to include?

**Decision:** **A) Briefly explain inline, with a "see Lesson 4.8" note**

**Rationale:**
- Some readers jump lessons (e.g., go straight to Lesson 6.2 on races)
- Brief recap (1 sentence) keeps them unblocked: "Transactions group operations atomically"
- Full explanation stops the flow; a callout lets readers choose depth
- Layered architecture principle: each lesson is self-contained but references others
- **Result:** "Transactions ensure multiple operations either succeed or fail together (atomicity). [See Lesson 4.8](link) for details."

**Rule Added to Spec:**
> Rule 5.6: Brief Recap + Link Strategy

---

### Decision 2.b: Reference Format

**Question:** Text links only, hyperlinks, or both?

**Decision:** **C) Both (text + link)**

**Rationale:**
- Text makes it readable in plaintext (if docs are read offline or in grep)
- Link enables quick navigation for digital readers
- Format: `[Lesson 4.8: Transactions & ACID](../module_4/lesson_4_8.md)`
- **Result:** References work in plaintext, Markdown, and web viewers

**Rule Added to Spec:**
> Rule 5.7: Reference Format

---

### Decision 2.c: Recap for Dependent Lessons

**Question:** If Lesson 6.2 (races) heavily depends on 4.8 (transactions), recap or link only?

**Decision:** **C) Provide a 1-paragraph recap, then reference Lesson 4.8**

**Rationale:**
- 1-paragraph recap isn't enough to *learn* transactions, but enough to *remember* them
- Avoids duplication; maintains single source of truth in Lesson 4.8
- If reader followed dependency graph (4.1 → 4.8 → 6.2), recap is a helpful reminder
- If reader jumped in, recap unblocks them without requiring backward reading
- **Result:** "BEGIN IMMEDIATE acquires exclusive lock so concurrent reads see consistent state. [See Lesson 4.8](link) for full details."

**Rule Added to Spec:**
> Rule 5.5: Required vs. Recommended Dependencies

---

### Decision 2.d: Prerequisite Notation

**Question:** Only in metadata, or separate "Prerequisites" section at lesson start?

**Decision:** **A) Dependency note at top + metadata block**

**Rationale:**
- Metadata block in header serves as reference (what prior lessons do I need?)
- Separate "Prerequisites" section at lesson start serves as checkpoint ("wait, did I read this?")
- Distinguishes required (must read first) from recommended (helpful context)
- **Result:** Add format:
  ```markdown
  ## Prerequisites
  **Required:** Lesson 4.1, Lesson 4.8
  **Recommended:** Lesson 4.2
  ```

**Rule Added to Spec:**
> Rule 5.5: Required vs. Recommended Dependencies

---

## SECTION 3: CODE SNIPPETS — MODULAR vs. FULL CONTEXT

### Decision 3.a: Showing Function Behaviors

**Question:** Show just transaction logic (10 lines), full function (30 lines), or pseudocode?

**Decision:** **D) Real function + separate pseudocode diagram**

**Rationale:**
- Showing just BEGIN/COMMIT (10 lines) is pseudocode; violates "all code is real"
- Showing full function (30 lines) makes transaction logic get lost in business logic
- Solution: Show full real function, then add pseudocode diagram of the pattern
- **Result:**
  ```markdown
  [Full place_order() code from repo]
  
  **Transaction Pattern (pseudocode):**
  BEGIN IMMEDIATE
    READ stock
    IF stock < qty
      ROLLBACK
    INSERT order
    UPDATE stock
  COMMIT
  ```

**Rule Added to Spec:**
> Rule 5.8: Show Patterns with Real Code + Diagram

---

### Decision 3.b: Multiple Related Functions

**Question:** Show functions separately or together in a sequence?

**Decision:** **B) Show together in a sequence showing how they're called**

**Rationale:**
- `insert_order()`, `update_stock()`, `fetch_product()` form a transaction sequence
- Showing them separately (3 code blocks) obscures the flow
- Showing them together reveals the atomic pattern
- **Result:**
  ```python
  conn.execute("BEGIN IMMEDIATE")
  product = fetch_product(product_id, conn=conn)
  if product["stock"] < qty:
      conn.rollback()
      return error
  insert_order(...)
  update_stock(...)
  conn.commit()
  ```

**Rule Added to Spec:**
> Rule 5.9: Sequences as Single Code Flow

---

### Decision 3.c: Database Schema Context

**Question:** Show just CREATE TABLE, or full context with relationships?

**Decision:** **C) Full context (CREATE + indexes + foreign key relationships)**

**Rationale:**
- Schema in isolation looks arbitrary (why is token PK? Why UNIQUE username?)
- Context reveals design intent (fast lookups, prevent duplicates, referential integrity)
- Relationships show why foreign keys matter
- **Result:**
  ```sql
  CREATE TABLE users (...)  -- The table
  
  Relationships:
  - Referenced by sessions.user_id
  - Referenced by orders.user_id
  - UNIQUE username prevents duplicates
  ```

**Rule Added to Spec:**
> Rule 5.10: Database Schema with Dependencies

---

### Decision 3.d: Import Management

**Question:** Show imports, reference them, or assume obvious?

**Decision:** **A) Show the imports**

**Rationale:**
- Intermediate devs know imports matter but may not remember them
- Showing imports makes the code complete and copy-pasteable
- If imports are explained in prior lesson, add a comment: `# See Lesson X.Y`
- **Result:** Code is immediately useful without requiring separate import lookup

**Rule Added to Spec:**
> Rule 5.12: Import Management

---

### Decision 3.e: Pattern Examples

**Question:** Show one example, multiple, or just explanation?

**Decision:** **C) Multiple decorator/function combinations (2-3 examples)**

**Rationale:**
- Single example (just `register`) might make readers think pattern only works for that case
- Three examples (register, login, chat) show how the pattern scales and adapts
- Seeing `@click.option()` used multiple ways cements understanding
- **Result:**
  ```python
  # Example 1: Command with options
  @click.command()
  @click.option("--username")
  def register(username):
  
  # Example 2: Command with multiple options
  @click.command()
  @click.option("--username")
  @click.option("--password", hide_input=True)
  def login(username, password):
  
  # Example 3: Command with no options
  @click.command()
  def chat():
  ```

**Rule Added to Spec:**
> Rule 5.11: Pattern Examples — Show 2-3, Not 1

---

## SECTION 4: SPECIFICITY & EDGE CASES

### Decision 4.a: Security Coverage

**Question:** Only ShopBot's implementations, or include vulnerabilities ShopBot avoids, or even doesn't address?

**Decision:** **B) Include common vulnerabilities ShopBot *avoids***

**Rationale:**
- Intermediate devs learn by understanding what could go wrong
- Explaining SQL injection (and why parameterized queries prevent it) is more impactful than just "use `?`"
- Vulnerabilities ShopBot *doesn't* address (HTTPS, DDoS) are out of scope
- **Result:** "SQL injection happens when [scenario]. We prevent it by [parameterized queries]." NOT "Just use ?"

**Rule Added to Spec:**
> Rule 5.4: Vulnerabilities as Teaching Moments

---

### Decision 4.b: Testing Scope (Pytest Fixtures)

**Question:** Only ShopBot's fixtures, general pytest patterns, or patterns NOT in ShopBot?

**Decision:** **A) Only pytest fixtures used in ShopBot**

**Rationale:**
- ShopBot uses: @pytest.fixture, in_memory_db, sample_user, sample_session, mock_openai_client
- ShopBot doesn't use: parametrize, markers, xfail
- Keeping scope narrow ensures lessons are directly applicable
- Official pytest docs handle patterns beyond ShopBot
- **Result:** Teach fixtures used in ShopBot; point to docs for extensions

**Rule Added to Spec:**
> (Covered under Rule 5.1 and 5.3: Library Scope, ShopBot Patterns Only)

---

## IMPACT ON SPEC

All decisions have been **integrated into spec.md** as new **PART 5: DEPTH & CONTEXT GUIDELINES** with 12 rules:

| Rule | Decision |
|------|----------|
| 5.1 | Library Scope — ShopBot Use Only |
| 5.2 | Configuration Trade-Offs Over Implementation |
| 5.3 | ShopBot Patterns Only |
| 5.4 | Vulnerabilities as Teaching Moments |
| 5.5 | Required vs. Recommended Dependencies |
| 5.6 | Brief Recap + Link Strategy |
| 5.7 | Reference Format |
| 5.8 | Show Patterns with Real Code + Diagram |
| 5.9 | Sequences as Single Code Flow |
| 5.10 | Database Schema with Dependencies |
| 5.11 | Pattern Examples — Show 2-3, Not 1 |
| 5.12 | Import Management |

---

## UPDATED GOLDEN RULES SUMMARY

The spec now has **20 golden rules** organized by category:

**Structure & Content:** 6 rules  
**Depth & Scope:** 4 rules  
**Pedagogy & Tone:** 4 rules  
**Cross-References & Context:** 6 rules  

---

## KEY PRINCIPLES UNDERLYING ALL DECISIONS

1. **Intermediate developer audience** — Assume Python/SQL/HTTP familiarity; don't oversimplify; don't go too deep
2. **Layered architecture** — Each lesson is self-contained; clear references enable non-linear reading
3. **Real code only** — Never fabricate; always show actual ShopBot patterns
4. **Grounding in ShopBot** — Every concept tied to how ShopBot implements it
5. **Progressive scaffolding** — Start simple, add nuance, explain trade-offs
6. **Reusability** — Lessons should be understandable even if read non-sequentially

---

## IMPLEMENTATION GUIDANCE

**For lesson writers:**
- Follow the 6-section template (unchanged)
- Apply the 12 new rules from PART 5 when grounding code and cross-references
- Use the 20 golden rules as a quality checklist

**For lesson reviewers:**
- Verify each lesson follows the rules in PART 5
- Check that code examples include required context and diagrams
- Ensure cross-references use the recommended format

---

**End of Interview Summary**

*This document captures editorial decisions made to solidify the textbook specification. All decisions are binding for the 63 lessons.*
