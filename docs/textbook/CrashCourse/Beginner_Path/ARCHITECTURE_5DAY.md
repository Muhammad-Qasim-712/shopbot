# ShopBot 5-Day Intensive Crash Course: Complete Architecture

**Duration:** 5 days intensive  
**Time per day:** 8-10 hours (morning to evening)  
**Total time:** 40-50 hours  
**Status:** All 3 crash courses compressed  
**Goal:** Complete mastery of ShopBot in ONE WEEK

---

## The 5-Day Breakdown

### DAY 1: Foundations & Core (8 hours)
**Goal:** Understand the system architecture and critical foundation

```
8:00-9:00   Module 0: Setup (30 min) + Module 1: Architecture (45 min)
            └─ Install, understand 5 layers
9:00-11:00  Module 4: Database (90 min) - CRITICAL
            └─ Transactions, BEGIN IMMEDIATE, race conditions
11:00-12:00 Exercise: Set up environment, write parameterized SQL
12:00-13:00 LUNCH
13:00-14:30 Module 4 continued: Transaction patterns
14:30-16:30 Module 5: Authentication (60 min) - CRITICAL
            └─ bcrypt, UUID4, session validation
16:30-17:00 Exercise: Trace login flow, validate session
17:00-17:30 Review Day 1 concepts
```

**Success Checkpoint:** Can explain transactions + auth flow

---

### DAY 2: Business Logic & Integration (8 hours)
**Goal:** Understand how orders work and LLM integration

```
8:00-9:00   Module 6: Business Logic (60 min) - CRITICAL
            └─ Service layer, orders, race prevention
9:00-10:00  Exercise: Trace complete order flow
10:00-11:00 Module 7-8: Tools & Agent Loop (90 min) - CRITICAL
            └─ Tool dispatch, agent loop, message history
11:00-12:00 Exercise: Trace tool → service → database
12:00-13:00 LUNCH
13:00-14:00 Module 7-8 continued: Agent loop deep dive
14:00-15:00 Exercise: Understand message accumulation
15:00-16:00 Integration exercise: Complete order via agent
16:00-17:00 Review concepts, trace end-to-end order
17:00-17:30 Q&A and clarification
```

**Success Checkpoint:** Can trace complete agent → tool → service → database flow

---

### DAY 3: Interfaces & Testing (8 hours)
**Goal:** Learn how users interact and how to verify code

```
8:00-9:00   Module 9: Interfaces (45 min)
            └─ CLI (Click), Web (FastAPI), zero duplication
9:00-10:00  Exercise: Add new CLI command
10:00-11:00 Module 12: Testing (60 min) - CRITICAL
            └─ Unit, integration, E2E testing
11:00-12:00 Exercise: Write unit test with mocks
12:00-13:00 LUNCH
13:00-14:00 Exercise: Write integration test (real DB)
14:00-15:00 Exercise: Write E2E test (full stack)
15:00-16:00 Coverage analysis: pytest --cov
16:00-17:00 Module 13: Debugging (45 min)
            └─ Top 5 bugs, pdb, stack traces
17:00-17:30 Exercise: Identify bugs in sample code
```

**Success Checkpoint:** Can write 3 types of tests + identify common bugs

---

### DAY 4: Security & Advanced Patterns (8 hours)
**Goal:** Understand security and complete remaining concepts

```
8:00-9:00   Module 11: Security (30 min quick overview)
            └─ OWASP Top 10, STRIDE, defense in depth
9:00-10:00  Exercise: Threat model a feature
10:00-11:00 Review Days 1-3: Interactive Q&A
            └─ What confused you? Let's clarify
11:00-12:00 Optional deep dives:
            - Performance optimization patterns
            - Connection pooling
            - Query optimization
12:00-13:00 LUNCH
13:00-15:00 Build small feature end-to-end:
            - Design: Add user profile feature
            - Schema: Add profile table
            - Implement: Service + tool
            - Test: Unit + integration tests
15:00-17:00 Code review of your implementation
            - Check for the 5 common bugs
            - Verify tests pass
            - Trace complete flow
17:00-17:30 Summary of key learnings
```

**Success Checkpoint:** Can build small feature end-to-end

---

### DAY 5: Integration, Review & Mastery (8 hours)
**Goal:** Tie everything together and verify complete understanding

```
8:00-9:00   Complete your feature from Day 4
            - Finish any remaining work
            - All tests passing
9:00-11:00  COMPREHENSIVE EXAM (real code, no notes):
            
            1. Trace order: User → CLI → Agent → Tool → Service → Database (20 min)
            2. Identify 5 bugs in sample code (15 min)
            3. Write test for edge case (15 min)
            4. Explain 5-layer architecture (10 min)
            5. Explain BEGIN IMMEDIATE why (10 min)
            6. Trace race condition scenario (15 min)
            
11:00-12:00 Review your exam answers
            - Walk through solutions
            - Clarify any gaps
12:00-13:00 LUNCH
13:00-15:00 CAPSTONE PROJECT: Build & deploy new feature
            
            Task: Add product ratings (1-5 stars)
            Requirements:
            - Design schema
            - Implement service + tool
            - Write 3 types of tests
            - Integrate into agent
            - Can users rate products via chat?
            
15:00-17:00 Your capstone project work time
            - Implement feature
            - Write tests
            - Get it working
            
17:00-17:30 Final presentation:
            - Show working feature
            - Explain architecture
            - Describe tests
            - Discuss what you learned
```

