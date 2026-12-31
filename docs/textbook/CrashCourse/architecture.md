# ShopBot Crash Course: Complete Learning Architecture

**Status:** Updated 2026-07-14  
**Total Content:** 92-111 hours across 3 learning paths  
**Target:** Intermediate Python developers → System architects

---

## Learning Paths Overview

### 🚀 Beginner Path (5 Days, 40-50 Hours)
**Goal:** Master ShopBot fundamentals in one intensive week

**What You'll Learn:**
- 5-layer architecture and why it matters
- Database transactions (BEGIN IMMEDIATE, race prevention)
- Authentication (bcrypt, UUID4, session validation)
- Business logic and order management
- LLM integration and agent loops
- Tool system and dispatch
- Testing (unit, integration, E2E)
- Debugging and common bugs
- Security fundamentals

**Files:**
- `Beginner_Path/ARCHITECTURE_5DAY.md` - Hour-by-hour 5-day schedule
- `Beginner_Path/INDEX.md` - Detailed path overview
- `Beginner_Path/module_*.md` - 10 compact module summaries (45 min - 90 min each)

**When to take:** First, as foundation for everything else

---

### 📈 Intermediate Path (15 Days, 38-41 Hours)
**Goal:** Build production features safely and deploy with confidence

**What You'll Learn:**
- Complete technology stack deep dive
- Configuration management (environments, secrets)
- Threat modeling (STRIDE framework)
- OWASP Top 10 with ShopBot mitigations
- Secure deployment practices
- Scaling strategies (vertical → horizontal)
- Performance monitoring and bottleneck identification
- Creating production checklists
- Hands-on feature implementation

**Files:**
- `Intermediate_Path/ARCHITECTURE_INTERMEDIATE.md` - 15-day detailed schedule
- `Intermediate_Path/INDEX.md` - Intermediate path overview
- `Intermediate_Path/module_*.md` - 4 compact module summaries (1-1.5 hours each)

**When to take:** After Beginner Path, before building real features

---

### ⚡ Advanced Path (2 Days, 16-20 Hours)
**Goal:** Master architecture and build production systems

**What You'll Learn:**
- Deep source code analysis (every line of ShopBot)
- Building real features end-to-end
- Performance optimization (25x speedup techniques)
- Tool chaining (multi-step reasoning)
- Conditional tool logic
- Fallback strategies and error handling
- Advanced agent patterns

**Files:**
- `Advanced_Path/ARCHITECTURE_ADVANCED_2DAY.md` - 2-day intensive schedule
- `Advanced_Path/INDEX.md` - Advanced path overview
- `Advanced_Path/module_15_source_code_mastery.md` - Deep codebase analysis (4-5h)
- `Advanced_Path/module_16_feature_implementation.md` - Build product search (4-5h)
- `Advanced_Path/module_17_performance_optimization.md` - 25x speedup (3-4h)
- `Advanced_Path/module_18_advanced_patterns.md` - Chaining, conditionals, fallbacks (3-4h)

**When to take:** After Intermediate Path, to master advanced patterns

---

## Quick Start Guide

### If You Have 5 Days (40-50 hours)
👉 **Start:** `Beginner_Path/ARCHITECTURE_5DAY.md`
- Intensive, focused learning
- Build capstone project (product ratings)
- Ready for Intermediate Path

### If You Have 15 Days (38-41 hours) 
👉 **Start:** `Intermediate_Path/ARCHITECTURE_INTERMEDIATE.md`
- Assumes Beginner mastery
- Review foundations + add production skills
- Build real feature (product search)
- Deploy safely

### If You Have 2 Days (16-20 hours)
👉 **Start:** `Advanced_Path/ARCHITECTURE_ADVANCED_2DAY.md`
- Assumes Beginner + Intermediate mastery
- Deep source code analysis
- Performance optimization
- Advanced agent patterns

### If You Have 22 Days (90-110 hours)
👉 **Do all three paths sequentially:**
```
Week 1 (5 days):  Beginner Path → Capstone project
Week 2-3 (15 days): Intermediate Path → Feature implementation  
Day 4-5 (2 days): Advanced Path → Performance + patterns mastery
```

---

## Core Modules (15 Total)

### Core Curriculum (Modules 0-14)

