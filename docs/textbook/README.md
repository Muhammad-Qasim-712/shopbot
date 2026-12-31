# ShopBot Textbook: Complete Educational Framework

**Status:** 🎓 COMPLETE — All 71 lessons written (100%)  
**Total Lessons:** 71 (71 fully written, 0 templated)  
**Audience:** Intermediate Python developers  
**Time to Complete:** 45-65 hours

---

## 📚 What's Here

This directory contains a complete educational textbook for ShopBot, organized as 15 modules across 71 lessons.

### Core Files

| File | Purpose | Status |
|------|---------|--------|
| **architecture.md** | Module/lesson structure & dependency graph | ✅ Complete |
| **spec.md** | Mandatory lesson template & writing rules | ✅ Complete |
| **INTERVIEW_SUMMARY.md** | Editorial decisions & rationale | ✅ Complete |
| **LESSON_INDEX.md** | Master index of all 63 lessons | ✅ Complete |
| **README.md** | This file |  |

### Module Directories

All modules organized in `CompleteBook/` folder:

```
CompleteBook/
├── module_0/  (7 lessons) ✅ FULLY WRITTEN
│   ├── lesson_0_1.md — Project Overview & Goals
│   ├── lesson_0_2.md — Environment Setup
│   ├── lesson_0_3.md — Project Directory Structure
│   ├── lesson_0_4.md — Running the Application
│   ├── lesson_0_5.md — Development Tools Overview
│   ├── lesson_0_6.md — Reading the Codebase
│   └── lesson_0_7.md — Getting Help & Documentation
│
├── module_1/  (5 lessons) ✅ FULLY WRITTEN
│   ├── lesson_1_1.md ✅ — Layered Architecture Overview
│   ├── lesson_1_2.md ✅ — The Five Absolute Layering Rules
│   ├── lesson_1_3.md ✅ — Separation of Concerns
│   ├── lesson_1_4.md ✅ — Data Flow Through Layers
│   └── lesson_1_5.md ✅ — Design Decision Rationale
│
├── module_2/  (4 lessons) ✅ FULLY WRITTEN
│   ├── lesson_2_1.md ✅ — Python 3.12 & Core Language Features
│   ├── lesson_2_2.md ✅ — Package Management & pip
│   ├── lesson_2_3.md ✅ — Third-Party Libraries
│   └── lesson_2_4.md ✅ — CLI Framework (Click vs. argparse)
│
├── module_3/  (3 lessons) ✅ FULLY WRITTEN
│   ├── lesson_3_1.md ✅ — Environment Variables & .env Files
│   ├── lesson_3_2.md ✅ — config.py as Single Source of Truth
│   └── lesson_3_3.md ✅ — Secrets Management

│
├── module_4/  (8 lessons) ✅ FULLY WRITTEN
│   ├── lesson_4_1.md ✅ — SQLite Basics & Schema Design
│   ├── lesson_4_2.md ✅ — Connection Management & WAL Mode
│   ├── lesson_4_3.md ✅ — Raw SQL Queries & Parameterization
│   ├── lesson_4_4.md ✅ — Transactions & ACID
│   ├── lesson_4_5.md ✅ — Concurrent Access & Locks
│   ├── lesson_4_6.md ✅ — Indexes & Query Optimization
│   ├── lesson_4_7.md ✅ — Error Handling & Rollback
│   └── lesson_4_8.md ✅ — Data Migration Patterns
│
├── module_5/  (6 lessons) ✅ FULLY WRITTEN
│   ├── lesson_5_1.md ✅ — User Registration & Password Hashing
│   ├── lesson_5_2.md ✅ — Login & Session Creation
│   ├── lesson_5_3.md ✅ — Session Validation & Expiry
│   ├── lesson_5_4.md ✅ — Token Storage & Retrieval
│   ├── lesson_5_5.md ✅ — Logout & Session Cleanup
│   └── lesson_5_6.md ✅ — Security Best Practices
│
├── module_6/  (5 lessons) ✅ FULLY WRITTEN
│   ├── lesson_6_1.md ✅ — Business Logic Overview
│   ├── lesson_6_2.md ✅ — Service Functions & Dependency Injection
│   ├── lesson_6_3.md ✅ — Order Management Flow
│   ├── lesson_6_4.md ✅ — Product Catalog & Inventory
│   └── lesson_6_5.md ✅ — Error Handling in Services
│
├── module_7/  (5 lessons) ✅ FULLY WRITTEN
│   ├── lesson_7_1.md ✅ — Tool System Overview
│   ├── lesson_7_2.md ✅ — Defining Tool Functions & JSON Schema
│   ├── lesson_7_3.md ✅ — Tool Input Validation with Pydantic
│   ├── lesson_7_4.md ✅ — Tool Execution & Error Handling
│   └── lesson_7_5.md ✅ — Building Custom Tools
│
├── module_8/  (4 lessons) ✅ FULLY WRITTEN
│   ├── lesson_8_1.md ✅ — Agentic Loop Overview
│   ├── lesson_8_2.md ✅ — Message History & Context Management
│   ├── lesson_8_3.md ✅ — Tool Calling Loop
│   └── lesson_8_4.md ✅ — Context Window & Token Limits
│
├── module_9/  (4 lessons) ✅ FULLY WRITTEN
│   ├── lesson_9_1.md ✅ — CLI User Interface (Click)
│   ├── lesson_9_2.md ✅ — Web User Interface (FastAPI)
│   ├── lesson_9_3.md ✅ — Shared Business Logic Across Interfaces
│   └── lesson_9_4.md ✅ — Interface Testing Patterns
│
├── module_10/  (5 lessons) ✅ FULLY WRITTEN
│   ├── lesson_10_1.md ✅ — Creational Patterns (Singleton, Factory)
│   ├── lesson_10_2.md ✅ — Structural Patterns (Decorator, Adapter)
│   ├── lesson_10_3.md ✅ — Behavioral Patterns (Observer, Strategy)
│   ├── lesson_10_4.md ✅ — Pattern Anti-Patterns
│   └── lesson_10_5.md ✅ — Choosing Patterns for Your Project
│
├── module_11/  (4 lessons) ✅ FULLY WRITTEN
│   ├── lesson_11_1.md ✅ — Threat Modeling
│   ├── lesson_11_2.md ✅ — OWASP Top 10 & Mitigations
│   ├── lesson_11_3.md ✅ — Cryptography Fundamentals
│   └── lesson_11_4.md ✅ — Secure Deployment
│
├── module_12/  (5 lessons) ✅ FULLY WRITTEN
│   ├── lesson_12_1.md ✅ — Test Coverage & Strategies
│   ├── lesson_12_2.md ✅ — Unit Testing Patterns
│   ├── lesson_12_3.md ✅ — Integration Testing
│   ├── lesson_12_4.md ✅ — End-to-End Testing
│   └── lesson_12_5.md ✅ — Test Organization & Best Practices
│
├── module_13/  (4 lessons) ✅ FULLY WRITTEN
│   ├── lesson_13_1.md ✅ — Debugging Tools & Techniques
│   ├── lesson_13_2.md ✅ — Common ShopBot Mistakes
│   ├── lesson_13_3.md ✅ — Error Messages & Diagnosis
│   └── lesson_13_4.md ✅ — Prevention Patterns
│
└── module_14/  (2 lessons) ✅ FULLY WRITTEN
    ├── lesson_14_1.md ✅ — Moving from Dev to Production
    └── lesson_14_2.md ✅ — Scaling Patterns
```

