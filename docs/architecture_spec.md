# Architecture Specification — ShopBot

> **Scope:** System boundaries, technology choices, data contracts, infrastructure topology, and security posture.  
> **Does not cover:** Feature implementation details, UI/UX flows, or per-function specifications.

---

## 1. Tech Stack

### 1.1 Language & Runtime

| Property | Value |
|---|---|
| Language | Python 3.12.7 |
| Runtime | CPython (no JIT, no container runtime required) |
| Package manager | pip 24.2 |
| OS target | Windows 11 (primary dev), POSIX-compatible (deployment) |
| Version control | Git 2.51.0 |

### 1.2 Database

| Property | Value |
|---|---|
| Engine | SQLite 3 (stdlib `sqlite3`) |
| Version (bundled) | Ships with CPython 3.12 — no standalone install |
| Concurrency mode | WAL (`PRAGMA journal_mode=WAL`) |
| Foreign keys | `PRAGMA foreign_keys=ON` (enabled per-connection) |
| Isolation | `BEGIN IMMEDIATE` for write transactions |
| File location | `~/.shopbot/shopbot.db` |
| No ORM | Raw SQL via `sqlite3` module. No SQLAlchemy or Alembic. |

### 1.3 External Dependencies (Production)

| Package | Version (installed) | Purpose |
|---|---|---|
| `openai` | *(latest)* | OpenAI Chat Completions API client |
| `bcrypt` | 3.2.0 | Password hashing (cost ≥ 12) |
| `click` | 8.3.0 | CLI argument parsing and subcommand routing |
| `pydantic` | 2.12.4 | Input validation for tool parameters and models |

### 1.4 External Dependencies (Dev)

| Package | Version (installed) | Purpose |
|---|---|---|
| `black` | 24.8.0 | Code formatting (line length 88) |
| `flake8` | 7.0.0 | Linting |
| `mypy` | 1.11.2 | Static type checking |
| `pytest` | 7.4.4 | Test runner |
| `pytest-cov` | *(latest)* | Coverage reporting |

### 1.5 LLM Provider

| Property | Value |
|---|---|
| Provider | OpenRouter (unified API gateway) |
| SDK | `openai` Python SDK routed to OpenRouter (no LangChain) |
| Model | `openai/gpt-4o` (primary); `openai/gpt-4o-mini` (cheaper alternative) |
| API base | `https://openrouter.ai/api/v1` |
| Auth mechanism | Bearer token via `OPENROUTER_API_KEY` env var |
| Max tokens (per turn) | 1024 (configurable) |
| Rationale | OpenRouter provides free/low-cost tiers ideal for learning. The `openai` SDK with a custom `base_url` makes this a drop-in — no code changes if switching to direct OpenAI later |

**Model flexibility:** Because OpenRouter proxies many providers, the `model` string can be swapped to any supported model (e.g. `"openai/gpt-4o-mini"`, `"meta-llama/llama-3-8b"`) without changing the application code. Tool/function calling is supported on all OpenAI-compatible models.

### 1.6 CLI Interface

- **Entry point:** `python -m shopbot <command> [args]`
- **Click subcommands:** `register`, `login`, `chat`, `--help`
- **Session token:** passed as `--token` flag or persisted to `~/.shopbot/session.txt`

---

## 2. Data Models

### 2.1 Entity-Relationship Overview

```
users  1─────N  sessions        (one user can have many sessions)
users  1─────N  orders           (one user can place many orders)
products 1─────N  orders         (one product appears in many orders)
```

All relationships are enforced by foreign key constraints at the SQLite level.

### 2.2 Schema: `users`

```sql
CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);
```

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PK AUTOINCREMENT` | Internal identifier, never exposed via CLI |
| `username` | `TEXT` | `NOT NULL UNIQUE` | Unique per user. Application validates format (alphanumeric, 3–32 chars) |
| `password_hash` | `TEXT` | `NOT NULL` | bcrypt output string (60 chars). Cost factor ≥ 12 |
| `created_at` | `TEXT` | `NOT NULL DEFAULT datetime('now')` | ISO-8601 format |

### 2.3 Schema: `sessions`

```sql
CREATE TABLE sessions (
    token       TEXT    PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    last_used_at TEXT   NOT NULL DEFAULT (datetime('now'))
);
```

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `token` | `TEXT` | `PK` | UUID4 string (36 chars) |
| `user_id` | `INTEGER` | `FK → users(id)` | CASCADE delete is NOT set — orphan detection is application-level |
| `created_at` | `TEXT` | `NOT NULL DEFAULT datetime('now')` | ISO-8601 |
| `last_used_at` | `TEXT` | `NOT NULL DEFAULT datetime('now')` | Updated on every `chat` command. Used for session expiry (24h inactivity) |

**Conversation history storage:** File-system based, not in the database. Each session's message history is a JSON array stored at:

```
~/.shopbot/sessions/<token>.json
```

Rationale: message blobs can grow large (token budgets up to 200K). Keeping them out of SQLite avoids DB bloat and simplifies truncation logic (delete + rewrite a file).

### 2.4 Schema: `products`

```sql
CREATE TABLE products (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    price           REAL    NOT NULL,
    stock_quantity  INTEGER NOT NULL DEFAULT 0,
    description     TEXT    DEFAULT ''
);
```

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PK AUTOINCREMENT` | |
| `name` | `TEXT` | `NOT NULL` | Display name for the product |
| `price` | `REAL` | `NOT NULL` | Price in a single currency (USD assumed). Must be ≥ 0 |
| `stock_quantity` | `INTEGER` | `NOT NULL DEFAULT 0` | Current available count. Decremented on order placement |
| `description` | `TEXT` | `DEFAULT ''` | Free-text product description |

