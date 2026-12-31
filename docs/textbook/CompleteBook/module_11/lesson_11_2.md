# Lesson 11.2: OWASP Top 10 & Mitigations

**Module:** 11 — Security Deep Dive  
**Difficulty:** Advanced  
**Time:** 20 minutes  
**Prerequisites:** Lesson 11.1 (Threat Modeling)  
**Learning Outcomes:**
- Understand OWASP Top 10 most critical vulnerabilities
- Know how ShopBot mitigates each
- Recognize when you're vulnerable

**Source Files:** `shopbot/auth.py`, `shopbot/db.py`, `shopbot/tools.py`, `CLAUDE.md`

---

## Context & Prerequisites

### Why This Matters

The OWASP Top 10 are the 10 most common and dangerous vulnerabilities in web applications. Knowing them prevents the most common attacks. It's the security checklist for any connected system.

### What You Should Know First

- Lesson 11.1: Threat modeling

### Where This Fits in ShopBot

ShopBot mitigates all Top 10 (for an educational system). Production systems need additional defenses (HTTPS, rate limiting, etc.).

---

## Key Concepts

### Concept 1: OWASP Top 10 (2021)

**1. Broken Access Control**
- Problem: Users access resources they shouldn't
- ShopBot mitigation: Session validation checks user_id on every operation
- Example: place_order checks token before allowing purchase

**2. Cryptographic Failures**
- Problem: Sensitive data exposed (passwords, keys)
- ShopBot mitigation: bcrypt for passwords, no secrets logged
- Example: "password" never stored plaintext, always hashed

**3. Injection**
- Problem: Attacker injects code (SQL, command, XPath)
- ShopBot mitigation: Parameterized queries, input validation
- Example: SQL uses `?` placeholders, not f-strings

**4. Insecure Design**
- Problem: Missing security controls from the start
- ShopBot mitigation: Threat modeling during design, layers isolate damage
- Example: Session tokens expire; passwords have rules

**5. Security Misconfiguration**
- Problem: Default settings, unnecessary features left on
- ShopBot mitigation: No unnecessary services, secrets in environment
- Example: API key not hardcoded, not in logs

**6. Vulnerable & Outdated Components**
- Problem: Using libraries with known CVEs
- ShopBot mitigation: Keep dependencies updated, minimal deps
- Example: bcrypt version is current, OpenAI SDK maintained

**7. Identification & Authentication Failures**
- Problem: Weak auth, no MFA, session fixation
- ShopBot mitigation: bcrypt (slow), UUID4 tokens, expiry
- Example: Session expires after 24 hours

**8. Software & Data Integrity Failures**
- Problem: Malicious code, unsigned updates, weak serialization
- ShopBot mitigation: Source control, code review, JSON (safe)
- Example: Session data is JSON, not pickle

**9. Logging & Monitoring Failures**
- Problem: No audit trail, breaches undetected
- ShopBot mitigation: Log all auth attempts (if needed)
- Challenge: Educational tool doesn't need full logging yet

**10. Server-Side Request Forgery (SSRF)**
- Problem: Server makes requests to attacker-controlled URLs
- ShopBot mitigation: No user-controlled URLs, no fetching arbitrary URIs
- Example: OpenRouter URLs are hardcoded, not user input

---

### Concept 2: ShopBot's Mitigation Strategy

**File:** `CLAUDE.md` (Section 5 — Security & Operational Rules)

```python
# 1. Broken Access Control
# Every operation checks session token + user_id
result = validate_session(token)
user_id = result["user_id"]
# Don't just trust token, verify it exists + not expired

# 2. Cryptographic Failures
# Passwords hashed with bcrypt cost=12
password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12))
# Never log or echo passwords

# 3. Injection
# All SQL parameterized
c.execute("SELECT * FROM users WHERE username = ?", (username,))
# Never use f-strings or .format() for SQL

# 4. Insecure Design
# Layered architecture isolates damage
# If tool compromised, service still safe
# If service compromised, data layer has constraints

# 5. Misconfiguration
# Secrets from environment only
OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]
# Not hardcoded, not in logs

# 6. Outdated Components
# Minimal dependencies, kept updated
pip install bcrypt openai click pydantic
# All widely used, well-maintained

# 7. Auth Failures
# Strong passwords enforced
if not re.search(r"[A-Z]", password):  # Uppercase required
    return error
# Sessions expire after 24 hours

# 8. Integrity Failures
# JSON for serialization (safe)
json.dumps(session_data)
# Not pickle (unsafe)

# 9. Logging & Monitoring
# Log auth attempts, never passwords
logger.info(f"Login attempt: user={username}")  # No password!

# 10. SSRF
# No user-controlled URLs
base_url = "https://openrouter.ai/api/v1"  # Hardcoded
# Not from user input
```

---

### Concept 3: Mitigation Layers

