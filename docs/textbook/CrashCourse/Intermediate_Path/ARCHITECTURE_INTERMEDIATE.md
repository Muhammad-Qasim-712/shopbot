# ShopBot Intermediate Crash Course: Complete Architecture

**Duration:** 15 days  
**Time per day:** 2.5-3 hours (Days 1-8 review, Days 9-15 intensive new content)  
**Total time:** 38-41 hours (24 beginner review + 14-17 intermediate new)  
**Goal:** Production-ready, secure feature development  
**Prerequisite:** Beginner Path completion

---

## The 15-Day Breakdown

### DAYS 1-8: Beginner Foundation Review (3 hours/day = 24 hours total)

**Goal:** Reinforce understanding. Skim modules you learned in Beginner Path.

**Daily Pattern (3 hours):**
- 30 min: Quick review of key concept from yesterday
- 90 min: Deep exercise (implement pattern, trace flow, write test)
- 60 min: Connect to next day's topic

**Day 1 (3 hours):** Architecture & Database
- Review: 5-layer model, never-import-upward rule
- Exercise: Trace complete order flow CLI → database
- Next: Authentication patterns

**Day 2 (3 hours):** Authentication & Services
- Review: bcrypt, UUID4, session validation
- Exercise: Implement session validation guard in new tool
- Next: Business logic and transactions

**Day 3 (3 hours):** Transactions & Race Conditions
- Review: BEGIN IMMEDIATE, ACID guarantees
- Exercise: Trace concurrent order scenario, verify oversell prevention
- Next: Tools and agent loop

**Day 4 (3 hours):** Tools & Agent Loop
- Review: JSON schema, Pydantic validation, tool dispatch
- Exercise: Create new tool (rate product), validate input, trace execution
- Next: Interfaces and testing

**Day 5 (3 hours):** Interfaces & Testing
- Review: CLI (Click), Web (FastAPI), testing pyramid
- Exercise: Write unit + integration test for rate product tool
- Next: Debugging and common patterns

**Day 6 (3 hours):** Debugging & Error Handling
- Review: Top 5 bugs, pdb usage, stack trace reading
- Exercise: Identify and fix 3 bugs in sample code
- Next: Design patterns and performance

**Day 7 (3 hours):** Design Patterns & Optimization
- Review: Singleton, Factory, Decorator patterns
- Exercise: Identify patterns in ShopBot, apply to new feature
- Next: Configuration and environment management

**Day 8 (3 hours):** Integration & Mastery Check
- Exercise: Build complete feature end-to-end
  - Design: Add new capability (e.g., user preferences)
  - Implement: Service + tool + interface
  - Test: Unit + integration tests
- Verify: All tests passing, no common bugs

**Success Checkpoint (End of Day 8):**
- Can trace any operation end-to-end
- Can write tests for edge cases
- Can identify common security issues
- Ready for production concepts

---

### DAY 9: Technology Stack Deep Dive (2.5 hours)

**Goal:** Understand technology choices and trade-offs

```
9:00-10:30  Module 2: Technology Stack (90 min)
            ├─ Python 3.12 features (type hints, f-strings, dataclasses)
            ├─ Package management (pip, requirements, poetry)
            ├─ Why sqlite3 (no ORM, clear SQL, educational)
            ├─ Why NOT: LangChain, ORMs, frameworks
            └─ Trade-offs: sqlite3 vs PostgreSQL, Click vs FastAPI

10:30-11:00 Exercise: Technology Decision
            ├─ If you were adding: image upload
            ├─ What tech would you use? Why?
            ├─ What are the trade-offs?
            └─ Document your decision

11:00-12:00 LUNCH + Reflection
```

**Key Insights:**
- Python 3.12: Type hints catch errors, f-strings readable, match expression power
- sqlite3: No ORM abstraction = you see SQL = you learn transactions
- pip: Simplicity, no lock files (for learning), pip install -e . for dev
- No LangChain: Manual loop teaches how LLMs reason over tools

**Success:** Can explain why each technology was chosen (learning goal, not just features)

---

### DAY 10: Configuration Management (2.5 hours)

**Goal:** Separate code from environment, enable safe deployment

