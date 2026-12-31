# Lesson 14.1: Moving from Dev to Production

**Module:** 14 — Production & Scaling  
**Difficulty:** Advanced  
**Time:** 25 minutes  
**Prerequisites:** Lesson 11.4 (Secure Deployment), Lesson 12.5 (Testing)  
**Learning Outcomes:**
- Understand differences between dev and production
- Prepare code for production deployment
- Configure environment parity
- Checklist for going live

**Source Files:** `shopbot/config.py`, `CLAUDE.md` (Section 5)

---

## Context & Prerequisites

### Why This Matters

Code that works in development often breaks in production. Production has real traffic, real failures, and real users. Understanding and preparing for these differences prevents outages.

### What You Should Know First

- Lesson 11.4: Secure deployment checklist
- Lesson 12.5: Testing strategy

### Where This Fits in ShopBot

ShopBot is educational (runs locally). Production deployment needs hardening beyond local setup.

---

## Key Concepts

### Concept 1: Environment Parity

**File:** `shopbot/config.py`

```python
# Dev: Local machine
import os
from pathlib import Path

ENVIRONMENT = os.getenv("ENV", "development")  # Default: dev
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")  # From .env
DB_PATH = Path.home() / ".shopbot" / "shopbot.db"  # User home
DEBUG = True  # Verbose logging
LLM_MODEL = "openai/gpt-4o-mini"  # Cheaper model for dev
```

**Production: Kubernetes/Docker**

```python
# Same config.py, but ENV=production
ENVIRONMENT = os.getenv("ENV")  # "production"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")  # From Secrets Manager
DB_PATH = Path("/data/shopbot.db")  # Persistent volume
DEBUG = False  # No verbose logging
LLM_MODEL = "openai/gpt-4o"  # Better model, cost acceptable
LOG_LEVEL = "WARNING"  # Only errors and warnings
```

**Key differences:**
- Secrets: .env file (dev) vs. Secrets Manager (prod)
- Database: Local file (dev) vs. Network volume (prod)
- Logging: Verbose (dev) vs. Minimal (prod)
- Model: Cheap (dev) vs. Better (prod)

---

### Concept 2: Deployment Process

**Local development:**
```bash
# Install
python -m venv venv
source venv/bin/activate
pip install -e .

# Run
python shopbot/main.py
```

**Production (Docker):**
```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY . .
RUN pip install -e .

# Environment from secrets
ENV OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
ENV ENV=production

CMD ["python", "-m", "shopbot.main"]
```

**Kubernetes:**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shopbot
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: shopbot
        image: shopbot:latest
        env:
        - name: OPENROUTER_API_KEY
          valueFrom:
            secretKeyRef:
              name: shopbot-secrets
              key: api-key
        - name: ENV
          value: "production"
        volumeMounts:
        - name: data
          mountPath: /data
      volumes:
      - name: data
        persistentVolumeClaim:
          claimName: shopbot-data
```

---

### Concept 3: Database Migration Strategy

**Before deploying new schema:**

```bash
# 1. Backup production database
pg_dump shopbot_prod > backup_2026_07_14.sql

# 2. Run migration on backup (test it works)
psql shopbot_test < migration_0042.sql

# 3. If successful, run on production
# During low-traffic window
psql shopbot_prod < migration_0042.sql

# 4. Verify migration succeeded
# Check row counts, spot-check data
```

**Idempotent migrations (safe to run multiple times):**

```python
# shopbot/db.py (Lesson 4.8)
def create_products_table():
    """Create products table if it doesn't exist."""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            stock_quantity INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
```

---

### Concept 4: Monitoring & Observability

**Logging (track what's happening):**

```python
import logging

logger = logging.getLogger(__name__)
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))

# Use in code
logger.info(f"User {user_id} placed order {order_id}")
logger.warning(f"Database took {elapsed_ms}ms (slow)")
logger.error(f"Failed to place order: {error}")
```

**Metrics (numbers you care about):**

```python
from prometheus_client import Counter, Histogram

orders_placed = Counter("orders_placed_total", "Total orders placed")
order_duration = Histogram("order_duration_seconds", "Order placement time")

