# Module 17: Performance Optimization (180 minutes)

**Module:** 17 — Performance Optimization  
**Duration:** 3 hours (180 min)  
**Difficulty:** Expert  
**Prerequisites:** Modules 0-16  
**Learning Outcomes:**
- Can profile code to find bottlenecks
- Can optimize queries (N+1, indexes)
- Can implement caching strategies
- Can achieve 25x speedup

**Source Files:** All shopbot/*.py, profiling tools

---

## Core Concepts

### Concept 1: Profiling Before Optimization - Measure First

**What it is:** Find actual bottleneck before guessing.

```python
import cProfile
import pstats

# Profile order placement
cProfile.run('place_order(user_id=1, product_id=1, qty=3)', 'stats')

# Analyze
stats = pstats.Stats('stats')
stats.sort_stats('cumulative').print_stats(10)

# Output:
#   ncalls  tottime  cumtime  function
#   1000    50.0     100.0    place_order
#   1000    45.0     45.0     db.execute (database!)
#   1000    3.0      3.0      validate_session
#   1000    2.0      2.0      pydantic validation

# ← Database is the bottleneck! (45/100 = 45%)
```

**Three ways to measure:**
1. **cProfile** - Function timing
2. **Query analysis** - SQL EXPLAIN PLAN
3. **Load testing** - Real traffic simulation

---

### Concept 2: Common Bottlenecks & Fixes - 25x Speedup

**What it is:** Identifying and fixing slowness.

| Problem | Cause | Fix | Speedup |
|---|---|---|---|
| **N+1 queries** | Fetch order, then for each, fetch items (1+100 queries) | Batch load (1 query) | 100x |
| **Missing indexes** | SELECT * WHERE created_at > X scans full table | Add index | 10-100x |
| **No caching** | Fetch popular product 1000x/sec from DB | Cache in Redis (5ms → 1ms) | 5x |
| **Connection overhead** | New connection per request (handshake) | Connection pooling | 2x |
| **Serialization** | Convert large results to JSON repeatedly | Cache JSON string | 3x |

---

### Concept 3: Caching Strategy - TTL & Invalidation

**What it is:** Cache frequently accessed data.

```python
# WITHOUT caching:
def get_product(product_id):
    conn = sqlite3.connect(DB_PATH)
    result = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    return result.fetchone()
# Each call: ~5ms (database round trip)

# WITH caching (Redis):
import redis
cache = redis.Redis(host='localhost', port=6379, db=0)

def get_product(product_id):
    # Check cache first
    cached = cache.get(f"product:{product_id}")
    if cached:
        return json.loads(cached)  # 1ms
    
    # Cache miss, fetch from DB
    conn = sqlite3.connect(DB_PATH)
    result = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    product = result.fetchone()
    
    # Store in cache (5 min TTL)
    cache.setex(f"product:{product_id}", 300, json.dumps(product))
    return product  # 5ms first time, 1ms on cache hit

# Average: (1 cache hit + 1 cache miss) / 100 requests = ~1.05ms (5x faster!)
```

---

## How It Works

### 25x Speedup Case Study - Order Status

**Before (Slow):**

```python
def get_order_status(order_id):
    conn = sqlite3.connect(DB_PATH)
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    
    # N+1: For each order item, fetch product
    items = conn.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    products = []
    for item in items:
        product = conn.execute("SELECT * FROM products WHERE id = ?", (item.product_id,)).fetchone()
        products.append(product)
    
    return {"order": order, "products": products}
    # Time: 1 main query + 10 item queries + 10 product queries = 21 queries = 100ms
```

**After (Fast - 25x):**

```python
def get_order_status(order_id):
    # Check cache first
    cached = cache.get(f"order_status:{order_id}")
    if cached:
        return json.loads(cached)  # 1ms
    
    conn = sqlite3.connect(DB_PATH)
    
    # 1 query: Get order
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    
    # 1 query: Get all items (batch)
    items = conn.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    
    # 1 query: Get all products (batch)
    product_ids = [item.product_id for item in items]
    placeholders = ",".join("?" * len(product_ids))
    products = conn.execute(f"SELECT * FROM products WHERE id IN ({placeholders})", product_ids).fetchall()
    
    result = {"order": order, "products": products}
    
    # Cache for 1 minute
    cache.setex(f"order_status:{order_id}", 60, json.dumps(result))
    return result
    # Time: 3 queries = 15ms (first time), 1ms (cached) = 6.7x on average
```

---

## Exercises

### Exercise 1: Profile and Optimize (60 min)

1. Write a slow function (intentionally N+1)
2. Profile with cProfile
3. Optimize (batch queries)
4. Verify speedup

### Exercise 2: Implement Caching (60 min)

1. Set up Redis locally
2. Add caching to search_products
3. Measure cache hit rate
4. Measure response time (with/without cache)

---

## Success Criteria

- [ ] Can use cProfile to measure
- [ ] Can identify N+1 queries
- [ ] Can optimize with indexes
- [ ] Can implement caching (Redis)
- [ ] Can measure speedup

**If checked → You can optimize performance**

---

## Takeaways

**3 things:**

1. **Measure first** → cProfile, query analysis, load testing. Don't guess bottlenecks.
2. **Fix common problems** → N+1 (batch load), missing indexes, no caching
3. **Cache strategically** → TTL-based (5 min), event-based invalidation, always fallback to DB

⏱️ **Time: 180 min**
