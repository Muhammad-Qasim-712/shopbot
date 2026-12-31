# Lesson 11.4: Secure Deployment

**Module:** 11 — Security Deep Dive  
**Difficulty:** Advanced  
**Time:** 20 minutes  
**Prerequisites:** Lesson 11.1-11.3 (All Security Deep Dive lessons)  
**Learning Outcomes:**
- Understand deployment security checklist
- Know production hardening beyond code
- Recognize operational security concerns

**Source Files:** Deployment conceptual; applies to DevOps

---

## Context & Prerequisites

### Why This Matters

Perfect code in an insecure environment is still insecure. Deployment security covers infrastructure, secrets management, monitoring, and incident response. Understanding this prevents breaches from operational weaknesses.

### What You Should Know First

- Lessons 11.1-11.3: Threat modeling, OWASP, crypto

### Where This Fits in ShopBot

ShopBot is educational (runs locally). Production deployment needs additional hardening.

---

## Key Concepts

### Concept 1: Deployment Checklist

**Before production, verify:**

```
┌─ Code Security ─────────────┐
│ ✓ HTTPS enabled             │  Encrypt in transit
│ ✓ Secrets in environment    │  Never hardcoded
│ ✓ No debug mode             │  Disable verbose logging
│ ✓ Dependencies updated      │  No known CVEs
│ ✓ Security headers set      │  X-Frame-Options, CSP, etc.
└─────────────────────────────┘

┌─ Infrastructure ────────────┐
│ ✓ Firewall configured       │  Only needed ports open
│ ✓ TLS certificates          │  Valid, auto-renewed
│ ✓ Rate limiting             │  Prevent brute force
│ ✓ Backups tested            │  Can restore if breached
│ ✓ Monitoring enabled        │  Detect anomalies
└─────────────────────────────┘

┌─ Operations ────────────────┐
│ ✓ Incident plan             │  What to do if breached
│ ✓ Audit logging             │  Who did what, when
│ ✓ Regular patching          │  OS, dependencies, DB
│ ✓ Access control            │  Minimal privileges
│ ✓ Secrets rotation          │  Change keys periodically
└─────────────────────────────┘
```

---

### Concept 2: Secrets Management in Production

