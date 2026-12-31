# ShopBot Textbook: Complete Architecture

**Purpose:** Educational textbook structure organizing all technical content into progressive modules and lessons.

**Organization:** 15 modules, 60+ lessons, organized as a dependency graph. Each lesson is self-contained but builds on prior knowledge.

**Total Lessons:** 63 lessons across 15 modules

---

## ARCHITECTURE OVERVIEW

```
┌─────────────────────────────────────────────────────────────┐
│  MODULE 0: FOUNDATIONS & PREREQUISITES (7 lessons)          │
│  (Everyone starts here)                                      │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│  MODULE 1: ARCHITECTURE & MENTAL MODELS (5 lessons)         │
│  (Core concepts: layering, design decisions)                │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
         ┌─────────────┴─────────────┐
         ↓                           ↓
    MODULE 2:              MODULE 3:
    TECH STACK (4)         CONFIG (3)
         ↓                           ↓
         └─────────────┬─────────────┘
                       ↓
    ┌──────────────────┴──────────────────┐
    ↓                                      ↓
MODULE 4:                          MODULE 5:
DATABASE (8)                   AUTHENTICATION (6)
    ↓                                      ↓
    └──────────────────┬──────────────────┘
                       ↓
    ┌──────────────────┴──────────────────┐
    ↓                                      ↓
MODULE 6:                          MODULE 7:
BUSINESS LOGIC (5)             LLM & TOOLS (5)
    ↓                                      ↓
    └──────────────────┬──────────────────┘
                       ↓
    ┌──────────────────┴──────────────────┐
    ↓                                      ↓
MODULE 8:                          MODULE 9:
AGENTIC LOOP (4)               USER INTERFACES (4)
                                   (CLI & Web)
    ↓                                      ↓
    └──────────────────┬──────────────────┘
                       ↓
MODULE 10: DESIGN PATTERNS & BEST PRACTICES (5)
                       ↓
MODULE 11: SECURITY DEEP DIVE (4)
                       ↓
MODULE 12: TESTING STRATEGIES (5)
                       ↓
MODULE 13: DEBUGGING & COMMON MISTAKES (4)
                       ↓
MODULE 14: PRODUCTION & SCALING (2)
```

---

## MODULE 0: FOUNDATIONS & PREREQUISITES (7 Lessons)

**Goal:** Setup environment, understand project scope, install dependencies.

**Prerequisite Knowledge:** Python basics, command line, Git.

### Lesson 0.1: Project Overview & Goals
**File:** `docs/textbook/CompleteBook/module_0/lesson_0_1.md`
**Topics:**
- What is ShopBot? (AI shopping assistant)
- Key features (browsing, ordering, status checks)
- Why this project teaches important concepts
- Technology stack summary
- Learning objectives

### Lesson 0.2: Environment Setup
**File:** `docs/textbook/CompleteBook/module_0/lesson_0_2.md`
**Topics:**
- Clone repository
- Create Python virtual environment (.venv)
- Install dependencies (pip install -e .)
- Set API key (OPENROUTER_API_KEY)
- Verify installation

### Lesson 0.3: Project Directory Structure
**File:** `docs/textbook/CompleteBook/module_0/lesson_0_3.md`
**Topics:**
- Directory tree explanation
- Source code organization (shopbot/ folder)
- Test organization (tests/ folder)
- Documentation (docs/ folder)
- Configuration files (pyproject.toml, CLAUDE.md)

### Lesson 0.4: Running the Application
**File:** `docs/textbook/CompleteBook/module_0/lesson_0_4.md`
**Topics:**
- CLI entry point (python -m shopbot)
- Registering a user
- Logging in
- Starting a chat session
- Web server startup (uvicorn)

### Lesson 0.5: Development Tools Overview
**File:** `docs/textbook/CompleteBook/module_0/lesson_0_5.md`
**Topics:**
- Black (code formatting, 88 chars)
- Flake8 (linting, PEP 8)
- Mypy (type checking)
- Pytest (testing)
- Coverage (test coverage ≥80%)

### Lesson 0.6: Reading the Codebase
**File:** `docs/textbook/CompleteBook/module_0/lesson_0_6.md`
**Topics:**
- How to navigate Python source files
- Module imports and dependencies
- Type hints and docstrings
- Common patterns to recognize
- Using CLAUDE.md as reference

### Lesson 0.7: Getting Help & Documentation
**File:** `docs/textbook/CompleteBook/module_0/lesson_0_7.md`
**Topics:**
- README.md (quick start)
- CLAUDE.md (engineering constitution)
- FEATURES_BACKLOG.md (feature breakdown)
- Doc files (architecture, specs)
- Inline code comments

---

## MODULE 1: ARCHITECTURE & MENTAL MODELS (5 Lessons)

**Goal:** Understand layered architecture, design principles, and why this structure matters.

**Prerequisite:** Module 0

### Lesson 1.1: Layered Architecture Overview
**File:** `docs/textbook/CompleteBook/module_1/lesson_1_1.md`
**Topics:**
- What is layered architecture?
- Five layers: IO → Controller → Service → Data → Config
- Dependency flow (downward only)
- Why layers prevent bugs and increase testability
- Visual diagram of layer interactions

