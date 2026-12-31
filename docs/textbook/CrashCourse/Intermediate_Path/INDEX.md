# Intermediate Crash Course Path (15-Day Intensive)

**Duration:** 38-41 hours (24h Beginner review + 14-17h new content)  
**Daily commitment:** 2.5-3 hours (Days 1-8 review, Days 9-15 intensive)  
**Goal:** Build new features safely and deploy to production  
**Target:** Intermediate Python developers ready to contribute  
**Prerequisite:** Beginner Path completion

**📌 START HERE:** Read [ARCHITECTURE_INTERMEDIATE.md](ARCHITECTURE_INTERMEDIATE.md) for your complete 15-day schedule

---

## Learning Path Overview

This path extends Beginner knowledge by adding **security, configuration, and production readiness**. You'll learn how to add features securely, understand production deployment, and mentor others.

**Important:** Read `ARCHITECTURE_INTERMEDIATE.md` in this folder for your complete day-by-day schedule and timeline.

---

## 14 Modules, 68 Lessons (All of Beginner + 4 New)

### PART 1: Beginner Foundation (24 hours, 57 lessons)

**Prerequisite:** Complete Beginner Path OR have equivalent knowledge

Review key modules:
- Module 0: Setup
- Module 1: Architecture  
- Module 4: Database
- Module 5: Authentication
- Module 6: Business Logic
- Module 7: Tools
- Module 8: Loop
- Module 9: Interfaces
- Module 10: Patterns
- Module 12: Testing
- Module 13: Debugging

---

### PART 2: New for Intermediate (14-17 hours, 13 additional lessons)

**Read module summaries in this folder:**
- `module_2_tech_stack.md` (1.5 hours)
- `module_3_configuration.md` (1 hour)
- `module_11_security.md` (1.5 hours)
- `module_14_production.md` (1 hour)

---

### Module 2: Technology Stack Deep Dive (4 lessons, 1.5 hours)

**Goal:** Understand why we chose each technology

**Quick summary:** `module_2_tech_stack.md`  
**Full reference:** `../../../CompleteBook/module_2/lesson_2_1.md`

**Lessons:**
- 2.1: Python 3.12 & Core Language Features
- 2.2: Package Management & pip
- 2.3: Third-Party Libraries
- 2.4: CLI Framework (Click vs. argparse)

**What You'll Learn:**
- Python 3.12 features: type hints, match, f-strings
- Why we use sqlite3 (no ORM), bcrypt, pydantic, click, fastapi
- Why we DON'T use: LangChain (manual loop for learning), ORMs (clear SQL)
- Trade-offs: sqlite3 vs PostgreSQL, Click vs framework

**Estimated Time:** 1.5 hours

**Critical Concept:** Technology choices have trade-offs. We chose for learning, not production-only features.

---

### Module 3: Configuration Management (3 lessons, 1 hour)

**Goal:** Understand how to configure different environments

**Quick summary:** `module_3_configuration.md`  
**Full reference:** `../../../CompleteBook/module_3/lesson_3_1.md`

**Lessons:**
- 3.1: Environment Variables & .env Files
- 3.2: config.py as Single Source of Truth
- 3.3: Secrets Management

**What You'll Learn:**
- How to use .env files in development
- How config.py centralizes all configuration
- Why secrets NEVER go in code
- How to rotate secrets in production
- Why environment parity matters

**Estimated Time:** 1 hour

**Critical Concept:** Configuration separates code from environment. Same code runs locally, staging, production with different configs.

---

### Module 11: Security Deep Dive (4 lessons, 1.5 hours)

**Goal:** Understand threat modeling and security

**Quick summary:** `module_11_security.md`  
**Full reference:** `../../../CompleteBook/module_11/lesson_11_1.md`

**Lessons:**
- 11.1: Threat Modeling
- 11.2: OWASP Top 10 & Mitigations
- 11.3: Cryptography Fundamentals
- 11.4: Secure Deployment

**What You'll Learn:**
- STRIDE threat model (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege)
- OWASP Top 10: SQL injection, auth failures, encryption, etc.
- Cryptography: Hashing (bcrypt), encryption (Fernet), signatures
- Deployment hardening: HTTPS, rate limiting, monitoring, incident response

**Estimated Time:** 1.5 hours

**Critical Concept:** Security is layers. Single defense never enough. Each layer assumes the one before can fail.

---

### Module 14: Production & Scaling (2 lessons, 1 hour)

**Goal:** Deploy safely and optimize for real traffic

**Quick summary:** `module_14_production.md`  
**Full reference:** `../../../CompleteBook/module_14/lesson_14_1.md`

**Lessons:**
- 14.1: Moving from Dev to Production
- 14.2: Scaling Patterns

**What You'll Learn:**
- Environment parity: Same config values, different secrets
- Database migrations: Backup, test, deploy
- Monitoring: Logs, metrics, alerts
- Rollback plans: How to revert if things break
- Scaling: Vertical first, horizontal with load balancer
- Bottleneck identification: Profile before optimizing

