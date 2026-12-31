# Module 5: Authentication & Sessions (60 minutes)

**Module:** 5 — Authentication & Sessions  
**Duration:** 60 minutes (6 lessons compressed)  
**Difficulty:** Intermediate  
**Prerequisites:** Module 0 (Setup), Module 4 (Database), Module 1 (Architecture)  
**Learning Outcomes:**
- Can implement user registration with password hashing (bcrypt)
- Can implement login with secure password comparison
- Can create and validate session tokens (UUID4)
- Can enforce session expiry (24 hours)
- Can validate sessions on every operation

**Source Files:** `shopbot/auth.py` (lines 1-200), `shopbot/db.py` (session management), CLAUDE.md (Section 3.4, 5)

---

## Core Concepts

### Concept 1: Password Hashing with bcrypt - Never Store Plain Passwords

**What it is:** bcrypt is a one-way hash function. You can never recover the original password from the hash. When a user logs in, you hash their input and compare hashes (not passwords).

**Why it matters:** If the database is breached, attackers get hashes, not passwords. A good hash is so slow (by design) that brute-forcing is infeasible.

**Visual - How bcrypt Works:**

```
Registration:
User enters: "MySecurePass123"
  ↓
bcrypt.hashpw(password) with cost=12
  ↓
Hash stored: $2b$12$R9h7cIPz0gi.URNNX3kh2OPST9/PgBkqquzi.Ee58tFqPQ6e2tV7q
  ↓
Database: users.password_hash = $2b$12$R9h7cIPz0gi.URNNX3kh2OPST9/PgBkqquzi.Ee58tFqPQ6e2tV7q

Login:
User enters: "MySecurePass123"
  ↓
bcrypt.checkpw(password, stored_hash)
  ↓
Comparison: Do they match?
  ↓
Result: True → login succeeds

Attacker steals database:
Gets: $2b$12$R9h7cIPz0gi.URNNX3kh2OPST9/PgBkqquzi.Ee58tFqPQ6e2tV7q
  ↓
Can't reverse it (one-way function)
  ↓
Has to brute-force: Try passwords, hash each, compare
  ↓
Each hash takes 100ms (cost=12)
  ↓
To try 1000 passwords: 100 seconds
  ↓
To try 1 billion passwords: 3000 years (infeasible)
```

**Real Code:**

```python
# File: shopbot/auth.py (lines 10-45)
import bcrypt
import uuid
from datetime import datetime, timedelta

def register_user(username: str, password: str) -> dict:
    """Register new user with hashed password."""
    # Validate input
    if len(username) < 3:
        return {"success": False, "error": "username too short"}
    if len(password) < 8:
        return {"success": False, "error": "password too short"}
    
    # Hash password with bcrypt (cost=12 → ~100ms to compute)
    password_hash = bcrypt.hashpw(
        password.encode(),  # Convert to bytes
        bcrypt.gensalt(rounds=12)  # cost=12 (balance: security vs speed)
    )
    
    # Store hash, NOT password
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash)
        )
        conn.commit()
        user_id = conn.lastrowid
        return {"success": True, "user_id": user_id}
    except sqlite3.IntegrityError:
        conn.rollback()
        return {"success": False, "error": "username already exists"}
    finally:
        conn.close()
```

**Key Points:**
- Never store plain passwords (even encrypted)
- bcrypt is one-way: hash → password is impossible
- cost=12 means each hash takes ~100ms (slow by design, good security)
- cost=1 would be fast but breakable; cost=20 would be secure but slow
- password.encode() converts string to bytes for hashing

---

### Concept 2: Session Tokens - Cryptographically Random Identifiers

**What it is:** A session token is a random identifier that proves you're logged in. It's not a password—it's a temporary key that expires.

**Why it matters:** Tokens don't contain user info, so you can revoke them without changing passwords. A leaked token is short-lived (24 hours), not permanent like a password.

**Visual - Token Lifecycle:**

```
User Registration
  ↓
login_user("alice", "SecurePass")
  ↓
bcrypt.checkpw(password, hash) → password is correct
  ↓
Generate token: uuid4() → "550e8400-e29b-41d4-a716-446655440000"
  ↓
Store session:
  token: "550e8400-e29b-41d4-a716-446655440000"
  user_id: 5
  created_at: 2026-07-14 10:00:00
  expires_at: 2026-07-15 10:00:00  (24 hours later)
  ↓
Return to user: {"success": True, "token": "550e8400..."}
  ↓
User stores token locally: ~/.shopbot/session.txt
  ↓
Every CLI command:
  Read token from file
  Send token with request
  Server validates: Is token in sessions table? Not expired?
  ↓
If valid: Allow operation
If invalid or expired: Reject ("please log in again")
  ↓
After 24 hours: Token expires
  ↓
Token useless even if stolen
```

**Real Code:**

