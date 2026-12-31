# Lesson 14.2: Scaling Patterns

**Module:** 14 — Production & Scaling  
**Difficulty:** Advanced  
**Time:** 20 minutes  
**Prerequisites:** Lesson 14.1 (Moving to Production), Lesson 4.2 (Connection Pooling)  
**Learning Outcomes:**
- Understand when scaling is needed
- Know vertical vs. horizontal scaling
- Recognize bottlenecks (CPU, memory, I/O)
- Apply caching and connection pooling

**Source Files:** `shopbot/db.py`, `shopbot/config.py`, `shopbot/agent.py`

---

## Context & Prerequisites

### Why This Matters

Your code works fine for 10 users. At 1000 users, everything breaks. Scaling is about anticipating and preventing bottlenecks. Measuring first prevents wasting effort on non-problems.

### What You Should Know First

- Lesson 14.1: Production deployment
- Lesson 4.2: Connection pooling

### Where This Fits in ShopBot

ShopBot is educational (single-user). Production scaling applies these patterns.

---

## Key Concepts

### Concept 1: Measure Before Optimizing

**Wrong approach (optimize blindly):**
```
"Let's cache everything!"
"Let's use Redis!"
"Let's add more servers!"

→ Wasted effort on non-bottleneck
→ Added complexity, no benefit
```

**Right approach (measure first):**
```bash
# 1. Run load test: 100 users, 10 requests each
locust -f locustfile.py --users 100 --spawn-rate 5 --run-time 5m

# 2. Find bottleneck:
#    - CPU at 95%? → Code is slow
#    - Memory at 95%? → Memory leak or caching issue
#    - Disk I/O at 95%? → Database queries too slow

# 3. Optimize that bottleneck only
```

---

### Concept 2: Vertical vs. Horizontal Scaling

**Vertical (bigger machine):**
```
Easier:
- No code changes
- No distributed coordination
- Tests still work same way

Harder:
- Eventually hits ceiling (can't buy bigger machine)
- Expensive (each server costs more)
- Single point of failure (one big server down = all down)
```

**Horizontal (more machines):**
```
Easier:
- No single point of failure
- Cost-effective (many cheap servers < few big ones)
- Can grow infinitely

Harder:
- Requires code changes (state sharing, coordination)
- Tests become complex (concurrent issues)
- Operational complexity (load balancer, monitoring)
```

**ShopBot scaling path:**
1. Single machine (dev → 100 users)
2. Vertical: Bigger machine + connection pooling (100 → 1K users)
3. Horizontal: Multiple machines + database replication (1K+ users)

---

### Concept 3: Connection Pooling

**File:** `shopbot/db.py` (lines 40-50)

**Without pooling (new connection per request):**
```python
def place_order(...):
    conn = sqlite3.connect(DB_PATH)  # ← Create new connection
    # ... do work ...
    conn.close()  # ← Destroy connection

# With 100 concurrent users:
# 100 connections opened/closed per second → slow, resource leak
```

**With pooling (reuse connections):**
```python
from threading import Lock

_connection_pool = []
_pool_lock = Lock()
MAX_POOL_SIZE = 10

def get_connection():
    """Get connection from pool, or create new one."""
    with _pool_lock:
        if _connection_pool:
            return _connection_pool.pop()
        return sqlite3.connect(DB_PATH)

def return_connection(conn):
    """Return connection to pool for reuse."""
    with _pool_lock:
        if len(_connection_pool) < MAX_POOL_SIZE:
            _connection_pool.append(conn)
        else:
            conn.close()

# Usage
def place_order(...):
    conn = get_connection()
    try:
        # ... do work ...
    finally:
        return_connection(conn)

# With pooling:
# Connections reused → 10x faster, no resource leak
```

---

### Concept 4: Caching

**When caching helps:**
```
Product catalog (changes rarely):
- Without cache: Every request queries database
- With cache: Load once, reuse for hours

Session validation (happens frequently):
- Without cache: Every request queries database
- With cache: Cache session token → validity, expiry

User info (rarely changes):
- Without cache: Every request queries database
- With cache: Cache after first lookup
```

**When caching hurts:**
```
Shopping cart (user-specific, changes frequently):
- Caching would return stale cart
- Cost of invalidation > benefit

Real-time inventory (changes with every order):
- Cache invalidation complex (all caches must update)
- Database is source of truth anyway
```

**Simple in-memory cache:**
```python
from datetime import datetime, timedelta

_cache = {}
_cache_ttl = {}
CACHE_TTL_SECONDS = 3600

def get_user_cached(user_id: int) -> Optional[dict]:
    """Get user, with in-memory caching."""
    now = datetime.now()
    
    # Check cache
    if user_id in _cache:
        if now < _cache_ttl[user_id]:
            return _cache[user_id]  # Cache hit
        else:
            del _cache[user_id]  # Cache expired
    
    # Cache miss, query database
    user = fetch_user_by_id(user_id)
    if user:
        _cache[user_id] = user
        _cache_ttl[user_id] = now + timedelta(seconds=CACHE_TTL_SECONDS)
    
    return user
```

---

### Concept 5: Database Optimization

**Indexes prevent full table scans:**
```python
# Without index: SELECT * FROM orders WHERE user_id = 1
# → Scans all 1M rows, finds matching 10 rows → SLOW

# With index: CREATE INDEX idx_orders_user_id ON orders(user_id)
# → Uses index to find matching rows directly → FAST

# Cost: Index takes disk space, slows writes (must update index)
# Benefit: Reads are much faster
```

