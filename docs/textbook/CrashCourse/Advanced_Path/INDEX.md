# Advanced Crash Course Path

**Duration:** 60+ hours (Beginner 24h + Intermediate 14h + Advanced 22h+)  
**Goal:** Master the system and architect new solutions  
**Target:** Senior developers, architects, technical leads

---

## Learning Path Overview

This path extends Intermediate knowledge by **mastering source code, optimizing performance, designing custom patterns, and scaling systems**. You'll learn to architect new systems from scratch, mentor teams, and make design decisions.

---

## Prerequisites

**Must Complete First:**
- Beginner Path (24 hours)
- Intermediate Path (14 hours)

**Assumed Knowledge:**
- Fluent in Python
- Understand databases, networking, distributed systems concepts
- Familiar with performance profiling tools
- Have deployed systems to production

---

## Advanced Learning Path: 22+ Hours of Deep Work

### PART 1: Foundation Review (30 min)

Quick review of critical concepts:
- 5-layer architecture and why it matters
- BEGIN IMMEDIATE and race condition prevention
- bcrypt, UUID4, session validation
- Tool system and agent loop
- Testing pyramid and coverage targets

**Action:** Skim Modules 1, 4, 5, 7, 8

---

### PART 2: Deep Source Code Analysis (6 hours)

**Goal:** Master ShopBot internals

#### Day 1: Database Layer Deep Dive (2 hours)

**Read:**
- `shopbot/db.py` - Every line
- `tests/test_db.py` - All tests
- Database schema setup

**Analyze:**
- Connection pooling implementation
- Transaction handling
- Error recovery strategies
- Index usage
- Query optimization opportunities

**Practice:**
- Write custom query with multiple JOINs
- Trace a data flow from UI to database
- Identify N+1 query problems
- Propose index improvements

#### Day 2: Service & Agent Architecture (2 hours)

**Read:**
- `shopbot/auth.py` - Authentication service
- `shopbot/orders.py` - Business logic
- `shopbot/agent.py` - Agent loop implementation
- `shopbot/tools.py` - Tool system

**Analyze:**
- Dependency injection patterns
- Service function design
- Error handling strategies
- Message history management
- Tool dispatch logic

**Practice:**
- Trace order placement end-to-end
- Identify where optimizations would help
- Propose new service functions
- Design tool system for new domain

#### Day 3: Interface & Testing Architecture (2 hours)

**Read:**
- `shopbot/main.py` - CLI implementation
- `shopbot/api.py` - FastAPI endpoints
- `tests/conftest.py` - Fixture design
- `tests/test_*.py` - All test patterns

**Analyze:**
- CLI vs. Web API patterns
- How services are reused
- Fixture design patterns
- Test isolation strategies
- Mock strategies

**Practice:**
- Design new CLI command
- Design new API endpoint
- Write fixture for new scenario
- Mock external service dependency

---

### PART 3: Performance Optimization (5 hours)

**Goal:** Identify and fix bottlenecks

#### Day 4: Profiling & Measurement (1.5 hours)

**Tools:**
- `cProfile` - CPU profiling
- `memory_profiler` - Memory usage
- `pytest --durations` - Test timing
- Database query analysis

**Practice:**
```bash
# Profile agent loop
python -m cProfile -s cumulative -m shopbot.agent

# Identify slow queries
sqlite3 ~/.shopbot/shopbot.db "EXPLAIN QUERY PLAN SELECT ..."

# Measure test performance
pytest --durations=10 tests/
```

#### Day 5: Caching Strategies (1.5 hours)

**Types:**
- In-memory cache (for read-heavy data)
- Redis cache (for multi-process)
- Database indexes (for query speed)
- Query result caching

**Decisions:**
- What can be cached? (Product catalog, not shopping cart)
- Cache invalidation strategy
- TTL and refresh patterns
- Cache warming

**Practice:**
- Add in-memory cache for product lookup
- Add Redis cache for session validation (if deployed)
- Add database index for slow query
- Measure before/after impact

#### Day 6: Scaling Strategies (2 hours)

**Vertical Scaling:**
- Bigger machine (CPU, RAM)
- Connection pool tuning
- Query optimization
- Single-process optimization

**Horizontal Scaling:**
- Multiple processes (gunicorn, uvicorn)
- Load balancer (nginx)
- Read replicas (database)
- Cache layers

**When to scale:**
- Measure first (which resource is bottleneck?)
- Vertical first (cheaper, simpler)
- Horizontal later (when vertical hits ceiling)

