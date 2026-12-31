# ShopBot Textbook: Complete Lesson Index & Template

**Purpose:** Master index of all 63 lessons with skeleton templates following spec.md.

**Status:** 
- ✅ Module 0: Fully written (7/7 lessons)
- ✅ Module 1: Lesson 1.1 written, 1.2-1.5 templated
- 🗺️ Modules 2-14: Templated structure ready for content

**Total Lessons:** 63 across 15 modules

---

## MODULE 0: FOUNDATIONS & PREREQUISITES (7/7 COMPLETE)

✅ [Lesson 0.1: Project Overview & Goals](CompleteBook/module_0/lesson_0_1.md)
✅ [Lesson 0.2: Environment Setup](CompleteBook/module_0/lesson_0_2.md)
✅ [Lesson 0.3: Project Directory Structure](CompleteBook/module_0/lesson_0_3.md)
✅ [Lesson 0.4: Running the Application](CompleteBook/module_0/lesson_0_4.md)
✅ [Lesson 0.5: Development Tools Overview](CompleteBook/module_0/lesson_0_5.md)
✅ [Lesson 0.6: Reading the Codebase](CompleteBook/module_0/lesson_0_6.md)
✅ [Lesson 0.7: Getting Help & Documentation](CompleteBook/module_0/lesson_0_7.md)

**Objective:** Setup, orientation, and navigation skills.

---

## MODULE 1: ARCHITECTURE & MENTAL MODELS (5 LESSONS)

✅ [Lesson 1.1: Layered Architecture Overview](CompleteBook/module_1/lesson_1_1.md) — Core 5-layer model

**TEMPLATE - Lesson 1.2: The Five Absolute Layering Rules**
```markdown
# Lesson 1.2: The Five Absolute Layering Rules

**Module:** 1 — Architecture & Mental Models  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 1.1  
**Learning Outcomes:**
- Understand each of the 5 rules and why it matters
- Recognize violations in code
- Apply rules to design decisions

**Source Files:** `CLAUDE.md` (Section 3.1), all shopbot/*.py files

## Context & Prerequisites
## Key Concepts
- Concept 1: Services never import IO modules
- Concept 2: DB layer never imports services
- Concept 3: All config reads from config.py only
- Concept 4: agent.py is the only LLM-coupled module
- Concept 5: tools.py wraps services with validation

## Code in Context
[Real code examples showing each rule]

## Hands-On: What To Do
- Exercise 1: Find rules in source code
- Exercise 2: Spot violations
- Exercise 3: Apply to design

## Takeaways
```

**TEMPLATE - Lesson 1.3: Separation of Concerns**
```markdown
# Lesson 1.3: Separation of Concerns

**Prerequisites:** Lesson 1.1, 1.2  
**Topics:**
- Why mixing concerns creates bugs
- How ShopBot separates: IO, orchestration, business logic, data
- Testability benefit
- Reusability benefit
- Maintainability benefit
```

**TEMPLATE - Lesson 1.4: Data Flow Through Layers**
```markdown
# Lesson 1.4: Data Flow Through Layers

**Prerequisites:** Lesson 1.1, 1.3  
**Topics:**
- Step-by-step trace of user action
- Example: user places order (input → output)
- Request-response pattern
- Error handling at each layer
```

**TEMPLATE - Lesson 1.5: Design Decision Rationale**
```markdown
# Lesson 1.5: Design Decision Rationale

**Prerequisites:** Lesson 1.1-1.4  
**Topics:**
- Why SQLite instead of PostgreSQL?
- Why manual agentic loop instead of LangChain?
- Why OpenRouter instead of direct OpenAI?
- Why bcrypt for passwords?
- Why UUID4 for tokens?
```

---

## MODULE 2: TECHNOLOGY STACK & LIBRARIES (4 LESSONS)

**TEMPLATE - Lesson 2.1: Core Runtime & Storage**
- Python 3.12 features
- SQLite3 (stdlib, no server)
- WAL mode for concurrency
- Row factory for dict-like access