**Success Checkpoint:** Capstone project complete and working

---

## Module Summaries (Read These)

Located in: `MODULE_SUMMARIES/`

| Module | File | Time | Criticality |
|--------|------|------|-------------|
| 0 | module_0_setup.md | 30 min | Setup |
| 1 | module_1_architecture.md | 45 min | ⭐ CRITICAL |
| 4 | module_4_database.md | 90 min | ⭐ CRITICAL |
| 5 | module_5_auth.md | 60 min | ⭐ CRITICAL |
| 6 | module_6_business_logic.md | 60 min | ⭐ CRITICAL |
| 7-8 | module_7_8_tools_agent.md | 90 min | ⭐ CRITICAL |
| 9 | module_9_interfaces.md | 45 min | Important |
| 12 | module_12_testing.md | 60 min | ⭐ CRITICAL |
| 13 | module_13_debugging.md | 45 min | Important |
| 11 | module_11_security.md | 30 min | Quick overview |

**Total:** ~545 minutes = 9 hours of reading + 31 hours of exercises/projects

---

## Success Criteria by Day

### DAY 1 ✅
- [ ] Environment installed and working
- [ ] Can explain 5-layer architecture
- [ ] Understand transactions (BEGIN IMMEDIATE)
- [ ] Understand bcrypt + UUID4 + session validation
- [ ] Can write parameterized SQL

### DAY 2 ✅
- [ ] Can trace order from CLI to database
- [ ] Understand tool system (JSON schema → Pydantic → Python)
- [ ] Understand agent loop (message history, tool calls)
- [ ] Can trace complete LLM → tool → service → database
- [ ] Understand race condition prevention

### DAY 3 ✅
- [ ] Can write unit test with mocks
- [ ] Can write integration test with real DB
- [ ] Can write E2E test (full stack)
- [ ] Understand testing pyramid (60/30/10)
- [ ] Know top 5 ShopBot bugs
- [ ] Can use pdb debugger

### DAY 4 ✅
- [ ] Can threat model a feature (STRIDE)
- [ ] Understand OWASP Top 10 mitigations
- [ ] Built small feature end-to-end
- [ ] Feature has tests passing
- [ ] No common bugs in implementation

### DAY 5 ✅
- [ ] Can trace entire flow under pressure
- [ ] Can identify bugs in code
- [ ] Can write tests from scratch
- [ ] Capstone project complete
- [ ] Can explain architecture to someone else

---

## The 8 Core Concepts (Know These Cold)

By end of week, you MUST understand:

1. **5-Layer Architecture** - Never import upward
2. **BEGIN IMMEDIATE** - Prevents race conditions
3. **Transactions (ACID)** - All or nothing
4. **Parameterized SQL** - Prevents injection
5. **bcrypt + UUID4 + Session Validation** - Auth flow
6. **Tool System** - Schema → Pydantic → Python
7. **Agent Loop** - Message history, tool dispatch
8. **Testing Pyramid** - Unit/Integration/E2E

Master these 8 → Master ShopBot

---

## Daily Study Pattern

Each day follows this rhythm:

```
Morning:   Read module summaries (2-3 hours)
Mid-day:   Do exercises, trace code (2 hours)
Afternoon: Build small project, write tests (2 hours)
Evening:   Review, Q&A, prepare for next day (1-2 hours)
```

**Key:** Don't just read. Code, test, trace, debug.

---

## How to Use This

1. **Print this file**
2. **Start Day 1 at 8 AM**
3. **Follow schedule exactly**
4. **Read module summaries** (not full textbook)
5. **Do every exercise**
6. **Complete capstone** on Day 5

---

## Intensive Study Tips

- **Stay focused:** No distractions during study blocks
- **Take breaks:** 10 min per hour
- **Hydrate:** Water is essential
- **Exercise:** 15 min walk at lunch
- **Sleep:** At least 6-7 hours nightly
- **Study with others:** Pair program if possible

---

## Reference Materials

If you get stuck:
- Full lessons: `CompleteBook/module_X/lesson_X_Y.md`
- Research: `CRASH_COURSE_RESEARCH.md`
- Code: `shopbot/` directory
- Tests: `tests/` directory

---

## The Journey

```
START (Monday 8 AM)
    ↓
DAY 1: "How does it work?" → 5 layers + transactions + auth
    ↓
DAY 2: "How does order work?" → Complete business logic + tools + agent loop
    ↓
DAY 3: "How do I verify it?" → Testing, debugging, interfaces
    ↓
DAY 4: "How do I build features?" → Security + small feature
    ↓
DAY 5: "Can I master this?" → Exam + capstone project
    ↓
END (Friday 5:30 PM) → COMPLETE MASTERY ✅
```

---

## Final Words

This is intensive. It's doable. You're learning:
- Architecture thinking
- Database fundamentals
- Authentication
- LLM integration
- Testing
- Debugging
- Security

In 5 days.

You've got this. 💪

---

**Crash Course Version:** 5-Day Intensive  
**Created:** 2026-07-14  
**Status:** Ready to start Monday morning  
**Time commitment:** 8-10 hours/day for 5 days
