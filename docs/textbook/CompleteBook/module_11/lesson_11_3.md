# Lesson 11.3: Cryptography Fundamentals

**Module:** 11 — Security Deep Dive  
**Difficulty:** Advanced  
**Time:** 25 minutes  
**Prerequisites:** Lesson 11.2 (OWASP Top 10), Lesson 5.1 (Password Hashing)  
**Learning Outcomes:**
- Understand cryptographic primitives (hashing, encryption, signatures)
- Know when to use each
- Recognize common mistakes

**Source Files:** `shopbot/auth.py`, `CLAUDE.md` (Section 5)

---

## Context & Prerequisites

### Why This Matters

Cryptography is how you keep secrets secret. Understanding the difference between hashing, encryption, and signatures prevents fundamental security mistakes (like storing passwords encrypted instead of hashed).

### What You Should Know First

- Lesson 11.2: OWASP Top 10
- Lesson 5.1: Password hashing with bcrypt

### Where This Fits in ShopBot

ShopBot uses bcrypt (hashing). Understanding why, and when to use encryption or signatures, teaches correct crypto usage.

---

## Key Concepts

### Concept 1: Hashing (One-Way, Irreversible)

**Purpose:** Verify data without storing original.

**Characteristics:**
- One-way: Can't reverse hash to get original
- Deterministic: Same input → same hash
- Fast to compute (except bcrypt, intentionally slow)

