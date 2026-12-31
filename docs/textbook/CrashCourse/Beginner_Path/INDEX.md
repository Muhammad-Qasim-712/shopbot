# Beginner Crash Course Path (5-Day Intensive)

**Duration:** 40-50 hours (8-10 hours/day for 5 days)  
**Goal:** Complete mastery of ShopBot fundamentals  
**Target:** Intermediate Python developers (1+ years)

**📌 START HERE:** Read [ARCHITECTURE_5DAY.md](ARCHITECTURE_5DAY.md) for your complete day-by-day schedule

**📚 THEN READ:** The module summaries in this folder (module_0_setup.md → module_11_security.md)

---

## Learning Path Overview

This is the **5-day intensive crash course**. You'll learn how to **read, understand, and write tests** for ShopBot in just 5 days. Master the 5-layer architecture, understand how orders are placed safely, and see how LLMs integrate with Python code.

**Important:** Read `ARCHITECTURE_5DAY.md` in this folder for your hour-by-hour schedule.

---

## 11 Modules, 57 Lessons (Beginner Core)

### Module 0: Foundations & Setup (7 lessons, 1 hour)

**Goal:** Get ShopBot running locally

Start here: `../../../CompleteBook/module_0/lesson_0_1.md`

**Lessons:**
- 0.1: Project Overview & Goals
- 0.2: Environment Setup
- 0.3: Project Directory Structure
- 0.4: Running the Application
- 0.5: Development Tools Overview
- 0.6: Reading the Codebase
- 0.7: Getting Help & Documentation

**What You'll Learn:**
- How to set up Python environment
- How to run ShopBot
- Project file organization
- Development workflow

**Estimated Time:** 1 hour

---

### Module 1: Architecture & Mental Models (5 lessons, 2 hours)

**Goal:** Understand the 5-layer model

Start here: `../../../CompleteBook/module_1/lesson_1_1.md`

**Lessons:**
- 1.1: Layered Architecture Overview
- 1.2: The Five Absolute Layering Rules
- 1.3: Separation of Concerns
- 1.4: Data Flow Through Layers
- 1.5: Design Decision Rationale

**What You'll Learn:**
- Why layers matter
- Data flow from UI to database
- How to keep layers isolated
- Why this prevents bugs

**Estimated Time:** 2 hours

**Critical Concept:** No layer imports from above. Service never imports UI.

---

### Module 4: Database Layer (8 lessons, 3 hours)

**Goal:** Understand SQLite, transactions, and race conditions

Start here: `../../../CompleteBook/module_4/lesson_4_1.md`

**Lessons:**
- 4.1: SQLite Basics & Schema Design
- 4.2: Connection Management & WAL Mode
- 4.3: Raw SQL Queries & Parameterization
- 4.4: Transactions & ACID
- 4.5: Concurrent Access & Locks
- 4.6: Indexes & Query Optimization
- 4.7: Error Handling & Rollback
- 4.8: Data Migration Patterns

**What You'll Learn:**
- SQLite fundamentals
- Why parameterized queries prevent SQL injection
- How BEGIN IMMEDIATE prevents overselling
- How transactions guarantee data consistency
- Why connections need cleanup

**Estimated Time:** 3 hours

**Critical Concept:** `BEGIN IMMEDIATE` locks database, ensuring only one transaction at a time can modify data. This prevents race conditions.

---

### Module 5: Authentication & Sessions (6 lessons, 2.5 hours)

**Goal:** Understand how users log in and stay logged in

Start here: `../../../CompleteBook/module_5/lesson_5_1.md`

**Lessons:**
- 5.1: User Registration & Password Hashing
- 5.2: Login & Session Creation
- 5.3: Session Validation & Expiry
- 5.4: Token Storage & Retrieval
- 5.5: Logout & Session Cleanup
- 5.6: Security Best Practices

**What You'll Learn:**
- How bcrypt makes passwords unrecoverable
- How UUID4 tokens are cryptographically random
- Why sessions expire after 24 hours
- How to validate sessions on every operation
- Why never log passwords or tokens

**Estimated Time:** 2.5 hours

