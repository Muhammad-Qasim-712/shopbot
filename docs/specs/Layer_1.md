# Layer 1: Authentication & Session Management Specification

**Features Covered:** FEAT-004 (User Registration), FEAT-005 (User Login & Session Creation), FEAT-006 (Session Validation & Expiry)

**Layer Dependencies:** FEAT-001 (Project Scaffold), FEAT-002 (Config), FEAT-003 (Database)

---

## 1. Goal

Layer 1 implements the complete authentication and session management subsystem for ShopBot. It provides user registration with secure password hashing, credential-based login with UUID4 session token generation, and session validation with 24-hour sliding-window expiry. This layer operates entirely at the service/data layer — no CLI, no session file persistence, no LLM integration. It exposes pure Python functions in `auth.py` backed by SQLite via `db.py`, forming the security foundation for all downstream layers (CLI, Agent, Tools).

---

## 2. Functional Requirements

### 2.1 Database Schema References

**Table: `users`**
```sql
CREATE TABLE users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Table: `sessions`**
```sql
CREATE TABLE sessions (
    token       TEXT PRIMARY KEY,           -- UUID4 string
    user_id     INTEGER NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

**Index:** `CREATE INDEX idx_sessions_user_id ON sessions(user_id);`

### 2.2 Function Signatures

#### `register_user(username: str, password: str, conn: sqlite3.Connection | None = None) -> dict`
Registers a new user account.

**Input Validation:**
- `username`: Must match regex `^[a-zA-Z0-9]{3,32}$` (alphanumeric, 3–32 chars)
- `password`: Minimum 8 characters; rejects common patterns (see §2.3)

**Parameters:**
- `conn`: Optional shared connection for transaction composition. If `None` (default), opens/closes own connection.

**Return Value (Success):**
```python
{"success": True, "user_id": int}
```

**Return Value (Error):**
```python
{"success": False, "error": str}  # error codes: "invalid_username", "invalid_password", "username_taken"
```

**Behavior:**
1. Validate password first per §2.3 rules. If invalid → return `{"success": False, "error": "invalid_password"}` immediately (password-first validation avoids username enumeration via error order).
2. Validate username per §2.3 rules. If invalid → return `{"success": False, "error": "invalid_username"}`.
3. Hash password with `bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(rounds=BCRYPT_COST))`
4. If `conn` is `None`: open connection, `BEGIN IMMEDIATE`, execute, `COMMIT`, close.
   If `conn` provided: assume caller manages `BEGIN IMMEDIATE`/`COMMIT`/`ROLLBACK`; execute on `conn`.
5. On `sqlite3.IntegrityError` (UNIQUE constraint on username) → return `{"success": False, "error": "username_taken"}`
6. Never log or return the password or hash

**Note on bcrypt 72-byte limit:** bcrypt truncates passwords at 72 bytes. UTF-8 encoding means non-ASCII characters may reduce effective character length. This is standard bcrypt behavior; **MVP does not enforce a max byte length** — truncation is silent and acceptable for the threat model.

---

#### `login_user(username: str, password: str, conn: sqlite3.Connection | None = None) -> dict`
Authenticates a user and creates a new session token.

**Input Validation:**
- `username`: Non-empty string (existence validated via DB lookup)
- `password`: Non-empty string

**Parameters:**
- `conn`: Optional shared connection for transaction composition. If `None` (default), opens/closes own connection.

**Return Value (Success):**
```python
{"success": True, "token": str}  # UUID4 string
```

**Return Value (Error):**
```python
{"success": False, "error": str}  # error codes: "invalid_credentials"
```

**Behavior:**
1. Look up user by username (read query)
2. If not found → return `{"success": False, "error": "invalid_credentials"}` (same as wrong password — no user enumeration)
3. Verify password with `bcrypt.checkpw(password.encode('utf-8'), stored_hash)`
4. If verification fails → return `{"success": False, "error": "invalid_credentials"}`
5. Generate UUID4 token: `str(uuid.uuid4())`
6. Insert session row with `created_at = last_used_at = CURRENT_TIMESTAMP`
   - If `conn` is `None`: own connection, `BEGIN IMMEDIATE`, `COMMIT`, close
   - If `conn` provided: execute on `conn` (caller manages transaction)
7. **Opportunistic cleanup:** If `conn` is `None` (standalone call), run `DELETE FROM sessions WHERE last_used_at < datetime('now', '-24 hours')` in the same transaction after session insert.
8. Return token
9. **Never log or print the token**

**Note on bcrypt 72-byte limit:** Same as registration — `bcrypt.checkpw(password.encode('utf-8'), ...)` uses UTF-8 encoding; truncation behavior is identical.

**Concurrent sessions:** Multiple active sessions per user are allowed (Model A). Each login creates a distinct token/row. Sessions expire independently after 24h inactivity. No session limit enforced at Layer 1. Layer 4 (CLI) may implement a soft limit (e.g., warn after 10 sessions).

---

#### `validate_session(token: str, conn: sqlite3.Connection | None = None) -> dict`
Validates a session token and updates `last_used_at` (sliding window).

**Input Validation:**
- `token`: UUID4 string (no format pre-validation — DB lookup is the source of truth)

**Parameters:**
- `conn`: Optional shared connection for transaction composition. If `None` (default), opens/closes own connection.
  **Critical:** When `conn` is provided, the caller **MUST** have an active `BEGIN IMMEDIATE` transaction on that connection. `validate_session` performs a check-then-update (read `last_used_at`, then `DELETE` or `UPDATE`) — both must execute in the same transaction for atomicity.

**Return Value (Success):**
```python
{"success": True, "user_id": int}
```

**Return Value (Error):**
```python
{"success": False, "error": str}  # error codes: "session_not_found", "session_expired"
```

**Behavior:**
1. Query session by token with `last_used_at` (no format pre-validation — see rationale below)
2. If no row → `{"success": False, "error": "session_not_found"}`
3. Compute expiry: `last_used_at < datetime('now', '-24 hours')` — **strict inequality**. A session is valid at exactly 24h (e.g., `last_used_at = 12:00:00` is valid at `12:00:00` next day, expired at `12:00:01`).
4. If expired → `DELETE FROM sessions WHERE token = ?` then return `{"success": False, "error": "session_expired"}`
5. If valid → `UPDATE sessions SET last_used_at = CURRENT_TIMESTAMP WHERE token = ?`
6. Return `{"success": True, "user_id": user_id}`
7. Use `BEGIN IMMEDIATE` transaction for check-and-update atomicity
8. **Never log or print the token**

**Timezone:** All timestamps (`CURRENT_TIMESTAMP`, `datetime('now')`, `last_used_at`, `created_at`) are **UTC**. SQLite's `CURRENT_TIMESTAMP` and `datetime('now')` both return UTC. No timezone conversion occurs.

**Rationale for no format pre-validation:** The only valid source of tokens is `login_user()` (Layer 1) which generates UUID4 via `uuid.uuid4()`. The CLI (Layer 4) stores/retrieves tokens opaquely. A malformed token can only reach `validate_session` via: (a) manual `session.txt` corruption, (b) cross-device sync error, (c) future migration. In all cases, the DB lookup returns "not found" — which is semantically correct and avoids a `uuid.UUID()` call. The `"invalid_token_format"` error code is removed; `"session_not_found"` covers all invalid tokens uniformly.

---

#### `delete_expired_sessions(conn: sqlite3.Connection | None = None) -> int`
Removes all expired sessions from the database.

**Parameters:**
- `conn`: Optional shared connection for transaction composition. If `None` (default), opens/closes own connection.
  **Critical:** When `conn` is provided, the caller **MUST** have an active `BEGIN IMMEDIATE` transaction on that connection.

**Return Value:** Number of deleted rows (`int`)

**Behavior:**
1. `DELETE FROM sessions WHERE last_used_at < datetime('now', '-24 hours')`
2. Return `cursor.rowcount`

**Invocation strategy (MVP):** Called opportunistically by `login_user()` *after* successful session insert. This bounds expired-row accumulation to "at most one login cycle per user" without adding latency to the hot path (`validate_session`). The cleanup runs in the same transaction as the session insert.

**Rationale:** No background workers, cron, or maintenance commands exist in MVP. Opportunistic cleanup on login is zero-user-impact, requires no new CLI surface, and keeps the sessions table small for a single-user CLI. `validate_session` does NOT call cleanup (avoids read-path latency).

---

### 2.3 Password Validation Rules

**Username:**
- Regex: `^[a-zA-Z0-9]{3,32}$`
- Reject: empty, < 3 chars, > 32 chars, non-alphanumeric (underscore, hyphen, spaces, unicode)

**Password:**
- Minimum length: 8 characters
- Reject common patterns (case-insensitive substring match):
  - `password`, `123456`, `12345678`, `qwerty`, `admin`, `letmein`, `welcome`, `monkey`, `dragon`, `111111`, `abc123`, `password1`, `qwerty123`
  - Sequential characters: `12345`, `abcde`, `qwert`
- Reject if password == username (case-insensitive)
- Allow: Unicode characters, spaces, special characters (no restrictions beyond length and deny-list)
- **Never log, print, return, or store plaintext password**

---

### 2.4 Session Token Specifications

- **Format:** UUID4 (RFC 4122) — `xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx` where `y` ∈ `[8,9,a,b]`
- **Generation:** `uuid.uuid4()` (cryptographically secure random)
- **Uniqueness:** UUID4 collision probability negligible; DB primary key enforces uniqueness
- **Expiry:** Sliding window — 24 hours from `last_used_at`
- **Storage:** Plain text in `sessions.token` (PK); not hashed (token is the credential)
- **Security:** Never logged, never printed, never returned in error messages

---

### 2.6 bcrypt Configuration (MVP)

- **Cost factor:** Fixed at `BCRYPT_COST = 12` (from `config.py`). **Immutable for MVP** — no rotation, no config migration, no version negotiation.
- **Hash generation:** `bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(rounds=BCRYPT_COST))` — **must reference the constant**, not a literal.
- **Verification:** `bcrypt.checkpw(password.encode('utf-8'), stored_hash)` — automatically uses cost encoded in hash.
- **Future rotation (out of scope):** If cost increases, new registrations use higher cost; existing hashes verify unchanged. No rehash-on-login in MVP.

| Operation | Transaction Mode | Isolation |
|-----------|------------------|-----------|
| `register_user` | `BEGIN IMMEDIATE` | Serialized (prevents duplicate username race) |
| `login_user` | `BEGIN IMMEDIATE` | Serialized (session insert) |
| `validate_session` | `BEGIN IMMEDIATE` | Serialized (check-then-update atomicity) |
| `delete_expired_sessions` | `BEGIN IMMEDIATE` | Serialized (bulk delete) |

All write operations use `BEGIN IMMEDIATE` to prevent race conditions. Read-only queries (e.g., user lookup by username) use default read transaction.

---

## 3. Edge Cases & Rules

| # | Scenario | Handling |
|---|----------|----------|
| 1 | **Duplicate username registration** | `sqlite3.IntegrityError` on UNIQUE constraint → return `{"success": False, "error": "username_taken"}` — never expose internal error |
| 2 | **Username too short (< 3)** | Return `{"success": False, "error": "invalid_username"}` |
| 3 | **Username too long (> 32)** | Return `{"success": False, "error": "invalid_username"}` |
| 4 | **Username non-alphanumeric** | Return `{"success": False, "error": "invalid_username"}` (underscore, hyphen, space, emoji, unicode letters all rejected) |
| 5 | **Password too short (< 8)** | Return `{"success": False, "error": "invalid_password"}` |
| 6 | **Password in common deny-list** | Return `{"success": False, "error": "invalid_password"}` — case-insensitive substring match |
| 7 | **Password == username (case-insensitive)** | Return `{"success": False, "error": "invalid_password"}` |
| 8 | **Password unicode / special chars** | Allowed (no restriction beyond length and deny-list) |
| 9 | **bcrypt hash verification failure** | Returns `False` → treated as "invalid credentials" (same as user not found) |
| 10 | **bcrypt cost factor < 12** | Rejected at config level — `BCRYPT_COST = 12` constant enforced |
| 11 | **bcrypt hash corruption / wrong format** | `bcrypt.checkpw` raises `ValueError` → treat as "invalid credentials" |
| 12 | **UUID4 token generation collision** | Astronomically improbable; DB PK constraint would catch → retry once with new UUID4 |
| 13 | **Invalid UUID4 token format** | DB lookup returns no row → `{"success": False, "error": "session_not_found"}` (uniform handling — no format pre-validation) |
| 14 | **Session not found (valid UUID4, no row)** | Return `{"success": False, "error": "session_not_found"}` |
| 15 | **Session expired (last_used_at > 24h ago)** | DELETE row, return `{"success": False, "error": "session_expired"}` |
| 16 | **Valid session — sliding window update** | `UPDATE sessions SET last_used_at = CURRENT_TIMESTAMP WHERE token = ?` in same transaction |
| 17 | **Concurrent session validation for same token** | `BEGIN IMMEDIATE` serializes; second request waits, sees updated `last_used_at`, extends window |
| 18 | **Concurrent login for same user** | Each login creates distinct UUID4 token + session row — multiple concurrent sessions allowed |
| 19 | **Concurrent registration same username** | `BEGIN IMMEDIATE` serializes; second gets `IntegrityError` → "username_taken" |
| 20 | **Password never logged/returned** | Enforced by code review rule — no `print`, `logging`, or return of `password` or `password_hash` |
| 21 | **Session token never logged/printed** | Enforced by code review — token only returned in `login_user` success dict, never logged |
| 22 | **Empty sessions table** | `validate_session` → "session_not_found"; `delete_expired_sessions` → returns 0 |
| 23 | **All sessions expired** | `delete_expired_sessions` deletes all rows, returns count |
| 24 | **bcrypt cost factor change** | Existing hashes still verify (bcrypt encodes cost in hash); new hashes use current cost |
| 25 | **Session token in logs/CLI output** | Forbidden by Layer 1 spec — Layer 4 (CLI) must not print token to stdout/stderr |

---

## 4. User Scenarios

### 4.1 New User Registration → Login → Chat
1. User runs `shopbot register --username alice --password "SecurePass123!"`
2. `register_user("alice", "SecurePass123!")` → `{"success": True, "user_id": 1}`
3. User runs `shopbot login --username alice --password "SecurePass123!"`
4. `login_user("alice", "SecurePass123!")` → `{"success": True, "token": "a1b2c3d4-..."}`
5. CLI stores token to `~/.shopbot/session.txt` (Layer 4)
6. User runs `shopbot chat "show me products"`
7. CLI reads token, calls `validate_session(token)` → `{"success": True, "user_id": 1}`
8. Agent loop proceeds with authenticated `user_id`

### 4.2 Existing User Login → Session Validation → Chat
1. User runs `shopbot login --username bob --password "Secret123!"`
2. `login_user("bob", "Secret123!")` → new UUID4 token
3. Subsequent `shopbot chat` calls validate session via `validate_session(token)`
4. Each valid request slides `last_used_at` forward 24 hours

### 4.3 Expired Session → Re-login Required
1. User has valid token in `~/.shopbot/session.txt`
2. User inactive for > 24 hours
3. User runs `shopbot chat "hello"`
4. CLI calls `validate_session(token)` → returns `{"success": False, "error": "session_expired"}`
5. CLI prints "Session expired. Please log in again." (Layer 4)
6. User runs `shopbot login` again

### 4.4 Invalid/Expired Token → Clear Error Message
1. User manually corrupts `~/.shopbot/session.txt` (or token expires)
2. `validate_session("not-a-uuid")` → `{"success": False, "error": "session_not_found"}`
3. `validate_session("valid-uuid-but-expired")` → `{"success": False, "error": "session_expired"}`
4. CLI maps error codes to user-friendly messages (Layer 4)

### 4.5 Concurrent Login Sessions for Same User
1. User logs in on Device A → token A created
2. User logs in on Device B → token B created (distinct UUID4)
3. Both tokens valid simultaneously; each has independent `last_used_at`
4. Device A chat → slides token A expiry
5. Device B inactive 24h → token B expires; token A unaffected
6. `delete_expired_sessions()` cleans up token B only

### 4.6 Duplicate Registration Attempt
1. User registers `alice` / `pass123` → success
2. User (or attacker) tries `register_user("alice", "different")`
3. `IntegrityError` on UNIQUE(username) → returns `{"success": False, "error": "username_taken"}`
4. No information leaked about whether password was correct

---

## 5. Boundary Rules

### 5.1 Input Validation Boundaries

| Field | Min | Max | Pattern | Reject Examples |
|-------|-----|-----|---------|-----------------|
| `username` | 3 | 32 | `^[a-zA-Z0-9]{3,32}$` | `ab`, `a@b`, `user_name`, `user-name`, `usér`, `""`, `a"*33` |
| `password` | 8 | 128* | deny-list substring | `password`, `Password1`, `12345678`, `qwerty123`, `admin123`, `username` (case-insensitive) |
| `token` (validate) | 36 | 36 | UUID4 regex | `""`, `"not-a-uuid"`, `"00000000-0000-0000-0000-000000000000"`, `"a1b2c3d4-e5f6-1890-abcd-ef1234567890"` (v1) |

*Password max 128 chars enforced by bcrypt input limit (72 bytes effective); validation caps at 128 for safety.

### 5.2 Timeout Handling
- SQLite operations: rely on default timeout (5s); no explicit timeout in Layer 1
- bcrypt hashing: ~100–300ms at cost=12; no timeout wrapper in Layer 1
- Network timeouts: N/A (Layer 1 has no network I/O)

### 5.3 Empty States
- Empty `users` table: `register_user` works; `login_user` returns "invalid_credentials"
- Empty `sessions` table: `validate_session` → "session_not_found"; `delete_expired_sessions` → returns 0
- Expired sessions only: `validate_session` cleans up single token; `delete_expired_sessions` bulk cleans

### 5.4 Database Transaction Isolation
- All write operations use `BEGIN IMMEDIATE` → `SERIALIZABLE` isolation
- `validate_session` check-then-update is atomic: no lost updates on `last_used_at`
- `register_user` and `login_user` serialize on `users` and `sessions` tables respectively

### 5.5 Session Cleanup Behavior
- `delete_expired_sessions()` deletes rows where `last_used_at < datetime('now', '-24 hours')`
- Called by maintenance script (Layer 5), not on every validation
- Does not affect active sessions (sliding window based on `last_used_at`)

### 5.6 Expired Session Cleanup Task Behavior
- Runs periodically (e.g., daily cron or Layer 5 maintenance command)
- Deletes in batches if table large (Layer 5 concern)
- Layer 1 function is stateless, idempotent, returns delete count

---

## 6. Acceptance Criteria

### 6.1 Registration (FEAT-004)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | Valid username (alphanum 3–32), valid password (≥8, not in deny-list) | `{"success": True, "user_id": int > 0}` | `assert result["success"] and isinstance(result["user_id"], int)` |
| 2 | Duplicate username | `{"success": False, "error": "username_taken"}` | `assert result == {"success": False, "error": "username_taken"}` |
| 3 | Username < 3 chars | `{"success": False, "error": "invalid_username"}` | `assert result["error"] == "invalid_username"` |
| 4 | Username > 32 chars | `{"success": False, "error": "invalid_username"}` | `assert result["error"] == "invalid_username"` |
| 5 | Username non-alphanumeric | `{"success": False, "error": "invalid_username"}` | `assert result["error"] == "invalid_username"` |
| 6 | Password < 8 chars | `{"success": False, "error": "invalid_password"}` | `assert result["error"] == "invalid_password"` |
| 7 | Password in deny-list (case-insensitive) | `{"success": False, "error": "invalid_password"}` | Test each deny-list entry |
| 8 | Password == username (case-insensitive) | `{"success": False, "error": "invalid_password"}` | `assert result["error"] == "invalid_password"` |
| 9 | Password unicode/special chars allowed | Success if ≥8 chars and not in deny-list | `assert register_user("user", "密码1234!")["success"]` |
| 10 | Password never in logs/returns | Code review: no `password` in `print`, `logging`, return dict | Manual code review |
| 11 | bcrypt cost ≥ 12 | `bcrypt.gensalt(rounds=12)` used | Code review; verify hash prefix `$2b$12$` |
| 12 | Register < 100ms (local SQLite) | `timeit` median < 100ms | Benchmark test |

### 6.2 Login & Session Creation (FEAT-005)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | Valid credentials | `{"success": True, "token": "uuid4-string"}` | `assert uuid.UUID(result["token"], version=4)` |
| 2 | Wrong password | `{"success": False, "error": "invalid_credentials"}` | `assert result["error"] == "invalid_credentials"` |
| 3 | Nonexistent user | `{"success": False, "error": "invalid_credentials"}` | Same error as wrong password (no enumeration) |
| 4 | Token is valid UUID4 | `uuid.UUID(token, version=4)` succeeds | `assert uuid.UUID(token, version=4)` |
| 5 | Token never logged/printed | Code review: no token in `print`, `logging`, `return` except success dict | Manual code review |
| 6 | Multiple logins → distinct tokens | Two calls return different UUID4 tokens | `assert login1["token"] != login2["token"]` |
| 7 | Login < 150ms (local SQLite + bcrypt) | `timeit` median < 150ms | Benchmark test |

### 6.3 Session Validation & Expiry (FEAT-006)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | Valid token, not expired | `{"success": True, "user_id": int}` + `last_used_at` updated | `assert result["success"]; assert row.last_used_at > before` |
| 2 | Valid token, expired (>24h since last_used_at) | `{"success": False, "error": "session_expired"}` + row deleted | `assert result["error"] == "session_expired"; assert rowcount == 0` |
| 3 | Valid UUID4, no session row | `{"success": False, "error": "session_not_found"}` | `assert result["error"] == "session_not_found"` |
| 4 | Invalid UUID4 format | `{"success": False, "error": "invalid_token_format"}` | `assert result["error"] == "invalid_token_format"` |
| 5 | Expired token cleanup removes row | Row deleted on validation | `assert not db.query("SELECT 1 FROM sessions WHERE token=?", token)` |
| 6 | `delete_expired_sessions()` removes all expired | Returns count; rows with `last_used_at < -24h` gone | `assert count == expected; assert no expired rows remain` |
| 7 | Sliding window: validate at 23h → extends to 47h | `last_used_at` updated to now | `assert new_last_used_at > old_last_used_at` |
| 8 | Concurrent validate same token | No deadlock; both succeed; `last_used_at` = later time | Concurrency test with threads |
| 9 | Validate < 50ms (local SQLite) | `timeit` median < 50ms | Benchmark test |
| 10 | bcrypt cost ≥ 12 enforced | Hash stored with `$2b$12$` prefix | Verify stored hash prefix |

### 6.4 Security Requirements

| # | Requirement | Verification |
|---|-------------|--------------|
| 1 | bcrypt cost factor ≥ 12 | Hash prefix `$2b$12$` |
| 2 | Password never logged/printed/returned | Static analysis / code review |
| 3 | Session token never logged/printed | Static analysis / code review |
| 4 | UUID4 tokens (cryptographically random) | `uuid.uuid4()` used; version=4 validated |
| 5 | No user enumeration (login) | Same error for "user not found" and "wrong password" |
| 6 | No username enumeration (register) | Error "username_taken" only on actual conflict |
| 7 | SQL injection prevention | All queries parameterized (verified by code review) |
| 8 | Session token not in URLs/logs | Layer 1 has no HTTP/CLI — Layer 4 enforces |

### 6.5 Concurrency Requirements

| # | Scenario | Expected Behavior |
|---|----------|-------------------|
| 1 | Concurrent `register_user` same username | One succeeds, one gets "username_taken" (no crash) |
| 2 | Concurrent `login_user` same user | Both succeed, distinct tokens created |
| 3 | Concurrent `validate_session` same token | Both succeed, `last_used_at` = later timestamp |
| 4 | Concurrent `validate_session` different tokens | No deadlock, both succeed |
| 5 | `delete_expired_sessions` concurrent with `validate_session` | No deadlock; expired deleted, valid updated |

### 6.6 Performance Benchmarks (Local SQLite, SSD, Python 3.12)

| Operation | P95 Target | Measurement Method |
|-----------|------------|-------------------|
| `register_user` | < 100 ms | `timeit` median over 100 runs |
| `login_user` | < 150 ms | `timeit` median over 100 runs (bcrypt dominates) |
| `validate_session` | < 50 ms | `timeit` median over 1000 runs |
| `delete_expired_sessions` | < 100 ms (10k rows) | `timeit` single run |

---

## 7. Programmatic Acceptance Criteria (Definition of Done)

The following table defines the **exact test cases a junior dev must implement** to consider Layer 1 complete. Each row maps 1:1 to a `pytest` test function.

| ID | Test Function Name | Scenario | Expected Result | Verification |
|----|-------------------|----------|-----------------|--------------|
| **Registration** |
| AC-001 | `test_register_user_success` | Valid username (alphanum 3–32), valid password (≥8, not in deny-list) | `{"success": True, "user_id": int > 0}` | `assert result["success"]; assert isinstance(result["user_id"], int)` |
| AC-002 | `test_register_user_duplicate_username` | Register same username twice | `{"success": False, "error": "username_taken"}` | `assert result == {"success": False, "error": "username_taken"}` |
| AC-003 | `test_register_user_username_too_short` | Username length 2 | `{"success": False, "error": "invalid_username"}` | `assert result["error"] == "invalid_username"` |
| AC-004 | `test_register_user_username_too_long` | Username length 33 | `{"success": False, "error": "invalid_username"}` | `assert result["error"] == "invalid_username"` |
| AC-005 | `test_register_user_username_invalid_chars` | Username contains `_`, `-`, space, unicode | `{"success": False, "error": "invalid_username"}` | `assert result["error"] == "invalid_username"` |
| AC-006 | `test_register_user_password_too_short` | Password length 7 | `{"success": False, "error": "invalid_password"}` | `assert result["error"] == "invalid_password"` |
| AC-007 | `test_register_user_password_common` | Password in deny-list (case-insensitive) | `{"success": False, "error": "invalid_password"}` | Parametrize over deny-list |
| AC-008 | `test_register_user_password_equals_username` | Password == username (case-insensitive) | `{"success": False, "error": "invalid_password"}` | `assert result["error"] == "invalid_password"` |
| AC-009 | `test_register_user_password_unicode_allowed` | Password "密码1234!" (≥8, not in deny-list) | Success | `assert register_user("user", "密码1234!")["success"]` |
| AC-010 | `test_register_user_bcrypt_cost` | Stored hash prefix | `$2b$12$` | `assert hash.startswith("$2b$12$")` |
| AC-011 | `test_register_user_performance` | 100 runs median | < 100ms | `timeit` benchmark |
| **Login & Session Creation** |
| AC-012 | `test_login_user_success` | Valid credentials | `{"success": True, "token": "uuid4"}` | `assert uuid.UUID(result["token"], version=4)` |
| AC-013 | `test_login_user_wrong_password` | Valid user, wrong password | `{"success": False, "error": "invalid_credentials"}` | `assert result["error"] == "invalid_credentials"` |
| AC-014 | `test_login_user_nonexistent_user` | Unknown username | `{"success": False, "error": "invalid_credentials"}` | Same error as wrong password |
| AC-015 | `test_login_user_token_format` | Token is valid UUID4 | `uuid.UUID(token, version=4)` succeeds | `assert uuid.UUID(token, version=4)` |
| AC-016 | `test_login_user_multiple_distinct_tokens` | Two logins for same user | Tokens are different | `assert login1["token"] != login2["token"]` |
| AC-017 | `test_login_user_performance` | 100 runs median | < 150ms | `timeit` benchmark |
| **Session Validation & Expiry** |
| AC-018 | `test_validate_session_valid` | Valid token, not expired | `{"success": True, "user_id": int}` + `last_used_at` updated | `assert result["success"]; assert row.last_used_at > before` |
| AC-019 | `test_validate_session_expired` | Token expired (>24h) | `{"success": False, "error": "session_expired"}` + row deleted | `assert result["error"] == "session_expired"; assert not row_exists` |
| AC-020 | `test_validate_session_not_found` | Valid UUID4, no DB row | `{"success": False, "error": "session_not_found"}` | `assert result["error"] == "session_not_found"` |
| AC-021 | `test_validate_session_invalid_format` | Malformed token (not UUID4) | `{"success": False, "error": "session_not_found"}` | Uniform error — no format pre-check |
| AC-022 | `test_validate_session_sliding_window` | Validate at 23h → extends 24h | `last_used_at` updated to now | `assert new_last_used_at > old_last_used_at` |
| AC-023 | `test_validate_session_performance` | 1000 runs median | < 50ms | `timeit` benchmark |
| AC-024 | `test_delete_expired_sessions` | Removes all expired rows | Returns correct count; no expired rows remain | `assert count == expected; assert no expired rows` |
| **Security** |
| AC-025 | `test_no_password_in_logs` | Run suite with known password | Zero occurrences in stdout/stderr | `grep -r "known_password" .` → 0 matches |
| AC-026 | `test_no_token_in_logs` | Run suite with known token | Zero occurrences in stdout/stderr | `grep -r "known_token" .` → 0 matches |
| AC-027 | `test_no_user_enumeration_login` | Login nonexistent vs wrong password | Identical error dicts | `assert login("nonexistent", "x") == login("exists", "wrong")` |
| AC-028 | `test_no_username_enumeration_register` | Register existing username | "username_taken" only on actual conflict | — |
| AC-029 | `test_sql_injection_prevention` | Parameterized queries | Code review: zero f-strings in SQL | Static analysis |
| **Concurrency** |
| AC-030 | `test_concurrent_register_same_username` | 10 threads register same user | 1 success, 9 "username_taken", no exceptions | Threaded test |
| AC-031 | `test_concurrent_login_same_user` | 10 threads login same user | 10 successes, 10 distinct tokens | Threaded test |
| AC-032 | `test_concurrent_validate_same_token` | 50 threads validate same token | All succeed, `last_used_at` = latest | Threaded test |
| AC-033 | `test_concurrent_validate_diff_tokens` | 50 threads, 50 tokens | No deadlock, all succeed | Threaded test |
| AC-034 | `test_delete_expired_concurrent_with_validate` | Cleanup + validate interleaved | No deadlock; expired gone, valid updated | Threaded test |

---

## 8. Out of Scope

The following are **explicitly excluded** from Layer 1 and belong to later layers:

| Feature | Layer | Spec Document |
|---------|-------|---------------|
| CLI `register` / `login` / `chat` commands | Layer 4 | `Layer_4.md` |
| Session file persistence (`~/.shopbot/sessions/{token}.json`, `~/.shopbot/session.txt`) | Layer 3/4 | `Layer_3.md` / `Layer_4.md` |
| LLM integration / OpenRouter API / agentic loop | Layer 3 | `Layer_3.md` |
| CLI REPL / chat loop | Layer 4 | `Layer_4.md` |
| Product catalog, listing, search | Layer 2 | `Layer_2.md` |
| Order placement, status, cancellation, modification | Layer 2 | `Layer_2.md` |
| Inventory / stock management | Layer 2 | `Layer_2.md` |
| Pydantic models for tool schemas | Layer 2 | `Layer_2.md` |
| Tool definitions for LLM (list_products, place_order, etc.) | Layer 2 | `Layer_2.md` |
| Seed data script (`seed.py`) | Layer 5 | `Layer_5.md` |
| Test infrastructure (`conftest.py`, fixtures) | Layer 6 | `Layer_6.md` |
| Auth tests (`test_auth.py`) | Layer 6 | `Layer_6.md` |
| Database tests (`test_db.py`) | Layer 6 | `Layer_6.md` |
| CLI entry point (`main.py`, Click commands) | Layer 4 | `Layer_4.md` |
| Configuration loading (`config.py` — already Layer 0) | Layer 0 | `FEAT-002` |
| Database schema init (`db.py` — already Layer 0) | Layer 0 | `FEAT-003` |
| OpenRouter / OpenAI SDK configuration | Layer 0 | `FEAT-002` |
| bcrypt config constant (`BCRYPT_COST`) | Layer 0 | `FEAT-002` |

---

*End of Layer 1 Specification*