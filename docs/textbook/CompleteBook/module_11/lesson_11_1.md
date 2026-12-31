# Lesson 11.1: Threat Modeling

**Module:** 11 — Security Deep Dive  
**Difficulty:** Advanced  
**Time:** 25 minutes  
**Prerequisites:** Lesson 5.6 (Security Best Practices), Lesson 10.4 (Anti-Patterns)  
**Learning Outcomes:**
- Understand threat modeling methodology
- Know how to identify threats in your system
- Recognize ShopBot's threat model

**Source Files:** Architecture conceptual; no specific code file

---

## Context & Prerequisites

### Why This Matters

Security isn't a checklist—it's a mindset. Threat modeling teaches you to think like an attacker: "What could go wrong?" and "What would I exploit?" This proactive approach prevents security holes better than any tool.

### What You Should Know First

- Lesson 5.6: Security best practices
- Lesson 10.4: Anti-patterns (helps recognize bad security)

### Where This Fits in ShopBot

ShopBot's threat model is educational: assume honest users, protect against common mistakes. Production systems threat model differently.

---

## Key Concepts

### Concept 1: Threat Modeling Framework (STRIDE)

**S**poofing: Pretend to be someone else  
**T**ampering: Modify data or code  
**R**epudiation: Deny you did something  
**I**nformation Disclosure: Leak secrets  
**D**enial of Service: Make system unavailable  
**E**levation of Privilege: Gain unauthorized access  

**Applied to ShopBot:**

| STRIDE | Example | Mitigation |
|--------|---------|-----------|
| **Spoofing** | Fake login as another user | bcrypt passwords, session tokens |
| **Tampering** | Modify order in DB | SQL injection prevention, transactions |
| **Repudiation** | "I didn't place that order" | Audit logging, session tokens |
| **Info Disclosure** | Leak password hash | bcrypt makes hash useless |
| **Denial of Service** | Crash server with large request | Input validation, rate limiting |
| **Elevation** | Admin privileges from guest | Authorization checks per operation |

---

### Concept 2: Attack Surfaces

**ShopBot's attack surfaces:**

```
┌─────────────────────┐
│   Attacker Entry    │
├─────────────────────┤
│ 1. CLI Input        │  "Buy --quantity=999999999"
│ 2. Web API Input    │  POST /orders with malicious JSON
│ 3. LLM Tool Calls   │  LLM calls place_order with invalid args
│ 4. Session Token    │  Stolen/guessed token
│ 5. Database Access  │  SQL injection
│ 6. File System      │  Read/write unauthorized files
└─────────────────────┘
```

**Defense per surface:**

| Surface | Defense |
|---------|---------|
| CLI Input | Click validation + Pydantic |
| Web Input | FastAPI + Pydantic |
| LLM Tool Calls | Pydantic validation in tools |
| Session Token | UUID4 (random), expiry, DB lookup |
| Database | Parameterized queries |
| File System | Restricted home directory, permissions |

---

### Concept 3: Asset Identification

**What does ShopBot protect?**

```
High Value (Protect at all costs):
  - User passwords (bcrypt)
  - Session tokens (UUID4, expiry)
  - Payment/order data (if added: encryption)

Medium Value (Protect reasonably):
  - User usernames (in DB)
  - Product catalog (moderate sensitivity)
  - Order history (user-specific)

Low Value (Nice to protect):
  - API keys (for LLM, but not critical for security)
  - Log files (operational info)
```

**Threat per asset:**

| Asset | Threat | Impact |
|-------|--------|--------|
| Passwords | Brute force, DB leak | Account takeover |
| Tokens | Theft, guessing | Session hijack |
| Orders | Modification | Fraud, wrong shipment |
| Payment | Interception | Fraud |

---

### Concept 4: Risk Scoring

**Risk = Likelihood × Impact**

**Example threats:**

| Threat | Likelihood | Impact | Risk | Mitigation |
|--------|-----------|--------|------|-----------|
| SQL Injection | Low (parameterized queries) | High (data theft) | Medium | Already mitigated |
| Weak password | Medium (users pick weak) | High (account loss) | Medium | Enforce rules, educate |
| Session theft | Low (HTTPS missing, but local) | High (account hijack) | Low | Use HTTPS in prod |
| Concurrent order race | Low (SQLite sequential) | Medium (oversell) | Low | Transactions prevent |
| API key leak in logs | Medium (devs might log it) | High (attacker gets access) | Medium | Never log secrets |

---

## Hands-On: What To Do

### Exercise 1: Map ShopBot's Attack Surface

**Goal:** Identify all entry points.

**Steps:**

1. **List all inputs to system:**
   - CLI: username, password, user_input (messages)
   - Web: JSON payloads
   - LLM: tool_calls with arguments
   - Files: session tokens in ~/.shopbot/session.txt

2. **For each input, ask:**
   - What if attacker sends malicious input?
   - How does system validate?
   - What's the impact if validation fails?

3. **Example:**
   ```
   Input: password via CLI
   Malicious: 999999999 chars, SQL injection, null bytes
   Validation: Click prompt (length limit), regex validation
   Impact if fails: Account creation fails gracefully or crashes
   ```

**Check Your Understanding:**
- How many attack surfaces does ShopBot have? (Hint: 6+)
- Which is most critical? (Hint: database queries)

---

### Exercise 2: Threat Brainstorm

**Goal:** Think like attacker for 5 minutes.

**Prompts:**

1. **Can I become another user?**
   - Brute force login? (Slow due to bcrypt)
   - Guess session token? (Impossible, UUID4)
   - Steal token from file? (Possible if file readable)

2. **Can I modify orders?**
   - SQL injection? (Prevented by parameterized queries)
   - Race condition? (Prevented by transactions)
   - Direct DB access? (If credentials leaked)

3. **Can I crash the system?**
   - Huge input? (Validated, rejected)
   - Malformed JSON? (FastAPI rejects)
   - Too many requests? (No rate limiting yet!)

4. **What secrets could I leak?**
   - Passwords? (Hashed, useless)
   - Tokens? (In file, readable if permissions bad)
   - API keys? (If logged, findable)

**Observation:** Most attacks are prevented, but file permissions and logging are weaknesses.

---

### Exercise 3: Create Threat Matrix

**Goal:** Organize threats systematically.

**Template:**

```
┌─────────────────┬─────────────┬─────────┬──────┐
│ Threat          │ Likelihood  │ Impact  │ Risk │
├─────────────────┼─────────────┼─────────┼──────┤
│ Brute force     │ Low         │ High    │ Med  │
│ SQL Injection   │ Low         │ High    │ Low  │
│ Token theft     │ Med         │ High    │ Med  │
│ Log leaks       │ Med         │ Med     │ Med  │
│ Race condition  │ Low         │ Med     │ Low  │
└─────────────────┴─────────────┴─────────┴──────┘
```

---

## Takeaways

**Remember:**
- Threat modeling: Assume attacker, find weaknesses
- STRIDE: Categorize threats systematically
- Risk = Likelihood × Impact (prioritize fixes)
- Attack surfaces: Every input is potential entry
- Assets: Protect highest-value data first

**Avoid:**
- Assuming "no one would attack this"
- Ignoring edge cases (they're attack vectors)
- Trusting user input (always validate)
- Forgetting about file permissions (often overlooked)

**Next:** [Lesson 11.2: OWASP Top 10 & Mitigations](lesson_11_2.md)

---

**Meta:** Threat modeling is imagination + methodology. The best security comes from thinking like an attacker before they arrive.