@order_duration.time()
def place_order(...):
    # ... code ...
    orders_placed.inc()
```

**Alerts (notify on problems):**

```
IF error_rate > 5% for 5 minutes
THEN send alert to on-call engineer

IF response_time > 1s for 10 minutes
THEN send alert to team
```

---

## Hands-On: What To Do

### Exercise 1: Create Production Config

**Goal:** Set up environment-specific configuration.

**Steps:**

```python
# shopbot/config.py
import os
from pathlib import Path

ENVIRONMENT = os.getenv("ENV", "development")

# Database path
if ENVIRONMENT == "production":
    DB_PATH = Path("/data/shopbot.db")  # Persistent volume
else:
    DB_PATH = Path.home() / ".shopbot" / "shopbot.db"

# Secrets
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY not set")

# Logging
LOG_LEVEL = "WARNING" if ENVIRONMENT == "production" else "INFO"

# Model (cost/quality tradeoff)
LLM_MODEL = "openai/gpt-4o" if ENVIRONMENT == "production" else "openai/gpt-4o-mini"

# Features
DEBUG = ENVIRONMENT != "production"
```

**Check Your Understanding:**
- When is DB_PATH different? (Hint: prod uses /data, dev uses home)
- Why different LLM_model? (Hint: cost vs. quality tradeoff)

---

### Exercise 2: Write Deployment Checklist

**Goal:** Formalize production readiness.

**Checklist:**

```markdown
# Production Readiness Checklist

## Code
- [ ] All tests passing (pytest)
- [ ] Coverage ≥80% (pytest --cov)
- [ ] Type checks pass (mypy)
- [ ] Lint passes (flake8)
- [ ] No hardcoded secrets (grep -r "sk-or-v1")
- [ ] No debug statements (grep -r "breakpoint\|print")
- [ ] Dependency versions pinned (pip freeze > requirements.txt)

## Infrastructure
- [ ] HTTPS certificate obtained (Let's Encrypt)
- [ ] Database backup tested (pg_dump works)
- [ ] Logging configured (DEBUG=False, LOG_LEVEL=WARNING)
- [ ] Monitoring alerts set up (error rate, latency)

## Secrets
- [ ] API keys stored in Secrets Manager (not .env)
- [ ] Database password rotated (not default)
- [ ] .env.production NOT in git

## Deployment
- [ ] Migration tested on backup (db runs without error)
- [ ] Rollback plan documented (how to revert)
- [ ] Team notified (who's on-call)

## Post-Deploy
- [ ] Smoke test: Can user place order? (manual)
- [ ] Monitor error rate (watch logs for 1 hour)
- [ ] Database size (ensure no bloat)
```

---

### Exercise 3: Document Rollback Plan

**Goal:** Prepare for "what if something breaks?"

**Template:**

```markdown
# Rollback Plan

## Detection
- Alert fires: "Error rate > 5% for 5 minutes"
- Check logs: `tail -f production.log`
- Identify root cause (bug in code? API down? Database issue?)

## Action
### If code bug (most common)
1. git revert <commit> (undo bad change)
2. pip install -e . (reinstall)
3. Restart service

### If API error (OpenRouter down)
1. Switch model to fallback (use local model)
2. Or queue orders, process when API back

### If database error (corruption)
1. Restore from backup: `pg_restore < backup_2026_07_14.sql`
2. Replay missed orders from log
3. Alert ops team

## Verification
- Order placement works again
- Error rate drops below 1%
- Notify users of incident (if data lost)
```

---

## Takeaways

**Remember:**
- Environment parity: Same config, different values for dev/prod
- Secrets: Never hardcode, use Secrets Manager
- Database: Backup before migration, test on copy first
- Monitoring: Logs, metrics, and alerts catch problems early
- Rollback: Have a plan before going live

**Avoid:**
- Assuming dev = prod (they're different)
- Deploying untested migrations (breaks production)
- Ignoring errors in production (customers see them)
- No way to rollback (stuck with bad version)

**Next:** [Lesson 14.2: Scaling Patterns](lesson_14_2.md)

---

**Meta:** Production is unforgiving. Prepare thoroughly, move carefully.