**Estimated Time:** 1 hour

**Critical Concept:** Production is unforgiving. Prepare thoroughly, move carefully, have rollback plan.

---

## Complete Intermediate Study Plan: 15 Days

**For detailed hour-by-hour breakdown, see:** `ARCHITECTURE_INTERMEDIATE.md`

**Days 1-8: Beginner Foundation Review (24 hours, 3h/day)**
- Reinforce understanding from Beginner Path
- Quick review of each concept
- Heavy exercise focus (implement patterns, trace flows, write tests)

**Day 9 (2.5 hours):**
- Module 2: Technology Stack (1.5 hours)
- Module 3 Lesson 1: Environment variables (1 hour)
- **Action:** Understand .env files, why we chose sqlite3

**Day 10 (2.5 hours):**
- Module 3 Lessons 2-3: config.py, secrets (1 hour)
- Module 11 Lesson 1: Threat modeling (1.5 hours)
- **Action:** Create threat model for new feature

**Day 11 (2.5 hours):**
- Module 11 Lessons 2-3: OWASP, crypto (2.5 hours)
- **Action:** Verify OWASP mitigations in ShopBot

**Day 12 (2.5 hours):**
- Module 11 Lesson 4: Secure deployment (1.5 hours)
- Module 14 Lesson 1: Moving to production (1 hour)
- **Action:** Create deployment checklist

**Day 13 (2.5 hours):**
- Module 14 Lesson 2: Scaling patterns (1 hour)
- Review: Revisit Modules 4, 5, 6, 7, 8 (1.5 hours)
- **Action:** Profile ShopBot, identify bottleneck

**Day 14 (2.5 hours):**
- Hands-on: Plan new feature (1 hour)
- Hands-on: Implement and test (1.5 hours)
- **Action:** Add feature: product ratings

**Day 15 (2.5 hours):**
- Hands-on: Deploy changes (1 hour)
- Hands-on: Monitor & verify (1.5 hours)
- **Action:** Test deployment checklist

**Total: 38-41 hours (24 beginner review + 14-17 intermediate new)**

---

## How to Start

### Step 1: Verify You've Completed Beginner Path
- [ ] Can explain 5-layer architecture
- [ ] Understand BEGIN IMMEDIATE and race prevention
- [ ] Can trace order end-to-end
- [ ] Can write unit, integration, E2E tests
- [ ] Can identify common security issues

If not ready, go back to `../Beginner_Path/ARCHITECTURE_5DAY.md`

### Step 2: Read the Complete Schedule
**Open:** `ARCHITECTURE_INTERMEDIATE.md`

Read the full 15-day breakdown with timing and goals.

### Step 3: Start Day 1 Tomorrow
Follow the schedule exactly. Days 1-8 review foundations, Days 9-15 add new production concepts.

---

## Building Your First Feature

### Feature: Product Ratings

**Requirements:**
- Users can rate products 1-5 stars
- Ratings visible with product details
- Average rating calculated
- Users can change or delete their rating

### Step 1: Design (Day 14, 30 min)

**Database Schema:**
```sql
CREATE TABLE ratings (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id),
    UNIQUE (user_id, product_id)  -- One rating per user per product
);
```

**Threat Model (30 min):**
- Spoofing: User rates as another user? → Validate session
- Tampering: Modify rating in transit? → Use HTTPS (production)
- Info Disclosure: Can user see others' ratings? → Only show aggregate
- Denial of Service: Rate bomb? → Rate limit per user

### Step 2: Implement (Day 14, 1 hour)

**Service Function:**
```python
def submit_rating(user_id: int, product_id: int, rating: int, conn=None) -> dict:
    """Submit or update product rating."""
    if not (1 <= rating <= 5):
        return {"success": False, "error": "rating must be 1-5"}
    
    conn = conn or get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        
        # Check product exists
        cursor = conn.execute("SELECT id FROM products WHERE id = ?", (product_id,))
        if not cursor.fetchone():
            return {"success": False, "error": "product not found"}
        
        # Check for existing rating
        cursor = conn.execute(
            "SELECT id FROM ratings WHERE user_id = ? AND product_id = ?",
            (user_id, product_id)
        )
        existing = cursor.fetchone()
        
        if existing:
            # Update
            conn.execute(
                "UPDATE ratings SET rating = ? WHERE user_id = ? AND product_id = ?",
                (rating, user_id, product_id)
            )
        else:
            # Insert
            conn.execute(
                "INSERT INTO ratings (user_id, product_id, rating) VALUES (?, ?, ?)",
                (user_id, product_id, rating)
            )
        
        conn.commit()
        return {"success": True}
    except sqlite3.IntegrityError as e:
        conn.rollback()
        return {"success": False, "error": str(e)}
    finally:
        conn.close()
```

**Tool Definition:**
```python
{
    "name": "submit_rating",
    "description": "Submit or update rating for product",
    "parameters": {
        "type": "object",
        "properties": {
            "product_id": {"type": "integer"},
            "rating": {"type": "integer", "minimum": 1, "maximum": 5}
        },
        "required": ["product_id", "rating"]
    }
}
```

