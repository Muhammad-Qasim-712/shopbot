# Lesson 10.5: Choosing Patterns for Your Project

**Module:** 10 — Design Patterns  
**Difficulty:** Advanced  
**Time:** 20 minutes  
**Prerequisites:** Lesson 10.1-10.4 (All pattern lessons)  
**Learning Outcomes:**
- Understand pattern selection criteria
- Know how to evaluate when to use patterns
- Recognize your project's pattern needs

**Source Files:** Conceptual; code examples from ShopBot architecture

---

## Context & Prerequisites

### Why This Matters

The hardest part of patterns is knowing which ones to use (and when NOT to). Decision-making frameworks help you choose wisely instead of guessing.

### What You Should Know First

- Lessons 10.1-10.4: Creational, Structural, Behavioral patterns, anti-patterns

### Where This Fits in ShopBot

ShopBot's pattern choices reflect deliberate decisions: minimize patterns until needed, maximize simplicity.

---

## Key Concepts

### Concept 1: Pattern Selection Matrix

**Ask these questions to decide if you need a pattern:**

| Question | Pattern Needed? | Example |
|----------|---|---|
| Multiple implementations of same interface? | Factory, Strategy | CLI + Web use same services |
| Object creation complex? | Factory, Builder | Simple `__init__` → no pattern |
| Need to add behavior without modifying code? | Decorator | Tools wrap services |
| Multiple components react to events? | Observer | Currently not used (could be) |
| One resource per app? | Singleton | Database connection |
| Make incompatible interfaces work? | Adapter | CLI ↔ service ↔ Web |

---

### Concept 2: ShopBot's Pattern Decisions

**Patterns ShopBot USES (justified):**

1. **Singleton (get_connection)**
   - Why: Database connection is single resource
   - Benefit: Consistent state, resource efficiency
   - Cost: Minimal (just a cache function)

2. **Factory (tool dispatcher)**
   - Why: Multiple tools, need central dispatch
   - Benefit: Easy to add tools, single registry
   - Cost: Minimal (just a dict lookup)

3. **Decorator (tools wrapping services)**
   - Why: Need validation at LLM boundary
   - Benefit: Services stay pure, tools add safety
   - Cost: Minimal (just one wrapper layer)

4. **Adapter (CLI + Web)**
   - Why: Multiple I/O layers, same business logic
   - Benefit: No duplication, consistent behavior
   - Cost: Minimal (just I/O conversion)

**Patterns ShopBot AVOIDS (unjustified):**

1. **Abstract Base Classes**
   - Why not: Only one implementation per interface
   - Cost if used: Extra indirection, no benefit

2. **Observer**
   - Why not: Simple callbacks suffice
   - Cost if used: More complex code, no benefit (yet)

3. **Dependency Injection Framework**
   - Why not: Function parameters are simpler
   - Cost if used: Framework overhead, reduced clarity

4. **Chain of Responsibility**
   - Why not: Straightforward logic, no chains
   - Cost if used: Harder to follow, no benefit

---

### Concept 3: Growth-Based Pattern Introduction

**Start simple, add patterns as needs grow:**

**Stage 1: MVP (like ShopBot now)**
- Simple functions
- Direct dependencies
- Single implementation per concept
- → No patterns needed beyond Singleton + Factory

**Stage 2: Multiple interfaces**
- CLI + Web + mobile
- → Add Adapter (already in ShopBot)

**Stage 3: Complex state**
- Order states, workflows
- → Add Strategy (ShopBot does this implicitly)

**Stage 4: Event-driven**
- Many components react to events
- → Add Observer (future ShopBot)

**Stage 5: Plugin system**
- Third-party extensions
- → Add more patterns as needed

---

### Concept 4: Decision Framework

**When you think "should I use pattern X?":**

**Step 1: Do you have multiple implementations?**
- NO → No pattern needed
- YES → Go to Step 2

**Step 2: How many implementations?**
- 1 → No pattern needed
- 2+ → Consider pattern

**Step 3: Will more implementations be added?**
- NO → Maybe not needed yet
- YES → Pattern makes sense

**Step 4: Does pattern simplify or complicate?**
- Simplifies → Use it
- Complicates → Don't use it

**Example:**

