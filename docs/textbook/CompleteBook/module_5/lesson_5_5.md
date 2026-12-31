# Lesson 5.5: Logout & Session Cleanup

**Module:** 5 — Authentication & Sessions  
**Difficulty:** Beginner  
**Time:** 15 minutes  
**Prerequisites:** Lesson 5.4 (Token Storage & Retrieval)  
**Learning Outcomes:**
- Understand logout flow and session termination
- Know how to clean up stored tokens
- Recognize idempotent logout patterns

**Source Files:** `shopbot/auth.py` (lines 240–260), `shopbot/main.py` (logout handling)

---

## Context & Prerequisites

### Why This Matters

Logout revokes the session token. If tokens aren't properly cleaned up, stolen tokens can still be used. Understanding logout ensures sessions can be terminated quickly.

### What You Should Know First

- Lesson 5.4: Token storage

### Where This Fits in ShopBot

ShopBot doesn't have explicit logout yet, but the pattern is important for security.

---

## Key Concepts

### Concept 1: Server-Side Logout

**Pattern: Delete token from sessions table**

```python
def logout_user(token: str) -> dict[str, object]:
    """Revoke session token."""
    
    if not token:
        return {"success": False, "error": "no_session_token"}
    
    # Delete session from DB (instantly revokes)
    try:
        delete_session(token)
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": "logout_failed"}
```

**Effect:** Token no longer in DB → validate_session fails → access denied.

**Speed:** Instant (no time delay before revocation).

---

### Concept 2: Client-Side Logout

**Delete local token file**

```python
def clear_stored_session():
    """Remove stored session token from local file."""
    session_file = Path.home() / ".shopbot" / "session.txt"
    if session_file.exists():
        session_file.unlink()  # Delete file
        print("✓ Session cleared")
```

**Effect:** App can't load token on next startup.

**Note:** Doesn't affect server (server already deleted token).

---

### Concept 3: Idempotent Logout

**Problem:** Logout twice should not error.

**Solution: Idempotent delete**

```python
def logout_user(token: str) -> dict[str, object]:
    """Revoke session token (idempotent)."""
    
    if not token:
        return {"success": True}  # No token = already logged out
    
    # Try to delete (safe if already deleted)
    c.execute("DELETE FROM sessions WHERE token = ?", (token,))
    conn.commit()
    
    # Always succeed (whether token existed or not)
    return {"success": True}
```

**Key:** Logout doesn't distinguish between "already logged out" and "just logged out". Both succeed.

---

## Hands-On: What To Do

### Exercise 1: Implement Server-Side Logout

**Goal:** Add logout function.

**Steps:**

1. **Check existing delete function:**
   ```python
   from shopbot.db import delete_session
   
   # This function already exists
   # Should delete row from sessions table
   ```

2. **Write logout wrapper:**
   ```python
   def logout_user(token: str) -> dict[str, object]:
       """Revoke session token."""
       try:
           delete_session(token)
           return {"success": True}
       except Exception:
           return {"success": True}  # Idempotent: fail silently
   ```

3. **Test:**
   ```python
   from shopbot.auth import login_user
   
   # Login
   login_result = login_user("alice", "SecurePass123!")
   token = login_result["token"]
   
   # Logout
   logout_result = logout_user(token)
   print(f"Logout: {logout_result}")  # {"success": True}
   
   # Try to use token (should fail)
   from shopbot.auth import validate_session
   validate_result = validate_session(token)
   print(f"Token after logout: {validate_result}")  # {"success": False, ...}
   ```

**Check Your Understanding:**
- Does logout delete token from DB? (Hint: yes)
- Can token be used after logout? (Hint: no)

---

### Exercise 2: Implement Client-Side Logout

**Goal:** Add local token cleanup.

**Steps:**

1. **Write clear function:**
   ```python
   from pathlib import Path
   
   def clear_stored_session():
       """Remove stored session token."""
       session_file = Path.home() / ".shopbot" / "session.txt"
       if session_file.exists():
           session_file.unlink()
           return {"success": True}
       return {"success": True}  # Idempotent
   ```

2. **Test:**
   ```python
   # Save a token
   token = "test-token-abc123"
   session_file = Path.home() / ".shopbot" / "session.txt"
   session_file.write_text(token)
   
   # Clear it
   clear_stored_session()
   
   # Verify it's gone
   print(f"File exists: {session_file.exists()}")  # False
   ```

**Check Your Understanding:**
- Does local clear delete the file? (Hint: yes)
- Is it safe to call twice? (Hint: yes, idempotent)

---

### Exercise 3: Test Idempotent Logout

**Goal:** Verify logout is safe to call multiple times.

**Steps:**

1. **Logout multiple times:**
   ```python
   from shopbot.auth import logout_user
   
   token = "some-token"
   
   # First logout
   result1 = logout_user(token)
   print(f"Logout 1: {result1}")  # {"success": True}
   
   # Second logout (token already gone)
   result2 = logout_user(token)
   print(f"Logout 2: {result2}")  # {"success": True} (idempotent!)
   
   # Third logout
   result3 = logout_user(token)
   print(f"Logout 3: {result3}")  # {"success": True}
   ```

2. **Observe:** All three succeed (idempotent pattern)

**Check Your Understanding:**
- Does second logout error? (Hint: no, idempotent)
- Is this good UX? (Hint: yes, user doesn't care if already logged out)

---

## Takeaways

**Remember:**
- Server logout: Delete token from sessions table (instant revocation)
- Client logout: Delete stored token file
- Idempotent: Logout twice succeeds both times
- Speed: Server-side deletion is instant (no grace period)
- Combined: Server-side + client-side ensures full cleanup

**Avoid:**
- Logout that fails if already logged out (not idempotent)
- Logout that only clears client (server still has token)
- Grace periods before revocation (instant is better)

**Next:** [Lesson 5.6: Security Best Practices](lesson_5_6.md)

---

**Meta:** Logout is simple but critical. A fast, idempotent logout ensures compromised tokens can be revoked instantly.