**Development (ShopBot's approach):**
```bash
# .env file (in .gitignore)
OPENROUTER_API_KEY=sk-or-v1-...
# Safe for single developer
```

**Production (what to do instead):**

```python
# Option 1: Environment variables
import os
api_key = os.environ["OPENROUTER_API_KEY"]
# Set via container orchestration (Kubernetes, Docker)

# Option 2: Secrets manager (AWS Secrets Manager, HashiCorp Vault)
import boto3
client = boto3.client('secretsmanager')
secret = client.get_secret_value(SecretId='openrouter-api-key')
api_key = secret['SecretString']
# Audit trail, rotation, access control

# Option 3: Encrypted secrets in repo (with audit trail)
# Use sealed-secrets, sops, or similar
# Secrets encrypted at rest, decrypted on deploy
```

**Never:**
- Commit secrets to git (even private repos)
- Pass secrets in command line arguments
- Log secrets (even with redaction, be paranoid)
- Reuse keys across environments

---

### Concept 3: HTTPS & TLS

**Why HTTPS:**
- Prevents man-in-the-middle (attacker reads/modifies traffic)
- Session tokens transmitted in cleartext without HTTPS

**Production setup:**

```python
# FastAPI with HTTPS
from fastapi import FastAPI
import ssl

app = FastAPI()

# HTTPS required
ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ssl_context.load_cert_chain(
    "path/to/cert.pem",
    keyfile="path/to/key.pem"
)

# Run with: uvicorn app:app --ssl-keyfile key.pem --ssl-certfile cert.pem
```

**Certificate management:**
- Use Let's Encrypt (free, auto-renewed)
- Never hardcode certificates
- Rotate every 90 days (automatic with tools)

---

### Concept 4: Monitoring & Incident Response

**Monitoring (detect breaches early):**

```python
# Log suspicious activity
logger.warning(f"Multiple failed logins: {ip_address}")
logger.warning(f"Unusual database query: {query}")
logger.warning(f"Large data export: {user_id}")

# Alert on thresholds
if failed_logins > 5:
    alert_security("Brute force attempt detected")

if request_rate > 1000/sec:
    alert_security("DDoS detected")
```

**Incident response plan:**

```
1. Detect: Monitor alerts for suspicious activity
2. Assess: Determine severity (minor vs. critical)
3. Contain: Stop the attack (revoke tokens, block IPs)
4. Investigate: Understand what happened (logs, forensics)
5. Remediate: Fix vulnerabilities (patches, config changes)
6. Notify: Inform users if data leaked (legal requirement)
7. Review: Post-mortem, prevent recurrence
```

---

### Concept 5: Least Privilege Access

**Principle:** Give each user/service minimum permissions needed.

**Example:**

```python
# ✗ WRONG: Admin access for everything
ADMIN_KEY = "super-secret-key"  # Can do anything

# ✓ RIGHT: Scoped permissions
api_keys = {
    "service-1": {
        "permissions": ["place_order", "check_status"],
        "rate_limit": 1000/hour
    },
    "service-2": {
        "permissions": ["list_products"],  # Read-only
        "rate_limit": 10000/hour
    }
}

# Database user
# ✗ WRONG: GRANT ALL
# ✓ RIGHT: GRANT SELECT, INSERT, UPDATE ON specific_table

# OS users
# ✗ WRONG: Run as root
# ✓ RIGHT: Run as unprivileged 'shopbot' user
```

---

## Hands-On: What To Do

### Exercise 1: Create Deployment Checklist

**Goal:** Make security concrete and measurable.

**Template:**

```markdown
# Deployment Checklist

## Code
- [ ] HTTPS enabled (no plaintext traffic)
- [ ] Secrets in environment (grep for hardcoded keys)
- [ ] Debug mode disabled (no stacktraces in production)
- [ ] Dependencies up-to-date (pip check for vulnerabilities)
- [ ] No logging of passwords/tokens (audit logs)

## Infrastructure
- [ ] Firewall allows only needed ports (3000 for API, etc.)
- [ ] TLS certificate valid and auto-renewed
- [ ] Rate limiting on login endpoint (prevent brute force)
- [ ] Backups tested (can restore if hacked)
- [ ] Monitoring alerts set up (watch for anomalies)

## Operations
- [ ] Incident response plan documented
- [ ] Audit logging enabled (who accessed what, when)
- [ ] Regular patching schedule (weekly security patches)
- [ ] Access control enforced (least privilege)
- [ ] Secrets rotation scheduled (quarterly key changes)

## Before Deploy
- [ ] All checkboxes checked
- [ ] Security review completed
- [ ] Incident team notified
- [ ] Backups verified working
```

---

### Exercise 2: Review Production vs. Development

**Goal:** Understand differences.

**Comparison:**

```
| Aspect | Development | Production |
|--------|-------------|-----------|
| HTTPS | Optional | Required |
| Secrets | .env file | Secrets manager |
| Logging | Verbose | Minimal, audit only |
| Rate limit | None | Strict |
| Access | Permissive | Least privilege |
| Backups | Not needed | Automated, tested |
| Monitoring | Console only | 24/7 automated |
| Response | Immediate | Incident protocol |
```

---

### Exercise 3: Plan Incident Response

**Goal:** Prepare for "when not if" breaches.

**Scenario: API key leaked in GitHub logs**

**Response plan:**

```
1. Detect: GitHub secret scanning alerts
2. Assess: Severity = Critical (attacker can call API)
3. Contain: 
   - Revoke leaked key immediately
   - Create new key
   - Rotate in Secrets Manager
4. Investigate:
   - Check API logs for suspicious calls
   - See what data accessed (if any)
   - How long was key exposed?
5. Remediate:
   - Add pre-commit hook to prevent future leaks
   - Enable GitHub secret scanning
   - Rotate all secrets (don't trust others aren't leaked)
6. Notify: 
   - Alert users if data accessed
   - Regulatory notification (if required)
7. Review:
   - Post-mortem meeting
   - Prevent similar breaches
```

---

## Takeaways

**Remember:**
- Security is operational, not just code
- Deployment checklist ensures nothing forgotten
- Secrets: Environment variables or manager, never hardcoded
- HTTPS: Non-negotiable in production
- Monitoring: Detect breaches early
- Incident plan: Minimize damage if breached

**Avoid:**
- Deploying without HTTPS (especially auth)
- Hardcoding secrets (even in private repos)
- Ignoring security alerts
- No backup/recovery plan
- No monitoring (blind to attacks)

**Next:** [Lesson 12.1: Test Coverage & Strategies](../module_12/lesson_12_1.md) (Module 12)

---

**Meta:** Security in production is boring. Until it isn't. Then it's your worst day.

---

## Module 11 Complete ✅

You now understand:
- ✓ Threat modeling (thinking like attacker)
- ✓ OWASP Top 10 (common vulnerabilities)
- ✓ Cryptography fundamentals (hash, encrypt, sign)
- ✓ Secure deployment (operations + checklist)

**Ready for:** Module 12 (Testing Strategies) or final modules