```
Question: Should we abstract the database layer?

Step 1: Multiple implementations? NO (only SQLite)
→ Result: No abstraction needed

Future: If we add PostgreSQL support
Step 1: Multiple implementations? YES
Step 2: How many? 2 (SQLite + PostgreSQL)
Step 3: Will more be added? Maybe
Step 4: Does abstraction simplify? YES (swap implementations)
→ Result: Now abstraction makes sense
```

---

### Concept 5: Real-World Pattern Needs

**Your project will need patterns if:**

| Scenario | Pattern | Example |
|----------|---------|---------|
| Multiple UI frameworks | Adapter | Web + mobile + CLI |
| Plugin system | Factory, Observer | Third-party extensions |
| Complex workflows | Strategy | Order states, approval flows |
| Event-driven arch | Observer | Email on event, analytics |
| Swappable components | Factory, Strategy | Multiple DB backends |
| Middleware chains | Chain of Responsibility | Request processing pipeline |
| Lazy object creation | Builder | Complex object setup |

**ShopBot needs patterns 1-4. Patterns 5-7 aren't needed yet.**

---

## Hands-On: What To Do

### Exercise 1: Evaluate ShopBot's Patterns

**Goal:** Understand why ShopBot chose specific patterns.

**Steps:**

1. **Singleton (get_connection):**
   - Multiple implementations? NO
   - Needed anyway? YES (resource efficiency)
   - Verdict: ✓ Justified

2. **Factory (tool dispatch):**
   - Multiple implementations? YES (multiple tools)
   - Will more be added? YES
   - Verdict: ✓ Justified

3. **No Abstract DB Classes:**
   - Multiple implementations? NO (only SQLite)
   - Verdict: ✓ Justified (would overcomplicate)

**Check Your Understanding:**
- Did ShopBot over-engineer? (Hint: no, patterns match need)
- Could it avoid Singleton? (Hint: not without losing efficiency)

---

### Exercise 2: Plan for Future Patterns

**Goal:** Anticipate when patterns become necessary.

**Scenario: ShopBot roadmap**

**Now:**
- CLI + Web
- SQLite only
- Simple order state
- Direct logging
- → Current patterns sufficient

**6 months:**
- +Mobile app
- PostgreSQL support planned
- Order workflows (approval, hold, delay)
- Event-driven analytics
- → Will need: More Adapters, DB abstraction, Strategy, Observer

**Migrate gradually:**
- Don't add patterns now
- When PostgreSQL support actually starts, add DB abstraction
- When events matter, add Observer
- Patterns should follow need, not precede it

**Check Your Understanding:**
- Should ShopBot add DB abstraction now? (Hint: no, premature)
- When should it? (Hint: when implementing PostgreSQL)

---

### Exercise 3: Design Pattern Strategy for Your Project

**Goal:** Apply framework to your own project.

**Questions:**

1. **What are your key abstractions?**
   - User management, data storage, events, business logic

2. **How many implementations of each?**
   - List current + planned

3. **Do you need to swap implementations?**
   - Yes → Consider Factory/Strategy
   - No → Simple design

4. **Will multiple UIs call same logic?**
   - Yes → Consider Adapter
   - No → Direct calls

5. **Do components need to react to state changes?**
   - Yes → Consider Observer
   - No → Direct calls

---

## Takeaways

**Remember:**
- Start simple, add patterns as needs grow
- Pattern ↔ benefit/cost tradeoff
- No single implementation? No abstraction needed
- Use decision framework to evaluate
- Defer patterns until justified

**Avoid:**
- Premature abstraction (YAGNI)
- Patterns for patterns' sake
- Over-complicated designs
- Forgetting to refactor when patterns become needed

**Next:** [Lesson 11.1: Threat Modeling](../module_11/lesson_11_1.md) (Module 11)

---

**Meta:** Pattern mastery is knowing when NOT to use patterns. That's the advanced move.

---

## Module 10 Complete ✅

You now understand:
- ✓ Creational patterns (Singleton, Factory)
- ✓ Structural patterns (Decorator, Adapter)
- ✓ Behavioral patterns (Strategy, Observer)
- ✓ Pattern anti-patterns (over-engineering)
- ✓ Pattern selection (when to use them)

**Ready for:** Module 11 (Security Deep Dive) or any other module