**Critical Concept:** Session validation is a guard on EVERY operation. If token is invalid, operation fails immediately.

---

### Module 6: Business Logic (5 lessons, 2 hours)

**Goal:** Understand order placement and inventory

Start here: `../../../CompleteBook/module_6/lesson_6_1.md`

**Lessons:**
- 6.1: Business Logic Overview
- 6.2: Service Functions & Dependency Injection
- 6.3: Order Management Flow
- 6.4: Product Catalog & Inventory
- 6.5: Error Handling in Services

**What You'll Learn:**
- How services separate business logic from I/O
- How to prevent overselling with transactions
- How to design service functions
- How to return error dicts instead of exceptions
- Why dependency injection makes testing possible

**Estimated Time:** 2 hours

**Critical Concept:** Services never do I/O. Database calls happen in Layer 1, logic lives in Layer 2.

---

### Module 7: LLM Integration & Tools (5 lessons, 2 hours)

**Goal:** Understand how LLMs call Python functions

Start here: `../../../CompleteBook/module_7/lesson_7_1.md`

**Lessons:**
- 7.1: Tool System Overview
- 7.2: Defining Tool Functions & JSON Schema
- 7.3: Tool Input Validation with Pydantic
- 7.4: Tool Execution & Error Handling
- 7.5: Building Custom Tools

**What You'll Learn:**
- Why JSON schema tells LLM what tools exist
- How Pydantic validates LLM-provided arguments
- How tool dispatcher routes to right function
- How to wrap services with tools
- How errors get returned to LLM

**Estimated Time:** 2 hours

**Critical Concept:** Tool = JSON schema + Pydantic model + Python function. Validates input BEFORE executing.

---

### Module 8: Agentic Loop (4 lessons, 2 hours)

**Goal:** Understand how LLM reasons over multiple steps

Start here: `../../../CompleteBook/module_8/lesson_8_1.md`

**Lessons:**
- 8.1: Agentic Loop Overview
- 8.2: Message History & Context Management
- 8.3: Tool Calling Loop
- 8.4: Context Window & Token Limits

**What You'll Learn:**
- Why agentic loop is a simple while True loop
- How messages array accumulates conversation history
- How tool results get added back to messages
- How LLM decides to call tools or return response
- Why context window matters

**Estimated Time:** 2 hours

**Critical Concept:** Loop continues WHILE finish_reason == "tool_calls". Exits when finish_reason == "end_turn".

---

### Module 9: User Interfaces (4 lessons, 1.5 hours)

**Goal:** Understand how users interact with ShopBot

Start here: `../../../CompleteBook/module_9/lesson_9_1.md`

**Lessons:**
- 9.1: CLI User Interface (Click)
- 9.2: Web User Interface (FastAPI)
- 9.3: Shared Business Logic Across Interfaces
- 9.4: Interface Testing Patterns

**What You'll Learn:**
- How Click creates CLI commands
- How FastAPI handles HTTP requests
- Why same service works for both CLI and Web
- How to test interfaces without testing business logic

**Estimated Time:** 1.5 hours

**Critical Concept:** UI layer is thin. Same service functions work for CLI and Web.

---

### Module 10: Design Patterns (5 lessons, 2 hours)

**Goal:** Understand common patterns used in ShopBot

Start here: `../../../CompleteBook/module_10/lesson_10_1.md`

**Lessons:**
- 10.1: Creational Patterns (Singleton, Factory)
- 10.2: Structural Patterns (Decorator, Adapter)
- 10.3: Behavioral Patterns (Observer, Strategy)
- 10.4: Pattern Anti-Patterns
- 10.5: Choosing Patterns for Your Project

**What You'll Learn:**
- Singleton: One connection pool
- Factory: Tool dispatcher
- Decorator: Tool validation wrapper
- Adapter: Same logic for CLI & Web
- When NOT to use patterns

**Estimated Time:** 2 hours

**Critical Concept:** Patterns solve real problems. Use only when needed.

---

### Module 12: Testing Strategies (5 lessons, 2 hours)

**Goal:** Write tests that actually work

Start here: `../../../CompleteBook/module_12/lesson_12_1.md`