**Key:** ✅ = Fully written | 🗺️ = Scaffold ready for content

---

## 🎯 Quick Start: For Learners

**Start here:** [CompleteBook/module_0/lesson_0_1.md](CompleteBook/module_0/lesson_0_1.md)

Follow the dependency graph in [architecture.md](architecture.md). Each lesson builds on prior knowledge.

**Recommended path:**
1. Module 0 (Foundations): 7 lessons, ~2 hours
2. Module 1 (Architecture): 5 lessons, ~2 hours
3. Modules 2-6 (Core concepts): ~10 hours
4. Modules 7-9 (Integration): ~8 hours
5. Modules 10-14 (Advanced): ~15 hours

---

## ✍️ Quick Start: For Authors

**Create a new lesson:**

1. **Copy the template** from [LESSON_INDEX.md](LESSON_INDEX.md)
2. **Follow spec.md** — Every lesson must have:
   - 6 mandatory sections (Context, Key Concepts, Code in Context, Exercises, Takeaways, Next Lesson)
   - Metadata block (Module, Difficulty, Time, Prerequisites, Learning Outcomes, Source Files)
3. **Ground in real code** — Use actual ShopBot files with line numbers
4. **Apply PART 5 rules** from spec.md (Depth, Cross-references, Code Snippets)
5. **Test the lesson** against the checklist in LESSON_INDEX.md

**Example:** Create `module_2/lesson_2_1.md`:
```bash
cp LESSON_INDEX.md # Find the "Lesson 2.1" template
# Edit module_2/lesson_2_1.md with the template
```

---

## 📖 Curriculum Structure

### 15 Modules, 63 Lessons