### Step 3: Test (Day 14, 1.5 hours)

**Unit Test:**
```python
def test_submit_rating_success(in_memory_db):
    result = submit_rating(user_id=1, product_id=1, rating=5)
    assert result["success"] is True

def test_submit_rating_out_of_range():
    result = submit_rating(user_id=1, product_id=1, rating=10)
    assert result["success"] is False
    assert "1-5" in result["error"].lower()

def test_submit_rating_product_not_found():
    result = submit_rating(user_id=1, product_id=999, rating=5)
    assert result["success"] is False

def test_submit_rating_update_existing():
    submit_rating(1, 1, 5)
    result = submit_rating(1, 1, 3)  # Change from 5 to 3
    assert result["success"] is True
```

**Integration Test:**
```python
def test_concurrent_ratings(in_memory_db):
    """Multiple users can rate same product."""
    results = []
    for user_id in [1, 2, 3]:
        result = submit_rating(user_id, 1, user_id)  # User 1→5, 2→5, 3→5
        results.append(result)
    
    assert all(r["success"] for r in results)
    
    # Verify all ratings in database
    cursor = in_memory_db.execute("SELECT COUNT(*) FROM ratings WHERE product_id = 1")
    assert cursor.fetchone()[0] == 3
```

### Step 4: Deploy (Day 15, 1 hour)

**Migration:**
```bash
# 1. Backup production
sqlite3 ~/.shopbot/shopbot.db ".backup backup_2026_07_14.db"

# 2. Run migration
python -m shopbot.migrate 0001_add_ratings

# 3. Verify
sqlite3 ~/.shopbot/shopbot.db "SELECT COUNT(*) FROM ratings;"

# 4. If error, restore
sqlite3 ~/.shopbot/shopbot.db ".restore backup_2026_07_14.db"
```

**Monitoring (30 min):**
```bash
# Watch for errors
tail -f /var/log/shopbot/app.log | grep -i rating

# Check performance
sqlite3 ~/.shopbot/shopbot.db "EXPLAIN QUERY PLAN SELECT AVG(rating) FROM ratings WHERE product_id = 1"

# Verify no overload
sqlite3 ~/.shopbot/shopbot.db "SELECT COUNT(*) FROM ratings"
```

---

## Success Criteria

After completing Intermediate Path, you should be able to:

- [ ] All Beginner criteria, plus:
- [ ] Understand why each technology was chosen
- [ ] Design database schemas with constraints
- [ ] Create threat models for features
- [ ] Implement secure services with transactions
- [ ] Write complete feature end-to-end
- [ ] Create production migrations
- [ ] Deploy safely with rollback plan
- [ ] Monitor deployed features
- [ ] Understand scaling strategies
- [ ] Mentor beginners on best practices

If you can do all 20, you're ready for **Advanced Path**.

---

## Common Pitfalls to Avoid

**1. Forgot Session Validation**
```python
# ✗ WRONG
def submit_rating(product_id, rating):
    # No token validation!
    
# ✓ RIGHT
def submit_rating(token, product_id, rating):
    result = validate_session(token)
    if not result["valid"]:
        return error
```

**2. No BEGIN IMMEDIATE**
```python
# ✗ WRONG: Race condition
cursor = conn.execute("SELECT rating FROM ratings WHERE ...")
# Another thread updates here!
conn.execute("UPDATE ratings SET ...")

# ✓ RIGHT: Lock first
conn.execute("BEGIN IMMEDIATE")
cursor = conn.execute("SELECT rating FROM ratings WHERE ...")
conn.execute("UPDATE ratings SET ...")
```

**3. Forgot Rollback**
```python
# ✗ WRONG: Partial transaction if error
try:
    conn.execute("INSERT INTO ratings ...")
    conn.execute("UPDATE products SET avg_rating = ...")
    conn.commit()
except:
    pass  # No rollback!

# ✓ RIGHT: Rollback on error
try:
    conn.execute("BEGIN IMMEDIATE")
    # ...
    conn.commit()
except:
    conn.rollback()
```

**4. Tested Only Happy Path**
```python
# ✗ WRONG: Only test success
def test_submit_rating():
    result = submit_rating(1, 1, 5)
    assert result["success"]

# ✓ RIGHT: Test errors too
def test_submit_rating_success():
    result = submit_rating(1, 1, 5)
    assert result["success"]

def test_submit_rating_invalid_product():
    result = submit_rating(1, 999, 5)
    assert not result["success"]

def test_submit_rating_invalid_rating():
    result = submit_rating(1, 1, 10)
    assert not result["success"]
```

---

## What's Next?

**After Intermediate Path:**
- Read `../Advanced_Path/INDEX.md` to master the system
- Or implement another feature (user reviews, recommendations)

**Want to help others?**
- Mentor a beginner through Beginner Path
- Code review their features
- Help debug their tests

---

**Path Created:** 2026-07-14  
**Status:** Ready for feature development  
**Estimated Completion:** 15 days at 2.5 hours/day