**Lessons:**
- 12.1: Test Coverage & Strategies
- 12.2: Unit Testing Patterns
- 12.3: Integration Testing
- 12.4: End-to-End Testing
- 12.5: Test Organization & Best Practices

**What You'll Learn:**
- Why 80% coverage is target, 100% for critical paths
- How to mock externals, test real logic
- How to use fixtures to avoid duplication
- How to test race conditions
- How to organize test files

**Estimated Time:** 2 hours

**Critical Concept:** Mock at I/O boundaries. Test real code, not mocks.

---

### Module 13: Debugging & Common Mistakes (4 lessons, 1.5 hours)

**Goal:** Find and fix bugs efficiently

Start here: `../../../CompleteBook/module_13/lesson_13_1.md`

**Lessons:**
- 13.1: Debugging Tools & Techniques
- 13.2: Common ShopBot Mistakes
- 13.3: Error Messages & Diagnosis
- 13.4: Prevention Patterns

**What You'll Learn:**
- How to use pdb debugger
- Common mistakes: missing validation, race conditions, no rollback
- How to read stack traces
- How type hints catch errors early
- Prevention via testing

**Estimated Time:** 1.5 hours

**Critical Concept:** Best bugs are prevented. Second best are caught by tests. Last resort: debugging.

---

## Study Plan: 8 Days x 3 Hours

**Day 1 (3 hours):**
- Module 0: Setup (1 hour)
- Module 1: Architecture (2 hours)
- **Action:** Run ShopBot, understand layers

**Day 2 (3 hours):**
- Module 4 Lessons 1-4: Database, SQL, transactions (3 hours)
- **Action:** Write SQL query, understand BEGIN IMMEDIATE

**Day 3 (3 hours):**
- Module 4 Lessons 5-8: Locking, errors, migration (3 hours)
- **Action:** Trace race condition scenario

**Day 4 (3 hours):**
- Module 5: Authentication (2.5 hours)
- Module 6 Lesson 1: Orders overview (0.5 hours)
- **Action:** Trace login flow, understand bcrypt

**Day 5 (3 hours):**
- Module 6 Lessons 2-5: Orders, inventory, errors (2.5 hours)
- Module 7 Lesson 1: Tools overview (0.5 hours)
- **Action:** Understand order placement end-to-end

**Day 6 (3 hours):**
- Module 7 Lessons 2-5: Tools, dispatch, validation (2.5 hours)
- Module 8 Lesson 1: Agent loop (0.5 hours)
- **Action:** Understand how LLM calls place_order

**Day 7 (3 hours):**
- Module 8 Lessons 2-4: Messages, loop, context (1.5 hours)
- Module 9: Interfaces (1.5 hours)
- **Action:** Run CLI and understand interface layer

**Day 8 (3 hours):**
- Module 10: Patterns (1 hour)
- Module 12: Testing (1 hour)
- Module 13: Debugging (1 hour)
- **Action:** Write a test, run debugger

**Total: 24 hours of focused learning**

---

## Success Criteria

After completing Beginner Path, you should be able to:

- [ ] Set up and run ShopBot locally
- [ ] Explain the 5-layer architecture
- [ ] Trace order placement from CLI to database
- [ ] Understand why BEGIN IMMEDIATE prevents overselling
- [ ] Explain bcrypt, UUID4 tokens, session validation
- [ ] Write unit tests with mocks
- [ ] Write integration tests with real database
- [ ] Understand tool system and agent loop
- [ ] Read ShopBot source code and understand it
- [ ] Identify common bugs and their fixes

If you can do all 10, you're ready for **Intermediate Path**.

---

## What's Next?

**After Beginner Path:**
- Read `../Intermediate_Path/INDEX.md` to add security, configuration, and production knowledge
- Or read `../../../CompleteBook/module_11/lesson_11_1.md` to deepen security understanding

**Want to build something?**
- Start with small feature: Add a new tool that validates input differently
- Write tests first (TDD)
- Trace through all layers

---

**Path Created:** 2026-07-14  
**Status:** Ready for intensive learning  
**Estimated Completion:** 8 days at 3 hours/day