### Lesson 1.2: The Five Absolute Layering Rules
**File:** `docs/textbook/CompleteBook/module_1/lesson_1_2.md`
**Topics:**
- Rule 1: Services never import IO modules
- Rule 2: DB layer never imports services
- Rule 3: All config reads from config.py only
- Rule 4: agent.py is the only LLM-coupled module
- Rule 5: tools.py wraps services and adds validation
- Rationale and consequences of breaking each rule

### Lesson 1.3: Separation of Concerns
**File:** `docs/textbook/CompleteBook/module_1/lesson_1_3.md`
**Topics:**
- What is separation of concerns?
- How ShopBot separates: IO, orchestration, business logic, data
- Testability benefit (test business logic without HTTP)
- Reusability benefit (CLI and Web use same services)
- Maintainability benefit (changes stay in one layer)

### Lesson 1.4: Data Flow Through Layers
**File:** `docs/textbook/CompleteBook/module_1/lesson_1_4.md`
**Topics:**
- User input enters IO layer
- IO layer calls service layer functions
- Service layer composes DB calls
- DB layer executes SQL
- Results flow back up
- Example: user places order (trace flow)

### Lesson 1.5: Design Decision Rationale
**File:** `docs/textbook/CompleteBook/module_1/lesson_1_5.md`
**Topics:**
- Why SQLite instead of PostgreSQL?
- Why manual agentic loop instead of LangChain?
- Why OpenRouter instead of direct OpenAI?
- Why bcrypt for password hashing?
- Why UUID4 for session tokens?

---

## MODULE 2: TECHNOLOGY STACK & LIBRARIES (4 Lessons)

**Goal:** Understand each library's role, key capabilities, and design constraints.

**Prerequisite:** Module 0

### Lesson 2.1: Core Runtime & Storage
**File:** `docs/textbook/CompleteBook/module_2/lesson_2_1.md`
**Topics:**
- Python 3.12 features (type hints, pattern matching)
- SQLite3 (stdlib, no server, single file)
- WAL mode (Write-Ahead Logging for concurrency)
- Foreign key constraints
- Row factory and dict-like access

### Lesson 2.2: Security & Validation Libraries
**File:** `docs/textbook/CompleteBook/module_2/lesson_2_2.md`
**Topics:**
- Bcrypt (password hashing, rounds=12, salting)
- UUID (cryptographically random tokens)
- Pydantic (declarative validation, type coercion)
- Field validators (gt, min_length, pattern)

### Lesson 2.3: Web & API Libraries
**File:** `docs/textbook/CompleteBook/module_2/lesson_2_3.md`
**Topics:**
- Click (CLI framework, subcommands, prompts)
- Hidden input for passwords (click.prompt hide_input)
- FastAPI (async handlers, middleware, CORS)
- Uvicorn (ASGI server, hot reload)
- OpenAI SDK (chat completions, tool calling)

### Lesson 2.4: Development Tools
**File:** `docs/textbook/CompleteBook/module_2/lesson_2_4.md`
**Topics:**
- Black (formatter, 88-char default)
- Flake8 (linter, PEP 8)
- Mypy (type checker, strict mode)
- Pytest (test runner, fixtures)
- Pytest-cov (coverage reporting, ≥80% target)

---

## MODULE 3: CONFIGURATION MANAGEMENT (3 Lessons)

**Goal:** Understand centralized configuration, environment variables, and setting management.

**Prerequisite:** Module 0, 1

### Lesson 3.1: Configuration as Code
**File:** `docs/textbook/CompleteBook/module_3/lesson_3_1.md`
**Topics:**
- Single source of truth principle
- config.py module overview
- Why no os.environ reads elsewhere?
- Constants vs. variables
- Environment-driven deployment

### Lesson 3.2: Required vs. Optional Settings
**File:** `docs/textbook/CompleteBook/module_3/lesson_3_2.md`
**Topics:**
- _get_required() function (raises ConfigurationError if missing)
- _get_optional() function (uses defaults)
- OPENROUTER_API_KEY (required)
- DB_PATH, SESSIONS_DIR (optional with defaults)
- BCRYPT_COST=12, SESSION_MAX_AGE_HOURS=24
- LLM_MODEL="gpt-4o", LLM_MAX_TOKENS=1024, MESSAGE_HISTORY_LIMIT=20

### Lesson 3.3: Configuration in Tests & Production
**File:** `docs/textbook/CompleteBook/module_3/lesson_3_3.md`
**Topics:**
- Test configuration (override DB_PATH for in-memory)
- Local development defaults (~/.shopbot/)
- Production configuration (env-specific paths)
- Docker/container config patterns
- Secrets management (never commit API keys)

---

## MODULE 4: DATABASE LAYER (8 Lessons)

**Goal:** Master SQLite, schema design, transactions, and the db.py module.

**Prerequisite:** Module 0, 1, 3

### Lesson 4.1: Connection Management
**File:** `docs/textbook/CompleteBook/module_4/lesson_4_1.md`
**Topics:**
- get_connection() function
- WAL mode (PRAGMA journal_mode=WAL)
- Foreign key enforcement (PRAGMA foreign_keys=ON)
- Row factory (sqlite3.Row for dict-like access)
- Special handling for :memory: (shared cache URI)