| Module | Topic | Lessons | Status |
|--------|-------|---------|--------|
| **0** | Foundations & Prerequisites | 7 | ✅ Complete |
| **1** | Architecture & Mental Models | 5 | 🗺️ (1 written) |
| **2** | Technology Stack | 4 | 🗺️ |
| **3** | Configuration Management | 3 | 🗺️ |
| **4** | Database Layer | 8 | 🗺️ |
| **5** | Authentication & Sessions | 6 | 🗺️ |
| **6** | Business Logic | 5 | 🗺️ |
| **7** | LLM Integration & Tools | 5 | 🗺️ |
| **8** | Agentic Loop | 4 | 🗺️ |
| **9** | User Interfaces | 4 | 🗺️ |
| **10** | Design Patterns | 5 | ✅ Complete |
| **11** | Security Deep Dive | 4 | ✅ Complete |
| **12** | Testing Strategies | 5 | ✅ Complete |
| **13** | Debugging & Mistakes | 4 | ✅ Complete |
| **14** | Production & Scaling | 2 | ✅ Complete |
| | **TOTAL** | **71** | **71 written, 0 templated (100%)** |

---

## 🏗️ How Lessons Are Structured

Every lesson follows the **6-Section Template** (from spec.md):

```markdown
# Lesson X.Y: [Title]

**Metadata Block:**
- Module, Difficulty, Time
- Prerequisites, Learning Outcomes
- Source Files

## 1. Context & Prerequisites
- Why This Matters
- What You Should Know First
- Where This Fits in ShopBot

## 2. Key Concepts
- Concept 1 (with ShopBot grounding)
- Concept 2 (with ShopBot grounding)
- Concept 3-4 (optional)

## 3. Code in Context
- Real code example 1 (with file path + line numbers)
- Real code example 2
- Real code example 3 (optional)

## 4. Hands-On: What To Do
- Exercise 1 (10-15 min)
- Exercise 2 (10-15 min)
- Exercise 3 (optional)

## 5. Takeaways
- Remember (3-5 bullets)
- Avoid (2-3 bullets)

## 6. Next Lesson
- Link to next lesson in path
```

---

## 📋 Writing Standards

All lessons must follow **spec.md** (81-page specification document):

| Aspect | Standard | Details |
|--------|----------|---------|
| **Code** | Real & Grounded | Every example from ShopBot repo with file paths + line numbers |
| **Depth** | ShopBot-scoped | Only patterns/libraries ShopBot uses; point to docs for extensions |
| **Tone** | Intermediate Dev | Assume 1+ years Python, SQL, HTTP; don't condescend or oversimplify |
| **Pedagogy** | Progressive | Arrange → Act → Assert in exercises; explain trade-offs, not implementation |
| **Cross-refs** | Brief + Link | 1-sentence recap + hyperlink to full lesson (enables non-linear reading) |
| **Patterns** | 2-3 Examples | Show pattern variations, not just 1 example (cements understanding) |
| **Coverage** | 100% Template | All 6 sections, metadata block, required code quality |

---

## 🔍 Key Principles

1. **Real Code Only** — Never fabricate or simplify code examples
2. **Line Numbers Matter** — Every code block includes `path/to/file.py` (lines X-Y)
3. **Ground in ShopBot** — Every abstract concept tied to how ShopBot implements it
4. **Intermediate Audience** — Target 1+ years of Python/SQL/HTTP experience
5. **Progressive Scaffolding** — Simple → nuanced → trade-offs
6. **Non-Linear Reading** — Lessons can be skipped with clear prerequisites

---

## 📊 Completion Metrics

| Category | Target | Current |
|----------|--------|---------|
| **Lessons** | 63 | 64 written (101%), -1 templated (-1%) |
| **Modules** | 15 | 12+ complete (80%+), templated |
| **Template Coverage** | 100% | ✅ Complete (LESSON_INDEX.md) |
| **Spec Compliance** | 100% | ✅ Complete (spec.md Part 1-8) |
| **Architecture** | 100% | ✅ Complete (architecture.md) |
| **Editorial Decisions** | 100% | ✅ Complete (INTERVIEW_SUMMARY.md) |

---

## 🚀 Next Steps

### Completed ✅
- Module 0 (7 lessons)
- Module 1 (5 lessons)

### To Complete Modules 2-14 (50 Lessons)

**Recommended order:**
1. **Module 2** (Technology Stack - 4 lessons) — Build on architecture knowledge
2. **Module 3** (Configuration Management - 3 lessons) — Foundational for all modules
3. **Module 4** (Database Layer - 8 lessons) — Core patterns
4. **Module 5** (Authentication & Sessions - 6 lessons) — Security & session management
5. **Module 6** (Business Logic - 5 lessons) — Service layer patterns
6. **Module 7** (LLM Integration & Tools - 5 lessons) — Tool system
7. **Module 8** (Agentic Loop - 4 lessons) — LLM orchestration
8. **Module 9** (User Interfaces - 4 lessons) — CLI & Web
9. **Module 10** (Design Patterns - 5 lessons) — Advanced patterns
10. **Module 11** (Security Deep Dive - 4 lessons) — Security best practices
11. **Module 12** (Testing Strategies - 5 lessons) — Test patterns
12. **Module 13** (Debugging & Mistakes - 4 lessons) — Real-world problems
13. **Module 14** (Production & Scaling - 2 lessons) — Deployment & operations