```python
# File: shopbot/auth.py (lines 50-95)
def login_user(username: str, password: str) -> dict:
    """Authenticate user, create session token."""
    conn = sqlite3.connect(DB_PATH)
    try:
        # Fetch user and hash
        cursor = conn.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username,)
        )
        row = cursor.fetchone()
        if not row:
            return {"success": False, "error": "invalid credentials"}
        
        user_id, password_hash = row
        
        # Verify password (bcrypt does safe timing-attack-resistant comparison)
        if not bcrypt.checkpw(password.encode(), password_hash):
            return {"success": False, "error": "invalid credentials"}
        
        # Create session token (cryptographically random)
        token = str(uuid.uuid4())  # e.g., "550e8400-e29b-41d4-a716-446655440000"
        expires_at = datetime.now() + timedelta(hours=24)
        
        # Store session in database
        conn.execute(
            "INSERT INTO sessions (user_id, token, created_at, expires_at) VALUES (?, ?, datetime('now'), ?)",
            (user_id, token, expires_at)
        )
        conn.commit()
        
        return {"success": True, "token": token}
    
    finally:
        conn.close()
```

**Key Points:**
- uuid4() generates 128-bit random number (collision probability: essentially zero)
- Token stored in database (server knows about it)
- Token expires after 24 hours (reduces impact of theft)
- Never include password or secrets in token
- UUID4 vs password: token is temporary, password is permanent

---

### Concept 3: Session Validation - Verifying Every Operation

**What it is:** On every user action, validate that their session token exists and hasn't expired.

**Why it matters:** Without validation, anyone can pretend to be anyone else. Validation ensures only authenticated users can perform operations.

**Real Code:**

```python
# File: shopbot/auth.py (lines 100-130)
def validate_session(token: str) -> dict | None:
    """Validate session token, return user if valid."""
    if not token:
        return None
    
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.execute(
            "SELECT user_id, expires_at FROM sessions WHERE token = ?",
            (token,)
        )
        row = cursor.fetchone()
        if not row:
            return None  # Token doesn't exist
        
        user_id, expires_at = row
        
        # Check if expired
        if datetime.fromisoformat(expires_at) < datetime.now():
            # Token expired, delete it
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return None
        
        # Valid and not expired
        return {"user_id": user_id, "token": token}
    
    finally:
        conn.close()


# Usage in agent.py (Layer 4): EVERY operation validates session
# File: shopbot/agent.py (lines 50-75)
def run_agent(user_token: str, user_input: str) -> dict:
    """Run agent, validate session first."""
    # Guard: Validate session before doing anything
    session = validate_session(user_token)
    if not session:
        return {"success": False, "error": "invalid or expired session"}
    
    user_id = session["user_id"]
    
    # Now safe to proceed with user_id
    messages = [{"role": "user", "content": user_input}]
    
    while True:
        response = client.chat.completions.create(...)
        # ... dispatch tools with user_id ...
        # All tool functions receive user_id (validated)
```

**Key Points:**
- Validate EVERY operation (not just login)
- Check: token exists + not expired
- Delete expired tokens (cleanup)
- Pass validated user_id to services, never trust client input

---

## How It Works in ShopBot

### Pattern 1: Registration → Login → Validated Session

**Scenario:** New user joins, logs in, places order

```
User: "I want to register"
  ↓
CLI: register_user("alice", "SecurePass123")
  ↓
Auth Layer (Layer 3):
  - Validate: username ≥ 3 chars, password ≥ 8 chars
  - Hash: bcrypt(password, cost=12) → $2b$12$...
  - Call db: INSERT users(username, hash) → success
  - Return: {"success": True, "user_id": 5}
  ↓
CLI: Save user_id locally
  ↓
User: "Log me in"
  ↓
CLI: login_user("alice", "SecurePass123")
  ↓
Auth Layer:
  - Fetch: SELECT password_hash FROM users WHERE username = "alice"
  - Verify: bcrypt.checkpw(password, hash) → correct
  - Generate: token = uuid4() → "550e8400-..."
  - Store: INSERT sessions(user_id=5, token, expires_at=+24h)
  - Return: {"success": True, "token": "550e8400-..."}
  ↓
CLI: Save token to ~/.shopbot/session.txt
  ↓
User: "I want 3 widgets"
  ↓
Agent Loop (Layer 4):
  - Read token from file
  - Call validate_session(token)
  - Validate returns: {"user_id": 5, "token": "550e8400-..."}
  - Now call place_order(user_id=5, product_id=1, quantity=3)
  ↓
Order placed with correct user_id
```

---

## Common Pitfalls to Avoid

### ✗ Mistake 1: Using a Low bcrypt Cost

**What happens:**
- When: You use `bcrypt.gensalt(rounds=4)` instead of 12
- Result: Passwords hash in 1ms, attacker can brute-force in seconds
- Why: Low cost = fast hash = easy to attack

**The wrong way:**
```python
# WRONG - Too fast
password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=4))
# Each hash takes ~1ms
# To brute-force 1 billion passwords: 1 billion ms = 11 days (feasible!)
```

