# ShopBot -- Technical Requirements Report

## 1. Project Scan Results

| Artifact | Status |
|---|---|
| Project root | `C:\projects\shopbot` exists, completely empty |
| Files / directories | None |
| package.json / requirements.txt / pyproject.toml | Not found |
| Language / framework | Not yet chosen |
| Version control | Not a git repository |

**Implication:** The project is a blank slate. Every technology choice documented below is available. Recommendation is to base decisions on the spec's requirements (CLI Python agent) rather than retrofitting an existing setup.

---

## 2. Industry Standards

### 2.1 Authentication Patterns

- **Password storage:** bcrypt (cost factor >= 12) or argon2. Both are adaptive, salted, and resist GPU/ASIC attacks. The Python standard library's `hashlib` alone is insufficient; `passlib` or `bcrypt` is the de-facto standard.
- **Session management for stateful CLI bots:** Server-side session tokens (a UUID string stored in a `sessions` table mapped to `user_id`) are the standard for non-HTTP contexts. Each CLI request includes the token; the backend looks up the associated user and conversation state.
- **Registration flow:** Validate username uniqueness at the database level (UNIQUE constraint on `username`), hash the password before INSERT. Never log or echo raw credentials.

### 2.2 Chatbot Architecture Patterns

The dominant pattern for tool-augmented LLMs is the **agentic loop** (or "tool-use loop"):

```
User message
    -> LLM (with tool definitions)
    -> If tool_use: application executes the tool, returns result
    -> Loop: LLM sees tool result, responds or calls another tool
    -> If text response: reply to user
```

