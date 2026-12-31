# Module 11: Security Deep Dive (90 minutes)

**Module:** 11 — Security (Intermediate)  
**Duration:** 90 minutes  
**Difficulty:** Advanced  
**Prerequisites:** Modules 0-10  
**Learning Outcomes:**
- Can model threats with STRIDE
- Can implement OWASP Top 10 mitigations
- Can design defense-in-depth architecture
- Can perform security code review

**Source Files:** `shopbot/auth.py`, `shopbot/db.py`, CLAUDE.md (Section 5)

---

## Core Concepts

### Concept 1: STRIDE Threat Modeling - Systematic Threats

**What it is:** 6 threat categories (Spoofing, Tampering, Repudiation, Information Disclosure, DoS, Elevation).

**Threat Analysis for ShopBot:**

```
Asset: Order Data

Spoofing (fake identity):
  Threat: Attacker claims user_id=5 without token
  Mitigation: UUID4 tokens + validate_session() every call

Tampering (modify data):
  Threat: Attacker intercepts order, changes qty before DB
  Mitigation: Parameterized SQL + BEGIN IMMEDIATE (atomic)

Repudiation (deny action):
  Threat: User claims they didn't place order
  Mitigation: Audit logs (who placed, when, from where)

Information Disclosure (leak secrets):
  Threat: Database breach exposes passwords
  Mitigation: bcrypt hashing (unrecoverable)

Denial of Service (crash system):
  Threat: Send qty=1000000 to overwhelm
  Mitigation: Input validation (max 1000), rate limiting

Elevation (gain unauthorized access):
  Threat: Regular user becomes admin
  Mitigation: No admin flag (role-based access in future)
```

---

### Concept 2: Defense in Depth - Layered Security

**What it is:** Multiple independent layers. Bypass one, others still protect.

```
Layer 5 (Input):     Pydantic validates quantity: 1-1000
Layer 4 (Session):   validate_session() on every call
Layer 3 (Logic):     Business rule: stock >= qty?
Layer 2 (DB):        BEGIN IMMEDIATE (atomic)
Layer 1 (Schema):    CHECK constraint: stock >= 0

Attack path:
├─ Bypass Layer 5: Modify request to qty=999999
│  → Layer 3 catches: qty > 1000? Error
│
├─ Bypass Layers 5+3: Modify tool definition
│  → Layer 2 catches: BEGIN IMMEDIATE locks
│
├─ Bypass all: Sophisticated race condition
│  → Layer 1 catches: CHECK constraint fails
```

---

### Concept 3: OWASP Top 10 Implementation

| Vulnerability | ShopBot Implementation |
|---|---|
| Injection | Parameterized queries (`?` placeholders) |
| Broken Auth | UUID4 tokens, bcrypt (cost=12), session validation |
| Sensitive Exposure | bcrypt hashing, HTTPS in production |
| Broken Access | validate_session() on EVERY operation |
| XSS | Not applicable (no web UI in core) |
| CSRF | Random UUID4 tokens |
| Insecure Deserialization | JSON only (never pickle) |
| Software & Deps | Keep pip packages updated |
| Logging & Monitoring | Never log secrets, audit logs for orders |
| Insufficient Rate Limiting | Add rate limiting per API (future) |

---

## How It Works

### Security Code Review Checklist

**For any new function:**

```python
def place_order(user_id: int, product_id: int, qty: int):
    # ✓ Check 1: Input validation
    if qty < 1 or qty > 1000:
        return {"success": False}  # Caught!
    
    # ✓ Check 2: Session validation (should be done by caller)
    # Caller MUST call validate_session(token) first
    
    # ✓ Check 3: Parameterized SQL
    conn.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    
    # ✓ Check 4: Transaction safety
    conn.execute("BEGIN IMMEDIATE")
    try:
        # ... update stock ...
        conn.commit()
    except:
        conn.rollback()
    
    # ✓ Check 5: No secrets logged
    # logger.info(f"Placed order for user {user_id} qty {qty}")  OK
    # logger.info(f"Token: {token}")  NOT OK - never log secrets!
    
    # ✓ Check 6: Error handling
    # Returns dict, never raises exception
    # Allows LLM to see error and retry
```

---

## Exercises

### Exercise 1: STRIDE Analysis (30 min)

Pick one ShopBot feature (e.g., search, cancel order).

For each STRIDE threat:
1. What could attacker do?
2. What's the impact?
3. How does ShopBot mitigate?

### Exercise 2: Security Code Review (30 min)

Review a function from shopbot/tools.py:
- Are inputs validated?
- Is session checked?
- Are queries parameterized?
- Is there proper error handling?
- Are secrets logged?

---

## Success Criteria

- [ ] Explain STRIDE (6 threat types)
- [ ] Design defense-in-depth (3+ layers)
- [ ] Implement 5+ OWASP mitigations
- [ ] Perform security code review
- [ ] Identify vulnerabilities in code

**If checked → You understand security**

---

## Takeaways

**3 things:**

1. **STRIDE** → 6 threat categories (Spoofing, Tampering, Repudiation, Information Disclosure, DoS, Elevation)
2. **Defense in depth** → Multiple independent layers (input, session, logic, transaction, schema)
3. **OWASP Top 10** → Injection, auth, exposure, access, XSS, CSRF, deserialization, deps, logging, rate limiting

**Next:** Production deployment (Module 14)

⏱️ **Time: 90 min**
