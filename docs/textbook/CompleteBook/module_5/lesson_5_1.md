# Lesson 5.1: User Registration & Password Hashing

**Module:** 5 — Authentication & Sessions  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 4.1 (SQLite Basics), Lesson 2.3 (Third-Party Libraries)  
**Learning Outcomes:**
- Understand password hashing with bcrypt
- Know registration flow and validation
- Recognize unsafe vs. safe password handling

**Source Files:** `shopbot/auth.py` (lines 1–140), `shopbot/models.py`, `tests/test_auth.py`

---

## Context & Prerequisites

### Why This Matters

Passwords are the gateway to user accounts. Storing passwords in plaintext is catastrophic. Understanding bcrypt, validation, and secure storage prevents account takeovers.

### What You Should Know First

- Lesson 4.1: SQLite basics
- Lesson 2.3: Third-party libraries (bcrypt)

### Where This Fits in ShopBot

ShopBot's registration validates usernames, enforces password rules, and securely hashes passwords before storage.

---

## Key Concepts

### Concept 1: Password Hashing with bcrypt

**Problem:** Can't store plaintext passwords (DB leak = accounts compromised).

**Solution:** Hash passwords with bcrypt (one-way function, can't reverse).

**File:** `shopbot/auth.py` (lines 37–60)

```python
import bcrypt
from shopbot.config import BCRYPT_COST

def _hash_password(password: str) -> str:
    """Hash password with bcrypt (one-way)."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=BCRYPT_COST)).decode()

def _verify_password(password: str, password_hash: str) -> bool:
    """Verify password against stored hash."""
    return bcrypt.checkpw(password.encode(), password_hash.encode())
```

**Why bcrypt?**
- Slow to compute (resistant to brute-force)
- Cost factor configurable (currently 12)
- Salt auto-generated (no two hashes identical)

**Example:**
```python
# Register
password = "MyPassword123!"
hashed = _hash_password(password)
# Store hashed in DB (not password)

# Login
if _verify_password("MyPassword123!", hashed):
    print("Correct!")
else:
    print("Wrong password")
```

---

### Concept 2: Registration Validation

**File:** `shopbot/auth.py` (lines 63–130)

```python
def register_user(username: str, password: str) -> dict[str, object]:
    """Register new user with validation."""
    
    # Validate username
    if not username or len(username) < 3:
        return {"success": False, "error": "username_too_short"}
    if len(username) > 20:
        return {"success": False, "error": "username_too_long"}
    if not re.match(r"^[a-zA-Z0-9_]+$", username):
        return {"success": False, "error": "username_invalid_chars"}
    
    # Validate password
    if not password or len(password) < 8:
        return {"success": False, "error": "password_too_short"}
    if not re.search(r"[A-Z]", password):
        return {"success": False, "error": "password_missing_uppercase"}
    if not re.search(r"[0-9]", password):
        return {"success": False, "error": "password_missing_digit"}
    if not re.search(r"[!@#$%^&*]", password):
        return {"success": False, "error": "password_missing_special"}
    
    # Check duplicate username
    existing = fetch_user_by_username(username)
    if existing is not None:
        return {"success": False, "error": "username_exists"}
    
    # Hash password
    password_hash = _hash_password(password)
    
    # Insert user
    try:
        user_id = insert_user(username, password_hash)
        return {"success": True, "user_id": user_id}
    except sqlite3.IntegrityError:
        return {"success": False, "error": "username_exists"}
```

**Validation rules:**
- Username: 3-20 chars, alphanumeric + underscore
- Password: 8+ chars, uppercase, digit, special char

---

### Concept 3: Never Log or Return Passwords

**Bad:**
```python
# ✗ WRONG: Password in log
logger.info(f"User registered: {username} with password {password}")

# ✗ WRONG: Password in response
return {"success": True, "password": password}
```

**Good:**
```python
# ✓ RIGHT: No password mentioned
logger.info(f"User registered: {username}")
return {"success": True, "user_id": user_id}
```

---

## Hands-On: What To Do

### Exercise 1: Hash and Verify Password

**Goal:** Understand bcrypt workflow.

**Steps:**

1. **Create test script:**
   ```python
   import bcrypt
   
   password = "MySecurePass123!"
   
   # Hash (one-way)
   hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12))
   print(f"Hashed: {hashed}")  # Looks like: b'$2b$12$...'
   
   # Verify correct password
   if bcrypt.checkpw(password.encode(), hashed):
       print("✓ Correct password")
   
   # Verify wrong password
   if not bcrypt.checkpw("WrongPassword".encode(), hashed):
       print("✓ Wrong password rejected")
   
   # Run again: different hash (random salt)
   hashed2 = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12))
   print(f"Different hash: {hashed != hashed2}")  # True
   print(f"But verification works: {bcrypt.checkpw(password.encode(), hashed2)}")  # True
   ```

2. **Run it:** Observe hashing behavior

**Check Your Understanding:**
- Do two hashes of same password match? (Hint: no, random salt)
- Does verification work with different hashes? (Hint: yes, salt is embedded in hash)

---

### Exercise 2: Test Validation Rules

**Goal:** Practice registration validation.

**Steps:**

1. **Create test:**
   ```python
   # Import from auth.py
   from shopbot.auth import register_user
   
   # Test cases
   tests = [
       ("alice", "Short1!"),  # password too short
       ("alice", "nouppercase123!"),  # no uppercase
       ("alice", "NoDigit!@#"),  # no digit
       ("alice", "NoSpecial123"),  # no special char
       ("ab", "Correct123!"),  # username too short
       ("ValidUser123", "Correct123!"),  # valid
   ]
   
   for username, password in tests:
       result = register_user(username, password)
       print(f"{username}/{password[:8]}... → {result['error'] if not result['success'] else 'OK'}")
   ```

2. **Observe:** Different validation errors

**Check Your Understanding:**
- What validation fails first? (Hint: username, then password)
- Can you register with weak password? (Hint: no, validation prevents it)

---

### Exercise 3: Audit Password Storage

**Goal:** Verify passwords are hashed, not plaintext.

**Steps:**

1. **Query database:**
   ```bash
   sqlite3 ~/.shopbot/shopbot.db "SELECT username, password_hash FROM users LIMIT 1;"
   ```

2. **Observe:** password_hash looks like `$2b$12$...` (bcrypt format)

3. **Try to reverse:**
   ```bash
   # Can you guess the password from the hash?
   # No—bcrypt is one-way!
   ```

**Check Your Understanding:**
- Are passwords stored as plaintext? (Hint: no, bcrypt hashes)
- Can you reverse the hash? (Hint: no, intentionally one-way)

---

## Takeaways

**Remember:**
- Never store plaintext passwords (always hash)
- Use bcrypt with cost=12 (current industry standard)
- Validate usernames and passwords at registration
- Never log or return passwords in responses
- Hash always unique per password (random salt embedded)

**Avoid:**
- Plaintext password storage (catastrophic if DB leaked)
- MD5 or SHA1 (fast to crack with GPU)
- Custom password hashing (bcrypt is battle-tested)
- Logging passwords (even "for debugging")

**Next:** [Lesson 5.2: Login & Session Creation](lesson_5_2.md)

---

**Meta:** Registration is where trust begins. A strong validation and hashing strategy prevents most authentication attacks before they start.