### Lesson 4.2: Schema Design (DDL)
**File:** `docs/textbook/CompleteBook/module_4/lesson_4_2.md`
**Topics:**
- CREATE TABLE IF NOT EXISTS pattern
- Four tables: users, sessions, products, orders
- Primary keys (INTEGER AUTOINCREMENT)
- Timestamps (TEXT DEFAULT datetime('now'))
- NOT NULL and DEFAULT constraints
- UNIQUE constraints (username)

### Lesson 4.3: users Table Deep Dive
**File:** `docs/textbook/CompleteBook/module_4/lesson_4_3.md`
**Topics:**
- id (INTEGER PK AUTOINCREMENT)
- username (TEXT NOT NULL UNIQUE) → IntegrityError on duplicate
- password_hash (TEXT NOT NULL) → bcrypt hash, never plaintext
- created_at (TEXT DEFAULT now)
- Foreign key relationships (referenced by sessions, orders)

### Lesson 4.4: sessions Table Deep Dive
**File:** `docs/textbook/CompleteBook/module_4/lesson_4_4.md`
**Topics:**
- token (TEXT PK) → UUID4 string
- user_id (INTEGER FK → users) → referential integrity
- created_at (TEXT DEFAULT now)
- last_used_at (TEXT DEFAULT now) → sliding window expiry
- Index for fast token lookups

### Lesson 4.5: products & orders Tables Deep Dive
**File:** `docs/textbook/CompleteBook/module_4/lesson_4_5.md`
**Topics:**
- products: id, name, price, stock_quantity, description
- orders: id, user_id (FK), product_id (FK), quantity (CHECK > 0), status (CHECK whitelist)
- CHECK constraints (quantity > 0, status in ('pending', 'fulfilled', 'cancelled'))
- Foreign key cascades

### Lesson 4.6: Query Functions & Optional Connection Pattern
**File:** `docs/textbook/CompleteBook/module_4/lesson_4_6.md`
**Topics:**
- Every query function accepts optional conn parameter
- _ensure_conn(conn) helper (get or create)
- _close_if_owned(conn, owned) helper (only close if we created)
- Why this pattern enables transaction composition
- Example: insert_order with optional conn

### Lesson 4.7: SQL Injection Prevention
**File:** `docs/textbook/CompleteBook/module_4/lesson_4_7.md`
**Topics:**
- Parameterized queries with ? placeholders
- Never use f-strings or string concatenation in SQL
- Example of SQL injection vulnerability
- How parameterized queries prevent injection
- Best practices checklist

### Lesson 4.8: Transactions & ACID
**File:** `docs/textbook/CompleteBook/module_4/lesson_4_8.md`
**Topics:**
- ACID properties (Atomicity, Consistency, Isolation, Durability)
- BEGIN IMMEDIATE (exclusive lock)
- COMMIT (finalize)
- ROLLBACK (undo on error)
- try/except/finally pattern for transaction safety
- When to use transactions (read-then-write sequences)

---

## MODULE 5: AUTHENTICATION & SESSIONS (6 Lessons)

**Goal:** Master password security, session management, and auth.py module.

**Prerequisite:** Module 4

### Lesson 5.1: Password Validation Rules
**File:** `docs/textbook/CompleteBook/module_5/lesson_5_1.md`
**Topics:**
- Minimum 8 characters
- Can't contain username (substring, case-insensitive)
- Can't contain common passwords (deny-list check)
- Can't contain sequential patterns ("12345", "abcde", "qwert")
- Validate before hashing (fail fast, avoid expensive computation)
- Error codes returned to user

### Lesson 5.2: Password Hashing with Bcrypt
**File:** `docs/textbook/CompleteBook/module_5/lesson_5_2.md`
**Topics:**
- Bcrypt algorithm basics
- rounds=12 (~100ms per hash)
- Computational cost prevents brute-force
- Random salt (different hash each time)
- OWASP compliance
- Never log or return plaintext passwords

### Lesson 5.3: User Registration Flow
**File:** `docs/textbook/CompleteBook/module_5/lesson_5_3.md`
**Topics:**
- register_user(username, password) function
- Validation order (password first for security)
- Bcrypt hashing
- INSERT INTO users with UNIQUE constraint
- IntegrityError handling (duplicate username)
- Structured return: {"success": True, "user_id": ...} or {"success": False, "error": "..."}

### Lesson 5.4: Session Token Generation & Storage
**File:** `docs/textbook/CompleteBook/module_5/lesson_5_4.md`
**Topics:**
- UUID4 token generation (str(uuid.uuid4()))
- UUID4 properties (cryptographically random, 2^128 possibilities)
- insert_session(token, user_id) into sessions table
- Token storage (CLI: ~/.shopbot/session.txt, Web: localStorage)
- Token as PRIMARY KEY for fast lookups