Key reference: The [OpenAI tool-use API](https://platform.openai.com/docs/guides/function-calling) defines tools via JSON Schema wrapped in a `{"type":"function","function":{...}}` envelope. The model returns `finish_reason: "tool_calls"` with structured `tool_calls` blocks; the application is responsible for execution and returning results via `"role":"tool"` messages.

Frameworks (LangChain, LangGraph, Vercel AI SDK) abstract the loop but add dependency weight. For a focused CLI project, direct API calls are simpler and more transparent.

**Alternative: ReAct pattern.** The LLM is prompted to reason step-by-step ("Thought"), choose a tool ("Action"), and observe the result ("Observation") before deciding the next step. This is compatible with OpenAI's function-calling API under the default tool choice behavior.

### 2.3 Session & State Management

- **Conversation history:** Accumulated as a `messages` array. Each turn appends user + assistant messages. The array is passed to every subsequent API call so the model has context.
- **Persistence:** For a stateful CLI, the conversation history should be serialized (e.g. JSON) and keyed by session ID in the database or a file. Truncation strategies (e.g. keep last N messages, or summarization) prevent token-limit overflow.
- **SQLite concurrency:** SQLite supports WAL mode for concurrent reads. Writes are serialized; for a single-user CLI this is irrelevant, but if multiple CLI instances share one database, WAL mode is a standard precaution.

### 2.4 Database Schema Conventions

Three-table design is standard for a minimal e-commerce backend:

| Table | Columns | Key Constraints |
|---|---|---|
| `users` | id, username (unique), password_hash, created_at | PK on id, UNIQUE on username |
| `products` | id, name, price, stock_quantity, description | PK on id |
| `orders` | id, user_id (FK), product_id (FK), quantity, status, created_at | PK on id, FK to users/products |

**Status enum convention:** `pending`, `fulfilled`, `cancelled`. Use CHECK constraint or application-level validation.

---

## 3. Recommended Architecture Options

### Option A: Pure CLI + OpenAI SDK (Recommended)

```
shopbot/
  main.py              # Entry point, CLI loop
  auth.py              # Register, login, session token management
  db.py                # SQLite connection, schema init, queries
  tools.py             # Tool definitions (functions with docstrings)
  agent.py             # Agentic loop (messages management, API calls)
  models.py            # Data classes / Pydantic models
  config.py            # API key, DB path, constants
```

**How it works:** Standard Python script. Uses `argparse` or `click` for CLI entry (`register`, `login`, `chat`). A REPL loop reads user input, calls the OpenAI Chat Completions API with tool definitions, and dispatches `tool_calls` blocks to the database-layer functions. Session token is stored in a local file and passed as a CLI flag or environment variable.

| Pros | Cons |
|---|---|
| Minimal dependencies (openai + bcrypt + sqlite3) | No web UI (CLI-only by design) |
| Full control over the agentic loop | Must manage message token budgets manually |
| Easy to understand, debug, and deploy | Concurrent multi-user support requires process-level coordination |
| Direct OpenAI API access -- newest features immediately available | |

### Option B: CLI + LangChain / LangGraph

Same CLI interface but replaces the manual agentic loop with LangChain's `create_agent` or LangGraph's graph-based state machine. Tool definitions become LangChain `@tool` decorated functions.

| Pros | Cons |
|---|---|
| Built-in message trimming, history management | Heavier dependency tree |
| LangGraph offers persistent state checkpoints | Abstraction can obscure failure points |
| Multi-provider swap with one config line | Overkill for a focused 4-tool agent |
| Memory and summarization built-in | API surface changes frequently |

### Option C: Web API Backend (FastAPI) + Separate CLI Client

```
shopbot/
  server/              # FastAPI application
    app.py             # Routes: /register, /login, /chat
    auth.py            # JWT or session-token auth
    db.py              # SQLite + models
    tools.py           # Tool functions
    agent.py           # LLM loop
  client/              # Separate CLI client
    cli.py             # HTTP calls to server
```

| Pros | Cons |
|---|---|
| Multi-client support (CLI, web, API consumers) | Significant complexity overhead |
| Stateless server (scale horizontally) | Requires running a persistent server process |
| Standard auth (HTTP cookies, JWT) | 2x the code to write and maintain |
| Natural fit for production deployment | Over-engineered for a CLI-first spec |

**Recommendation:** Option A for initial delivery (simplest, fastest, most transparent). The architecture is trivially refactorable into Option C later because the business logic (tools, database layer) is cleanly separated from the IO layer in Option A's structure.

---

## 4. System Alignment: Architecture Decision Records

### 4.1 Language: Python

- SQLite3 ships with the standard library
- `openai` SDK is first-class Python
- `bcrypt` or `passlib` are pip installs
- argparse for CLI is built in

### 4.2 Framework choice: Direct OpenAI API vs. meta-framework

The spec calls for four concrete tools (place order, check status, modify order, cancel order). This is a small, deterministic surface. A meta-framework like LangChain is unnecessary -- the agentic loop can be written in ~40 lines. Direct API usage also means zero dependency churn.

### 4.3 Session management design

Session tokens are UUID4 strings. The `sessions` table:

```sql
CREATE TABLE sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

Conversation history per session is stored in a JSON file at `~/.shopbot/sessions/<token>.json` or inline in a `session_context` TEXT column. File-based storage avoids bloating the main database with message blobs.

### 4.4 SQLite-specific notes

- Enable WAL mode: `PRAGMA journal_mode=WAL;`
- Enable foreign keys: `PRAGMA foreign_keys=ON;`
- Use parameterized queries everywhere (`?` placeholders) to prevent SQL injection
- Stock-check logic must use a transaction (`BEGIN IMMEDIATE`) to prevent race conditions on concurrent order placement

---

## 5. Critical Failure Modes

### 5.1 Security Risks

| Risk | Severity | Mitigation |
|---|---|---|
| SQL injection via tool parameters | Critical | Parameterized queries; never f-string interpolation in SQL |
| Password stored in plaintext | Critical | bcrypt with cost >= 12; never log or echo passwords |
| Session token leakage (logged, displayed in history) | High | Token is a CLI flag or env var; suppress in output |
| LLM prompt injection via user input | Medium | System prompt instructs model to only use defined tools; never execute raw user input as code |
| API key exposure | High | Read from `OPENROUTER_API_KEY` env var; add to `.gitignore` |

### 5.2 Business Logic Edge Cases

- **Order placement with insufficient stock:** The `place_order` tool must check `stock_quantity` BEFORE writing the order and rollback if insufficient. Return a clear user-facing message.
- **Modify order after fulfillment:** The system must reject quantity changes on orders where `status = 'fulfilled'`. Check status first.
- **Cancel an already-cancelled order:** Idempotent -- return a message indicating the order is already cancelled.
- **Cancel a fulfilled order:** Must be rejected. Fulfilled orders are final.
- **Concurrent stock depletion:** Two users order the last item simultaneously. Mitigation: use SQLite transactions (`BEGIN IMMEDIATE` ... `COMMIT`) so the second write fails or sees the updated stock.
- **Orphan sessions:** A user registers but never completes login; a session is created but unused. Mitigation: periodic cleanup of sessions with `last_used_at` older than e.g. 24 hours.

### 5.3 LLM-Specific Failure Modes

| Risk | Severity | Mitigation |
|---|---|---|
| LLM hallucinates a tool call with invalid parameters | Medium | Validate all tool inputs against schema before executing; return a structured error as `tool_result` |
| LLM refuses to call a tool and responds generically | Low | System prompt: "You are a support agent. Use the provided tools to fulfill orders and answer queries." |
| Token limit exceeded on long conversations | Medium | Implement message truncation: keep last N exchanges (e.g. 20), optionally summarize older context |
| LLM invents order IDs or product names | Medium | Always query the database for existence before acting; never trust the LLM's internal knowledge for dynamic data |
| Cost from unlimited chat turns | Low | Set a per-session or per-user cap on API calls, or length-limit individual conversations |

### 5.4 Operational Bottlenecks

- **SQLite write lock under concurrent use:** WAL mode mitigates reads, but writes are still serialized. Acceptable for single-user CLI; for a shared CLI tool, consider a simple lock file or connection pooling.
- **No observability by default:** Add optional logging of tool calls (sanitized) and API response times. Do not log raw user messages or session tokens.
- **Cold start on first use:** The database is empty. Seed products via a `seed.py` script that populates the Products table with sample data.

---

## 6. Glossary

| Term | Definition |
|---|---|
| Tool-use loop | The LLM proposes a tool call; the application executes it and returns the result; repeat until the LLM responds directly |
| Session token | A unique identifier (UUID) that associates a CLI session with a specific user and their conversation history |
| Agentic pattern | The architectural approach where an LLM is given tools and a loop, enabling it to take multi-step actions |
| WAL mode | SQLite Write-Ahead Logging -- allows concurrent reads while a write is in progress |

---

*Report generated 2026-07-09 for ShopBot project at `C:\projects\shopbot/`.*
