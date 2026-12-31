# Lesson 5.3: Session Validation & Expiry

**Module:** 5 — Authentication & Sessions  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 5.2 (Login & Session Creation)  
**Learning Outcomes:**
- Understand session validation workflow
- Know how to implement session expiry
- Recognize race conditions in session checks

**Source Files:** `shopbot/auth.py` (lines 194–240), `shopbot/db.py` (sessions queries), `CLAUDE.md` (Section 3.6)

---

## Context & Prerequisites

### Why This Matters

Sessions must be validated on every request. Expired sessions should be rejected. Understanding expiry prevents unauthorized access after logout or timeout.

### What You Should Know First

- Lesson 5.2: Login & session creation

### Where This Fits in ShopBot

Every user action validates session token before proceeding.

---

## Key Concepts

### Concept 1: Session Validation Flow

**File:** `shopbot/auth.py` (lines 194–220)

```python
def validate_session(token: str) -> dict[str, object]:
    """Validate session token and check expiry."""
    
    if not token:
        return {"success": False, "error": "no_session_token"}
    
    # Fetch session from DB
    session = fetch_session(token)
    if session is None:
        return {"success": False, "error": "invalid_session"}
    
    # Check expiry
    created_at = datetime.fromisoformat(session["created_at"])
    age_hours = (datetime.now() - created_at).total_seconds() / 3600
    
    if age_hours > SESSION_MAX_AGE_HOURS:
        # Token too old: delete it
        delete_session(token)
        return {"success": False, "error": "session_expired"}
    
    # Valid and not expired
    return {
        "success": True,
        "user_id": session["user_id"],
        "token": token
    }
```

**Steps:**
1. Check token exists (empty = no session)
2. Fetch session from DB (missing = invalid)
3. Calculate age (time since created_at)
4. Check against max age (old = expired)
5. Delete expired session (clean up)
6. Return user_id if valid

---

### Concept 2: Session Expiry Strategy

**Sliding window (recommended):**
```python
# Option 1: Touch session on each request
def update_last_accessed(token):
    c.execute(
        "UPDATE sessions SET last_accessed_at = CURRENT_TIMESTAMP WHERE token = ?",
        (token,)
    )
    conn.commit()

# Expiry: 24 hours since last access
age_seconds = (now - last_accessed_at).total_seconds()
if age_seconds > 24 * 3600:
    session_expired()
```

**Fixed window (ShopBot's approach):**
```python
# Expiry: 24 hours since creation (no touch)
age_seconds = (now - created_at).total_seconds()
if age_seconds > 24 * 3600:
    session_expired()
```

**File:** `CLAUDE.md` (Section 3.6)

```python
SESSION_MAX_AGE_HOURS = 24  # 24-hour expiry
```

---

### Concept 3: Race Condition: Check-Then-Use

**Problem (unsafe):**
```python
# Thread 1: Check session valid
session = fetch_session(token)  # Returns valid session

# Thread 2: Delete session (user logs out)
delete_session(token)

# Thread 1: Use session (already deleted!)
# Race condition: action succeeds even though user logged out
```

**Solution (transactions):**
```python
# Atomic: Check expiry + return user_id in one transaction
def validate_session(token):
    conn.execute("BEGIN IMMEDIATE")
    try:
        session = fetch_session(token)  # Locks row
        if session and is_valid(session):
            user_id = session["user_id"]
            # Update last_accessed (if using sliding window)
            conn.commit()
            return {"success": True, "user_id": user_id}
        else:
            conn.rollback()
            return {"success": False, "error": "invalid"}
    finally:
        conn.close()
```

---

## Hands-On: What To Do

### Exercise 1: Validate Active Session

**Goal:** Test session validation.

**Steps:**

1. **Register and login:**
   ```python
   from shopbot.auth import register_user, login_user, validate_session
   
   register_user("alice", "SecurePass123!")
   login_result = login_user("alice", "SecurePass123!")
   token = login_result["token"]
   print(f"Token: {token}")
   ```

2. **Validate session:**
   ```python
   result = validate_session(token)
   print(f"Validation: {result}")  # {"success": True, "user_id": 1}
   ```

3. **Try invalid token:**
   ```python
   result = validate_session("invalid-token")
   print(f"Validation: {result}")  # {"success": False, "error": "invalid_session"}
   ```

**Check Your Understanding:**
- Does valid token pass validation? (Hint: yes)
- Does invalid token fail? (Hint: yes)

---

### Exercise 2: Test Session Expiry

**Goal:** Understand expiry behavior.

**Steps:**

1. **Temporarily lower expiry for testing:**
   ```python
   import shopbot.config as config
   
   # Save original
   original_max_age = config.SESSION_MAX_AGE_HOURS
   
   # Set to 0 (expire immediately)
   config.SESSION_MAX_AGE_HOURS = 0
   ```

2. **Login and validate:**
   ```python
   from shopbot.auth import register_user, login_user, validate_session
   
   register_user("bob", "SecurePass123!")
   login_result = login_user("bob", "SecurePass123!")
   token = login_result["token"]
   
   # Immediately validate (should fail due to 0 hour expiry)
   result = validate_session(token)
   print(f"Validation with 0-hour expiry: {result}")  # {"success": False, "error": "session_expired"}
   ```

3. **Restore original:**
   ```python
   config.SESSION_MAX_AGE_HOURS = original_max_age
   ```

**Check Your Understanding:**
- Can expired sessions be used? (Hint: no)
- Are expired sessions deleted? (Hint: yes, on validation)

---

### Exercise 3: Measure Session Lifespan

**Goal:** Understand real-world session duration.

**Steps:**

1. **Check session creation time:**
   ```python
   from shopbot.db import get_connection
   from shopbot.auth import login_user
   
   login_result = login_user("alice", "SecurePass123!")
   token = login_result["token"]
   
   conn = get_connection()
   c = conn.cursor()
   session = c.execute("SELECT created_at FROM sessions WHERE token = ?", (token,)).fetchone()
   print(f"Session created: {session['created_at']}")
   ```

2. **Calculate expiry time:**
   ```python
   from datetime import datetime, timedelta
   from shopbot.config import SESSION_MAX_AGE_HOURS
   
   created = datetime.fromisoformat(session['created_at'])
   expires = created + timedelta(hours=SESSION_MAX_AGE_HOURS)
   print(f"Session expires: {expires}")
   print(f"Duration: {SESSION_MAX_AGE_HOURS} hours")
   ```

**Check Your Understanding:**
- How long do sessions last? (Hint: SESSION_MAX_AGE_HOURS, default 24)
- Can you extend session by logging in again? (Hint: yes, new token)

---

## Takeaways

**Remember:**
- Validate token on every request (fetch from DB, check expiry)
- Expiry strategy: Fixed window (created_at) or sliding window (last_accessed_at)
- Expired tokens: Delete from DB on validation
- Race conditions: Use transactions for atomic check + use
- Generic errors: "invalid_session" for missing/expired/malformed

**Avoid:**
- Trusting tokens without validation (always check DB)
- Long session timeouts (increases exposure if token stolen)
- Not cleaning up expired sessions (DB bloat)
- Check-then-use pattern without transactions (race condition)

**Next:** [Lesson 5.4: Token Storage & Retrieval](lesson_5_4.md)

---

**Meta:** Session validation happens on every request. A fast, secure implementation is critical for both performance and security.
