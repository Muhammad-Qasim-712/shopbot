# Lesson 5.6: Security Best Practices

**Module:** 5 — Authentication & Sessions  
**Difficulty:** Advanced  
**Time:** 25 minutes  
**Prerequisites:** Lesson 5.1-5.5 (All prior authentication lessons)  
**Learning Outcomes:**
- Understand common authentication vulnerabilities
- Know how to prevent common attacks
- Recognize when security practices are sufficient

**Source Files:** `CLAUDE.md` (Section 5), `shopbot/auth.py`, `shopbot/db.py`

---

## Context & Prerequisites

### Why This Matters

Authentication is the foundation of security. Understanding vulnerabilities prevents the most common attacks: credential stuffing, session hijacking, brute force, etc.

### What You Should Know First

- Lessons 5.1-5.5: Registration, login, validation, storage, logout

### Where This Fits in ShopBot

ShopBot follows OWASP best practices. Knowing why each practice matters helps you apply them elsewhere.

---

## Key Concepts

### Concept 1: Common Attack Vectors

**Attack 1: Brute Force (Try many passwords)**
```
GET /login?username=alice&password=password123
GET /login?username=alice&password=password124
GET /login?username=alice&password=password125
... (10M attempts)
```

**Defense:** Rate limiting (after 5 failures, block for 15 min)

**ShopBot status:** Not implemented yet (dev-only)

---

**Attack 2: Credential Stuffing (Use leaked passwords)**
```
credentials.txt: alice@example.com:password123!
Attacker: Try alice:password123! on ShopBot
```

**Defense:** Passwords hashed (even if DB leaks, passwords safe)

**ShopBot status:** ✓ Uses bcrypt (immune)

---

**Attack 3: Session Hijacking (Steal token)**
```
Attacker reads ~/.shopbot/session.txt (weak permissions)
Uses token to impersonate user
```

**Defense:** File permissions (chmod 600), HTTPS (if web), short expiry

**ShopBot status:** ✓ File permissions (CLI-only, no HTTPS needed)

---

**Attack 4: SQL Injection (Inject malicious SQL)**
```
username = "admin' OR '1'='1"
Query: SELECT * FROM users WHERE username = 'admin' OR '1'='1'
Returns all users (authentication bypassed)
```

**Defense:** Parameterized queries

**ShopBot status:** ✓ All queries parameterized

---

### Concept 2: OWASP Top 10 (Authentication-related)

**File:** `CLAUDE.md` (Section 5 — Security & Operational Rules)

```
1. Broken Authentication
   → Weak passwords, no rate limiting, exposed sessions
   → ShopBot: Strong password rules, bcrypt, token expiry

2. Sensitive Data Exposure
   → Plaintext storage, unencrypted transmission
   → ShopBot: Bcrypt hashing, filesystem-based (no network)

3. Injection
   → SQL injection, command injection
   → ShopBot: Parameterized queries everywhere

4. Broken Access Control
   → Users can access others' data
   → ShopBot: Token validates user_id on every operation

5. Security Misconfiguration
   → Exposed secrets, default credentials
   → ShopBot: Secrets in environment, no defaults
```

---

### Concept 3: Defense in Depth

**Don't rely on one control. Layer multiple.**

```
Layer 1: Input Validation
  → Password must be 8+ chars, uppercase, digit, special

Layer 2: Secure Storage
  → Password hashed with bcrypt (cost=12)

Layer 3: Session Tokens
  → UUID4 (cryptographically random)
  → Stored in DB (can revoke instantly)
  → File permissions restrict access (chmod 600)

Layer 4: Validation on Every Request
  → Check token in DB
  → Check expiry (24 hours)
  → Reject if missing/expired/invalid

Layer 5: Audit Logging
  → Log login attempts
  → Log logout
  → Alert on suspicious patterns
```

**Principle:** If one layer fails (e.g., DB breach), others still protect.

---

## Hands-On: What To Do

### Exercise 1: Test Attack Resistance

**Goal:** Verify ShopBot resists common attacks.

