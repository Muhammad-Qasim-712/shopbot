# Module 11: Security Fundamentals (30 minutes)

**Module:** 11 — Security  
**Duration:** 30 minutes  
**Difficulty:** Intermediate  
**Prerequisites:** Modules 4-5 (Database & Auth)  
**Learning Outcomes:**
- Can identify OWASP Top 10 vulnerabilities
- Can explain STRIDE threat model
- Can apply defense-in-depth principle

**Source Files:** `shopbot/auth.py`, `shopbot/db.py`, CLAUDE.md (Section 5)

---

## Core Concepts

### Concept 1: OWASP Top 10 - Recognize & Mitigate Common Vulnerabilities

**What it is:** OWASP Top 10 lists the most dangerous web vulnerabilities. ShopBot has mitigations for all of them.

| Vulnerability | Example Attack | ShopBot Mitigation |
|---|---|---|
| **Injection** | `username = "' OR 1=1--"` | Parameterized queries (`?` placeholders) |
| **Broken Auth** | Guess session token | UUID4 (128-bit random), 24h expiry |
| **Sensitive Exposure** | Read password from DB | bcrypt one-way hash |
| **Broken Access** | User A reads User B's orders | Session validation EVERY operation |
| **XSS** | JavaScript in input | Not applicable (no web frontend) |
| **CSRF** | Cross-site request forgery | Random UUID4 tokens |

**Key:** Vulnerabilities happen when layers are skipped. Mitigation = layered defense.

---

### Concept 2: Defense in Depth - Multiple Independent Layers

**What it is:** Never rely on one defense. Attack must bypass MULTIPLE independent layers to succeed.

**Visual - Overselling Prevention:**

```
Layer 5 (Input):    Pydantic validates quantity: 1-1000
Layer 4 (Session):  validate_session() ensures real user
Layer 3 (Logic):    Business rule: stock >= quantity?
Layer 2 (DB):       BEGIN IMMEDIATE lock (atomic)
Layer 1 (Schema):   CHECK constraint: stock_qty >= 0

Attacker path:
  ├─ Bypass Layer 5: Send qty=999999
  │  → Layer 3 catches: qty > 1000? Return error
  │
  ├─ Bypass Layers 5+3: Modify tool definition
  │  → Layer 2 catches: BEGIN IMMEDIATE locks, only one wins
  │
  ├─ Bypass all: Race condition attempt
  │  → Layer 1 catches: CHECK constraint on commit
  
Result: Attacker must bypass ALL layers (infeasible)
```

**Real Code:**

```python
# File: shopbot/tools.py (Layer 5 - Input)
class PlaceOrderInput(BaseModel):
    quantity: int = Field(..., gt=0, le=1000)

# File: shopbot/agent.py (Layer 4 - Session)
session = validate_session(token)  # ← Guard
if not session:
    return error

# File: shopbot/tools.py (Layer 3 - Logic)
if product["stock"] < quantity:
    return {"success": False, "error": "insufficient stock"}

# File: shopbot/db.py (Layer 2 - Transaction)
conn.execute("BEGIN IMMEDIATE")
conn.commit()

# SQL Schema (Layer 1 - Constraint)
CREATE TABLE products (
    stock_quantity INTEGER NOT NULL CHECK (stock_quantity >= 0)
)
```

---

### Concept 3: STRIDE Threat Model - 6 Categories of Threats

**What it is:** STRIDE identifies threat types: **S**poofing, **T**ampering, **R**epudiation, **I**nformation Disclosure, **D**enial of Service, **E**levation.

**ShopBot Threats & Defenses:**

```
Spoofing (pretend to be someone):
  → Attacker claims user_id=5 without token
  → Mitigation: validate_session() on EVERY tool call

Tampering (modify data):
  → Intercept order, change quantity before insert
  → Mitigation: parameterized SQL + BEGIN IMMEDIATE (atomic)

Repudiation (deny action):
  → User claims they didn't place order
  → Mitigation: Session tokens + audit logs (future)

Information Disclosure (leak secrets):
  → Database breach exposes passwords
  → Mitigation: bcrypt hashing (unrecoverable)

Denial of Service (crash system):
  → Send quantity=1000000000 to overwhelm
  → Mitigation: Pydantic validates max=1000

Elevation of Privilege (gain unauthorized access):
  → Regular user gets admin powers
  → Mitigation: No admin field in schema (not an issue here)
```

---

## How It Works

**SQL Injection Prevention:**

```python
# WRONG - String concatenation
query = f"SELECT * FROM users WHERE id = {user_id}"  # Vulnerable

# RIGHT - Parameterized
cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
```

**Session Validation Guard:**

```python
# WRONG - No validation
def place_order(user_id):
    return db.insert_order(user_id, ...)  # Trusts user_id!

# RIGHT - Validate session
def run_agent(user_token):
    session = validate_session(user_token)  # ← Guard
    if not session:
        return error
    user_id = session["user_id"]  # From validated session only
```

---

## Common Pitfalls

### ✗ Mistake 1: Only One Defense Layer

**Wrong:** Validate input but no database constraints  
**Right:** Validate input AND database constraints AND transactions

### ✗ Mistake 2: Trusting LLM Output Directly

**Wrong:** Use LLM's proposed user_id without validation  
**Right:** Get user_id ONLY from validated session

### ✗ Mistake 3: Logging Secrets

**Wrong:** `logger.info(f"user={username}, password={password}")`  
**Right:** Never log passwords, tokens, or API keys

---

## Exercises

### Exercise 1: Spot the Vulnerability (3 min)

```python
def place_order(product_id, quantity, user_id):  # user_id from client!
    # Missing: validate_session(token)
    conn.execute("INSERT INTO orders (...) VALUES (...)")  # No transaction!
    conn.commit()
```

**Vulnerabilities:**
1. No session validation (attacker can claim any user_id)
2. No transaction lock (race condition possible)
3. No Pydantic validation (negative quantity accepted)

### Exercise 2: Add One Defense Layer (2 min)

Add: `BEGIN IMMEDIATE` transaction + Pydantic validation + session check

---

## Success Criteria

- [ ] Identify 3 OWASP vulnerabilities
- [ ] Explain defense-in-depth with 3+ layers
- [ ] Explain STRIDE (6 threat types)
- [ ] Show why each layer is independent

**If checked → You understand security basics**

---

## Takeaways

**3 things:**

1. **Defense in Depth** → Multiple independent layers (validation → session → logic → transaction → schema)
2. **STRIDE** → 6 threat categories to consider (Spoofing, Tampering, Repudiation, Information Disclosure, DoS, Elevation)
3. **Validate at boundaries** → API input, tool input, database constraints (never trust one layer)

**Next:** Module 12 (Testing) verifies these defenses work

⏱️ **Time: 30 min**
