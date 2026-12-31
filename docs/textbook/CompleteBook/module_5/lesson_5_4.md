# Lesson 5.4: Token Storage & Retrieval

**Module:** 5 — Authentication & Sessions  
**Difficulty:** Beginner  
**Time:** 20 minutes  
**Prerequisites:** Lesson 5.2 (Login & Session Creation)  
**Learning Outcomes:**
- Understand where and how to store session tokens
- Know client-side storage strategies (files, environment)
- Recognize security implications of each approach

**Source Files:** `shopbot/main.py` (session handling), `shopbot/config.py` (SESSIONS_DIR)

---

## Context & Prerequisites

### Why This Matters

Users need a way to store and retrieve session tokens between commands. Different storage strategies have different security/convenience trade-offs.

### What You Should Know First

- Lesson 5.2: Login & session creation

### Where This Fits in ShopBot

ShopBot stores tokens in local files (`.shopbot/session.txt`). Understanding the options helps you choose for your app.

---

## Key Concepts

### Concept 1: Server-Side Storage (Always)

**Server stores:** Token → user_id mapping in sessions table

```sql
SELECT * FROM sessions WHERE token = 'abc123...';
-- Returns: user_id = 5
```

**Benefit:** Revoke access instantly (delete token from table).

---

### Concept 2: Client-Side Storage Options

**Option A: File-based (ShopBot's approach)**

```python
# File: ~/.shopbot/session.txt
# Contents: abc123-def456-ghi789...

# Save after login
session_file = Path.home() / ".shopbot" / "session.txt"
session_file.write_text(token)

# Load on startup
def get_stored_session():
    session_file = Path.home() / ".shopbot" / "session.txt"
    if session_file.exists():
        return session_file.read_text().strip()
    return None
```

**Pros:** Simple, survives app restart  
**Cons:** Single file (one session at a time), cleartext storage

---

**Option B: Environment Variable**

```bash
# Set
export SHOPBOT_SESSION_TOKEN="abc123..."

# Read
import os
token = os.environ.get("SHOPBOT_SESSION_TOKEN")
```

**Pros:** Isolated per shell, no file I/O  
**Cons:** Lost on shell close, still cleartext

---

**Option C: Cookies (Web apps)**

```python
# Set on login response
response.set_cookie("session_token", token, httponly=True)

# Browser sends automatically on each request
# httponly=True: JS can't access (prevents XSS theft)
```

**Pros:** Automatic per request, secure (httponly)  
**Cons:** Web-only, size limit

---

### Concept 3: Security Implications

**Cleartext storage (ShopBot's approach):**
```
~/.shopbot/session.txt contains: abc123-def456...
```

**Risk:** If attacker reads file, gets token = account access.

**Mitigation:**
- File permissions: `chmod 600` (owner only)
- OS isolation: `/root` user can't read `/home/user` files
- Good enough for: Development, single-user machines
- NOT OK for: Shared systems, production servers

**Better (production):**
- OS Keyring (macOS Keychain, Windows Credential Manager, Linux Secret Service)
- Encrypted storage
- Hardware security keys

---

## Hands-On: What To Do

### Exercise 1: Store and Retrieve Token

**Goal:** Test file-based token storage.

**Steps:**

1. **Login and save token:**
   ```python
   from shopbot.auth import login_user
   from pathlib import Path
   
   result = login_user("alice", "SecurePass123!")
   token = result["token"]
   
   # Save to file
   session_file = Path.home() / ".shopbot" / "session.txt"
   session_file.parent.mkdir(parents=True, exist_ok=True)
   session_file.write_text(token)
   print(f"✓ Token saved to {session_file}")
   ```

2. **Retrieve in new session:**
   ```python
   # Simulate new app startup
   from pathlib import Path
   
   session_file = Path.home() / ".shopbot" / "session.txt"
   if session_file.exists():
       token = session_file.read_text().strip()
       print(f"✓ Token loaded: {token[:20]}...")
   ```

3. **Validate loaded token:**
   ```python
   from shopbot.auth import validate_session
   
   result = validate_session(token)
   print(f"Validation: {result}")  # Should succeed
   ```

**Check Your Understanding:**
- Can token survive app restart? (Hint: yes, stored in file)
- Is token readable? (Hint: yes, cleartext in file)

---

### Exercise 2: Compare Storage Strategies

**Goal:** Understand trade-offs.

**Scenario:** You're building a CLI tool. Where should users store session tokens?

**Strategy A: Environment variable**
```bash
export MY_APP_TOKEN="abc123..."
my-app chat
# Pros: Shell-isolated, survives process death
# Cons: Lost when shell closes, not persistent
```

**Strategy B: File**
```bash
# Auto-stored at ~/.my-app/session.txt
my-app login  # Saves token
my-app chat   # Loads token
# Pros: Persistent, survives shell restart
# Cons: File permissions risk, single session
```

**Strategy C: OS Keyring**
```bash
# Uses system credential storage
my-app login  # Stores in Keyring
my-app chat   # Retrieves from Keyring
# Pros: Encrypted, OS-managed, secure
# Cons: OS-specific, complex implementation
```

**Choose:** File (ShopBot) for simplicity, Keyring for production.

---

### Exercise 3: Check File Permissions

**Goal:** Understand security implications.

**Steps:**

1. **Check session file permissions:**
   ```bash
   ls -la ~/.shopbot/session.txt
   # Should show: -rw------- (owner read/write only)
   ```

2. **Make more restrictive (if not already):**
   ```bash
   chmod 600 ~/.shopbot/session.txt
   ```

3. **Try to read as different user (if available):**
   ```bash
   # This should fail (permission denied)
   sudo cat ~/.shopbot/session.txt
   ```

**Check Your Understanding:**
- Who can read your session file? (Hint: owner only, if chmod 600)
- What happens if file is world-readable? (Hint: anyone can steal token)

---

## Takeaways

**Remember:**
- Server: Always store token in DB (sessions table)
- Client: Store token where user can persist it (file, env, keyring)
- File-based: Simple, persistent, but cleartext
- Env var: Shell-isolated, no file I/O, ephemeral
- Keyring: Encrypted, OS-managed, production-ready
- Permissions: Use `chmod 600` to restrict file access

**Avoid:**
- Storing token in version control
- World-readable token files
- Hardcoding tokens in code
- Sending tokens over unencrypted HTTP

**Next:** [Lesson 5.5: Logout & Session Cleanup](lesson_5_5.md)

---

**Meta:** Token storage is a practical problem, not a theoretical one. Different contexts (CLI, web, mobile) need different solutions.