**TEMPLATE - Lesson 2.2: Security & Validation Libraries**
- Bcrypt (password hashing)
- UUID (token generation)
- Pydantic (declarative validation)
- Field validators (constraints)

**TEMPLATE - Lesson 2.3: Web & API Libraries**
- Click (CLI framework)
- FastAPI (async handlers, middleware, CORS)
- Uvicorn (ASGI server)
- OpenAI SDK (chat completions, tool calling)

**TEMPLATE - Lesson 2.4: Development Tools**
- Black (formatter)
- Flake8 (linter)
- Mypy (type checker)
- Pytest (test runner)
- Pytest-cov (coverage)

---

## MODULE 3: CONFIGURATION MANAGEMENT (3 LESSONS)

**TEMPLATE - Lesson 3.1: Configuration as Code**
- Single source of truth principle
- Environment-driven deployment
- Why no os.environ elsewhere

**TEMPLATE - Lesson 3.2: Required vs. Optional Settings**
- _get_required() function
- _get_optional() with defaults
- All config exports

**TEMPLATE - Lesson 3.3: Configuration in Tests & Production**
- Test overrides
- Local development defaults
- Production config patterns

---

## MODULE 4: DATABASE LAYER (8 LESSONS)

**TEMPLATE - Lesson 4.1: Connection Management & WAL Mode**
- get_connection() function
- WAL mode (Write-Ahead Logging)
- Foreign key enforcement
- Row factory (dict-like access)
- Special handling for :memory: in tests

**TEMPLATE - Lesson 4.2: Schema Design (DDL)**
- CREATE TABLE IF NOT EXISTS pattern
- Four tables: users, sessions, products, orders
- Primary keys, timestamps, constraints

**TEMPLATE - Lesson 4.3: users Table Deep Dive**
- id, username (UNIQUE), password_hash, created_at
- UNIQUE constraint behavior
- Foreign key relationships

**TEMPLATE - Lesson 4.4: sessions Table Deep Dive**
- token (TEXT PK), user_id (FK), created_at, last_used_at
- Sliding window expiry design
- Fast lookups by token

**TEMPLATE - Lesson 4.5: products & orders Tables Deep Dive**
- Products: id, name, price, stock_quantity, description
- Orders: id, user_id, product_id, quantity, status
- CHECK constraints (quantity > 0, status whitelist)
- Foreign keys

**TEMPLATE - Lesson 4.6: Query Functions & Optional Connection Pattern**
- _ensure_conn(conn) helper
- _close_if_owned(conn, owned) helper
- Transaction composition pattern
- Example: insert_order with optional conn

**TEMPLATE - Lesson 4.7: SQL Injection Prevention**
- Parameterized queries with ? placeholders
- Attack examples and prevention
- Best practices checklist

**TEMPLATE - Lesson 4.8: Transactions & ACID**
- ACID properties
- BEGIN IMMEDIATE (exclusive lock)
- COMMIT/ROLLBACK
- When to use transactions
- Race condition prevention

---

## MODULE 5: AUTHENTICATION & SESSIONS (6 LESSONS)

**TEMPLATE - Lesson 5.1: Password Validation Rules**
- 8+ characters
- No username substring
- No common passwords (deny-list)
- No sequential patterns
- Validate before hashing (fail-fast)

**TEMPLATE - Lesson 5.2: Password Hashing with Bcrypt**
- Bcrypt algorithm basics
- rounds=12 (~100ms per hash)
- Computational cost prevents brute-force
- Random salt
- OWASP compliance

**TEMPLATE - Lesson 5.3: User Registration Flow**
- register_user() function
- Validation order (password first for security)
- Bcrypt hashing
- IntegrityError handling
- Structured returns

**TEMPLATE - Lesson 5.4: Session Token Generation & Storage**
- UUID4 token generation
- insert_session() into sessions table
- Token storage (CLI: ~/.shopbot/session.txt, Web: localStorage)
- Token as PRIMARY KEY for fast lookups