**Read replicas reduce database load:**
```
Single database:
- All reads and writes to one machine
- At high load, queries queue

With read replica:
- Writes to primary database
- Reads from replica (copy of primary)
- Replicas are read-only
- Multiple replicas for different queries
- At high load, distribute reads across replicas
```

---

## Hands-On: What To Do

### Exercise 1: Profile Code to Find Bottleneck

**Goal:** Measure before optimizing.

**Steps:**

```python
import cProfile
import pstats

# Profile agent loop
cProfile.run('agent_loop(messages)', 'output.prof')

# Analyze results
stats = pstats.Stats('output.prof')
stats.sort_stats('cumulative')
stats.print_stats(10)  # Top 10 slowest functions

# Output:
# Function                      Calls  Cumulative
# openai.ChatCompletion.create   10    5.2s
# sqlite3.execute                500   0.8s
# json.loads                     1000  0.3s

# → LLM API call is bottleneck (5.2s / 6.3s total)
# → Optimize LLM latency, not database
```

**Check Your Understanding:**
- What's the bottleneck? (Hint: LLM API call)
- Where to optimize? (Hint: LLM latency or caching)

---

### Exercise 2: Add Connection Pooling

**Goal:** Reuse database connections.

**Steps:**

```python
# shopbot/db.py (from Lesson 4.2)
from threading import Lock
from typing import Optional

_pool: list = []
_lock = Lock()
MAX_POOL_SIZE = 10

def get_connection() -> sqlite3.Connection:
    """Get connection from pool or create new."""
    with _lock:
        if _pool:
            return _pool.pop()
    return sqlite3.connect(str(DB_PATH), timeout=30)

def release_connection(conn: sqlite3.Connection) -> None:
    """Return connection to pool."""
    with _lock:
        if len(_pool) < MAX_POOL_SIZE:
            _pool.append(conn)
        else:
            conn.close()

# Update all code to use release_connection in finally block
def place_order(...) -> dict:
    conn = get_connection()
    try:
        # ... do work ...
        return success
    except Exception as e:
        return error
    finally:
        release_connection(conn)
```

**Check Your Understanding:**
- What does pooling do? (Hint: reuses connections)
- How much faster? (Hint: ~2-5x faster, less overhead)

---

### Exercise 3: Add Simple Cache

**Goal:** Speed up frequent lookups.

**Steps:**

```python
# shopbot/cache.py (new file)
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

class CacheEntry:
    def __init__(self, value: Any, ttl_seconds: int):
        self.value = value
        self.expires_at = datetime.now() + timedelta(seconds=ttl_seconds)
    
    def is_expired(self) -> bool:
        return datetime.now() > self.expires_at

_product_cache: Dict[int, CacheEntry] = {}

def get_product_cached(product_id: int) -> Optional[dict]:
    """Get product with caching (TTL: 1 hour)."""
    if product_id in _product_cache:
        entry = _product_cache[product_id]
        if not entry.is_expired():
            return entry.value  # Cache hit
        del _product_cache[product_id]  # Expired
    
    # Cache miss
    product = fetch_product_by_id(product_id)
    if product:
        _product_cache[product_id] = CacheEntry(product, ttl_seconds=3600)
    
    return product
```

**Check Your Understanding:**
- When is caching safe? (Hint: read-only, infrequent changes)
- When is it unsafe? (Hint: frequently changing data)

---

## Takeaways

**Remember:**
- Measure first, optimize later
- Connection pooling: ~2-5x faster
- Caching: Only for stable data
- Indexes: Speed up reads, slow down writes
- Vertical scaling first, horizontal when needed

**Avoid:**
- Over-optimizing (optimize what matters)
- Premature optimization (90/10 rule: 10% code is bottleneck)
- Caching everything (defeats purpose)
- Ignoring trade-offs (faster = more memory/complexity)

---

**Meta:** Scaling is about doing the right thing first. Measure, optimize, repeat.

---

## Module 14 Complete ✅

You now understand:
- ✓ Moving from dev to production
- ✓ Environment parity and secrets management
- ✓ Monitoring and rollback strategies
- ✓ Scaling patterns and bottleneck identification

---

## 🎓 TEXTBOOK COMPLETE ✅

**All 15 Modules, 63 Lessons — 100% Written**

### Journey Summary

| Module | Topic | Lessons | Status |
|--------|-------|---------|--------|
| **0** | Foundations | 7 | ✅ |
| **1** | Architecture | 5 | ✅ |
| **2** | Technology Stack | 4 | ✅ |
| **3** | Configuration | 3 | ✅ |
| **4** | Database Layer | 8 | ✅ |
| **5** | Authentication | 6 | ✅ |
| **6** | Business Logic | 5 | ✅ |
| **7** | LLM Integration | 5 | ✅ |
| **8** | Agentic Loop | 4 | ✅ |
| **9** | User Interfaces | 4 | ✅ |
| **10** | Design Patterns | 5 | ✅ |
| **11** | Security | 4 | ✅ |
| **12** | Testing | 5 | ✅ |
| **13** | Debugging | 4 | ✅ |
| **14** | Production | 2 | ✅ |
| | **TOTAL** | **63** | **✅ COMPLETE** |

### Reading Path

**For Beginners:** Start with Module 0-3 (Foundations & Setup)  
**For Intermediate:** Continue with Modules 4-9 (Core Features)  
**For Advanced:** End with Modules 10-14 (Patterns & Production)

**Time estimate:** 40-60 hours to complete all lessons

Thank you for building this with me! 🚀