### Lesson 5.5: Sliding Window Session Expiry
**File:** `docs/textbook/CompleteBook/module_5/lesson_5_5.md`
**Topics:**
- validate_session(token) function
- Check: last_used_at < datetime('now', '-24 hours')?
- Delete expired sessions
- Update last_used_at = now on valid sessions
- Sliding window concept (timer resets with each action)
- 24-hour inactivity threshold

### Lesson 5.6: Session Logout & Cleanup
**File:** `docs/textbook/CompleteBook/module_5/lesson_5_6.md`
**Topics:**
- logout_user(token) function
- Delete session row
- Unconditionally return success (idempotent)
- cleanup_expired_sessions() for maintenance
- Token revocation timing

---

## MODULE 6: BUSINESS LOGIC - ORDERS & PRODUCTS (5 Lessons)

**Goal:** Master order lifecycle, stock management, and orders.py module.

**Prerequisite:** Module 4, 5

### Lesson 6.1: Product Catalog Browsing
**File:** `docs/textbook/CompleteBook/module_6/lesson_6_1.md`
**Topics:**
- list_products() → all products, ordered by id
- get_product(product_id) → single product or error
- search_products(query) → name/description substring match
- Handling empty catalog gracefully
- Product representation (id, name, price, stock, description)

### Lesson 6.2: Race Conditions & BEGIN IMMEDIATE
**File:** `docs/textbook/CompleteBook/module_6/lesson_6_2.md`
**Topics:**
- Race condition scenario (two users buy last item)
- Problem without transactions (oversell)
- Solution: BEGIN IMMEDIATE (exclusive lock)
- How lock serializes concurrent access
- Step-by-step execution with two users
- Rule: Any read-then-write must be wrapped in BEGIN IMMEDIATE

### Lesson 6.3: Placing Orders with Stock Validation
**File:** `docs/textbook/CompleteBook/module_6/lesson_6_3.md`
**Topics:**
- place_order(user_id, product_id, quantity) function
- Transaction flow: BEGIN IMMEDIATE → fetch → check stock → insert → update → COMMIT
- Stock check (product.stock >= quantity)
- Order insertion and stock decrement (atomic)
- Rollback on failure
- Error returns (product_not_found, insufficient_stock, invalid_quantity)