```
9:00-10:00  Module 3: Configuration (60 min)
            ├─ Environment variables (.env files)
            ├─ config.py as single source of truth
            ├─ Secrets management (never in code)
            └─ Environment parity (dev ≈ prod config)

10:00-11:00 Exercise: Configuration for New Feature
            ├─ Add feature: Product recommendations (needs new API)
            ├─ Where does API key go? Environment variable.
            ├─ How does it flow? Via config.py
            ├─ How do you test without real API? Mock + environment flag
            └─ Write: config additions, test with mock

11:00-12:00 LUNCH + Reflection
```

**Key Patterns:**
```python
# BAD: Hardcoded
API_KEY = "sk-12345"  # NEVER!

# GOOD: Environment variable via config.py
API_KEY = os.environ["RECOMMENDATION_API_KEY"]

# TESTING: Mock the config
import shopbot.config
with patch.dict(os.environ, {"RECOMMENDATION_API_KEY": "test-key"}):
    # Test with mock API
```

**Success:** Can add feature with new config without touching code at deploy time

---

### DAY 11: Threat Modeling (2.5 hours)

**Goal:** Think like attacker. Identify threats before they're exploited.

```
9:00-10:30  Module 11 Part 1: Threat Modeling & STRIDE (90 min)
            ├─ STRIDE framework (Spoofing, Tampering, Repudiation, Info Disclosure, DoS, Elevation)
            ├─ ShopBot attack surfaces (CLI, Web, LLM, Session, Database, Files)
            ├─ Asset identification (passwords, tokens, orders)
            └─ Risk scoring (Likelihood × Impact)

10:30-12:00 Exercise: Threat Model Your Feature
            ├─ Draw attack surface diagram
            ├─ Apply STRIDE to each surface
            ├─ Score risks (High/Medium/Low)
            ├─ Identify mitigations
            └─ Example: Product ratings feature
                - Spoofing: Fake rating as another user? → Validate session
                - Tampering: Modify rating in DB? → Parameterized queries
                - DoS: Rate bomb? → Rate limiting per user
                - Elevation: See admin-only ratings? → Authorization check
```

**Key Framework:**
```
For each attack surface:
1. What threat applies? (STRIDE)
2. How likely? (Low/Med/High)
3. How bad if it happens? (Low/Med/High)
4. Risk = Likelihood × Impact
5. Mitigation = reduce one or both
```

**Success:** Can draw threat model and explain mitigations for any feature

---

### DAY 12: Security Deep Dive & Deployment (2.5 hours)

**Goal:** Secure code + secure infrastructure = safety

```
9:00-10:00  Module 11 Part 2: OWASP Top 10 & Cryptography (60 min)
            ├─ OWASP Top 10 (Injection, Broken Auth, Exposure, etc.)
            ├─ ShopBot mitigations (parameterized queries, bcrypt, HTTPS)
            ├─ Cryptography basics (hashing, encryption, signatures)
            ├─ bcrypt cost=12: Why not 1 or 20?
            └─ When to use: hashing (passwords), encryption (data), signatures (integrity)

10:00-11:00 Module 14 Part 1: Moving to Production (60 min)
            ├─ Environment parity (dev ≈ staging ≈ prod)
            ├─ Config differences (secrets, database, logging)
            ├─ Database migration strategy (backup, test, deploy)
            └─ Checklist: All secrets in .env/Secrets Manager? All tests passing?

11:00-12:00 LUNCH + Reflection
```

**Security Checklist:**
- [ ] No SQL injection (parameterized queries everywhere)
- [ ] No hardcoded secrets (.env or Secrets Manager)
- [ ] No password logging (never log passwords or tokens)
- [ ] Transactions for race conditions (BEGIN IMMEDIATE)
- [ ] Input validation (Pydantic at boundaries)
- [ ] Session validation (on every operation)
- [ ] Error messages don't leak (SQL errors hidden from user)

**Success:** Can deploy feature securely and identify security gaps

---

### DAY 13: Scaling Patterns (2.5 hours)

**Goal:** Code works for 1 user. How to scale to 1M users?