### 2.5 Schema: `orders`

```sql
CREATE TABLE orders (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    product_id      INTEGER NOT NULL REFERENCES products(id),
    quantity        INTEGER NOT NULL CHECK (quantity > 0),
    status          TEXT    NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'fulfilled', 'cancelled')),
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);
```

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `INTEGER` | `PK AUTOINCREMENT` | |
| `user_id` | `INTEGER` | `FK → users(id)` | Order owner |
| `product_id` | `INTEGER` | `FK → products(id)` | Ordered product |
| `quantity` | `INTEGER` | `CHECK (quantity > 0)` | Must be positive |
| `status` | `TEXT` | `DEFAULT 'pending'`, `CHECK (pending\|fulfilled\|cancelled)` | State machine: `pending → fulfilled` or `pending → cancelled`. Fulfilled is terminal |
| `created_at` | `TEXT` | `NOT NULL DEFAULT datetime('now')` | ISO-8601 |

### 2.6 Valid State Transitions

```
pending  ──→  fulfilled   (terminal)
pending  ──→  cancelled   (terminal)
fulfilled ──→  cancelled   (forbidden)
cancelled ──→  any         (forbidden, idempotent)
```

### 2.7 Data Primitives (Pydantic Models)

All data crossing the application boundary (LLM → tool, tool → user, DB → service) is validated through Pydantic models defined in `models.py`.

| Model | Source | Fields (abbreviated) |
|---|---|---|
| `UserCreate` | CLI input | `username: str`, `password: str` |
| `UserLogin` | CLI input | `username: str`, `password: str` |
| `SessionInfo` | DB query | `token: str`, `user_id: int`, `created_at: datetime` |
| `Product` | DB query | `id: int`, `name: str`, `price: float`, `stock: int`, `description: str` |
| `OrderInput` | LLM tool params | `product_id: int`, `quantity: int` |
| `OrderStatus` | DB query | `order_id: int`, `product_name: str`, `quantity: int`, `status: str`, `created_at: datetime` |

No Pydantic models are used at the DB layer — raw `sqlite3.Row` dicts are consumed by service functions.

---

## 3. Infrastructure Map

### 3.1 Deployment Topology

```
┌──────────────────────────────────────────────────┐
│              End User Machine                     │
│                                                   │
│  Terminal ─→ CLI (click) ─→ Agent Loop           │
│                                   │               │
│                         ┌─────────┴──────────┐    │
│                         ▼                     ▼    │
│                  SQLite (local)        OpenRouter  │
│                  ~/.shopbot/          API (HTTPS)  │
│                  shopbot.db           openrouter.ai│
│                  sessions/*.json                   │
│                                                   │
│                         OpenRouter forwards to     │
│                         model of choice (e.g.      │
│                         openai/gpt-4o, etc.)       │
└──────────────────────────────────────────────────┘
```

**Key properties:**
- **Single-machine deployment.** There is no server, no network daemon, no multi-tenant host.
- **All state is local.** The database and session files live on the end user's filesystem.
- **The only external call** is the outbound HTTPS request to `openrouter.ai:443`.
- **No reverse proxy, load balancer, or container orchestration** is involved.

### 3.2 Future Web API Boundary (Option C mapped)

The current architecture (Option A) is a flat module layout inside a single process. The service and data layers are already decoupled from the IO layer, so the system can be split into a FastAPI server + separate CLI client without rewriting business logic:

```
┌────────────┐     HTTPS      ┌──────────────────┐     ┌──────────────┐
│ CLI Client │ ─────────────→ │ FastAPI Server    │ ──→ │ SQLite /     │
│ (httpx)    │ ←───────────── │ (uvicorn)         │ ←── │ PostgreSQL   │
└────────────┘                │ - auth routes     │     └──────────────┘
                              │ - chat endpoint   │
                              │ - tool dispatch   │     ┌──────────────┐
                              │ - agentic loop    │ ──→ │ OpenRouter   │
                              └──────────────────┘     │ API          │
                                                       └──────────────┘
```