**TEMPLATE - Lesson 5.5: Sliding Window Session Expiry**
- validate_session() function
- last_used_at < datetime('now', '-24 hours') check
- Delete expired, update valid
- Sliding window concept
- 24-hour inactivity threshold

**TEMPLATE - Lesson 5.6: Session Logout & Cleanup**
- logout_user() idempotent behavior
- cleanup_expired_sessions() maintenance
- Token revocation timing

---

## MODULE 6: BUSINESS LOGIC - ORDERS & PRODUCTS (5 LESSONS)

**TEMPLATE - Lesson 6.1: Product Catalog Browsing**
- list_products(), get_product(), search_products()
- Empty catalog handling
- Product representation

**TEMPLATE - Lesson 6.2: Race Conditions & BEGIN IMMEDIATE**
- Two users buying last item scenario
- Problem without transactions
- Solution: BEGIN IMMEDIATE (exclusive lock)
- Step-by-step execution with two users
- Rule: read-then-write must use BEGIN IMMEDIATE

**TEMPLATE - Lesson 6.3: Placing Orders with Stock Validation**
- place_order() function
- Transaction flow: BEGIN → fetch → check → insert → update → COMMIT
- Stock validation
- Order insertion & stock decrement (atomic)
- Error returns

**TEMPLATE - Lesson 6.4: Order Status State Machine**
- States: pending, fulfilled, cancelled
- Transitions (pending → cancelled/fulfilled)
- Terminal states (fulfilled, cancelled)
- Idempotency pattern

**TEMPLATE - Lesson 6.5: Cancelling & Modifying Orders**
- cancel_order() function
- Ownership verification
- Stock restoration
- modify_order() function
- Increase/decrease handling

---

## MODULE 7: LLM INTEGRATION & TOOL CALLING (5 LESSONS)

**TEMPLATE - Lesson 7.1: OpenRouter & OpenAI SDK Compatibility**
- OpenAI SDK as client
- OpenRouter as endpoint
- Drop-in replacement pattern
- Model strings
- API key management

**TEMPLATE - Lesson 7.2: Tool Definition Structure (JSON Schema)**
- TOOL_DEFINITIONS list
- Tool structure: type, function, parameters
- JSON Schema
- Example: place_order tool

**TEMPLATE - Lesson 7.3: Pydantic Validation at Boundaries**
- Pydantic models for input validation
- Field validators (gt, min_length, pattern)
- Type coercion
- ValidationError handling
- Defense in depth

**TEMPLATE - Lesson 7.4: User ID Injection (Security Pattern)**
- Never let LLM pass user_id
- USER_ID_TOOLS set
- Injecting from session
- Prevents cross-user access

**TEMPLATE - Lesson 7.5: Tool Dispatch & Error Handling**
- TOOL_MAP dictionary
- Dispatching from LLM
- Error catching (KeyError, ValidationError, TypeError)
- Structured error returns

---

## MODULE 8: AGENTIC LOOP (4 LESSONS)

**TEMPLATE - Lesson 8.1: process_message() Entry Point**
- 6-step flow: validate → load → build → run → persist → return
- Session validation
- Return structure

**TEMPLATE - Lesson 8.2: The Tool-Call Loop**
- _run_loop() function
- MAX_TOOL_ITERATIONS=10
- finish_reason handling (tool_calls, stop, length)
- Why iteration cap?

**TEMPLATE - Lesson 8.3: History Persistence & Truncation**
- Storage: ~/.shopbot/sessions/<token>.json
- _load_history() and _persist_history()
- _truncate_history() exchange-aware
- MESSAGE_HISTORY_LIMIT=20

**TEMPLATE - Lesson 8.4: Error Handling & Retry Strategy**
- RateLimitError (back off 2s, 4s, retry twice)
- TimeoutError/ConnectionError (back off 2s, retry once)
- AuthenticationError/BadRequestError (fail immediately)
- User-facing error messages

---

## MODULE 9: USER INTERFACES (4 LESSONS)