```
9:00-10:30  Module 14 Part 2: Scaling Patterns (90 min)
            ├─ Vertical scaling (bigger machine)
            ├─ Horizontal scaling (more machines + load balancer)
            ├─ Database bottlenecks (indexes, caching, sharding)
            ├─ Monitoring (logs, metrics, alerts)
            ├─ Bottleneck identification (profile before optimizing)
            └─ Rollback plans (always have way to revert)

10:30-12:00 Exercise: Profile & Optimize
            ├─ Use pytest-benchmark to measure operation
            ├─ Identify slow query (database, N+1 query?)
            ├─ Add index, measure again
            ├─ Trace impact: local machine vs. production
            └─ Example: Product lookup is slow
                - Before: SELECT * FROM products WHERE id = ? (no index)
                - After: CREATE INDEX idx_product_id; SELECT * ...
                - Measurement: 100ms → 1ms per query
```

**Key Insight:**
```
Optimize ONLY what matters:
1. Profile (measure)
2. Identify bottleneck
3. Optimize bottleneck
4. Measure improvement
5. Move to next bottleneck

NOT: Optimize everything because it might matter
```

**Success:** Can identify bottleneck and improve performance

---

### DAY 14: Review & Production Checklist (2.5 hours)

**Goal:** Consolidate learning, prepare for deployment

```
9:00-10:00  Review: Revisit Modules 4, 5, 6, 7 (Databases, Auth, Services, Tools)
            ├─ Race condition prevention (transactions)
            ├─ Session validation (on every operation)
            ├─ Error handling (try/except/finally, rollback)
            └─ Tool validation (Pydantic before execution)

10:00-11:00 Create Production Checklist for Your Feature
            ├─ Code
            │  ├─ All tests passing (pytest)
            │  ├─ Type checking passed (mypy)
            │  ├─ Linting passed (flake8)
            │  ├─ All secrets in config (not in code)
            │  └─ Error handling for all failure modes
            ├─ Testing
            │  ├─ Unit tests written (60% coverage)
            │  ├─ Integration tests written (30% coverage)
            │  ├─ Edge cases tested
            │  └─ Race conditions tested
            ├─ Security
            │  ├─ Threat model complete
            │  ├─ Input validation (Pydantic)
            │  ├─ SQL injection prevented (parameterized)
            │  ├─ Session validation (every operation)
            │  └─ Error messages hidden (no SQL details)
            ├─ Deployment
            │  ├─ Database migration script ready
            │  ├─ Backup strategy documented
            │  ├─ Rollback plan documented
            │  └─ Environment parity verified
            └─ Monitoring
               ├─ Logs will show errors
               ├─ Metrics will show performance
               ├─ Alerts configured
               └─ On-call knows what to do

11:00-12:00 LUNCH + Reflection
```

**Production Readiness:** 100% of checklist = safe to deploy

---

### DAY 15: Deployment & Hands-On (3 hours)

**Goal:** Deploy your feature to production (simulated)

```
9:00-10:00  Final Review & Q&A
            ├─ Answer any lingering questions
            ├─ Walk through production checklist
            └─ Address deployment concerns

10:00-12:00 HANDS-ON: Deploy Your Feature
            ├─ Phase 1: Backup (simulated)
            │  └─ Create backup of database
            ├─ Phase 2: Deploy code
            │  └─ Update code from git
            ├─ Phase 3: Run migration
            │  └─ Execute database migration script
            ├─ Phase 4: Verify
            │  ├─ All tests passing?
            │  ├─ Feature works end-to-end?
            │  ├─ No errors in logs?
            │  └─ Metrics look normal?
            └─ Phase 5: Monitor
               ├─ Watch metrics for 30 min
               ├─ Verify no errors
               ├─ Confirm feature adoption
               └─ Celebrate! 🎉

12:00-12:30 Retrospective
            ├─ What did you build?
            ├─ What went well?
            ├─ What would you do differently?
            ├─ How confident are you in production?
            └─ What's next?

TOTAL: 3 hours (Days 1-8 = 24h, Days 9-15 = 17h, Total = 41 hours)
```

**Success:** Feature deployed, tested, secure, and monitored

---

## Module Summaries (Read These in Order)

Located in: `Intermediate_Path/`

### Days 1-8: Beginner Foundation Review
**Source:** `Beginner_Path/` (skim existing summaries)

### Days 9-15: New Intermediate Content

| Module | File | Time | Focus |
|--------|------|------|-------|
| 2 | module_2_tech_stack.md | 1.5h | Why each technology |
| 3 | module_3_configuration.md | 1h | Config + environment |
| 11 | module_11_security.md | 1.5h | Threat model + OWASP |
| 14 | module_14_production.md | 1h | Deployment + scaling |