| # | Module | Topics | Status |
|---|--------|--------|--------|
| 0 | Setup & Foundations | Environment, project structure | ✓ CompleteBook |
| 1 | Architecture | 5-layer model, layering rules | ✓ Beginner, Intermediate |
| 2 | Technology Stack | Python 3.12, pip, sqlite3, bcrypt | ✓ Intermediate |
| 3 | Configuration | .env, config.py, secrets | ✓ Intermediate |
| 4 | Database | SQLite, transactions, BEGIN IMMEDIATE | ✓ Beginner, Intermediate |
| 5 | Authentication | bcrypt, UUID4, sessions | ✓ Beginner, Intermediate |
| 6 | Business Logic | Services, dependency injection, orders | ✓ Beginner, Intermediate |
| 7 | Tools | JSON schema, Pydantic validation | ✓ Beginner, Intermediate |
| 8 | Agent Loop | Message history, tool dispatch | ✓ Beginner, Intermediate |
| 9 | Interfaces | CLI (Click), Web (FastAPI) | ✓ Beginner, Intermediate |
| 10 | Design Patterns | Singleton, Factory, Decorator | ✓ Beginner, Intermediate |
| 11 | Security | STRIDE, OWASP Top 10 | ✓ Beginner, Intermediate |
| 12 | Testing | Unit, integration, E2E tests | ✓ Beginner, Intermediate |
| 13 | Debugging | Tools, common bugs, stack traces | ✓ Beginner, Intermediate |
| 14 | Production & Scaling | Deployment, migrations, scaling | ✓ Intermediate |

### Advanced Modules (Extended 15-18)

| # | Module | Topics | Path |
|---|--------|--------|------|
| 15 | Source Code Mastery | Deep codebase analysis | Advanced |
| 16 | Feature Implementation | Build product search | Advanced |
| 17 | Performance Optimization | Profiling, caching, 25x speedup | Advanced |
| 18 | Advanced Patterns | Tool chaining, conditionals, fallbacks | Advanced |

---

## Folder Structure

```
docs/textbook/
├── CrashCourse/
│   └── architecture.md (THIS FILE - Master reference)
│
├── CompleteBook/
│   ├── module_0/  → Full 71-lesson textbook
│   ├── module_1/     (Beginner uses compact summaries instead)
│   ├── ...
│   └── module_14/
│
└── CrashCourse/
    ├── Beginner_Path/
    │   ├── ARCHITECTURE_5DAY.md (5-day schedule)
    │   ├── INDEX.md
    │   ├── module_0_setup.md
    │   ├── module_1_architecture.md
    │   ├── module_4_database.md
    │   ├── module_5_auth.md
    │   ├── module_6_business_logic.md
    │   ├── module_7_8_tools_agent.md
    │   ├── module_9_interfaces.md
    │   ├── module_12_testing.md
    │   ├── module_13_debugging.md
    │   └── module_11_security.md
    │
    ├── Intermediate_Path/
    │   ├── ARCHITECTURE_INTERMEDIATE.md (15-day schedule)
    │   ├── INDEX.md
    │   ├── module_2_tech_stack.md
    │   ├── module_3_configuration.md
    │   ├── module_11_security.md
    │   └── module_14_production.md
    │
    └── Advanced_Path/
        ├── ARCHITECTURE_ADVANCED_2DAY.md (2-day schedule)
        ├── INDEX.md
        ├── module_15_source_code_mastery.md
        ├── module_16_feature_implementation.md
        ├── module_17_performance_optimization.md
        └── module_18_advanced_patterns.md
```

---

## Learning Progression

```
START
  ↓
Beginner Path (5 days, 40-50h)
├─ Understand 5-layer architecture
├─ Master transactions & race prevention
├─ Learn auth (bcrypt, sessions)
├─ Understand tool system & agent loop
├─ Write comprehensive tests
└─ Build capstone: product ratings feature
  ↓
SUCCESS CHECKPOINT
✓ Can explain entire system
✓ Can trace order flow end-to-end
✓ Can write unit + integration + E2E tests
✓ Can identify common bugs
  ↓
Intermediate Path (15 days, 38-41h)
├─ Deep dive: Technology choices
├─ Learn configuration management
├─ Master threat modeling (STRIDE)
├─ Learn OWASP Top 10 mitigations
├─ Understand production deployment
├─ Learn scaling strategies
└─ Build feature: product search
  ↓
SUCCESS CHECKPOINT
✓ Can build production features safely
✓ Can design secure systems
✓ Can deploy with confidence
✓ Can scale for real users
  ↓
Advanced Path (2 days, 16-20h)
├─ Master source code (read every line)
├─ Optimize for performance (25x speedup)
├─ Implement tool chaining
├─ Add conditional tool logic
└─ Implement fallback strategies
  ↓
MASTERY
✓ Can architect new systems from scratch
✓ Can optimize for scale & performance
✓ Can mentor and teach others
✓ Can lead technical initiatives
```