**Data layer transition path:**
- SQLite → PostgreSQL if multi-process concurrency becomes a bottleneck.
- File-based session history → `session_context` column or a dedicated `conversations` table.

### 3.3 Caching Strategy

| Cache Target | Mechanism | Scope | TTL |
|---|---|---|---|
| LLM response | None — responses are non-deterministic and per-session | — | — |
| Product catalog | In-memory dict reloaded on write (optional optimization) | Process-local | Until next write |
| Conversation history | File read on session resume, append on each turn | Per-session file | Duration of session |

**Intentional lack of a distributed cache layer:** The single-user, single-process deployment does not warrant Redis or Memcached. If a future web API introduces multi-tenancy, a read-through cache for the product catalog (Redis or in-process LRU) is the first addition.

### 3.4 Third-Party API Dependencies

| Service | Dependency Type | Failover | Rate Limit |
|---|---|---|---|
| OpenRouter API | **Hard** — no operation without it | None; if the API is unreachable, the CLI returns an error | OpenRouter tier limits apply (429 handling required). Free-tier models may have stricter rate limits |

**SL-1 (Single Source of Latency)**: End-to-end response time is dominated by the OpenRouter + model API round-trip (~1–5 seconds on average). OpenRouter adds minimal proxy overhead (~50ms). The local SQLite operations are sub-millisecond.

### 3.5 Data Storage Layout

```
~/.shopbot/
├── shopbot.db              # SQLite database (all relational data)
├── sessions/               # Per-session conversation histories
│   ├── <uuid4-token>.json  # JSON array of message dicts
│   └── <uuid4-token>.json
└── session.txt             # (Optional) last-used session token
```

**Initialization:** The directory and `sessions/` subdirectory are created on first run if absent. The DB schema is initialized via `db.py` at startup using `CREATE TABLE IF NOT EXISTS`.

---

## 4. Security Posture

### 4.1 Authentication Mechanics

#### 4.1.1 Password Registration

```
User provides username + password
    → Service validates format (length, allowed characters)
    → bcrypt.hashpw(password, bcrypt.gensalt(rounds=12))
    → INSERT INTO users (username, password_hash)
```

- Password is never logged, echoed, or stored in plaintext at any point.
- `bcrypt.gensalt(rounds=12)` — cost factor 12 (= 2¹² iterations). This is the lowest acceptable threshold; higher costs (13–15) may be adopted as hardware improves.
- The application layer validates minimum password length (8 chars) and rejects common patterns, but bcrypt handles the cryptographic strength.

#### 4.1.2 Authentication & Session Creation

```
User provides username + password
    → SELECT password_hash FROM users WHERE username = ?
    → bcrypt.checkpw(provided_password, stored_hash)
    → If match: INSERT INTO sessions (token=uuid4(), user_id=...)
    → Return token to CLI
```

- `token` is a UUID4 string (122 bits of entropy, 36 chars).
- Token is returned to the CLI and either stored in `~/.shopbot/session.txt` or held in-memory for the session duration.
- SQL UNIQUE collision on token UUIDs is not handled — UUID4 collision probability is negligible.

#### 4.1.3 Session Validation

```
On every chat command:
    → SELECT user_id, last_used_at FROM sessions WHERE token = ?
    → If no row: reject with "Invalid session. Please login again."
    → If last_used_at < (now - 24h): reject with "Session expired. Please login again."
    → UPDATE sessions SET last_used_at = datetime('now') WHERE token = ?
    → Proceed with conversation
```

- Session expiry is 24 hours of inactivity (configurable via constant).
- There is no session refresh mechanism — users must re-authenticate after expiry.

### 4.2 Data Encryption Standards

#### 4.2.1 At Rest

| Data | Encryption | Key Management |
|---|---|---|
| `users.password_hash` | bcrypt (algorithm-level, not disk-level) | N/A — bcrypt is self-contained (salt embedded in output) |
| `session` tokens | Plaintext in DB | No application-level encryption — security relies on filesystem permissions |
| API key | Plaintext in environment variable | User-managed; OS-level secret storage recommended (Windows Credential Manager, macOS Keychain) |
| Conversation histories | Plaintext JSON files | No application-level encryption; `~/.shopbot/` permissions are user responsibility |

**Recommendation:** The `~/.shopbot/` directory should be `chmod 700` (POSIX) or equivalent ACL (Windows). The application does not enforce this — documented user responsibility.

**No disk-level encryption is provided.** The application relies on the OS (BitLocker, FileVault, LUKS) for full-disk encryption. This is an acceptable trade-off for a CLI tool operating on a single-user machine.

#### 4.2.2 In Transit

