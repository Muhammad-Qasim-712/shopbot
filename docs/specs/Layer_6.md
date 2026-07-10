# Layer 6: Web Frontend Interface Specification

**Features Covered:** FEAT-018 (FastAPI Service Layer & REST Endpoints), FEAT-019 (Responsive HTML/CSS Chat Interface)

**Layer Dependencies:** FEAT-004 (User Registration), FEAT-005 (Login & Session Creation), FEAT-006 (Session Validation), FEAT-014 (Agentic Loop / `process_message`)

---

## 1. Goal

Layer 6 exposes ShopBot's existing service layer over HTTP so it can be driven from a browser instead of only the terminal. It introduces two features:

- **FEAT-018** — a FastAPI REST API (`shopbot/api.py`) that wraps `auth.register_user`, `auth.login_user`, `auth.logout_user` (new), and `agent.process_message` behind four JSON endpoints.
- **FEAT-019** — a static, single-page HTML/CSS/JS chat client that talks to those endpoints via `fetch()`, with no build step and no external CDN dependencies.

**No new business logic is introduced in this layer.** The FastAPI app is an **IO-layer sibling of `main.py`** (the existing CLI) — it translates HTTP requests into calls against the *same* service functions the CLI already uses, and translates the service functions' return dicts into HTTP status codes and JSON envelopes. Authentication rules, password policy, session expiry, and the agentic loop are not reimplemented, extended, or bypassed; they are reused verbatim. This lets ShopBot be used through a browser — register, log in, and chat — without duplicating auth, session, or agent logic, and without either surface (CLI or web) drifting out of sync with the other.

---

## 2. Functional Requirements

### 2.1 FastAPI App Structure & Middleware

**File:** `shopbot/api.py`
**Entry point:** `python -m uvicorn shopbot.api:app --reload`
**App object:** `app = FastAPI(title="ShopBot API", version="1.0")`

**Middleware stack** (applied in this order):