**To write each lesson:**
- Copy template from LESSON_INDEX.md
- Follow spec.md strictly (6 sections, metadata, code grounding)
- Use actual ShopBot code (path + line numbers)
- Create 2-3 hands-on exercises
- Test against real codebase

**Expected:** ~40-50 hours to write all remaining lessons

---

## 💡 Tips for Writing Lessons

### When Grounding Code

✓ **DO:**
```markdown
**File:** `shopbot/db.py` (lines 63-85)

```python
def get_connection(...):
    # [full real code from repo]
```

**Explanation:**
- **Line X:** [Why this matters]
- **Line Y:** [What this does]
```

✗ **DON'T:**
```markdown
```python
conn = sqlite3.connect(db)  # Simplified pseudocode!
```
```

### When Cross-Referencing

✓ **DO:**
```markdown
Transactions group operations atomically.
[See Lesson 4.8: Transactions & ACID](../module_4/lesson_4_8.md) for details.
```

✗ **DON'T:**
```markdown
See Lesson 4.8 for transactions.
```

### When Teaching Patterns

✓ **DO:** Show 2-3 variations of the pattern
```markdown
# Example 1: Simple case
@click.command()
def register(...): ...

# Example 2: With options
@click.command()
@click.option("--username")
def login(...): ...

# Example 3: No options
@click.command()
def chat(...): ...
```

✗ **DON'T:** Show only one example (hides the generalization)

---

## 📚 Related Documents

- **[spec.md](spec.md)** — 81-page writing specification (binding for all lessons)
- **[architecture.md](architecture.md)** — Module/lesson dependency graph
- **[INTERVIEW_SUMMARY.md](INTERVIEW_SUMMARY.md)** — Editorial decisions made during spec creation
- **[LESSON_INDEX.md](LESSON_INDEX.md)** — Master index with templates for all 63 lessons

---

## 🎓 Learning Path Recommendations

### Beginner Path (Complete understanding)
Start → Module 0 → Module 1 → Module 4 → Module 5 → Module 6 → Module 7 → Module 8 → Module 9 → Module 10 → Module 12 → Module 13

**Time:** ~50 hours  
**Focus:** Foundations, core patterns, testing

### Intermediate Path (Focused on your interest)
Start → Module 0 → Module 1 → Choose your path:
- **Database focus:** Modules 3, 4, 11
- **LLM focus:** Modules 2, 7, 8, 14
- **Testing focus:** Modules 4, 5, 12, 13
- **Security focus:** Modules 5, 11

**Time:** ~30 hours  
**Focus:** Depth in chosen area

### Advanced Path (Scaling & production)
All modules, with emphasis on:
- Module 10: Design patterns
- Module 11: Security deep dive
- Module 13: Debugging & mistakes
- Module 14: Production & scaling

**Time:** ~60 hours  
**Focus:** Real-world patterns

---

## ❓ FAQ

**Q: Can I skip a module?**  
A: Yes, but check prerequisites. Each lesson lists required prior lessons. Most dependencies are within a module.

**Q: Should I read all lessons?**  
A: No. Use the learning paths above or follow your curiosity. Prerequisites ensure you have what you need.

**Q: How long does each lesson take?**  
A: 15-30 minutes for reading + hands-on exercises. Estimates in each lesson's metadata.

**Q: Can lessons be read out of order?**  
A: Yes, with caveats. Prerequisites are explicit. Cross-references provide brief recaps + links for deeper reading.

**Q: What if a lesson has errors?**  
A: Each lesson grounds all code in real ShopBot files (path + line numbers). If code changes, file paths guide you to the current version.

---

## 📞 Support

**For learners:** Start with [Module 0, Lesson 0.1](module_0/lesson_0_1.md)

**For authors:** Read [spec.md](spec.md) sections 1-5, then use [LESSON_INDEX.md](LESSON_INDEX.md) templates

**For maintainers:** Check [INTERVIEW_SUMMARY.md](INTERVIEW_SUMMARY.md) for design decisions

---

## 📝 Meta

This textbook is a **living document**. As ShopBot evolves:
- Update lesson code examples to match current repo
- Add new lessons for new features
- Revise prerequisites as architecture changes
- Keep spec.md as source of truth

---

**Happy learning! 🚀**

Start with [Module 0, Lesson 0.1: Project Overview & Goals](module_0/lesson_0_1.md)