**Practice:**
- Deploy multiple workers
- Set up load balancer
- Create read replica (simulation)
- Measure throughput improvement

---

### PART 4: Custom Patterns & Extensions (6 hours)

**Goal:** Design new patterns for custom needs

#### Day 7: Multi-Step LLM Reasoning (2 hours)

**Current:** Single tool call per LLM turn

**Extensions:**
- Tool chaining (output of one tool → input of next)
- Conditional tool calling (if X, call tool A, else B)
- Parallel tool calls (multiple tools at once)
- Fallback strategies (if tool fails, try alternate)

**Design:**
- Extend tool system to support chaining
- Design message format for sequential tools
- Handle tool failures gracefully
- Test complex reasoning paths

**Example:**
```
User: "What's the cheapest way to order 10 widgets and 5 gadgets?"
LLM: I need to check prices first
Tool: check_price(product="widget") → $5
Tool: check_price(product="gadget") → $3
LLM: Widget $50, gadget $15, total $65
Tool: place_order(widget=10, gadget=5) → order #42
LLM: Placed order #42 for $65 total
```

#### Day 8: Custom Domain Implementation (2 hours)

**Pick a domain:** Inventory management, customer support, financial advisor, etc.

**Design from scratch:**
- Database schema
- Service layer functions
- Tool definitions
- Agent loop customization
- Testing strategy

**Build:**
- Implement schema and services
- Implement tools and dispatcher
- Implement agent loop (customize if needed)
- Write comprehensive tests

**Example: Inventory Management Bot**
- Schema: Warehouses, stock levels, reorder points
- Services: check_stock(), reorder(), forecast_demand()
- Tools: check_inventory(), create_reorder(), predict_shortage()
- Agent: Proactively suggest reorders when stock low

#### Day 9: Incident Response & Observability (2 hours)

**Logging Strategy:**
- Structured logs (JSON format)
- Log levels (DEBUG, INFO, WARNING, ERROR)
- Sensitive data filtering
- Distributed tracing

**Monitoring:**
- Key metrics (requests/sec, errors/sec, latency)
- Alerts (error rate > 5%, latency > 1s)
- Dashboards (Grafana, CloudWatch)
- On-call rotation

**Incident Response:**
- Detection: Alert fires
- Assessment: How bad is this?
- Communication: Notify team
- Investigation: What went wrong?
- Remediation: Fix the problem
- Post-mortem: Prevent recurrence

**Practice:**
- Set up structured logging
- Create monitoring alerts
- Write incident runbook
- Simulate incident response

---

### PART 5: Architectural Decisions (3 hours)

**Goal:** Make trade-offs consciously

#### Day 10: When to Use Each Technology

**Database Decisions:**
- SQLite (learning, single-process) vs. PostgreSQL (production, ACID, concurrent) vs. MongoDB (flexible schema, document)
- Raw SQL (control, learning) vs. ORM (convenience, security) vs. QueryBuilder (middle ground)

**Cache Decisions:**
- In-memory (fast, single-process) vs. Redis (distributed, persistent) vs. Memcached (simple, fast)

**Message Queue Decisions:**
- In-process queue (simple) vs. RabbitMQ (reliable) vs. Kafka (high-throughput)

**LLM Integration:**
- Direct API (simple, full control) vs. LangChain (convenience) vs. Custom loop (learning, control)

**Practice:**
- For a 1M user system, design architecture
- Choose technologies with justification
- Identify trade-offs
- Plan migration path if needs change

#### Day 11: Scaling Decisions

**At 10 users:** Single laptop, SQLite, everything in-process

**At 100 users:** Bigger machine, still SQLite, basic monitoring

**At 1K users:** PostgreSQL, multiple workers, cache layer, load balancer

**At 10K users:** Read replicas, message queue for async tasks, CDN for static content

**At 100K users:** Multi-region deployment, event sourcing for audit trail, complex caching strategy

**Practice:**
- Design system for 10K concurrent users
- Identify bottlenecks at each scale
- Plan migration strategy
- Estimate infrastructure cost

#### Day 12: Security Architecture Decisions

**Defense-in-Depth:**
- Application layer (validation, type hints)
- Data access layer (parameterized queries, constraints)
- Database layer (encryption at rest)
- Network layer (HTTPS, rate limiting)
- Infrastructure layer (WAF, intrusion detection)

**Threat Modeling:**
- STRIDE: Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege
- CVSS scoring: Severity of vulnerabilities
- Risk assessment: Likelihood × Impact