**The right way:**
```python
# RIGHT - Slow by design
password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12))
# Each hash takes ~100ms
# To brute-force 1 billion passwords: 100 billion ms = 3000 years (infeasible)
```

**Why it matters:** Attacker with stolen database can break weak hashes.

---

### ✗ Mistake 2: Forgetting Session Validation

**What happens:**
- When: You allow operations without checking session
- Result: Anyone can call place_order(user_id=5) without token
- Why: No guard against unauthorized access

**The wrong way:**
```python
# WRONG - No session validation
def place_order(user_input: str, user_id: int) -> dict:
    """VULNERABLE: Trusts user_id from client."""
    # Attacker can send user_id=999 and modify any user's orders!
    quantity = parse_quantity(user_input)
    return db.place_order(user_id, product_id=1, quantity)
```

**The right way:**
```python
# RIGHT - Validate session first
def run_agent(user_token: str, user_input: str) -> dict:
    """Validate session, then proceed."""
    # Guard: Check token exists and is valid
    session = validate_session(user_token)
    if not session:
        return {"success": False, "error": "invalid session"}
    
    # Now we know user_id is real and belongs to this token
    user_id = session["user_id"]
    
    # Pass validated user_id to tools
    response = run_llm_loop(user_input, user_id=user_id)
```

**Why it matters:** Without validation, anyone can impersonate anyone else.

---

### ✗ Mistake 3: Comparing Passwords with `==` Instead of bcrypt

**What happens:**
- When: You compare plain password to hash with `==`
- Result: Always False (password ≠ hash by definition)
- Why: bcrypt.checkpw() is a special safe comparison function

**The wrong way:**
```python
# WRONG - Can't compare plain password to hash
if password == password_hash:  # ALWAYS False
    return login_success

# Or worse:
if password in password_hash:  # String comparison, unsafe
    return login_success
```

**The right way:**
```python
# RIGHT - Use bcrypt.checkpw()
if bcrypt.checkpw(password.encode(), password_hash):
    return login_success
# bcrypt does safe timing-attack-resistant comparison
```

**Why it matters:** bcrypt.checkpw() is designed to prevent timing attacks where attacker can guess password length.

---

## Hands-On Exercises

### Exercise 1: Implement Registration with Password Hashing (5 minutes)

**Goal:** Practice bcrypt password hashing

**Task:**
1. Write `register_user(username, password)` function
2. Validate: username ≥ 3 chars, password ≥ 8 chars
3. Hash password with bcrypt (cost=12)
4. Insert into database
5. Handle UNIQUE constraint error (duplicate username)

**Expected behavior:**
```python
# First call
register_user("alice", "SecurePass123")
→ {"success": True, "user_id": 1}

# Duplicate username
register_user("alice", "DifferentPass456")
→ {"success": False, "error": "username already exists"}

# Short password
register_user("bob", "short")
→ {"success": False, "error": "password too short"}
```

**Verify your understanding:**
- [ ] Did you use bcrypt.hashpw() and bcrypt.gensalt(rounds=12)?
- [ ] Did you validate input before hashing?
- [ ] Did you handle the UNIQUE constraint error?

---

### Exercise 2: Implement Session Validation (5 minutes)

**Goal:** Practice session token validation

**Task:**
1. Write `validate_session(token)` function
2. Look up token in sessions table
3. Check: token exists + not expired
4. Return user_id if valid, None if invalid
5. Delete expired tokens (cleanup)

**Expected behavior:**
```python
# Valid token
validate_session("550e8400-e29b-41d4-a716-446655440000")
→ {"user_id": 5, "token": "550e8400-..."}

# Expired token
validate_session("old-token-from-yesterday")
→ None

# Non-existent token
validate_session("fake-token")
→ None
```

**Verify your understanding:**
- [ ] Did you check token exists in database?
- [ ] Did you check expiry time?
- [ ] Did you delete expired tokens?
- [ ] Did you return user_id?

---

## Success Criteria

After this module, you should be able to:

- [ ] Explain why bcrypt is one-way and why that matters
- [ ] Choose appropriate bcrypt cost (12 for security, not 4 or 20)
- [ ] Implement user registration with hashed passwords
- [ ] Implement login with session token creation
- [ ] Validate sessions on every operation
- [ ] Handle expired tokens (delete, return error)

**If you can check all boxes → You can implement secure authentication.**

---

## Takeaways

**Remember these 3 things:**

1. **Never store plain passwords** → Always hash with bcrypt. Even if database is breached, attackers get hashes, not passwords.

2. **Sessions expire** → Token is valid for 24 hours. After expiry, user must log in again. Reduces impact of token theft.

3. **Validate every operation** → Before executing any user action, check: does token exist + is it expired? This is the guard that prevents unauthorized access.

**Next module builds on:** Module 6 (Business Logic) uses validated sessions. When placing an order, the service receives user_id from a validated session (safe).

⏱️ **Time: 60 min**