**Defense in depth (multiple layers):**

```
┌─────────────────────────────────────┐
│ Application Layer (Validation)      │  ← Pydantic validates input
│ ↓                                   │
│ Service Layer (Business Logic)      │  ← Access control checks
│ ↓                                   │
│ Data Layer (Constraints)            │  ← NOT NULL, UNIQUE, CHECK
│ ↓                                   │
│ Database (ACID guarantees)          │  ← Transactions prevent races
└─────────────────────────────────────┘
```

**Example: Place order**
1. Validation layer: Pydantic validates quantity > 0
2. Service layer: Check user owns session, product exists
3. Data layer: Foreign keys verified, NOT NULL enforced
4. Database: Transaction ensures atomicity

**If validation fails:** Service layer catches it  
**If service logic fails:** Data layer constraints catch it  
**If data layer fails:** Database guarantees catch it

---

## Hands-On: What To Do

### Exercise 1: Audit ShopBot for Top 10

**Goal:** Verify mitigations are in place.

**Steps:**

```bash
# 1. Broken Access Control
grep -n "validate_session\|user_id" shopbot/tools.py | head -5
# Check: Every tool validates session

# 2. Cryptographic Failures
grep -n "bcrypt.hashpw\|password" shopbot/auth.py | head -5
# Check: Passwords are hashed, not plaintext

# 3. Injection
grep -n "?\|parameterized" shopbot/db.py | head -5
# Check: SQL uses parameterized queries

# 4. Insecure Design
grep -n "layered\|separation" CLAUDE.md | head -5
# Check: Architecture isolates concerns

# 5. Misconfiguration
grep -n "environ\|OPENROUTER_API_KEY" shopbot/config.py
# Check: Secrets from environment only

# 6. Outdated Components
pip list | grep "bcrypt\|openai\|click"
# Check: Versions are current

# 7. Auth Failures
grep -n "bcrypt.gensalt\|SESSION_MAX_AGE" shopbot/config.py
# Check: Cost=12, expiry set

# 8. Integrity Failures
grep -n "json.dumps\|pickle" shopbot/*.py
# Check: JSON used, no pickle

# 9. Logging & Monitoring
grep -n "logger.info.*password\|echo.*password" shopbot/*.py
# Check: No passwords logged

# 10. SSRF
grep -n "OPENAI_BASE_URL" shopbot/config.py
# Check: URLs hardcoded, not from user
```

**Check Your Understanding:**
- Is ShopBot vulnerable to any Top 10? (Hint: no, mitigated)
- Is mitigation sufficient for production? (Hint: mostly; needs HTTPS, rate limiting)

---

### Exercise 2: Identify Weaknesses

**Goal:** Recognize remaining risks even with mitigations.

**Remaining risks (not strictly Top 10 but still security-relevant):**

```
1. No HTTPS (Lesson 5 assumed local-only)
   - Risk: Man-in-the-middle attack if web API exposed
   - Mitigation needed for production: HTTPS certificate

2. No rate limiting
   - Risk: Brute force passwords (though bcrypt is slow)
   - Mitigation needed: Limit login attempts per IP

3. No MFA
   - Risk: Password leak = account compromise
   - Mitigation needed: Two-factor authentication

4. Weak file permissions
   - Risk: ~/.shopbot/session.txt readable by others
   - Mitigation needed: chmod 600 session file

5. No audit logging
   - Risk: Breaches undetected
   - Mitigation needed: Log all sensitive operations
```

---

### Exercise 3: Map Top 10 to Your Project

**Goal:** Apply OWASP thinking to your own system.

**For each Top 10, ask:**
1. Am I vulnerable to this?
2. What could an attacker do?
3. What's my mitigation?
4. Is it sufficient?

**Example for your project:**

```
✓ Broken Access Control
  Q: Do I check authorization on every operation?
  A: Yes, validate_session() checks user_id
  Sufficient? Yes (for educational system)

✗ Cryptographic Failures
  Q: Are passwords hashed?
  A: Yes, bcrypt
  Sufficient? Yes

✗ Injection
  Q: Could attacker inject code?
  A: No, parameterized queries prevent SQL injection
  Sufficient? Yes
```

---

## Takeaways

**Remember:**
- OWASP Top 10: 10 most critical web vulnerabilities
- ShopBot mitigates all (for educational context)
- Defense in depth: Multiple layers catch failures
- No single mitigation is 100% effective
- Each layer should assume the one before could fail

**Avoid:**
- Trusting a single defense layer
- Assuming "if we use X, we're secure" (never true)
- Logging sensitive data (passwords, tokens, API keys)
- Misconfiguring security features (weak bcrypt cost, no expiry)

**Next:** [Lesson 11.3: Cryptography Fundamentals](lesson_11_3.md)

---

**Meta:** OWASP Top 10 is the minimum bar. Security is a mindset, not a checklist.