**Attack 1: SQL Injection**
```python
from shopbot.auth import login_user

# Attempt injection
result = login_user("admin' OR '1'='1", "anypassword")
print(f"Injection attempt: {result}")  # {"success": False, ...}
# Parameterized queries prevent it!
```

**Attack 2: Weak Password**
```python
from shopbot.auth import register_user

# Attempt weak password
result = register_user("alice", "weak")
print(f"Weak password: {result}")  # {"success": False, "error": "password_too_short"}
# Validation prevents it!
```

**Attack 3: Brute Force (Simulated)**
```python
# Try 10 wrong passwords
for i in range(10):
    result = login_user("alice", f"wrongpassword{i}")
    print(f"Attempt {i+1}: {result['success']}")
# All fail (bcrypt makes each attempt slow)
```

**Check Your Understanding:**
- Can SQL injection bypass login? (Hint: no, parameterized queries)
- Can weak passwords be registered? (Hint: no, validation)
- Are brute force attempts slow? (Hint: yes, bcrypt cost=12)

---

### Exercise 2: Audit Security Practices

**Goal:** Verify ShopBot follows best practices.

**Checklist:**
```python
# 1. Password hashing
from shopbot.auth import _hash_password
hash1 = _hash_password("mypass")
hash2 = _hash_password("mypass")
print(f"Hashes differ: {hash1 != hash2}")  # True (random salt)

# 2. Parameterized queries
import shopbot.db as db
# All queries use ? placeholders ✓

# 3. Session expiry
from shopbot.config import SESSION_MAX_AGE_HOURS
print(f"Expiry: {SESSION_MAX_AGE_HOURS} hours")  # Reasonable (24)

# 4. Token uniqueness
from shopbot.auth import login_user
token1 = login_user("user", "pass")["token"]
token2 = login_user("user", "pass")["token"]
print(f"Tokens differ: {token1 != token2}")  # True (new token each login)

# 5. No passwords logged
# grep "password" shopbot/*.py | grep log  # Should find nothing
```

---

### Exercise 3: Plan Security Improvements

**Goal:** Identify next security enhancements.

**If ShopBot were production (not dev-only):**

```
Priority 1 (Critical):
☐ Rate limiting on login (5 attempts → 15 min block)
☐ HTTPS only (encrypt in transit)
☐ Audit logging (log all auth attempts)

Priority 2 (High):
☐ 2FA (two-factor authentication)
☐ Password reset flow (secure email link)
☐ Session revocation on suspicious activity

Priority 3 (Medium):
☐ HSTS headers (force HTTPS)
☐ CSRF protection (web endpoints)
☐ Account lockout after N failures

Priority 4 (Low):
☐ Passwordless auth (WebAuthn/FIDO2)
☐ Biometric login (platform-specific)
☐ Single sign-on (OAuth2/OIDC)
```

**For ShopBot (dev-only):** Current practices are sufficient.

---

## Takeaways

**Remember:**
- Defense in depth: Multiple security layers
- Parameterized queries prevent SQL injection
- Bcrypt resists brute force (intentionally slow)
- Session tokens: Random, short-lived, revocable
- Audit logging: Track suspicious patterns
- OWASP Top 10: Know the most common vulnerabilities

**Avoid:**
- Trusting user input (validate everything)
- Custom crypto (use battle-tested libraries)
- Ignoring security practices ("it's just dev")
- Logging sensitive data (passwords, tokens)
- Single-point-of-failure defenses

**Next:** [Lesson 6.1: Business Logic Overview](../module_6/lesson_6_1.md) (Module 6)

---

**Meta:** Security is a mindset, not a checklist. Understand the threats, apply proportional defenses, and regularly review. ShopBot's practices are solid for its scope.

---

## Module 5 Complete ✅

You now understand:
- ✓ User registration & password hashing (bcrypt)
- ✓ Login & session creation (UUID tokens)
- ✓ Session validation & expiry (24-hour window)
- ✓ Token storage & retrieval (file-based)
- ✓ Logout & session cleanup (idempotent deletion)
- ✓ Security best practices (defense in depth, OWASP)

**Ready for:** Module 6 (Business Logic) or any other module