| Channel | Protocol | Encryption |
|---|---|---|
| CLI → OpenRouter API | HTTPS / TLS 1.3 | yes |
| CLI → local SQLite | Unix socket / local file | no (localhost) |
| CLI → local filesystem | OS syscall | no |

**OpenRouter API only accepts HTTPS.** The CLI never sends credentials or data over unencrypted channels.

### 4.3 Threat Model (System Boundary View)

| Threat | Vector | Mitigation |
|---|---|---|
| Credential disclosure | `.bash_history`, process listing | Password read via `getpass()` (no stdin echo). API key from env var, not CLI arg |
| Session hijacking | Token file read by another process | File permissions on `~/.shopbot/`. Token never logged |
| SQL injection | LLM-generated tool parameters | Parameterized queries (`?` placeholders) exclusively. Pydantic validation of all tool input |
| API key leak | `.env` committed to git | `~/.shopbot/` in `.gitignore`. Env var vs. checked-in file |
| Prompt injection | User message contains tool-call instructions | System prompt constrains the LLM to only use defined tools. Tool input validated at application layer before execution |
| Race condition (stock) | Concurrent `place_order` calls | `BEGIN IMMEDIATE` transaction isolates the read-check-write sequence |

### 4.4 Security Boundaries Diagram

```
User (untrusted) ──→ CLI ──→ Service Layer ──→ DB / OpenRouter
     │                    │         │
     │ (trust boundary 1) │         └── Tool input validated via Pydantic
     │                    │             (trust boundary 3)
     │                    └── Session token validated
     │                        (trust boundary 2)
     └── Password hashed before any storage
         (trust boundary 1)
```

- **Trust Boundary 1:** The user's machine. All inputs from the terminal are treated as untrusted.
- **Trust Boundary 2:** The application. Session tokens gate access to conversation state and order operations.
- **Trust Boundary 3:** The LLM. Even though the LLM generates tool parameters, they are validated at the application boundary before execution. The LLM is never trusted to produce correct database queries or authentication decisions.

### 4.5 Environment Variable Reference

| Variable | Required | Purpose | Example |
|---|---|---|---|
| `OPENROUTER_API_KEY` | Yes | OpenRouter API authentication | `sk-or-v1-...` |
| `OPENAI_BASE_URL` | No | Override API base URL (defaults to `https://openrouter.ai/api/v1` in `config.py`) | `https://api.openai.com/v1` |
| `SHOPBOT_DB_PATH` | No | Override default `~/.shopbot/shopbot.db` | `/data/shopbot.db` |
| `SHOPBOT_SESSION_DIR` | No | Override default `~/.shopbot/sessions` | `/tmp/sessions` |

---

## 5. System Boundaries (Summary)

| Boundary | Owner | External Interface | Protocol |
|---|---|---|---|
| User ↔ CLI | User terminal | stdin/stdout | Text (UTF-8) |
| CLI ↔ Service Layer | Application | Function calls | Python import |
| Service ↔ Data Layer | Application | Function calls (`db.py`) | Python import |
| Data ↔ SQLite file | Application | `sqlite3` module | Local file I/O |
| Application ↔ OpenRouter API | Application | `openai` SDK (with `base_url=https://openrouter.ai/api/v1`) | HTTPS / TLS 1.3 |
| Application ↔ Session files | Application | File I/O (`json`) | Local file I/O |

Every boundary crossing is a validation point:
- **User input:** Validated immediately at the CLI (format constraints) and again at the service layer (domain logic).
- **LLM output:** Tool parameters validated via Pydantic before execution.
- **DB input:** Parameterized queries prevent injection — no additional validation needed at the SQL layer.
- **API responses:** HTTP status checked; JSON payload assumed well-formed.

---

## 6. Configuration & Contract Schema

All configuration is defined in `config.py` as module-level constants, read from environment variables with sensible defaults. No configuration file (`.ini`, `.yaml`, `.toml`) is used — the project is small enough that env vars plus `config.py` is sufficient.

```python
# config.py — Contract (all values subject to override via env vars)

# Hard requirement
OPENROUTER_API_KEY: str          # os.environ["OPENROUTER_API_KEY"]
OPENAI_BASE_URL: str             # "https://openrouter.ai/api/v1"

# Paths (with defaults)
DB_PATH: Path                    # Path.home() / ".shopbot" / "shopbot.db"
SESSIONS_DIR: Path               # Path.home() / ".shopbot" / "sessions"

# Security constants
BCRYPT_COST: int                 # 12
SESSION_MAX_AGE_HOURS: int       # 24

# LLM constants
LLM_MODEL: str                   # "gpt-4o"
LLM_MAX_TOKENS: int              # 1024
MESSAGE_HISTORY_LIMIT: int       # 20 (pairs)
```

---

*Document version 1.0 — Generated 2026-07-09. Derives from `docs/research/research.md` and `CLAUDE.md`.*