**Incident Response:**
- Detection: Monitoring and alerts
- Response: How to contain damage?
- Recovery: How to restore service?
- Post-incident: How to prevent recurrence?

**Practice:**
- Threat model your system
- Score vulnerabilities
- Design defense-in-depth
- Plan incident response

---

### PART 6: Mentorship & Leadership (2+ hours)

**Goal:** Help others learn effectively

#### Mentoring Strategies

**Code Review:**
- Explain why, not just what
- Point to relevant lessons
- Link to source code
- Ask questions to build understanding

**Pair Programming:**
- Work together on features
- Explain thought process
- Let them drive sometimes
- Celebrate wins

**Hands-On Training:**
- Pick a feature to implement together
- They write code, you guide
- Work through debugging together
- Review and improve

#### Knowledge Transfer

**Documentation:**
- Keep runbooks up-to-date
- Document architecture decisions
- Write post-mortems
- Share lessons learned

**Teaching:**
- Present at team meetings
- Write technical blog posts
- Conduct architecture reviews
- Lead design discussions

---

## Sample Study Schedule: 22 Hours Over 2 Weeks

**Week 1:**
- Day 1-3: Deep source code analysis (6 hours)
- Day 4-5: Profiling and caching (3 hours)
- Day 6: Scaling strategies (2 hours)
- Day 7: Multi-step LLM reasoning (2 hours)

**Week 2:**
- Day 1-2: Custom domain implementation (4 hours)
- Day 3: Incident response (2 hours)
- Day 4-5: Architectural decisions (3 hours)
- Day 6: Practice & review (1 hour)

**Total: 22 hours focused deep work**

---

## Success Criteria

After completing Advanced Path, you should be able to:

- [ ] All Intermediate criteria, plus:
- [ ] Read and understand entire ShopBot codebase
- [ ] Identify performance bottlenecks and fix them
- [ ] Design and implement caching strategies
- [ ] Scale system from 10 to 10,000+ users
- [ ] Design multi-step LLM reasoning patterns
- [ ] Build new domains from scratch
- [ ] Set up comprehensive monitoring and alerting
- [ ] Make architectural technology decisions with trade-offs
- [ ] Plan and execute incident response
- [ ] Mentor and teach other developers
- [ ] Design secure systems with defense-in-depth
- [ ] Create observability and logging strategies

If you can do all 20+, you're a **master of ShopBot and can architect new systems**.

---

## Next Steps After Advanced Path

### Option 1: Go Deeper on Specific Topic

- **LLM Agents:** Study ReAct, Chain-of-Thought, function calling patterns
- **Distributed Systems:** Study CAP theorem, consensus algorithms, sharding
- **Security:** Study advanced cryptography, zero-knowledge proofs, secure enclaves
- **Performance:** Study profiling, optimization, benchmarking at scale

### Option 2: Build in Production

- Deploy ShopBot to production (AWS, GCP, Azure)
- Handle real traffic (100+ users)
- Implement continuous deployment
- Build operational excellence
- Lead incident response

### Option 3: Teach Others

- Create your own course
- Mentor team members
- Write technical blog
- Present at conferences
- Build open-source community

### Option 4: Build New System

- Apply learnings to new project
- Design from scratch
- Make all architectural decisions
- Build and scale it

---

## Advanced Resources

**Beyond ShopBot:**

**LLM Agents:**
- OpenAI Function Calling API
- Anthropic Tool Use
- Claude API reference

**System Design:**
- Designing Data-Intensive Applications (Martin Kleppmann)
- System Design Interview (Alex Xu)
- Google SRE Book

**Security:**
- OWASP Top 10 & CWE
- STRIDE threat modeling
- NIST Cybersecurity Framework

**Performance:**
- Profiling tools documentation
- Database optimization guides
- Cache invalidation strategies

**Distributed Systems:**
- DDIA chapters 7-14
- Consensus algorithms (Raft, Paxos)
- Distributed tracing (Jaeger, Honeycomb)

---

## The Journey

**Beginner (24 hours):** "How does ShopBot work?"

**Intermediate (38 hours):** "How do I add features safely?"

**Advanced (60+ hours):** "How do I architect systems from scratch?"

**Master (100+ hours):** "How do I mentor teams and make strategic decisions?"

You are here: **Advanced Path**

Next: **Mastery through building, teaching, and continuous learning**

---

**Path Created:** 2026-07-14  
**Status:** Ready for deep technical mastery  
**Estimated Completion:** Self-paced, 22+ hours minimum