**Total:** 5 hours reading + 9 hours exercises = 14 hours new content

---

## Success Criteria by Day

### DAYS 1-8 ✅
- [ ] Can trace any operation end-to-end
- [ ] Can write unit, integration, E2E tests
- [ ] Can identify race conditions
- [ ] Can explain all 5 layers
- [ ] Can debug with pdb

### DAY 9 ✅
- [ ] Understand why each technology was chosen
- [ ] Can list trade-offs (sqlite3 vs PostgreSQL, etc.)
- [ ] Can defend technology decisions

### DAY 10 ✅
- [ ] All configuration is environment-driven
- [ ] No secrets in code
- [ ] config.py is single source of truth
- [ ] Can test with different configs

### DAY 11 ✅
- [ ] Can apply STRIDE framework
- [ ] Can draw attack surface diagram
- [ ] Can identify threats per surface
- [ ] Can score risks (Likelihood × Impact)

### DAY 12 ✅
- [ ] Can mitigate OWASP Top 10 threats
- [ ] Understand bcrypt cost choice
- [ ] Can plan safe deployment
- [ ] Database migration strategy clear

### DAY 13 ✅
- [ ] Can profile code to find bottleneck
- [ ] Can add index to speed query
- [ ] Understand vertical vs. horizontal scaling
- [ ] Know when to scale (measurement first)

### DAY 14 ✅
- [ ] Production checklist 100% complete
- [ ] All tests passing
- [ ] Type checking passed
- [ ] Linting passed
- [ ] All security requirements met

### DAY 15 ✅
- [ ] Feature deployed successfully
- [ ] Monitoring shows no errors
- [ ] End-to-end testing passed
- [ ] Rollback plan documented
- [ ] Ready to support in production

---

## The Golden Questions

By end of Intermediate Path, you must answer:

1. **Technology:** "Why did we choose sqlite3 instead of PostgreSQL?"
   - Answer: For learning (see SQL clearly), not production scale

2. **Configuration:** "How do different environments use different API keys?"
   - Answer: Environment variables, via config.py, read at startup

3. **Threat Modeling:** "What's the biggest security risk in ShopBot?"
   - Answer: [Your threat model] with STRIDE analysis + mitigations

4. **Deployment:** "What's our database migration strategy?"
   - Answer: Backup → Test → Deploy during low traffic → Verify

5. **Scaling:** "When would we need horizontal scaling?"
   - Answer: When bottleneck is database or CPU, after adding indexes/caching

6. **Monitoring:** "How would we know if production is broken?"
   - Answer: Error logs, metrics (latency, error rate), alerts to on-call

---

## Time Allocation Summary

```
Beginner Review (Days 1-8):      24 hours
├─ Day 1-2: Architecture + Auth: 6 hours
├─ Day 3-4: Transactions + Tools: 6 hours
├─ Day 5-6: Testing + Debugging: 6 hours
└─ Day 7-8: Patterns + Mastery:  6 hours

Intermediate New (Days 9-15):    17 hours
├─ Day 9: Technology Stack:      2.5 hours
├─ Day 10: Configuration:        2.5 hours
├─ Day 11: Threat Modeling:      2.5 hours
├─ Day 12: Security + Deploy:    2.5 hours
├─ Day 13: Scaling:              2.5 hours
├─ Day 14: Checklist:            2.5 hours
└─ Day 15: Production Deploy:    2.5 hours

TOTAL:                           41 hours
```

---

## What's Next After Intermediate Path

### If You Built a Feature
- Get code review
- Merge to main
- Deploy to production
- Monitor for issues
- Iterate based on feedback

### If You Want to Go Deeper
- Advanced Path: System design, optimization, mentoring
- Read CompleteBook modules for deep dives
- Contribute to ShopBot core
- Build your own LLM-integrated system

### If You're Ready to Lead
- Mentor others through Beginner Path
- Design new features
- Make architecture decisions
- Build production-grade systems

---

**Path Created:** 2026-07-14  
**Status:** Ready for intermediate learning  
**Estimated Completion:** 15 days (2.5-3 hours/day)  
**Prerequisite:** Beginner Path mastery

Start with Day 1 tomorrow morning. Follow the schedule. Build something real. Deploy it.

You've got this. 🚀