---

## Time Investment Summary

| Path | Duration | Hours | Focus | Next Step |
|------|----------|-------|-------|-----------|
| Beginner | 5 days | 40-50 | Fundamentals | Intermediate |
| Intermediate | 15 days | 38-41 | Production-ready | Advanced |
| Advanced | 2 days | 16-20 | Mastery & patterns | Build systems |
| **Total** | **22 days** | **90-110** | **Complete system mastery** | Lead teams |

---

## Key Concepts to Master (8 Core)

After all three paths, you must understand:

1. **5-Layer Architecture** - How everything fits together
2. **BEGIN IMMEDIATE** - Prevent race conditions
3. **bcrypt + UUID4** - Secure authentication
4. **Tool System** - JSON schema → Pydantic → Python
5. **Agent Loop** - Message history & reasoning
6. **Transactions** - ACID guarantees
7. **Testing Pyramid** - 60% unit, 30% integration, 10% E2E
8. **Threat Modeling** - STRIDE framework

Master these 8 → Master ShopBot

---

## How to Use This Architecture

### Single Path (5 days)
1. Open `Beginner_Path/ARCHITECTURE_5DAY.md`
2. Follow day-by-day schedule
3. Read compact module summaries
4. Do every exercise
5. Complete capstone

### Two Paths (20 days)
1. Complete Beginner Path (5 days)
2. Open `Intermediate_Path/ARCHITECTURE_INTERMEDIATE.md`
3. Follow 15-day schedule
4. Review Beginner concepts (Days 1-8)
5. Learn new concepts (Days 9-15)
6. Complete feature implementation

### Three Paths (22 days)
1. Complete Beginner Path (5 days)
2. Complete Intermediate Path (15 days)
3. Open `Advanced_Path/ARCHITECTURE_ADVANCED_2DAY.md`
4. Deep source code analysis (Day 1)
5. Performance optimization + advanced patterns (Day 2)

---

## Success Criteria by Path

### Beginner (After 5 days)
- [ ] Explain 5-layer architecture
- [ ] Understand BEGIN IMMEDIATE and race prevention
- [ ] Trace complete order flow
- [ ] Write unit, integration, E2E tests
- [ ] Identify common bugs
- [ ] Build working capstone project

### Intermediate (After 15 days)
- [ ] Understand technology trade-offs
- [ ] Manage configuration per environment
- [ ] Apply STRIDE threat modeling
- [ ] Know OWASP Top 10 mitigations
- [ ] Deploy safely with migrations
- [ ] Understand scaling strategies
- [ ] Build production-ready feature

### Advanced (After 2 days)
- [ ] Read and explain entire codebase
- [ ] Implement performance optimizations (25x speedup)
- [ ] Design tool chaining
- [ ] Implement conditional tool logic
- [ ] Add fallback strategies
- [ ] Design new systems from scratch

---

## Additional Resources

### In This Repository
- **CompleteBook/** - Full 71-lesson textbook (deep reference)
- **CLAUDE.md** - Project engineering constitution
- **shopbot/** - Source code to read and learn from

### External Resources
- OpenAI API documentation
- OpenRouter documentation
- SQLite documentation
- Python 3.12 documentation

---

## Recommendations

**Best approach:** Do all three paths sequentially
- **Why:** Each builds on previous
- **Time:** 22 days intensive
- **Outcome:** Complete mastery

**Fast track (5 days):** Beginner Path only
- **For:** Quick fundamentals
- **Outcome:** Understand architecture, not production-ready

**Production focus (15 days):** Beginner + Intermediate
- **For:** Building real features
- **Outcome:** Production-ready feature development

**Master's path (22 days):** All three
- **For:** Architects and leaders
- **Outcome:** Can design and scale new systems

---

## Getting Started Today

### Right Now (5 minutes)
1. Pick your path above
2. Open the corresponding `ARCHITECTURE_*.md` file

### In Your Path (5 days, 15 days, or 2 days)
1. Follow the schedule exactly
2. Read module summaries
3. Do every exercise
4. Write code, not just read
5. Test everything

### After Your Path
- Review success criteria
- Check off all boxes
- Move to next path OR build something new

---

**Choose your path. Start today. Master ShopBot.** 🚀
