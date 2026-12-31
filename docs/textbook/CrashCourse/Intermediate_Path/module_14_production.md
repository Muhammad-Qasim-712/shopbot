# Module 14: Production & Scaling Strategies (90 minutes)

**Module:** 14 — Production & Scaling  
**Duration:** 90 minutes  
**Difficulty:** Advanced  
**Prerequisites:** Modules 0-13  
**Learning Outcomes:**
- Can deploy safely with migrations
- Can identify scaling bottlenecks
- Can scale vertically and horizontally

**Source Files:** `shopbot/`, deployment patterns

---

## Core Concepts

### Concept 1: Deployment Checklist - Before Going Live

**What it is:** Critical checks before pushing to production.

**Database:**
- [ ] Schema initialized (tables, indexes, constraints)
- [ ] Backups automated (daily, tested restore)
- [ ] Migrations planned (how to add columns safely)
- [ ] Connection pooling configured

**Security:**
- [ ] HTTPS enforced (TLS 1.2+)
- [ ] Secrets in environment (not code)
- [ ] API key rotation policy (old keys disabled)
- [ ] Rate limiting on endpoints (prevent DoS)
- [ ] Logging doesn't expose secrets

**Performance:**
- [ ] Database indexed (WHERE, JOIN columns)
- [ ] Slow queries identified (> 100ms)
- [ ] N+1 queries fixed (batch loads)
- [ ] Caching implemented (Redis for hot data)

**Monitoring:**
- [ ] Error tracking (Sentry, DataDog)
- [ ] Performance monitoring (response times)
- [ ] Uptime checks (ping every minute)
- [ ] Log aggregation (centralized, searchable)

---

### Concept 2: Database Migrations - Adding Columns Safely

**What it is:** Schema changes without downtime.

**Challenge:** Adding NOT NULL column to 1M-row table

```python
# WRONG - Locks table for hours
ALTER TABLE products ADD COLUMN popularity INT NOT NULL DEFAULT 0;
# ↑ All reads/writes blocked!

# RIGHT - 3-step safe migration
# Step 1: Add column nullable
ALTER TABLE products ADD COLUMN popularity INT;

# Step 2: Backfill with default (in chunks)
UPDATE products SET popularity = 0 WHERE popularity IS NULL LIMIT 10000;
# Repeat until done (or async job)

# Step 3: Add constraint (now everyone has value)
ALTER TABLE products ALTER COLUMN popularity SET NOT NULL;
```

**General pattern:**
1. Add column (nullable)
2. Backfill in background
3. Add constraint
4. Update code to use new column

---

### Concept 3: Scaling Strategies - From 1K to 1M Users

**What it is:** Different strategies for different scales.

| Scale | Bottleneck | Strategy |
|---|---|---|
| 1-10K users | Database (single machine) | Optimize queries, add indexes |
| 10-100K users | Database (more writes) | Vertical scaling (bigger machine) |
| 100K-1M users | Database (limits reached) | Horizontal (read replicas, sharding) |
| 1M+ users | Everything | Microservices, caching, CDN |

**Vertical Scaling - Single Machine:**

```
Upgrade from:
  1 CPU, 4GB RAM, 100MB/s disk
To:
  8 CPU, 64GB RAM, 1GB/s disk

Cost: 5x ($50 → $250/month)
Benefit: 5-10x throughput
Limit: Can't scale beyond best hardware
```

**Horizontal Scaling - Many Machines:**

```
Layer 1 (Load Balancer):
  Distributes requests across servers

Layer 2 (Web Servers):
  3 instances of ShopBot API
  Each handles ~300 req/sec
  Total: ~900 req/sec

Layer 3 (Database):
  Primary (writes)
  Read replicas (reads)
  Writes go to primary, reads spread across replicas

Layer 4 (Cache):
  Redis (hot products, session data)
  Reduces database load
```

---

## How It Works

### Production Flow - Order to Fulfillment

```
1. User places order (10 req/sec)
   → Load balancer routes
   → ShopBot instance 1

2. validate_session(token) - Fast (in-memory cache)

3. place_order() hits database
   → Write goes to primary
   → Replicas eventually consistent

4. Response returned (200ms)

5. Background job fulfills order
   → Separate process (doesn't block user)
   → Updates database → cache invalidated

6. User checks status (read)
   → Load balancer routes
   → ShopBot instance 2
   → Read from replica (instant)
```

---

## Common Pitfalls

### ✗ Mistake 1: No Monitoring Until Crisis

**Wrong:** Add monitoring after outage  
**Right:** Monitor from day 1 (error rates, response times)

### ✗ Mistake 2: Backfilling Without Chunks

**Wrong:** Update 1M rows at once → locks database  
**Right:** Update 10K rows, pause, repeat

### ✗ Mistake 3: Caching Without Invalidation

**Wrong:** Cache user's order status forever  
**Right:** TTL (5 min) or explicit invalidation

---

## Exercises

### Exercise 1: Deployment Checklist (5 min)

Review the checklist. Which 3 items are most critical?
- Database?
- Security?
- Performance?

### Exercise 2: Design Scaling (5 min)

Your system gets 1000x more users. How would you scale?
- Vertical first or horizontal?
- Database strategy?
- Caching?

---

## Success Criteria

- [ ] Complete production checklist
- [ ] Understand migration strategy
- [ ] Know vertical vs horizontal scaling
- [ ] Can identify production bottlenecks

**If checked → You understand production**

---

## Takeaways

**3 things:**

1. **Deployment checklist** → Database backups, HTTPS, secrets in env, rate limiting, monitoring
2. **Safe migrations** → Add nullable, backfill, add constraint (no downtime)
3. **Scaling strategy** → Vertical (bigger machine), horizontal (more machines), cache (hot data)

**Next:** Advanced Path (2 days) teaches mastery

⏱️ **Time: 90 min**
