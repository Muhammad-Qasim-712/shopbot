# Lesson 5.2: Login & Session Creation

**Module:** 5 — Authentication & Sessions  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 5.1 (User Registration & Password Hashing)  
**Learning Outcomes:**
- Understand login flow and credential verification
- Know how sessions are created and stored
- Recognize session token best practices

**Source Files:** `shopbot/auth.py` (lines 139–193), `shopbot/db.py` (sessions table)

---

## Context & Prerequisites

### Why This Matters

Login verifies credentials and creates a session (token). Sessions enable users to stay logged in without repeatedly entering passwords. Understanding the flow prevents security holes.

### What You Should Know First

- Lesson 5.1: Password hashing

### Where This Fits in ShopBot

ShopBot's login verifies username/password, creates UUID session token, and stores token in DB.

---

## Key Concepts

### Concept 1: Login Verification Flow

**File:** `shopbot/auth.py` (lines 139–168)

```python
def login_user(username: str, password: str) -> dict[str, object]:
    """Authenticate user and create session token."""
    
    # Step 1: Fetch user by username
    user = fetch_user_by_username(username)
    if user is None:
        return {"success": False, "error": "invalid_credentials"}
    
    # Step 2: Verify password
    if not _verify_password(password, user["password_hash"]):
        return {"success": False, "error": "invalid_credentials"}
    
    # Step 3: Create session token
    token = str(uuid.uuid4())  # Unique, hard to guess
    
    # Step 4: Store token in database
    insert_session(token, user["id"])
    
    # Step 5: Return token to user
    return {"success": True, "token": token}
```

**Key points:**
- Check username exists (safe to fail with generic "invalid_credentials")
- Verify password against stored hash
- Create UUID session token (cryptographically random)
- Store token in DB for later validation

---

### Concept 2: Session Token Design

**Properties of good tokens:**
- **Unique:** No two users have same token
- **Random:** Impossible to guess
- **Stateless (optional):** Can encode user_id (but DB lookup is safer)

**ShopBot's approach:** UUID4 + database lookup (stateless but verifiable)

```python
# Generate token (UUID4 = 128-bit random)
token = str(uuid.uuid4())  # Example: "550e8400-e29b-41d4-a716-446655440000"

# Store in DB
# sessions table: token, user_id, created_at, last_accessed_at

# Later: Validate token
session = fetch_session(token)
if session:
    user_id = session["user_id"]  # Know who this token belongs to
else:
    return {"error": "invalid_session"}
```

---

### Concept 3: Session Lifecycle

**Database schema:**

```sql
CREATE TABLE sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    last_accessed_at TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

**Lifecycle:**
1. User logs in → token created → stored in sessions table
2. User makes requests → token validated (still in table?)
3. Session expires → token deleted (or marked invalid)
4. User logs out → token deleted

---

## Hands-On: What To Do

### Exercise 1: Test Login Flow

**Goal:** Understand complete authentication.

**Steps:**

1. **Register user:**
   ```python
   from shopbot.auth import register_user
   
   result = register_user("alice", "SecurePass123!")
   print(f"Registration: {result}")  # {"success": True, "user_id": 1}
   ```

2. **Login with correct password:**
   ```python
   from shopbot.auth import login_user
   
   result = login_user("alice", "SecurePass123!")
   print(f"Login success: {result}")  # {"success": True, "token": "..."}
   token = result["token"]
   ```

3. **Try wrong password:**
   ```python
   result = login_user("alice", "WrongPassword123!")
   print(f"Login failed: {result}")  # {"success": False, "error": "invalid_credentials"}
   ```

4. **Try non-existent user:**
   ```python
   result = login_user("bob", "AnyPassword123!")
   print(f"Login failed: {result}")  # {"success": False, "error": "invalid_credentials"}
   ```

**Check Your Understanding:**
- Does wrong password fail safely? (Hint: yes, generic error)
- Does non-existent user fail safely? (Hint: yes, same error)

---

### Exercise 2: Verify Session Token Created

**Goal:** See token stored in database.

**Steps:**

1. **Query sessions table:**
   ```python
   from shopbot.db import get_connection
   
   conn = get_connection()
   c = conn.cursor()
   
   # Login user (creates session)
   from shopbot.auth import login_user
   result = login_user("alice", "SecurePass123!")
   token = result["token"]
   
   # Query session
   session = c.execute("SELECT * FROM sessions WHERE token = ?", (token,)).fetchone()
   print(f"Session: {dict(session)}")  # Should show token, user_id, created_at
   ```

2. **Observe:** Token is stored and associated with user_id

**Check Your Understanding:**
- Is token stored in database? (Hint: yes)
- Can you look up user_id from token? (Hint: yes)

---

### Exercise 3: Test Token Uniqueness

**Goal:** Verify each login creates new token.

**Steps:**

1. **Login twice:**
   ```python
   from shopbot.auth import login_user
   
   result1 = login_user("alice", "SecurePass123!")
   token1 = result1["token"]
   
   result2 = login_user("alice", "SecurePass123!")
   token2 = result2["token"]
   
   print(f"Tokens different: {token1 != token2}")  # True (each login new token)
   ```

2. **Verify both tokens work:**
   ```python
   from shopbot.auth import validate_session
   
   print(f"Token1 valid: {validate_session(token1)}")  # True
   print(f"Token2 valid: {validate_session(token2)}")  # True
   ```

**Check Your Understanding:**
- Does each login create new token? (Hint: yes)
- Are both tokens valid? (Hint: yes, until logout)

---

## Takeaways

**Remember:**
- Login: Verify username exists → verify password → create token
- Token: UUID4 (random, unique, hard to guess)
- Store token in DB: Session table with user_id reference
- Generic error: "invalid_credentials" for both wrong password and missing user
- Each login: New token (old tokens still valid until explicit logout)

**Avoid:**
- Returning password (never send it back)
- Storing token in plaintext in cookies (token is secret!)
- Guessable tokens (always use crypto randomness)
- Specific error messages that leak whether user exists

**Next:** [Lesson 5.3: Session Validation & Expiry](lesson_5_3.md)

---

**Meta:** Login is the trust checkpoint. Get it right, and everything else works. Get it wrong, and all security collapses.