**TEMPLATE - Lesson 9.1: CLI Entry Point & Commands**
- Click framework (@click.group, @click.command)
- @click.option, click.prompt
- hide_input=True for passwords
- register, login, chat commands

**TEMPLATE - Lesson 9.2: Session Persistence & REPL Loop**
- Session file: ~/.shopbot/session.txt
- Atomic write (temp + rename)
- REPL loop: input → process_message → display
- Special commands: help, quit, exit
- Error handling

**TEMPLATE - Lesson 9.3: FastAPI REST Endpoints**
- FastAPI app initialization
- POST /api/register, /api/login, /api/chat, /api/logout
- GET /, GET /static/*
- Request validation

**TEMPLATE - Lesson 9.4: HTTP Status Codes & Error Mapping**
- 200, 400, 401, 409, 413, 422, 500
- Error response structure
- Status code mapping rules

---

## MODULE 10: DESIGN PATTERNS & BEST PRACTICES (5 LESSONS)

**TEMPLATE - Lesson 10.1: Structured Error Returns**
- Return dicts instead of exceptions
- Success/error/error-with-details formats
- When to use exceptions (internal invariants)

**TEMPLATE - Lesson 10.2: Transaction Composition Pattern**
- Optional conn parameter
- _ensure_conn(), _close_if_owned() helpers
- Composing multiple DB calls atomically

**TEMPLATE - Lesson 10.3: Idempotent Operations**
- Definition and safety
- cancel_order already cancelled → success
- logout unknown token → success
- Why idempotency matters

**TEMPLATE - Lesson 10.4: Validation Layers**
- Layer 1: Pydantic (type coercion, field validation)
- Layer 2: Service logic (business rules)
- Layer 3: Database (CHECK, FOREIGN KEY, UNIQUE)
- Defense in depth

**TEMPLATE - Lesson 10.5: Dependency Injection Pattern**
- User ID injection (never from LLM)
- Session injection (from validated session)
- Connection injection (optional, for transactions)

---

## MODULE 11: SECURITY DEEP DIVE (4 LESSONS)

**TEMPLATE - Lesson 11.1: Authentication Security**
- Bcrypt rounds=12
- Password validation rules
- UUID4 tokens
- Sliding window expiry
- Never log plaintext passwords

**TEMPLATE - Lesson 11.2: Database Security**
- Parameterized queries
- Foreign key constraints
- CHECK constraints
- UNIQUE constraints
- Transaction isolation (BEGIN IMMEDIATE)

**TEMPLATE - Lesson 11.3: API & Web Security**
- CORS configuration
- Body size limit (prevent DoS)
- Error messages (never expose sensitive data)
- Tokens in request body (not cookies for MVP)

**TEMPLATE - Lesson 11.4: Input Validation Security**
- Pydantic at boundaries
- User ID injected from session
- Product/order IDs validated
- Quantities > 0 (Pydantic + DB)

---

## MODULE 12: TESTING STRATEGIES (5 LESSONS)

**TEMPLATE - Lesson 12.1: Test Fixtures & In-Memory Database**
- @pytest.fixture decorator
- in_memory_db fixture
- Shared cache URI for multiple connections
- DDL execution on setup
- Why in-memory? (speed, isolation)

**TEMPLATE - Lesson 12.2: Sample Data Fixtures**
- sample_user, sample_session, sample_product
- Using fixtures as parameters
- Pytest dependency injection

**TEMPLATE - Lesson 12.3: Test Patterns & Arrange-Act-Assert**
- AAA pattern
- Setup, execution, verification
- Side effect checking
- Example test

**TEMPLATE - Lesson 12.4: Critical Test Scenarios**
- Auth: success, duplicate, weak password, invalid credentials, expiry, invalid token
- Orders: place (success, insufficient, negative), cancel (pending, fulfilled reject, idempotent), modify
- Products: lookup, search, empty catalog
- Agent: dispatch, unknown tool, timeout + retry, session validation, history, truncation
- DB: schema init, constraints, foreign keys, WAL, unique username

**TEMPLATE - Lesson 12.5: Race Condition Testing**
- Concurrent stock depletion scenario
- ThreadPoolExecutor for concurrent access
- Expected outcome assertions
- Coverage target (80% overall, 100% critical)

---

## MODULE 13: DEBUGGING & COMMON MISTAKES (4 LESSONS)

**TEMPLATE - Lesson 13.1: Token & Credential Exposure**
- Never print tokens in logs
- Never return plaintext passwords
- Never include tokens in error messages
- Solutions: log user_id only

**TEMPLATE - Lesson 13.2: LLM Security Bypass**
- Mistake: LLM passes user_id
- Mistake: Not filtering kwargs
- Attack scenario
- Solutions: inject user_id, filter kwargs

**TEMPLATE - Lesson 13.3: Transaction & Race Condition Bugs**
- Mistake: Missing BEGIN IMMEDIATE
- Mistake: Not passing conn to nested calls
- Attack scenario: concurrent orders
- Solutions with examples

**TEMPLATE - Lesson 13.4: Testing & Mocking Mistakes**
- Mistake: Mocking DB layer
- Mistake: Forgetting history truncation
- Solution: Use in-memory SQLite
- Solution: Mock only at I/O boundary

---

## MODULE 14: PRODUCTION & SCALING (2 LESSONS)

**TEMPLATE - Lesson 14.1: From MVP to Production**
- SQLite limitations
- PostgreSQL migration
- Docker containerization
- Environment-specific configs
- Secrets management

**TEMPLATE - Lesson 14.2: Scaling & Future Features**
- Redis for session caching
- Async order processing
- LangChain integration
- Distributed tracing
- Advanced LLM patterns

---

## CREATING REMAINING LESSONS

**To complete Modules 1.2–14.2:**

1. **Copy template skeleton above for each lesson**
2. **Follow spec.md structure:**
   - Lesson Header (metadata)
   - Context & Prerequisites
   - Key Concepts (2-4 per lesson)
   - Code in Context (2-3 real examples)
   - Hands-On: What To Do (2-3 exercises)
   - Takeaways
   - Next Lesson pointer

3. **Apply PART 5 rules from spec.md:**
   - Rule 5.1: Library Scope (ShopBot use only)
   - Rule 5.2: Configuration Trade-Offs
   - Rule 5.3: ShopBot Patterns Only
   - Rule 5.4: Vulnerabilities + Mitigations
   - Rule 5.5-5.12: Cross-references, code snippets, patterns

4. **Ground in real code:**
   - Every code example from actual ShopBot repo
   - Include file paths + line numbers
   - Add brief explanations for key lines
   - Show 2-3 examples per pattern (not just 1)

5. **Test the result:**
   - Verify all 6 sections present
   - Check prerequisites chain correctly
   - Confirm code examples exist in repo
   - Review for tone (intermediate dev audience)

---

## LESSON COMPLETION CHECKLIST

For each lesson, verify:

- [ ] Header with metadata (Module, Difficulty, Time, Prerequisites, Learning Outcomes, Source Files)
- [ ] Prerequisites section (Why This Matters, What You Should Know, Where It Fits)
- [ ] 2-4 Key Concepts (each with "In ShopBot" grounding)
- [ ] 2-3 Code in Context examples (from real repo, with file paths + line numbers)
- [ ] 2-3 Hands-On exercises (doable in 10-20 min total)
- [ ] Takeaways (Remember, Avoid)
- [ ] Next Lesson pointer
- [ ] All code follows spec.md PART 5 (Depth, Cross-references, Snippets)

---

**Total Progress:**
- **Complete:** 8 lessons (Module 0: 7, Module 1.1: 1)
- **Templated:** 55 lessons (Modules 1.2-14.2)
- **Ready to write:** All lessons follow this structure

---

**Next Steps:**
1. Fill in Modules 1.2–1.5 (Architecture deep dives)
2. Fill in Modules 2–14 (Technical content)
3. Verify each lesson follows spec.md strictly
4. Test lessons against real ShopBot code