### Lesson 6.4: Order Status State Machine
**File:** `docs/textbook/CompleteBook/module_6/lesson_6_4.md`
**Topics:**
- Order states: pending, fulfilled, cancelled
- State transitions (pending → cancelled, pending → fulfilled)
- Terminal states (fulfilled, cancelled can't change)
- Idempotency (already-cancelled order returns success)
- Validation at service layer

### Lesson 6.5: Cancelling & Modifying Orders
**File:** `docs/textbook/CompleteBook/module_6/lesson_6_5.md`
**Topics:**
- cancel_order(order_id, user_id) function
- Ownership verification (prevent cross-user access)
- Reject fulfilled (terminal state)
- Idempotent on already-cancelled
- Stock restoration on cancel
- modify_order(order_id, user_id, new_quantity) function
- Increase quantity (re-check stock)
- Decrease quantity (restore difference)

---

## MODULE 7: LLM INTEGRATION & TOOL CALLING (5 Lessons)

**Goal:** Understand OpenRouter, tool definitions, and LLM-agent interaction.

**Prerequisite:** Module 0, 1, 2

### Lesson 7.1: OpenRouter & OpenAI SDK Compatibility
**File:** `docs/textbook/CompleteBook/module_7/lesson_7_1.md`
**Topics:**
- OpenAI SDK as client library
- OpenRouter as API endpoint
- Drop-in replacement (same code, different base_url + key)
- Model strings (gpt-4o, gpt-4o-mini, llama models)
- Why OpenRouter (cost, model variety, flexibility)
- API key management (OPENROUTER_API_KEY env var)

### Lesson 7.2: Tool Definition Structure (JSON Schema)
**File:** `docs/textbook/CompleteBook/module_7/lesson_7_2.md`
**Topics:**
- TOOL_DEFINITIONS list (array of tool objects)
- Tool structure: type, function (name, description, parameters)
- Parameters: type, properties, required fields
- JSON Schema (integer, string, constraints like minimum=1)
- Example: place_order tool definition
- Description from function docstring

### Lesson 7.3: Pydantic Validation at Boundaries
**File:** `docs/textbook/CompleteBook/module_7/lesson_7_3.md`
**Topics:**
- Pydantic models for input validation
- Field validators (gt=0, min_length, pattern)
- Type coercion (string "5" → int 5)
- ValidationError handling
- Returning structured error responses
- Defense in depth (Pydantic + service logic + DB constraints)

### Lesson 7.4: User ID Injection (Security Pattern)
**File:** `docs/textbook/CompleteBook/module_7/lesson_7_4.md`
**Topics:**
- Never let LLM pass user_id
- USER_ID_TOOLS set (place_order, get_order, list_my_orders, cancel_order, modify_order)
- Injecting user_id from session before tool dispatch
- Filtering kwargs to only include function parameters
- Prevents: LLM accessing another user's data
- Security principle: trust authentication, not LLM

### Lesson 7.5: Tool Dispatch & Error Handling
**File:** `docs/textbook/CompleteBook/module_7/lesson_7_5.md`
**Topics:**
- TOOL_MAP dictionary (tool name → function)
- Dispatching tool calls from LLM
- Catching KeyError (unknown tool)
- Catching ValidationError (invalid input)
- Catching TypeError (wrong parameters)
- Structured error returns (no exception propagation)

---

## MODULE 8: AGENTIC LOOP (4 Lessons)

**Goal:** Master the LLM conversation loop, history management, and agent.py module.

**Prerequisite:** Module 5, 7

### Lesson 8.1: process_message() Entry Point
**File:** `docs/textbook/CompleteBook/module_8/lesson_8_1.md`
**Topics:**
- process_message(user_message, session_token) function
- 6 steps: validate session → load history → build messages → run loop → persist → return
- Session validation (user_id extraction)
- Return structure: {"success": True, "response": "..."} or {"success": False, "error": "..."}

### Lesson 8.2: The Tool-Call Loop
**File:** `docs/textbook/CompleteBook/module_8/lesson_8_2.md`
**Topics:**
- _run_loop(messages, user_id) function
- For loop with MAX_TOOL_ITERATIONS=10
- finish_reason == "tool_calls" (dispatch tools, continue loop)
- finish_reason == "stop" (return text)
- finish_reason == "length" (hit token limit)
- Why MAX_TOOL_ITERATIONS? (prevent infinite loops, bound latency)

### Lesson 8.3: History Persistence & Truncation
**File:** `docs/textbook/CompleteBook/module_8/lesson_8_3.md`
**Topics:**
- History storage: ~/.shopbot/sessions/<token>.json
- _load_history() function
- _persist_history() function (atomic write with temp file)
- _truncate_history() function
- Exchange concept (user message + all responses until next user message)
- Keep last MESSAGE_HISTORY_LIMIT=20 exchanges
- Why exchange-aware? (don't split tool_calls from result)

### Lesson 8.4: Error Handling & Retry Strategy
**File:** `docs/textbook/CompleteBook/module_8/lesson_8_4.md`
**Topics:**
- RateLimitError (back off 2s, then 4s, retry twice)
- TimeoutError / ConnectionError (back off 2s, retry once)
- AuthenticationError / BadRequestError (fail immediately)
- _ApiError exception (wrap user-facing message)
- Retry backoff strategy and timeouts
- User-friendly error messages

---

## MODULE 9: USER INTERFACES (4 Lessons)

**Goal:** Master CLI and Web interfaces, and their interaction with service layer.

**Prerequisite:** Module 6, 8

### Lesson 9.1: CLI Entry Point & Commands
**File:** `docs/textbook/CompleteBook/module_9/lesson_9_1.md`
**Topics:**
- Click framework (CLI builder)
- @click.group() and @click.command() decorators
- @click.option() for parameters
- click.prompt() for interactive input
- click.prompt(..., hide_input=True) for passwords
- register, login, chat commands
- --help on all commands

### Lesson 9.2: Session Persistence & REPL Loop
**File:** `docs/textbook/CompleteBook/module_9/lesson_9_2.md`
**Topics:**
- Session file: ~/.shopbot/session.txt
- Atomic write (write to .tmp, rename to target)
- REPL loop: input → process_message → display
- Special commands: help, quit, exit
- Error handling: session_expired → exit REPL
- Transient errors → re-prompt

### Lesson 9.3: FastAPI REST Endpoints
**File:** `docs/textbook/CompleteBook/module_9/lesson_9_3.md`
**Topics:**
- FastAPI app initialization
- POST /api/register (input validation, register_user call)
- POST /api/login (login_user call, return token)
- POST /api/chat (process_message call)
- POST /api/logout (logout_user call, always 200)
- GET / (serve index.html)
- GET /static/* (serve CSS, JS)

### Lesson 9.4: HTTP Status Codes & Error Mapping
**File:** `docs/textbook/CompleteBook/module_9/lesson_9_4.md`
**Topics:**
- 200 OK (success)
- 400 Bad Request (invalid_username, invalid_password, empty_message)
- 401 Unauthorized (session_not_found, session_expired, invalid_credentials)
- 409 Conflict (username_taken)
- 413 Payload Too Large (body size limit)
- 422 Unprocessable Entity (Pydantic validation)
- 500 Internal Server Error (api_error, internal_error)
- Error response structure: {success, error, code}

---

## MODULE 10: DESIGN PATTERNS & BEST PRACTICES (5 Lessons)

**Goal:** Master recurring patterns that make code safe, testable, and maintainable.

**Prerequisite:** Module 4, 6, 8

### Lesson 10.1: Structured Error Returns
**File:** `docs/textbook/CompleteBook/module_10/lesson_10_1.md`
**Topics:**
- Pattern: return dicts instead of raising exceptions
- Success format: {"success": True, ...}
- Error format: {"success": False, "error": "..."}
- Detailed error: {"success": False, "error": "...", "details": "..."}
- Advantages (no exception handling, errors as data)
- When to use exceptions (internal invariant violations)

### Lesson 10.2: Transaction Composition Pattern
**File:** `docs/textbook/CompleteBook/module_10/lesson_10_2.md`
**Topics:**
- Optional conn parameter pattern
- _ensure_conn(conn) helper
- _close_if_owned(conn, owned) helper
- Composing multiple DB calls atomically
- Example: place_order wrapping fetch + insert + update
- Passing conn through all nested calls

### Lesson 10.3: Idempotent Operations
**File:** `docs/textbook/CompleteBook/module_10/lesson_10_3.md`
**Topics:**
- Idempotency definition (safe to retry)
- cancel_order already cancelled → return success
- logout_user unknown token → return success
- Why idempotency matters (network retries, distributed systems)
- Checking desired state before action

### Lesson 10.4: Validation Layers
**File:** `docs/textbook/CompleteBook/module_10/lesson_10_4.md`
**Topics:**
- Layer 1: Pydantic at boundary (type coercion, field validation)
- Layer 2: Service logic (business rule validation)
- Layer 3: Database constraints (CHECK, FOREIGN KEY, UNIQUE)
- Defense in depth benefits
- Example: order quantity validation (Pydantic + service + DB CHECK)

### Lesson 10.5: Dependency Injection Pattern
**File:** `docs/textbook/CompleteBook/module_10/lesson_10_5.md`
**Topics:**
- User ID injection (never from LLM)
- Session injection (from validated session)
- Connection injection (optional, for transactions)
- Benefits (security, testability, flexibility)
- Filtering kwargs to match function signature

---

## MODULE 11: SECURITY DEEP DIVE (4 Lessons)

**Goal:** Understand security requirements, threats, and mitigations.

**Prerequisite:** Module 5, 7, 9

### Lesson 11.1: Authentication Security
**File:** `docs/textbook/CompleteBook/module_11/lesson_11_1.md`
**Topics:**
- Bcrypt rounds=12 (~100ms per hash)
- Password validation (min 8 chars, no common patterns)
- UUID4 tokens (2^128 possibilities)
- Sliding window session expiry (24h inactivity)
- Never log or return plaintext passwords
- Checklist: password hashing, token generation, session lifecycle

### Lesson 11.2: Database Security
**File:** `docs/textbook/CompleteBook/module_11/lesson_11_2.md`
**Topics:**
- Parameterized queries (? placeholders)
- Foreign key constraints (referential integrity)
- CHECK constraints (value validation)
- UNIQUE constraints (prevent duplicates)
- Transaction isolation (BEGIN IMMEDIATE)
- SQL injection examples and prevention

### Lesson 11.3: API & Web Security
**File:** `docs/textbook/CompleteBook/module_11/lesson_11_3.md`
**Topics:**
- CORS configuration (frontend origin only)
- Body size limit (prevent DoS via large uploads)
- Error messages never expose sensitive data
- Tokens in request body (not cookies for MVP)
- No session tokens, passwords in logs
- HTTPS in production (not covered in this MVP)

### Lesson 11.4: Input Validation Security
**File:** `docs/textbook/CompleteBook/module_11/lesson_11_4.md`
**Topics:**
- Pydantic validation at boundaries
- User ID injected from session, not from input
- Product/order IDs validated before use
- Quantities > 0 (Pydantic + DB)
- Username pattern (alphanumeric only)
- Reject zero/negative quantities at Pydantic layer

---

## MODULE 12: TESTING STRATEGIES (5 Lessons)

**Goal:** Master pytest, fixtures, and comprehensive test coverage.

**Prerequisite:** Module 4, 5, 6, 8

### Lesson 12.1: Test Fixtures & In-Memory Database
**File:** `docs/textbook/CompleteBook/module_12/lesson_12_1.md`
**Topics:**
- @pytest.fixture decorator
- in_memory_db fixture (fresh DB per test)
- Shared cache URI for :memory: (multiple connections)
- DDL execution on fixture setup
- Cleanup on fixture teardown
- Why in-memory? (speed, isolation)

### Lesson 12.2: Sample Data Fixtures
**File:** `docs/textbook/CompleteBook/module_12/lesson_12_2.md`
**Topics:**
- sample_user fixture (pre-inserted user, bcrypt-hashed password)
- sample_session fixture (pre-inserted session)
- sample_product fixture (pre-inserted product with stock)
- sample_product_raw fixture (plaintext password for login tests)
- Using fixtures as parameters (pytest dependency injection)

### Lesson 12.3: Test Patterns & Arrange-Act-Assert
**File:** `docs/textbook/CompleteBook/module_12/lesson_12_3.md`
**Topics:**
- AAA pattern (Arrange, Act, Assert)
- Setup (Arrange): create test data
- Execution (Act): call function
- Verification (Assert): check results
- Side effect checking (verify DB state changed)
- Example test: test_place_order_success

### Lesson 12.4: Critical Test Scenarios
**File:** `docs/textbook/CompleteBook/module_12/lesson_12_4.md`
**Topics:**
- Auth: success, duplicate username, weak password, invalid credentials, session expiry, invalid token
- Orders: place (success, insufficient stock, negative qty), cancel (pending, fulfilled rejection, idempotent), modify (increase, decrease, insufficient stock)
- Products: lookup (exists, not found), search, empty catalog
- Agent: tool dispatch, unknown tool, API timeout + retry, session validation, history persistence, truncation
- DB: schema init, constraints, foreign keys, WAL mode, unique username

### Lesson 12.5: Race Condition Testing
**File:** `docs/textbook/CompleteBook/module_12/lesson_12_5.md`
**Topics:**
- Concurrent stock depletion scenario (two users buy last item)
- ThreadPoolExecutor for simulating concurrent access
- Expected outcome (exactly one succeeds, one fails)
- Test assertion logic
- Coverage target (overall ≥80%, critical paths 100%)
- Why this test matters (proves BEGIN IMMEDIATE works)

---

## MODULE 13: DEBUGGING & COMMON MISTAKES (4 Lessons)

**Goal:** Learn from common errors and how to avoid them.

**Prerequisite:** All prior modules

### Lesson 13.1: Token & Credential Exposure
**File:** `docs/textbook/CompleteBook/module_13/lesson_13_1.md`
**Topics:**
- Mistake: Printing token in logs or responses
- Mistake: Returning plaintext password
- Mistake: Including token in error messages
- Solution: Never log tokens; log user_id instead
- Solution: Check all print statements and logging
- Checklist: grep for "token" and "password" in code

### Lesson 13.2: LLM Security Bypass
**File:** `docs/textbook/CompleteBook/module_13/lesson_13_2.md`
**Topics:**
- Mistake: Letting LLM pass user_id
- Mistake: Not filtering tool kwargs before dispatch
- Attack scenario: LLM calls place_order(user_id=999)
- Solution: Inject user_id from session only
- Solution: Filter kwargs to match function signature
- Principle: Never trust LLM for security-critical parameters

### Lesson 13.3: Transaction & Race Condition Bugs
**File:** `docs/textbook/CompleteBook/module_13/lesson_13_3.md`
**Topics:**
- Mistake: Missing BEGIN IMMEDIATE
- Mistake: Not passing conn to nested calls
- Mistake: Mixing auto-commit with explicit transactions
- Attack scenario: Two concurrent orders, same last item
- Solution: Wrap read-then-write in BEGIN IMMEDIATE
- Solution: Pass conn through all calls in transaction
- Testing: race condition test with ThreadPoolExecutor

### Lesson 13.4: Testing & Mocking Mistakes
**File:** `docs/textbook/CompleteBook/module_13/lesson_13_4.md`
**Topics:**
- Mistake: Mocking DB layer (tests don't catch SQL bugs)
- Mistake: Forgetting history truncation (unbounded memory)
- Mistake: Using real APIs in tests (slow, non-deterministic)
- Solution: Use in-memory SQLite (real SQL, fast)
- Solution: Mock only at I/O boundary (OpenAI client)
- Solution: Set MESSAGE_HISTORY_LIMIT and truncate actively

---

## MODULE 14: PRODUCTION & SCALING (2 Lessons)

**Goal:** Understand production considerations beyond MVP.

**Prerequisite:** All prior modules

### Lesson 14.1: From MVP to Production
**File:** `docs/textbook/CompleteBook/module_14/lesson_14_1.md`
**Topics:**
- SQLite limitations (single writer, file locks)
- When to migrate to PostgreSQL
- Docker containerization
- Environment-specific configs (dev, staging, prod)
- Secrets management (never commit API keys)
- Monitoring and observability (without leaking tokens)

### Lesson 14.2: Scaling & Future Features
**File:** `docs/textbook/CompleteBook/module_14/lesson_14_2.md`
**Topics:**
- Redis for session caching
- Async order processing (background jobs)
- LangChain integration (more tools, complex flows)
- Distributed tracing (OpenTelemetry)
- Advanced LLM patterns (prompt caching, token counting)
- Multi-tenant support

---

## DEPENDENCY GRAPH

```
MODULE 0 (Foundations)
    ↓
MODULE 1 (Architecture)
    ├→ MODULE 2 (Tech Stack)
    ├→ MODULE 3 (Config)
    ├→ MODULE 4 (Database)
    │   ├→ MODULE 5 (Auth)
    │   ├→ MODULE 6 (Business Logic)
    │   │   ├→ MODULE 10 (Patterns)
    │   │   ├→ MODULE 12 (Testing)
    │   │   ├→ MODULE 13 (Mistakes)
    │   │   └→ MODULE 14 (Production)
    │   └→ MODULE 11 (Security)
    │
    ├→ MODULE 7 (LLM & Tools)
    │   └→ MODULE 8 (Agentic Loop)
    │       ├→ MODULE 10 (Patterns)
    │       ├→ MODULE 12 (Testing)
    │       └→ MODULE 13 (Mistakes)
    │
    └→ MODULE 9 (UI)
        ├→ MODULE 11 (Security)
        ├→ MODULE 12 (Testing)
        └→ MODULE 13 (Mistakes)
```

**Learning Paths:**

**Beginner Path (Start Here):**
- MODULE 0 (setup)
- MODULE 1 (architecture)
- MODULE 4 (database)
- MODULE 5 (auth)
- MODULE 6 (orders)
- MODULE 7 (tools)
- MODULE 8 (loop)
- MODULE 9 (UI)
- MODULE 10 (patterns)
- MODULE 12 (testing)
- MODULE 13 (mistakes)

**Intermediate Path:**
- All of Beginner Path, plus:
- MODULE 11 (security)
- MODULE 2 (tech stack deep dive)
- MODULE 3 (config patterns)
- MODULE 14 (production)

**Advanced Path:**
- All previous paths, then:
- Deep dives into source code
- Adding new features
- Performance optimization
- Custom agent patterns

---

## FILE ORGANIZATION

```
docs/textbook/
├── architecture.md                    (this file)
├── research.md                        (original comprehensive research)
├── filteredResearch.md                (condensed research)
│
├── module_0/                          (Foundations & Prerequisites)
│   ├── lesson_0_1.md
│   ├── lesson_0_2.md
│   ├── lesson_0_3.md
│   ├── lesson_0_4.md
│   ├── lesson_0_5.md
│   ├── lesson_0_6.md
│   └── lesson_0_7.md
│
├── module_1/                          (Architecture & Mental Models)
│   ├── lesson_1_1.md
│   ├── lesson_1_2.md
│   ├── lesson_1_3.md
│   ├── lesson_1_4.md
│   └── lesson_1_5.md
│
├── module_2/                          (Technology Stack)
│   ├── lesson_2_1.md
│   ├── lesson_2_2.md
│   ├── lesson_2_3.md
│   └── lesson_2_4.md
│
├── module_3/                          (Configuration)
│   ├── lesson_3_1.md
│   ├── lesson_3_2.md
│   └── lesson_3_3.md
│
├── module_4/                          (Database Layer)
│   ├── lesson_4_1.md
│   ├── lesson_4_2.md
│   ├── lesson_4_3.md
│   ├── lesson_4_4.md
│   ├── lesson_4_5.md
│   ├── lesson_4_6.md
│   ├── lesson_4_7.md
│   └── lesson_4_8.md
│
├── module_5/                          (Authentication & Sessions)
│   ├── lesson_5_1.md
│   ├── lesson_5_2.md
│   ├── lesson_5_3.md
│   ├── lesson_5_4.md
│   ├── lesson_5_5.md
│   └── lesson_5_6.md
│
├── module_6/                          (Business Logic)
│   ├── lesson_6_1.md
│   ├── lesson_6_2.md
│   ├── lesson_6_3.md
│   ├── lesson_6_4.md
│   └── lesson_6_5.md
│
├── module_7/                          (LLM Integration & Tools)
│   ├── lesson_7_1.md
│   ├── lesson_7_2.md
│   ├── lesson_7_3.md
│   ├── lesson_7_4.md
│   └── lesson_7_5.md
│
├── module_8/                          (Agentic Loop)
│   ├── lesson_8_1.md
│   ├── lesson_8_2.md
│   ├── lesson_8_3.md
│   └── lesson_8_4.md
│
├── module_9/                          (User Interfaces)
│   ├── lesson_9_1.md
│   ├── lesson_9_2.md
│   ├── lesson_9_3.md
│   └── lesson_9_4.md
│
├── module_10/                         (Design Patterns)
│   ├── lesson_10_1.md
│   ├── lesson_10_2.md
│   ├── lesson_10_3.md
│   ├── lesson_10_4.md
│   └── lesson_10_5.md
│
├── module_11/                         (Security Deep Dive)
│   ├── lesson_11_1.md
│   ├── lesson_11_2.md
│   ├── lesson_11_3.md
│   └── lesson_11_4.md
│
├── module_12/                         (Testing Strategies)
│   ├── lesson_12_1.md
│   ├── lesson_12_2.md
│   ├── lesson_12_3.md
│   ├── lesson_12_4.md
│   └── lesson_12_5.md
│
├── module_13/                         (Debugging & Mistakes)
│   ├── lesson_13_1.md
│   ├── lesson_13_2.md
│   ├── lesson_13_3.md
│   └── lesson_13_4.md
│
└── module_14/                         (Production & Scaling)
    ├── lesson_14_1.md
    └── lesson_14_2.md
```

---

## LESSON TEMPLATE STRUCTURE

Each lesson file follows this structure:

```markdown
# Lesson X.Y: [Title]

**Module:** [Module Number]
**Prerequisite:** [List of prior lessons]
**Learning Outcomes:** [3-5 bullets of what you'll understand]
**Code Files:** [Relevant source files: config.py, db.py, etc.]

---

## Key Concepts

[Main content with code examples]

---

## Takeaways

- Bullet point 1
- Bullet point 2
- Bullet point 3

---

## Next Steps

Read: [Next lesson in path]
Practice: [Hands-on exercise or code exploration]
```

---

## TOTAL STATISTICS

- **15 Modules**
- **63 Lessons**
- **Estimated Study Time:** 40-60 hours (varies by pace)
- **Code-Focused:** Each lesson references actual source files
- **Progressive:** Each lesson builds on prior knowledge
- **Non-Linear:** Can skip modules based on interests (with dependencies noted)

---

**End of Textbook Architecture**

*Use this architecture to navigate the 63 lessons. Start at Module 0, follow the dependency graph, or jump to specific modules based on learning goals. Each lesson includes code examples and direct links to source files.*