| Order | Middleware | Purpose |
|---|---|---|
| 1 | Body-size guard (custom `@app.middleware("http")`) | Rejects any request whose body exceeds `MAX_BODY_SIZE_BYTES` (see below) **before** the route or Pydantic model parses it. Runs first so oversized payloads are rejected as cheaply as possible. |
| 2 | `CORSMiddleware` | Allows the browser frontend's origin to call the API cross-origin (see §2.5). |
| 3 | Logging middleware (custom `@app.middleware("http")`) | Logs method, path, status code, and duration in milliseconds to stdout for every request. **Never logs request bodies, the `password` field, or the `token` field** (Security Rule #2, #3). |
| 4 | Global exception handler (`@app.exception_handler(Exception)`) | Catches any exception not handled by a route, logs the traceback server-side only, and returns a generic `500` JSON error envelope (never leaks stack traces or internal error text to the client). |

**Body-size guard details:**

- New constant `MAX_BODY_SIZE_BYTES = 16_384` (16 KiB) — comfortably above the largest legitimate payload (`ChatRequest.message` at 4000 chars + `token` at 200 chars + JSON overhead), with generous headroom for multi-byte UTF-8.
- Implementation checks the `Content-Length` header first (cheap, no body read) and rejects immediately if it exceeds the cap. If `Content-Length` is absent (e.g. chunked transfer), the middleware reads the body incrementally and aborts as soon as the accumulated size exceeds the cap, rather than buffering an unbounded stream.
- On rejection: **`413 Payload Too Large`**, body `{"success": false, "error": "payload_too_large", "code": "payload_too_large"}`. Added to the status tables in §2.4 and §5.4.
- Applies to all four endpoints uniformly — there is no per-route override.

**No rate-limiting middleware.** Rate limiting on `/api/register`/`/api/login` is explicitly deferred for v1 (see §7) — there is no fourth middleware entry for it, and `429` does not appear in the status code tables in §2.4/§5.4.

**Startup behavior:**

- `api.py` does **not** run schema migrations. It assumes the database at `shopbot.config.DB_PATH` already exists (created by the CLI, `seed.py`, or a prior run).
- An `@app.on_event("startup")` hook **may** defensively call `shopbot.db.init_db()` so the API is independently runnable without first invoking the CLI. This is safe because `init_db()` is idempotent (`CREATE TABLE IF NOT EXISTS`).

**Layering rule (non-negotiable per CLAUDE.md §3.1):**

- `api.py` calls `shopbot.auth.register_user`, `shopbot.auth.login_user`, `shopbot.auth.logout_user` (new, see §2.3.4), and `shopbot.agent.process_message` directly — the exact same entry points the CLI calls (`logout_user` has no CLI caller today, but lives in `auth.py` for the same reason the others do: it is business logic, not IO).
- `api.py` **must never**: open its own `sqlite3.Connection`, construct SQL, import `shopbot.tools`, call `shopbot.auth.validate_session` redundantly when `process_message` already performs that check internally (see §2.3.3), or duplicate password/username validation logic that already lives in `auth.py`.

---

### 2.2 Pydantic Request Models

**File:** `shopbot/schemas.py` (new)

| Model | Field | Type | Constraints | Mirrors |
|---|---|---|---|---|
| `RegisterRequest` | `username` | `str` | `min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9]+$"` | `shopbot.models.UserCreate.username` |
| `RegisterRequest` | `password` | `str` | `min_length=8, max_length=128` | `shopbot.models.UserCreate.password` |
| `LoginRequest` | `username` | `str` | `min_length=1, max_length=128` | `shopbot.models.UserLogin.username` |
| `LoginRequest` | `password` | `str` | `min_length=1, max_length=128` | `shopbot.models.UserLogin.password` |
| `ChatRequest` | `message` | `str` | `min_length=1, max_length=4000` | *(new — no domain-model equivalent)* |
| `ChatRequest` | `token` | `str` | `min_length=1, max_length=200` | *(new — no domain-model equivalent)* |
| `LogoutRequest` | `token` | `str` | `min_length=1, max_length=200` | *(new — no domain-model equivalent; same shape as `ChatRequest.token`)* |

**Design notes:**

- `RegisterRequest` and `LoginRequest` intentionally mirror `shopbot.models.UserCreate` / `UserLogin` field-for-field. To avoid a second source of truth for the same format rule, the implementation **should** alias these directly (e.g. `RegisterRequest = UserCreate`) rather than re-declaring the pattern/length constraints in a second place. If the team prefers distinct API-layer names for OpenAPI-docs clarity, the constraint *values* must still be copied exactly, not approximated.
- `LoginRequest` deliberately does **not** enforce the 3–32/alphanumeric username shape, because `login_user` performs a lookup-then-bcrypt-check regardless of format — rejecting a syntactically "invalid" username at the API boundary before authentication is attempted would leak information about the registration format and is unnecessary (a nonexistent or malformed username both correctly resolve to `invalid_credentials`).
- `ChatRequest` has no `models.py` counterpart because `agent.process_message(user_message: str, session_token: str)` takes plain strings, not a Pydantic model — validation of chat input has historically been informal (just the `.strip()` empty check inside `process_message`). `ChatRequest.message`'s `max_length=4000` is an **API-layer-only** guard; it exists purely to reject pathological payloads before they reach the LLM call and has no equivalent enforcement inside `agent.py` itself (see edge case in §3).

**Two-tier validation, by design:**

1. **Syntax tier (FastAPI/Pydantic):** Malformed JSON, missing fields, wrong types, or values outside declared length/pattern bounds are rejected with **HTTP 422** before any service function is called.
2. **Semantics tier (service layer — source of truth):** Business-rule errors such as `username_taken`, `invalid_credentials`, `session_expired`, or password-strength failures are decided *only* by `auth.py`/`agent.py`, exactly as they are for the CLI. The API layer never second-guesses or duplicates these checks — it only translates the returned `error` string to an HTTP status (see §2.4).

---

### 2.3 Endpoint Contracts

#### 2.3.1 `POST /api/register`

**Request body:**

| Field | Type | Required | Source of truth |
|---|---|---|---|
| `username` | string | yes | `RegisterRequest.username` (422 if malformed) → `auth.register_user` (business validation) |
| `password` | string | yes | `RegisterRequest.password` (422 if malformed) → `auth.register_user` (business validation) |

**Handler flow:** validate `RegisterRequest` → call `register_user(username, password)` → map result.

| `register_user(...)` return | HTTP status | Response body |
|---|---|---|
| `{"success": True, "user_id": N}` | 200 | `{"success": true, "user_id": N}` |
| `{"success": False, "error": "invalid_username"}` | 400 | `{"success": false, "error": "invalid_username", "code": "invalid_username"}` |
| `{"success": False, "error": "invalid_password"}` | 400 | `{"success": false, "error": "invalid_password", "code": "invalid_password"}` |
| `{"success": False, "error": "username_taken"}` | 409 | `{"success": false, "error": "username_taken", "code": "username_taken"}` |
| *(request body fails Pydantic validation)* | 422 | FastAPI's default validation-error envelope, `code` field added: `"validation_error"` |

#### 2.3.2 `POST /api/login`

**Request body:**

| Field | Type | Required |
|---|---|---|
| `username` | string | yes |
| `password` | string | yes |

**Handler flow:** validate `LoginRequest` → call `login_user(username, password)` → map result.

| `login_user(...)` return | HTTP status | Response body |
|---|---|---|
| `{"success": True, "token": "<uuid4>"}` | 200 | `{"success": true, "token": "<uuid4>"}` |
| `{"success": False, "error": "invalid_credentials"}` | 401 | `{"success": false, "error": "invalid_credentials", "code": "invalid_credentials"}` |
| *(request body fails Pydantic validation)* | 422 | validation-error envelope |

**Note:** `login_user`'s `invalid_credentials` error is intentionally the *same* code whether the username doesn't exist or the password is wrong (per `auth.py`) — the API must not split this into two distinct codes, as that would reintroduce the username-enumeration risk `auth.py` was written to avoid.

#### 2.3.3 `POST /api/chat`

**Request body:**

| Field | Type | Required |
|---|---|---|
| `message` | string | yes |
| `token` | string | yes |

**Handler flow:** validate `ChatRequest` → call `process_message(message, token)` **directly** → map result. `process_message` already calls `validate_session` internally as its first real step (see `agent.py` lines 187–189), so the API handler does **not** call `auth.validate_session` a second time — it only inspects the `error` field of `process_message`'s return dict.

| `process_message(...)` return | HTTP status | Response body |
|---|---|---|
| `{"success": True, "response": "<text>"}` | 200 | `{"success": true, "response": "<text>"}` |
| `{"success": False, "error": "empty_message"}` | 400 | `{"success": false, "error": "empty_message", "code": "empty_message"}` |
| `{"success": False, "error": "session_not_found"}` | 401 | `{"success": false, "error": "session_not_found", "code": "session_not_found"}` |
| `{"success": False, "error": "session_expired"}` | 401 | `{"success": false, "error": "session_expired", "code": "session_expired"}` |
| `{"success": False, "error": "api_error", "details": "<msg>"}` | 500 | `{"success": false, "error": "api_error", "code": "api_error", "details": "<msg>"}` |
| *(request body fails Pydantic validation)* | 422 | validation-error envelope |

**Important subtlety:** `ChatRequest.message` has `min_length=1`, so a whitespace-only string like `"   "` **passes** Pydantic validation (length ≥ 1) and reaches `process_message`, whose own `if not user_message.strip():` check then returns `empty_message`. This is intentional two-tier behavior, not a gap: the 422 tier catches truly empty bodies (`""` fails `min_length=1`); the 400 `empty_message` tier catches whitespace-only content that only the service layer can detect.

#### 2.3.4 `POST /api/logout`

**New service-layer dependency introduced by this endpoint:** neither `auth.py` nor `db.py` currently expose a way to delete a *single* session by token — only `auth.delete_expired_sessions()` (bulk, time-based) exists. FEAT-018 requires two small additions, following the exact pattern of the existing service functions:

- **`shopbot/db.py`** — new `delete_session(token: str, conn: sqlite3.Connection | None = None) -> None`, following the same `_ensure_conn`/`_close_if_owned` pattern as every other query function in the file: `DELETE FROM sessions WHERE token = ?`. No error if the token doesn't exist (a `DELETE` matching zero rows is not an error in SQLite).
- **`shopbot/auth.py`** — new `logout_user(token: str, conn: sqlite3.Connection | None = None) -> dict[str, object]`, calling `db.delete_session(token, conn=conn)` and always returning `{"success": True}`. Deliberately idempotent and side-effect-only — there is no failure mode to report, by design (see rationale below).

**Request body:**

| Field | Type | Required |
|---|---|---|
| `token` | string | yes |

**Handler flow:** validate `LogoutRequest` → call `logout_user(token)` → always return 200.

| `logout_user(...)` return | HTTP status | Response body |
|---|---|---|
| `{"success": True}` (always) | 200 | `{"success": true}` |
| *(request body fails Pydantic validation — missing/empty `token`)* | 422 | validation-error envelope |

**Design rationale — why this is unconditionally idempotent (200 no matter what):**

- **Unknown/already-expired/already-logged-out token:** still 200. The end state the caller wants ("this token must not be valid anymore") is already true. Returning 401/404 here would leak whether a token *ever* existed, and would force `app.js` to special-case a "logout failed" state that has no sensible recovery action anyway — the client is clearing its own token regardless of the server's answer (see `logout()` below).
- **This intentionally differs from `/api/chat`'s treatment of a bad token** (`401 session_not_found`/`session_expired`): `/api/chat` needs to distinguish "your session is dead, log in again" as an actionable state the UI reacts to (§2.3.3, §2.9). `/api/logout` has only one caller intent — "make sure this token is dead" — which a bad/missing token already satisfies trivially.
- **No session-validation step before deleting:** the handler does not call `validate_session` or check ownership before deleting. This is safe (not an authorization hole) because knowledge of the exact token string is already the only credential `/api/chat` itself relies on — anyone who could log out a session by token could already use that same token to act as that session via `/api/chat`.

**`app.js` integration (updates §2.9's `logout()` contract):**

`logout()` now performs, in order: (1) `fetch("/api/logout", {method: "POST", body: {token: getToken()}})` — **awaited**, but its result is not branched on (200 is the only possible outcome short of a network failure); (2) `clearToken()`; (3) empty `#message-list`; (4) show `#auth-view`. If the `fetch` itself rejects (network failure — the browser is offline), `app.js` proceeds to steps 2–4 anyway: the user's intent to log out locally must succeed even if the server can't be reached, since forcing them to stay "logged in" in the UI because of a network blip would be worse than leaving a stale session row that will naturally expire within 24h.

---

### 2.4 Error Envelope & HTTP Status Code Mapping

**Uniform error shape** for every non-2xx JSON response (except FastAPI's built-in 422 body, which additionally carries FastAPI's own `detail` array):

```json
{
  "success": false,
  "error": "<machine-readable slug, same string as the service-layer error code>",
  "code": "<identical to error, kept for forward-compatibility with a future numeric/enum code space>",
  "details": "<optional human-readable string, present only for api_error and 500>"
}
```

**Consolidated status table:**

| HTTP Status | Meaning | Triggered by |
|---|---|---|
| 200 | Success | Any endpoint's happy path |
| 400 | Request was well-formed but rejected by business validation | `invalid_username`, `invalid_password`, `empty_message` |
| 401 | Authentication/session failure | `invalid_credentials`, `session_not_found`, `session_expired` |
| 409 | Conflict with existing resource | `username_taken` |
| 413 | Request body exceeds `MAX_BODY_SIZE_BYTES` (16 KiB) | Body-size guard middleware, before parsing — see §2.1 |
| 422 | Request body failed schema validation (missing field, wrong type, out-of-bounds length/pattern) | Pydantic/FastAPI, before the handler body runs |
| 500 | Unexpected/unrecoverable failure | `api_error` from `process_message`, or any uncaught exception (global handler) |

`code` and `error` are always identical in this MVP — the duplication exists so the frontend can key off a stable `code` field even if `error`'s prose ever changes, without a breaking API change.

---

### 2.5 CORS Policy

**Why CORS exists despite same-origin serving:** In the default deployment (§2.6), `GET /` and `/api/*` are served by the same `uvicorn` process, so `app.js`'s `fetch()` calls are same-origin and CORS headers are inert for that traffic — the browser never even sends a preflight. CORS is retained anyway for a documented secondary case: a developer iterating on the frontend from a separate static file server or dev server (e.g. `python -m http.server` on a different port, or a future hot-reload tool) that is not the `uvicorn` process serving `/api/*`. Without CORS configured, that workflow would be blocked entirely. If the "separate dev server" workflow is never adopted in practice, `CORSMiddleware` remains harmless — same-origin requests are unaffected by it either way.

- Implemented via Starlette's `CORSMiddleware`, added first in the middleware stack.
- `allow_origins`: an explicit list read from configuration (e.g. a new `FRONTEND_ORIGIN` constant in `shopbot/config.py`, defaulting to `http://localhost:8000` for local dev where `uvicorn` also serves the static frontend). **Wildcard `"*"` is not used** in combination with credentials, though credentials are moot here (see below).
- `allow_credentials`: `False` — the API never relies on cookies (tokens travel in the JSON body per FEAT-018's MVP decision), so there is nothing for the browser to attach automatically.
- `allow_methods`: `["GET", "POST", "OPTIONS"]`.
- `allow_headers`: `["Content-Type"]`.
- Preflight `OPTIONS` requests are handled transparently by `CORSMiddleware`; no route needs to implement `OPTIONS` explicitly.

---

### 2.6 Static File & Template Serving

- `static/` (containing `styles.css` and `app.js`) is mounted with FastAPI's `StaticFiles`: `app.mount("/static", StaticFiles(directory="static"), name="static")`.
- `GET /` returns `templates/index.html` via `FileResponse("templates/index.html")`.
- **No Jinja2 templating is used for MVP** — `index.html` is a plain, static file with no server-side variable interpolation. "Templates" here is a directory-naming convention carried over from the backlog wording, not a templating engine dependency.
- `index.html` references its assets with absolute paths (`/static/styles.css`, `/static/app.js`) so it works regardless of the request path it was served from.

---

### 2.7 `templates/index.html` — Structure Contract

Single HTML file containing both the auth views and the chat view; JS toggles visibility, there is no client-side router.

| Element (`id`) | Purpose |
|---|---|
| `#auth-view` | Container wrapping the login/register forms; visible when no valid token is held. |
| `#login-form` | `<form>` with username/password inputs and a submit button; posts to `/api/login`. |
| `#register-form` | `<form>` with username/password inputs and a submit button; posts to `/api/register`. |
| `#auth-toggle` | Button/link that switches between showing `#login-form` and `#register-form`. Disabled for the duration of any pending `register()`/`login()` request (see §2.9) — a user cannot switch forms mid-request. |
| `#auth-error` | Element that displays login/register error messages (e.g. "Username already taken"). |
| `#chat-view` | Container wrapping the header, message list, and input bar; visible only when a token is held. |
| `#chat-header` | Fixed header: ShopBot branding + `#logout-button`. |
| `#logout-button` | Triggers `logout()` — revokes the session server-side via `POST /api/logout`, clears the stored token, and switches back to `#auth-view` (see §2.3.4, §2.9). |
| `#message-list` | Scrollable container that messages are appended to. |
| `#chat-input-bar` | Fixed footer containing `#message-input` and `#send-button`. |
| `#message-input` | A single-line `<input type="text">` (not `<textarea>` — no multi-line composition in this MVP) for composing a message. Pressing **Enter** while it is focused triggers the same send path as clicking `#send-button` (see §2.9). |
| `#send-button` | Submits the current input to `/api/chat`. |
| `#typing-indicator` | Hidden by default; shown while a `/api/chat` request is in flight ("ShopBot is thinking..."). |

Exactly one of `#auth-view` / `#chat-view` is visible at a time; toggling between them is driven by whether a token is present (see §2.9).

**Default (pre-JS) state — avoiding a flash of the wrong view:** Both `#auth-view` and `#chat-view` carry a shared `.hidden` class (`display: none`, defined in `static/styles.css`) directly in the raw `index.html` markup — **neither is visible by default.** `checkAuthOnLoad()` is the first thing `app.js` does on load; it removes `.hidden` from exactly one of the two views based on whether a token is present, and never adds `.hidden` back to the other until a later state change (login/logout) requires it. The page is briefly blank (matching the body background) between initial paint and `checkAuthOnLoad()` running, rather than showing — and then possibly swapping away from — the wrong view. This is acceptable for a local dev tool where that window is a handful of milliseconds; it is not acceptable to let a returning user see a flash of `#auth-view` before being swapped to `#chat-view`.

---

### 2.8 `static/styles.css` — Behavior Contract

| Rule | Requirement |
|---|---|
| Layout | `#chat-header` fixed to top, `#chat-input-bar` fixed to bottom, `#message-list` scrolls independently and fills the remaining viewport height. |
| Initial visibility | `.hidden { display: none; }` — applied to both `#auth-view` and `#chat-view` in the raw `index.html` markup by default (see §2.7). `app.js`'s `checkAuthOnLoad()` is solely responsible for removing it from exactly one view. |
| Message bubbles | User messages: light background, right-aligned. Assistant messages: colored background (e.g. blue), left-aligned. (Per FEAT-019 backlog wording — this alignment convention is intentionally the opposite of some popular chat apps; it is a deliberate MVP choice, not an error to "fix.") |
| Input bar | `#message-input` spans the available width; `#send-button` sits inline beside it. |
| Responsiveness | Layout stacks/adapts for small screens (font sizes, bubble max-width) via media queries; no fixed pixel widths that overflow on mobile viewports. |
| Dark mode | Optional; if implemented, via `prefers-color-scheme: dark` media query — not a hard MVP requirement. |
| No external assets | All CSS is inline in `static/styles.css`; no CDN font/icon/framework imports. |

---

### 2.9 `static/app.js` — Behavior Contract

**Storage:** the session token is persisted under the `localStorage` key **`shopbot_token`**. No other key is used for auth state.

**Required functions** (names are illustrative of responsibility, not a mandated public API, but each responsibility below must exist as identifiable, separately-testable logic):

| Function | Responsibility |
|---|---|
| `getToken()` / `setToken(token)` / `clearToken()` | Read/write/remove `localStorage["shopbot_token"]`. |
| `checkAuthOnLoad()` | **The first call `app.js` makes on load**, before any other setup. Reads the token; removes `.hidden` from `#chat-view` if present (empty — see §4.3 for the no-history-replay limitation), or from `#auth-view` if absent. Both views start with `.hidden` already applied in the raw markup (see §2.7) — this function is what makes either one visible for the first time, not a toggle between two already-visible states. |
| `register(username, password)` | **Trims leading/trailing whitespace from `username` before use (`password` is sent verbatim, never trimmed — see rationale below).** Disables the register form's submit button, its inputs, **and `#auth-toggle`** before calling `fetch` — a single "auth request in flight" state covering the whole `#auth-view` (see `#auth-toggle` row below). `fetch("/api/register", {method: "POST", ...})` with the trimmed username; **on success, immediately calls `login(username, password)`** with the same credentials still held in memory from the form submission — no re-entry step, no intermediate `#login-form` state. `login()` is itself responsible for re-enabling/disabling controls during its own call (see below), so `register()` does not re-enable anything itself before delegating. On `register`'s own failure (`username_taken`, `invalid_username`, `invalid_password`, or the 422/413 tiers), render `#auth-error` from the response's `error`/`code`, **re-enable the register form**, and remain on `#register-form`; `login()` is never called in this branch. |
| `login(username, password)` | **Trims leading/trailing whitespace from `username` before use; `password` is sent verbatim, never trimmed.** Disables the active form's submit button, its inputs, and `#auth-toggle` before calling `fetch` (guards both the direct login-form path and the auto-chained call from `register()`). `fetch("/api/login", ...)`; on success, `setToken(token)` and show `#chat-view` (the disabled controls are moot once `#auth-view` is hidden); on error, render `#auth-error` and **re-enable the form's submit button and inputs** so the user can retry. |
| `sendMessage(text)` | Appends the user's message to `#message-list` **immediately** (optimistic UI); **disables `#send-button` and `#message-input`**; shows `#typing-indicator`; `fetch("/api/chat", {body: {message: text, token: getToken()}})`; appends the assistant's reply (or an inline error) when the response resolves; hides `#typing-indicator`; **re-enables `#send-button` and `#message-input`** — in a `finally`-equivalent path so re-enabling happens on both success and error/network-failure branches. Invoked identically whether triggered by a `#send-button` click or an `Enter` keydown on `#message-input` — both are just two event listeners calling the same function. |
| `#message-input` Enter-key listener | On `keydown` where `event.key === "Enter"`, calls `event.preventDefault()` (to stop implicit form submission if `#message-input` is wrapped in a `<form>`) and invokes the same handler as `#send-button`'s click listener — subject to the same disabled-while-pending guard, so Enter is a no-op while a request is already in flight. |
| `logout()` | `fetch("/api/logout", {method: "POST", body: {token: getToken()}})` (awaited, result not branched on — see §2.3.4), then `clearToken()`, empties `#message-list`, shows `#auth-view`. Proceeds to the local cleanup steps even if the `fetch` rejects (network failure). |
| `escapeHtml(text)` / equivalent | **Mandatory.** Chat message text is inserted into the DOM via text-node APIs (`textContent`) or an explicit HTML-escaping function — **never** via `innerHTML` with raw user- or assistant-controlled text. This is the app's only defense against stored/reflected XSS from chat content (see §3, XSS edge case). |

**Trimming rationale:** `username` is trimmed because stray whitespace is never a deliberate part of a username — `auth.py`'s own format rule (`^[a-zA-Z0-9]{3,32}$`) has no notion of a "meaningful" leading/trailing space, so trimming it client-side only removes accidental input (autocomplete, tab-key artifacts) and never changes a user's actual intended identity. `password` is **never** trimmed, in either `register()` or `login()`: a password's value is opaque by design, a leading/trailing space could be a deliberate part of a password the user chose, and silently stripping characters from it would be a correctness bug — `register()` would store a hash of a different string than what the user believes they set, then `login()`'s trimmed-vs-untrimmed handling would need to match, permanently locking the user out of an account whose real password contains meaningful whitespace.

**"Auth request in flight" state — what it covers and when it clears:** `register()`, `login()`, and by extension the auto-chained `register()`→`login()` sequence, share one conceptual disabled state across `#register-form`'s (or `#login-form`'s) submit button, its own inputs, and `#auth-toggle`. It is set the instant a `fetch` begins and cleared only when there is nothing left pending: for a standalone `login()` call, on its own success (moot, since `#auth-view` is about to hide) or failure; for `register()`, **not** on `register`'s own success (control stays disabled through the immediately-following `login()` call) — only on `register`'s own failure, or on the chained `login()` call's eventual success/failure. `#auth-toggle` is re-enabled under the exact same conditions as the form's submit button, never independently.

**Error handling in `sendMessage`:**

| Response received | UI behavior |
|---|---|
| `401` with `code: "session_expired"` or `"session_not_found"` | `clearToken()`; **before** clearing/hiding `#message-list`, copy the just-sent message's text back into `#message-input`'s value (it is not resent automatically — the user reviews and hits send again after logging back in); empty `#message-list`; show `#auth-view` with a message such as "Your session expired — please log in again." This mirrors `logout()`'s message-list reset (§2.9), with the one addition of preserving the unsent text in the input field. |
| `400` with `code: "empty_message"` | Do not send; ideally prevented client-side by disabling `#send-button` on blank input. |
| `500` with `code: "api_error"` | Append an inline error bubble to `#message-list` (e.g. "ShopBot is temporarily unavailable — please try again."); the user's own optimistically-appended message remains visible. |
| Network failure (`fetch` rejects — offline, DNS, timeout) | Append an inline error bubble; do not clear the token (a network failure is not a session failure). |

**No frameworks, no build step:** vanilla JS only (`fetch`, DOM APIs), no jQuery/React/Vue, no bundler — `static/app.js` is served as-is.

---

## 3. Edge Cases & Rules

| # | Scenario | Handling |
|---|----------|----------|
| **Request Shape** | | |
| 1 | Empty request body (`POST /api/login` with no body) | 422 — Pydantic requires `username`/`password` |
| 2 | Malformed JSON (unparseable body) | 422 — FastAPI's JSON decode failure, standard `detail` array |
| 3 | Missing required field (e.g. `{"username": "bob"}` with no `password`) | 422 |
| 4 | Extra/unknown fields in body | Ignored (Pydantic default: extra fields dropped, not an error) |
| 5 | Wrong field type (`{"password": 12345}`) | 422 — type coercion failure |
| 5b | Request body exceeds `MAX_BODY_SIZE_BYTES` (16 KiB), with or without a correct `Content-Length` header | 413 — rejected by the body-size guard middleware before JSON parsing or Pydantic validation runs (see §2.1) |
| **Auth Endpoints** | | |
| 6 | Duplicate registration attempted by two concurrent requests for the same username | Both pass Pydantic; `register_user`'s `INSERT` + `UNIQUE` constraint on `users.username` ensures only one succeeds — the loser gets `username_taken` (409), not a corrupted row. |
| 6b | `register()` succeeds (200) but the immediately-chained `login()` call fails (e.g. `POST /api/login` returns `401`/`500`/network error) | Treated as a login failure, not a registration failure: `#auth-error` renders the *login* error message (per §2.9's `login()` contract), the user remains on the registration/login screen with their username already known, and no token is stored. The account was created successfully in this case — the user can retry logging in without re-registering. This is expected to be rare (the same backend just validated these exact credentials moments earlier) but is not impossible (e.g. a session-creation failure, or the account being deleted in the split second between the two calls). |
| 7 | Wrong password on login | `invalid_credentials`, 401 — same code/status as "user does not exist" |
| 8 | Registration with password containing username as substring | `invalid_password`, 400 (per `auth.py`'s `_validate_password`) |
| 8b | Login with a username that has accidental leading/trailing whitespace (e.g. autocomplete artifact) | `app.js` trims `username` before sending (see §2.9) — `POST /api/login` receives the clean value, lookup succeeds normally. Trimming happens client-side only; the API itself does no trimming of its own. |
| 8c | Login/register with a password containing meaningful leading/trailing whitespace as part of its actual value | Sent verbatim, untrimmed, by `app.js`; `auth.py` hashes/compares the exact string including the whitespace — a deliberately-chosen space-containing password works correctly and consistently across register and login |
| **Chat Endpoint** | | |
| 9 | Expired token on `/api/chat` | `session_expired`, 401 |
| 10 | Invalid/unknown token on `/api/chat` | `session_not_found`, 401 |
| 11 | Whitespace-only message (`"   "`) | Passes 422 gate (`min_length=1`), then `process_message` returns `empty_message`, 400 (see §2.3.3) |
| 12 | Extremely long chat message (> 4000 chars) | Rejected at 422 by `ChatRequest.message`'s `max_length` — never reaches `process_message` or the LLM call |
| 13 | Concurrent `/api/chat` requests using the same token | Each request independently calls `process_message`, which loads/persists `~/.shopbot/sessions/<token>.json` via an atomic write-then-`os.replace`; the *last write wins* — a lost-update race on interleaved history is possible and is accepted as an MVP limitation (see §7), not a crash risk. **Note:** the single-tab double-send path is now precluded client-side by `sendMessage()`'s input-disable guard (§2.9); this race remains reachable only via multiple open tabs/devices sharing the same `localStorage`-persisted token, or a client that bypasses `app.js` entirely (e.g. `curl`). |
| 14 | OpenRouter/LLM failure surfaced through `process_message` | `api_error`, 500, with a `details` string safe to show the user (never the raw exception) |
| **Logout Endpoint** | | |
| 14b | `POST /api/logout` called twice in a row with the same token | Both calls return 200 `success: true` — idempotent by design (see §2.3.4); the second call's `DELETE` simply matches zero rows |
| 14c | `POST /api/logout` races a concurrent `/api/chat` call using the same token | Whichever request's SQLite statement commits first wins; if `/api/chat`'s `validate_session` read happens before the `DELETE` commits, that in-flight chat request completes normally — logout does not cancel an already-in-progress request, it only prevents *future* ones |
| **CORS / Transport** | | |
| 15 | Browser sends `OPTIONS` preflight before `POST /api/chat` | Handled by `CORSMiddleware`; returns 200 with appropriate `Access-Control-Allow-*` headers, no business logic invoked |
| 16 | Request from an origin not in `allow_origins` | Browser blocks the response client-side (no `Access-Control-Allow-Origin` header returned); server still processes the request (CORS is a browser-enforced, not server-enforced, boundary) |
| **Server Lifecycle** | | |
| 17 | Server restarts mid-session (`uvicorn --reload` picks up a code change) | Conversation history is file-based (`~/.shopbot/sessions/<token>.json`), not in-memory, so it survives the restart; the session token itself is a DB row and also survives. The next `/api/chat` call after restart works normally. |
| **Frontend** | | |
| 18 | Network failure mid-`fetch` (browser goes offline) | `app.js` catches the rejected promise, shows an inline error bubble, does not clear the stored token |
| 19 | Chat message content contains HTML/script (`<script>alert(1)</script>`, `<img onerror=...>`) | Rendered via `textContent`/escaping only — never `innerHTML` with raw text — so it displays as literal text and never executes (see §2.9) |
| 20 | Page refresh with a valid token in `localStorage` | `checkAuthOnLoad()` finds the token and shows `#chat-view` directly, skipping the login form — but with an **empty** message list (no history replay; see §4.3 and §7) |
| 21 | Any page load, before `checkAuthOnLoad()` has run | Both `#auth-view` and `#chat-view` carry `.hidden` in the raw markup — neither is visible. The user sees a blank page for the brief window before `app.js` runs, never a flash of `#auth-view` followed by a swap to `#chat-view` (see §2.7). |
| 22 | User clicks `#auth-toggle` while a `register()`/`login()` request is pending | No-op — `#auth-toggle` is disabled for the duration of the "auth request in flight" state (see §2.9), so the click has no handler to fire; the form cannot be switched mid-request |

---

## 4. User Scenarios

### 4.1 First-Time User Registers, Logs In, and Chats

1. User navigates to `http://localhost:8000/` — `GET /` serves `templates/index.html`.
2. `app.js`'s `checkAuthOnLoad()` finds no `shopbot_token` in `localStorage`; `#auth-view` is shown with `#register-form` active (or the user clicks `#auth-toggle` to switch to it).
3. User submits username `shopper1`, password `correcthorse1`. `app.js` calls `register("shopper1", "correcthorse1")` → `POST /api/register`.
4. `register_user` succeeds → API returns `200 {"success": true, "user_id": 7}`.
5. `register()` immediately calls `login("shopper1", "correcthorse1")` with the same credentials — no form re-submission, no intermediate `#login-form` state visible to the user.
6. `POST /api/login` → `login_user` succeeds → `200 {"success": true, "token": "<uuid4>"}`.
7. `app.js` calls `setToken(token)`, shows `#chat-view` with an empty `#message-list`. From the user's perspective, submitting the register form goes directly to the chat view.
8. User types "show me wireless mice" and clicks `#send-button` → `sendMessage()` optimistically appends the user bubble, shows `#typing-indicator`, `POST /api/chat` with `{"message": "...", "token": "<uuid4>"}`.
9. `process_message` validates the session, runs the agentic loop, returns `200 {"success": true, "response": "..."}`.
10. `app.js` hides `#typing-indicator`, appends the assistant bubble.

### 4.2 Returning User With a Token Already in `localStorage`

1. User who logged in previously (token still valid, < 24h since `last_used_at`) reopens the page.
2. `checkAuthOnLoad()` finds `shopbot_token` present and shows `#chat-view` directly — **the login form is skipped entirely**.
3. `#message-list` starts empty (per the MVP no-history-replay limitation — see §4.5 and §7); the user can immediately send a new message, and `process_message` still has the full server-side history to give context to the LLM even though the UI doesn't render it.

### 4.3 Session Expires Mid-Chat

1. User has been idle for over `SESSION_MAX_AGE_HOURS` (24h) with the tab left open and a token still in `localStorage`.
2. User types a new message and sends it → `POST /api/chat`.
3. `process_message` → `validate_session` finds the session's `last_used_at` older than 24h, deletes the row, returns `{"success": false, "error": "session_expired"}`.
4. API returns `401 {"success": false, "error": "session_expired", "code": "session_expired"}`.
5. `app.js` catches this: `clearToken()`; copies the just-sent message's text back into `#message-input`'s value (see §2.9's `sendMessage` error-handling table); empties `#message-list` (the optimistically-appended user bubble goes away along with it — this is a deliberate simplification, not an oversight, since `#chat-view` is about to be hidden regardless); shows `#auth-view` with a message such as "Your session expired — please log in again."
6. User logs back in. `#chat-view` reappears with an empty `#message-list` (per §4.5's no-history-replay design) but `#message-input` is pre-filled with their unsent text — one click on `#send-button` (or Enter) resends it, no retyping required.

### 4.4 Invalid Login Attempt

1. User submits a wrong password (or a username that doesn't exist) on `#login-form`.
2. `POST /api/login` → `login_user` returns `{"success": false, "error": "invalid_credentials"}`.
3. API returns `401 {"success": false, "error": "invalid_credentials", "code": "invalid_credentials"}`.
4. `app.js` renders `#auth-error` with a generic message (e.g. "Invalid username or password") — it does **not** distinguish "wrong password" from "no such user," matching the anti-enumeration behavior of `auth.py`.
5. `#login-form` remains visible for another attempt; the stored token (if any, from a prior session) is untouched.

### 4.5 Browser Refresh Mid-Session (MVP Limitation Called Out Explicitly)

1. User is mid-conversation in `#chat-view`; several exchanges are visible in `#message-list` and also persisted server-side in `~/.shopbot/sessions/<token>.json`.
2. User refreshes the browser tab (F5).
3. `checkAuthOnLoad()` finds the still-valid token in `localStorage` and shows `#chat-view` again — **but `#message-list` starts empty.** The frontend does not fetch or replay prior conversation history on load.
4. This is an intentional MVP limitation, not a bug: FEAT-018/019 provide no "get history" endpoint, and `process_message` only *returns* the latest assistant reply, never the full transcript. The server-side history file is still used by `process_message` to give the LLM context on the *next* message the user sends — only the browser's *visual* transcript is reset. See §7 (Out of Scope).

---

## 5. Boundary Rules

### 5.1 Input Validation Layering

| Boundary | Enforced by | Failure mode |
|---|---|---|
| Field presence/type/length/pattern | `RegisterRequest` / `LoginRequest` / `ChatRequest` (Pydantic, in `shopbot/schemas.py`) | 422, before any service function runs |
| Username format (alphanumeric, 3–32) | `RegisterRequest` (syntax) **and** `auth._validate_username` (semantics, redundant by design — service layer is the source of truth even if called some other way in the future, e.g. from the CLI or a future gRPC surface) | 422 (syntax) or 400 `invalid_username` (semantics) |
| Password strength (length, deny-list, sequential patterns, username-substring) | `auth._validate_password` only — **not** re-implemented in `schemas.py` beyond the 8-char floor | 400 `invalid_password` |
| Username existence / credential correctness | `auth.login_user` only | 401 `invalid_credentials` |
| Session validity/expiry | `auth.validate_session` (invoked internally by `agent.process_message`) | 401 `session_not_found` / `session_expired` |
| Chat message non-blank | `agent.process_message`'s `.strip()` check | 400 `empty_message` |
| Chat message max length | `ChatRequest.message` (API-layer only — no equivalent in `agent.py`) | 422 |

### 5.2 Timeouts

| Boundary | Rule |
|---|---|
| `/api/chat` → OpenRouter call | Governed entirely by `agent.py`'s existing retry/backoff (`_call_llm`); the API layer applies no additional timeout on top of it and does not need to, since `process_message` always returns (either a result or an `api_error`) rather than hanging indefinitely. |
| Frontend `fetch()` calls | No explicit client-side timeout in MVP; a slow response simply keeps `#typing-indicator` visible until the browser's own network stack resolves or rejects the request. |

### 5.3 Data Constraints

| Field | Min | Max | Format | Enforced by |
|---|---|---|---|---|
| `username` (register) | 3 | 32 | `^[a-zA-Z0-9]+$` | `RegisterRequest` + `auth._validate_username` |
| `password` (register) | 8 | 128 | any chars; substring/deny-list/sequential rules apply | `RegisterRequest` (length only) + `auth._validate_password` |
| `username` (login) | 1 | 128 | any non-empty string | `LoginRequest` |
| `password` (login) | 1 | 128 | any non-empty string | `LoginRequest` |
| `message` (chat) | 1 | 4000 | any UTF-8 text | `ChatRequest` |
| `token` (chat) | 1 | 200 | UUID4 string in practice, but not pattern-enforced at the schema level (an oversized/garbage string simply fails `validate_session` as `session_not_found`) | `ChatRequest` |

### 5.4 HTTP Status Code Summary

| Status | Scenario |
|---|---|
| 200 | Request succeeded (registration, login, or chat reply) |
| 400 | Well-formed request rejected by business validation (`invalid_username`, `invalid_password`, `empty_message`) |
| 401 | Authentication or session failure (`invalid_credentials`, `session_not_found`, `session_expired`) |
| 409 | `username_taken` |
| 413 | Request body exceeds the 16 KiB size cap (rejected before parsing) |
| 422 | Request body failed Pydantic schema validation |
| 500 | `api_error` from the LLM/agent layer, or any uncaught server exception |

---

## 6. Acceptance Criteria

### 6.1 `POST /api/register` (MUST PASS)

| # | Scenario | Expected Result | Verification |
|---|----------|---|---|
| 1 | Valid new username + valid password | 200, `success: true`, `user_id` present | `register_user` called with exact body values; response `user_id` matches DB row |
| 2 | Duplicate username | 409, `error: "username_taken"` | Register same username twice; 2nd call returns 409 |
| 3 | Username too short (< 3 chars) | 422 | Pydantic rejects before `register_user` is called |
| 4 | Password too short (< 8 chars) | 422 | Pydantic rejects before `register_user` is called |
| 5 | Password containing username substring, but otherwise schema-valid | 400, `error: "invalid_password"` | Reaches `register_user`, which rejects it — proves the 422 gate doesn't shadow business validation |
| 6 | Missing `password` field | 422 | Standard FastAPI validation error body |

### 6.2 `POST /api/login` (MUST PASS)

| # | Scenario | Expected Result | Verification |
|---|----------|---|---|
| 1 | Correct username + password | 200, `success: true`, `token` is a UUID4 string | Response token validates via `validate_session` |
| 2 | Wrong password | 401, `error: "invalid_credentials"` | |
| 3 | Nonexistent username | 401, `error: "invalid_credentials"` (identical to #2, not a distinct code) | |
| 4 | Empty body | 422 | |

### 6.3 `POST /api/chat` (MUST PASS)

| # | Scenario | Expected Result | Verification |
|---|----------|---|---|
| 1 | Valid token + non-empty message | 200, `success: true`, `response` is a non-empty string | |
| 2 | Expired token | 401, `error: "session_expired"` | Session row with stale `last_used_at` used |
| 3 | Unknown/garbage token | 401, `error: "session_not_found"` | |
| 4 | Whitespace-only message (`"   "`) | 400, `error: "empty_message"` | Confirms message passes 422 gate but fails service-layer check |
| 5 | Message over 4000 chars | 422 | Never reaches `process_message` (mockable: assert the mock was not called) |
| 6 | OpenRouter call fails after retries | 500, `error: "api_error"`, `details` present and non-empty | `process_message` mocked/forced to return `api_error` |
| 7 | Response never contains a raw Python traceback or exception class name | Verified across all error paths | Grep response bodies in tests for `"Traceback"`, `"Error("`, etc. — none present |

### 6.4 `POST /api/logout` (MUST PASS)

| # | Scenario | Expected Result | Verification |
|---|----------|---|---|
| 1 | Valid, currently-active token | 200, `success: true`; the session row for that token is gone from `sessions` | `fetch_session(token)` returns `None` after the call |
| 2 | Unknown/garbage token | 200, `success: true` (idempotent — not a 404/401) | No exception raised; `delete_session` matching zero rows is not an error |
| 3 | Already-expired token (row already deleted by a prior expiry check) | 200, `success: true` | Same idempotent path as #2 |
| 4 | Logging out, then immediately calling `/api/chat` with the same token | `/api/chat` returns 401 `session_not_found` | Proves logout actually revokes server-side, not just client-side |
| 5 | Missing `token` field | 422 | Pydantic rejects before `logout_user` is called |

### 6.5 CORS & Middleware (MUST PASS)

| # | Scenario | Expected Result | Verification |
|---|----------|---|---|
| 1 | `OPTIONS` preflight to `/api/chat` from an allowed origin | 200 with `Access-Control-Allow-Origin` header matching the request origin | |
| 2 | Request logging never includes `password` or `token` values | Log lines for `/api/login`/`/api/chat`/`/api/logout` contain no raw password/token substrings | Grep captured stdout in tests |
| 3 | Unhandled exception in a route | 500, generic error body, no stack trace in the HTTP response | Force an exception via a monkeypatched dependency; assert response body |
| 4 | Request body exceeding `MAX_BODY_SIZE_BYTES` sent to any of the four endpoints | 413, `error: "payload_too_large"`; body-size guard rejects before the route handler or Pydantic model runs | Assert `register_user`/`login_user`/`logout_user`/`process_message` mocks were never called |

### 6.6 Frontend (`templates/index.html`, `static/styles.css`, `static/app.js`) (MUST PASS)

| # | Requirement | Verification |
|---|---|---|
| 1 | `index.html` contains all element IDs listed in §2.7 | Static grep/parse of the file |
| 2 | `app.js` never assigns user- or assistant-controlled text via `innerHTML` | Static grep for `innerHTML` in `app.js`; any match must not carry unescaped chat content |
| 3 | Token is stored under the exact `localStorage` key `shopbot_token` | Grep `app.js` for the literal string |
| 4 | No `<script src="https://...">` or other CDN references anywhere in `index.html`/`styles.css`/`app.js` | Static grep for `http://`/`https://` in these three files |
| 5 | `styles.css` positions the message input bar and header as fixed, with `#message-list` scrollable | Manual/visual check or CSS rule assertion |
| 6 | On `session_expired`/`session_not_found` response, `app.js` clears the token and shows the auth view | Simulated `fetch` mock returning 401 in a headless-DOM test |
| 7 | `#send-button` and `#message-input` are disabled immediately on send and re-enabled after the response resolves — on both the success path and the error/network-failure path | Headless-DOM test: assert `disabled === true` synchronously after calling `sendMessage()`, and `disabled === false` after the mocked `fetch` promise settles (test both a resolved and a rejected promise) |
| 8 | Clicking `#logout-button` calls `POST /api/logout` with the current token, then clears the token, empties `#message-list`, and shows `#auth-view` — and still completes steps 2–4 if the `fetch` call rejects | Headless-DOM test: mock `fetch` to reject for `/api/logout`, assert `localStorage` no longer contains `shopbot_token` and `#auth-view` is shown anyway |
| 9 | `register()` on success calls `login()` with the same credentials rather than showing an intermediate login form | Mock `/api/register` to resolve 200, assert `fetch` is then called against `/api/login` with the same username/password without any user interaction in between |
| 10 | Pressing Enter in `#message-input` sends the message, identically to clicking `#send-button` | Headless-DOM test: dispatch a `keydown` event with `key: "Enter"` on `#message-input`, assert the same `fetch("/api/chat", ...)` call is made as the click-triggered path |
| 11 | Register/login form submit buttons and inputs are disabled while their respective request is pending, and re-enabled on failure (register: on its own failure; login: on failure, including when auto-chained from a successful register) | Headless-DOM test: assert `disabled === true` synchronously after submit, and `disabled === false` after a mocked failure response settles |
| 12 | `username` is trimmed of leading/trailing whitespace before being sent to `/api/register` and `/api/login`; `password` is never trimmed | Fill `#message-input`-equivalent username field with `"  bob  "`, submit, assert the `fetch` body's `username` is `"bob"`; repeat with a whitespace-padded password and assert the `fetch` body's `password` is unchanged |
| 13 | `index.html`'s raw markup has `.hidden` applied to both `#auth-view` and `#chat-view` (neither visible without JS) | Static parse of `index.html`: both elements carry the `hidden` class in the source, with no inline `style` overriding it |
| 14 | `checkAuthOnLoad()` is called before any other DOM-visibility logic runs in `app.js` | Static/behavioral check: it is the first statement in the load handler, or is otherwise provably invoked before any other view-mutating function |
| 15 | `#auth-toggle` is disabled for the entire "auth request in flight" window, including through the register→login auto-chain, and re-enabled only once both calls have settled | Headless-DOM test: submit register, assert `#auth-toggle.disabled === true` immediately, mock a successful `/api/register` and `/api/login` in sequence, assert `#auth-toggle.disabled === false` only after the second (`login`) call resolves — not after the first |
| 16 | On a `session_expired`/`session_not_found` response to `/api/chat`, the just-sent message text is copied into `#message-input`'s value before `#chat-view` is hidden | Headless-DOM test: call `sendMessage("restock the mice")`, mock a 401 `session_expired` response, assert `#message-input.value === "restock the mice"` after the handler runs and `#auth-view` is shown |

---

## 7. Out of Scope

The following are **explicitly excluded** from FEAT-018/FEAT-019 and belong to future features or higher layers:

| Feature | Reason | Future Layer |
|---|---|---|
| WebSockets / streaming responses | Plain request/response is sufficient for MVP chat latency; streaming adds protocol complexity | Layer 6+ |
| Server-side rendering of prior chat history into the page on load | No "get history" endpoint exists; `process_message` returns only the latest reply, not a transcript. The frontend starts each page load with an empty `#message-list` even when the token is valid and server-side history exists (see §4.5). | Layer 6+ |
| Cookie-based session auth | MVP deliberately keeps the token in the request body / `localStorage`, per FEAT-018's stated decision | Layer 6+ |
| CSRF tokens | Not applicable while auth uses a bearer-style token in the JSON body rather than cookies — flagged here so it is revisited if cookie auth is ever added | Layer 6+ |
| Multi-tab / multi-device session sync | Each tab independently reads its own `localStorage`; no `BroadcastChannel` or server push to keep tabs in sync | Layer 6+ |
| Password reset flow | No email/SMS delivery mechanism exists in ShopBot | Layer 6+ |
| User profile page | No profile data beyond `username` exists in the schema | Layer 6+ |
| React/Vue/any frontend framework, bundler, or build step | FEAT-019 explicitly mandates vanilla JS and inline CSS | N/A |
| HTTPS enforcement / TLS termination | `uvicorn --reload` is a dev server; production TLS is an infra concern outside this spec | Layer 6+ (ops) |
| Rate limiting on `/api/register`/`/api/login` (any form) | **Deferred entirely for v1** — no limiter middleware, no `429` response, no per-IP/per-username counters. The backlog's "optional but recommended" wording is resolved here: not implemented. Revisit once real traffic patterns justify a threshold; a distributed store (Redis, etc.) would only become relevant if a limiter is added *and* the API is horizontally scaled. | Layer 6+ |
| A "get conversation history" endpoint | Would require exposing `_load_history` behavior via HTTP; not requested by FEAT-018 | Layer 6+ |
| Server-authoritative fix for the concurrent-same-token lost-update race (§3, edge case 13) | Accepted MVP limitation; the existing atomic file write prevents corruption but not a last-write-wins race under true concurrency | Layer 6+ |

---

## 8. Implementation Notes

### 8.1 File Structure

```
shopbot/
├── api.py               # FastAPI app, middleware, four routes (new)
├── schemas.py            # RegisterRequest, LoginRequest, ChatRequest, LogoutRequest, error envelope (new)
├── auth.py               # +logout_user() (new function; rest unchanged) — called by api.py
├── db.py                  # +delete_session() (new function; rest unchanged) — called by auth.logout_user, not by api.py directly
├── agent.py               # unchanged — called by api.py
├── models.py              # unchanged — UserCreate/UserLogin referenced by schemas.py
templates/
└── index.html             # single-page app shell (new)
static/
├── styles.css              # inline CSS, no CDN deps (new)
└── app.js                  # vanilla JS, fetch()-based (new)
```

### 8.2 Imports (`shopbot/api.py`)

```python
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from shopbot.auth import register_user, login_user, logout_user
from shopbot.agent import process_message
from shopbot.schemas import RegisterRequest, LoginRequest, ChatRequest, LogoutRequest
```

`api.py` imports only from `shopbot.auth`, `shopbot.agent`, and `shopbot.schemas` — never from `shopbot.db` or `shopbot.tools` directly, preserving the layering rule in CLAUDE.md §3.1. This holds for `/api/logout` too: `api.py` calls `auth.logout_user(token)`, not `db.delete_session(token)` — the new `db.py` function is only ever called from within `auth.py`.

### 8.3 Calling Into the Service Layer Without Duplicating Logic

```python
@app.post("/api/register")
def register(body: RegisterRequest) -> JSONResponse:
    """Register a new user; delegates entirely to auth.register_user."""
    result = register_user(body.username, body.password)
    if result["success"]:
        return JSONResponse(status_code=200, content=result)
    status = {
        "invalid_username": 400,
        "invalid_password": 400,
        "username_taken": 409,
    }[result["error"]]
    return JSONResponse(
        status_code=status,
        content={**result, "code": result["error"]},
    )
```

This pattern — call the service function, then look up the returned `error` string in a small status-code dict — is the model for `/api/register`, `/api/login`, and `/api/chat`. `/api/logout` is simpler still: `logout_user`'s return is unconditionally `{"success": True}`, so its handler skips the status-code dict entirely and always returns 200 (see §2.3.4). No password/username validation, no bcrypt, no session logic is ever written inside `api.py`.

### 8.4 Dependency Note for CLAUDE.md

CLAUDE.md's `pip install` line (§1) currently reads:

```bash
pip install black flake8 mypy pytest pytest-cov bcrypt openai click pydantic
```

Implementing FEAT-018/FEAT-019 requires adding `fastapi` and `uvicorn`:

```bash
pip install black flake8 mypy pytest pytest-cov bcrypt openai click pydantic fastapi uvicorn
```

`python-multipart` is **not** required — all four endpoints accept `application/json` bodies, not multipart form data.

### 8.5 Running the Stack Locally

```bash
python -m uvicorn shopbot.api:app --reload
# then open http://localhost:8000/ in a browser
```

---

## 9. Dependencies

### 9.1 Internal Modules

- `shopbot.auth` — `register_user()`, `login_user()`, `logout_user()` (new, see §2.3.4)
- `shopbot.db` — `delete_session()` (new; called only from `auth.logout_user()`, never directly from `api.py`)
- `shopbot.agent` — `process_message()` (which itself internally uses `shopbot.auth.validate_session`)
- `shopbot.models` — `UserCreate`, `UserLogin` (referenced/aliased by `shopbot.schemas`)
- `shopbot.config` — `DB_PATH` (for the optional defensive `init_db()` startup hook), new `FRONTEND_ORIGIN` constant for CORS, new `MAX_BODY_SIZE_BYTES` constant for the body-size guard (§2.1)

### 9.2 External Packages (new for this layer)

- `fastapi` — web framework, routing, Pydantic-based request validation, `StaticFiles`/`FileResponse`
- `uvicorn` — ASGI server to run `shopbot.api:app`

### 9.3 External Packages (already present, reused)

- `pydantic` — request/response models
- `openai` — via `agent.py`, unchanged

---

## 10. Acceptance Criteria Summary

By end of FEAT-018/FEAT-019 implementation, all of the following must be verifiable:

1. **`python -m uvicorn shopbot.api:app --reload` runs** and serves `GET /` returning `templates/index.html`.
2. **All four endpoints delegate to existing or newly-added service functions** — `register_user`, `login_user`, `logout_user`, `process_message` — with no reimplemented business logic in `api.py`.
3. **Status code mapping is exact** per §2.4 — 200/400/401/409/413/422/500 map to the correct service-layer outcomes.
4. **CORS preflight succeeds** for the configured frontend origin; requests from other origins are blocked by the browser, not the server.
5. **No secrets or tokens appear in server logs** — verified by grepping captured stdout in tests.
6. **Frontend has no XSS-unsafe DOM writes** — no `innerHTML` assignment of unescaped chat content in `static/app.js`.
7. **Frontend has no external CDN references** — all CSS/JS is local and inline, per FEAT-019's no-framework mandate.
8. **Token persistence uses the `shopbot_token` `localStorage` key** exactly, checked in both `login()`/`logout()` and `checkAuthOnLoad()`.
9. **No-history-replay-on-load is explicit and intentional**, not an oversight — documented in §4.5 and §7, and the frontend correctly starts with an empty `#message-list` on a fresh page load even with a valid stored token.
10. **Logout is server-authoritative** — `POST /api/logout` deletes the session row (§2.3.4); a token used with `/api/chat` after logout returns 401 `session_not_found`, not a stale-but-accepted session.
11. **Oversized requests are rejected before parsing** — any request body over `MAX_BODY_SIZE_BYTES` (16 KiB) returns 413 without invoking a service function (§2.1, §6.5).
12. **Post-registration flow requires no re-entry** — `register()` chains directly into `login()` with the same in-memory credentials; there is no intermediate login form shown on the happy path (§2.9, §4.1).
13. **Code quality** — `shopbot/api.py` and `shopbot/schemas.py` are Black/flake8/mypy clean, and `api.py` never imports `shopbot.db` or `shopbot.tools` directly (it calls `auth.logout_user`, not `db.delete_session`).

---

*End of Layer 6 Specification*