**Uses:**
- Passwords: Hash before storing
- Integrity: Hash file, verify not tampered
- NOT for encryption (can't decrypt)

**File:** `shopbot/auth.py` (lines 37–60)

```python
import bcrypt

# Hashing password (one-way)
password = "MyPassword123!"
password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12))
# password_hash = b'$2b$12$...' (can't reverse to get password)

# Verifying (compare new attempt to stored hash)
if bcrypt.checkpw("MyPassword123!".encode(), password_hash):
    print("✓ Correct password")
else:
    print("✗ Wrong password")
```

**Why bcrypt (not MD5/SHA):**
- Slow to compute (resistant to brute force)
- Configurable cost (future-proof)
- Salt built-in (prevents rainbow tables)

---

### Concept 2: Encryption (Reversible, Requires Key)

**Purpose:** Hide data; only authorized parties can read.

**Characteristics:**
- Reversible: Decrypt to get original
- Requires secret key
- Slower than hashing

**Uses:**
- Session data at rest: Encrypt if sensitive
- Message confidentiality: Encrypt before sending
- NOT for passwords (use hashing instead)

**Example (ShopBot doesn't use this, but illustrative):**

```python
from cryptography.fernet import Fernet

# Generate key (keep secret!)
key = Fernet.generate_key()

# Encrypt
cipher = Fernet(key)
plaintext = "sensitive data"
ciphertext = cipher.encrypt(plaintext.encode())
# ciphertext = b'gAAAAAB...' (gibberish without key)

# Decrypt (only with key)
decrypted = cipher.decrypt(ciphertext).decode()
assert decrypted == plaintext
```

---

### Concept 3: Digital Signatures (Verify Authenticity)

**Purpose:** Prove message came from sender & wasn't modified.

**Characteristics:**
- Asymmetric: Sender has private key, receiver has public key
- Can't forge without private key
- Verifiable by anyone with public key

**Uses:**
- Code signing: Prove code came from developer
- API requests: Sign requests with private key, verify with public
- NOT for confidentiality (public key is public)

**Example (ShopBot doesn't use this):**

```python
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding

# Generate keys
private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
public_key = private_key.public_key()

# Sign message
message = b"Order placed"
signature = private_key.sign(message, padding.PSS(...), hashes.SHA256())

# Verify (anyone with public key can verify)
try:
    public_key.verify(signature, message, padding.PSS(...), hashes.SHA256())
    print("✓ Signature valid")
except:
    print("✗ Signature invalid or tampered")
```

---

### Concept 4: Common Mistakes

**Mistake 1: Using hashing where encryption is needed**

```python
# ✗ WRONG: Can't decrypt (data lost)
secret = "credit card: 4111-1111-1111-1111"
secret_hash = hashlib.sha256(secret.encode()).hexdigest()
# Later: Can't decrypt to get credit card back!
```

**Mistake 2: Using encryption for passwords**

```python
# ✗ WRONG: Key compromise = all passwords exposed
key = Fernet.generate_key()
password_encrypted = Fernet(key).encrypt(password.encode())
# If key leaked, attacker decrypts all passwords at once
# With bcrypt, each password is independent (different salt)
```

**Mistake 3: Slow hashing for verification (frequent checks)**

```python
# ✗ WRONG: bcrypt is intentionally slow (good for passwords, bad for frequent checks)
# Don't use bcrypt for: file integrity, API signatures, etc.

# ✓ RIGHT: Use fast hash for frequent checks
import hashlib
file_hash = hashlib.sha256(file_contents).hexdigest()  # Fast
# Use bcrypt only for: passwords, secrets
```

---

## Hands-On: What To Do

### Exercise 1: Understand Hashing vs. Encryption

**Goal:** See the difference in action.

**Steps:**

1. **Hashing (one-way):**
   ```python
   import hashlib
   
   password = "MyPassword123!"
   password_hash = hashlib.sha256(password.encode()).hexdigest()
   print(f"Hash: {password_hash}")
   # ca761c2b... (can't reverse)
   
   # Try to "decrypt" (impossible)
   print(f"Can we reverse? NO")
   ```

2. **Encryption (reversible):**
   ```python
   from cryptography.fernet import Fernet
   
   key = Fernet.generate_key()
   cipher = Fernet(key)
   
   message = "MyMessage"
   encrypted = cipher.encrypt(message.encode())
   print(f"Encrypted: {encrypted}")
   # gAAAAAB... (gibberish)
   
   # Decrypt with key
   decrypted = cipher.decrypt(encrypted).decode()
   print(f"Decrypted: {decrypted}")  # MyMessage (recoverable!)
   ```

3. **Observation:**
   - Hash is one-way, encryption is two-way
   - Hash good for passwords, encryption good for data

**Check Your Understanding:**
- Can you reverse a hash? (Hint: no)
- Can you reverse encryption? (Hint: yes, with key)

---

### Exercise 2: Test bcrypt vs. SHA256

**Goal:** Feel the speed difference.

**Steps:**

```python
import hashlib
import bcrypt
import time

password = "MyPassword123!"

# SHA256 (fast but weak for passwords)
start = time.time()
for _ in range(1000):
    hashlib.sha256(password.encode()).hexdigest()
sha_time = time.time() - start
print(f"SHA256 (1000x): {sha_time:.3f}s")  # ~0.01s

# bcrypt (slow but strong for passwords)
start = time.time()
bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12))
bcrypt_time = time.time() - start
print(f"bcrypt (1x): {bcrypt_time:.3f}s")  # ~0.1s

# For passwords, slow is better (resists brute force)
```

**Check Your Understanding:**
- Why is bcrypt slower? (Hint: intentionally, to resist brute force)
- Would you use bcrypt for file hashing? (Hint: no, too slow)

---

### Exercise 3: Design Crypto Strategy for Your System

**Goal:** Choose right tool for each use case.

**Matrix:**

```
Use Case           | Tool           | Why
───────────────────┼────────────────┼─────────────────
Passwords          | bcrypt         | Slow, salt, resistant
File integrity     | SHA256         | Fast, deterministic
API signatures     | RSA            | Asymmetric, verifiable
Session secrets    | Fernet         | Symmetric, authenticated
At-rest data       | AES-256 (GCM)  | Strong, fast
───────────────────┴────────────────┴─────────────────
```

**For ShopBot:**
- Passwords: ✓ bcrypt (implemented)
- File integrity: Could add SHA256 for seed.py verification
- At-rest data: Not needed (educational)
- Signatures: Not needed (educational)

---

## Takeaways

**Remember:**
- Hashing: One-way, verify without storing original
- Encryption: Two-way, requires key, hides data
- Signatures: Asymmetric, prove authenticity
- bcrypt for passwords (slow is good)
- SHA256 for integrity (fast is good)

**Avoid:**
- Using encryption for passwords (defeats purpose)
- Using hashing for secrets (can't retrieve)
- Weak hashing (MD5, SHA1 for passwords)
- Storing keys with encrypted data (defeats purpose)

**Next:** [Lesson 11.4: Secure Deployment](lesson_11_4.md)

---

**Meta:** Cryptography is math. Understanding the fundamentals prevents common mistakes.
