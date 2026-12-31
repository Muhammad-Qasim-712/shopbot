# ShopBot Advanced Crash Course: 2-Day Intensive

**Duration:** 2 days intensive  
**Time per day:** 8-10 hours (morning to evening)  
**Total time:** 16-20 hours  
**Goal:** Master source code, build production feature, optimize performance  
**Prerequisite:** Complete Beginner + Intermediate paths

---

## The 2-Day Breakdown

### DAY 1: Source Code Mastery + Feature Implementation (8-10 hours)

**Goal:** Understand every line of ShopBot, then build a real feature

```
8:00-9:00   Deep Dive: db.py - Connection management
            ├─ Connection pooling (if implemented)
            ├─ Transaction patterns (BEGIN IMMEDIATE)
            ├─ Error handling & rollback
            └─ Query execution patterns

9:00-10:00  Deep Dive: auth.py - Session validation
            ├─ Password hashing (bcrypt)
            ├─ Session token generation (UUID4)
            ├─ Validation guard pattern
            └─ Session expiry check

10:00-11:00 Deep Dive: tools.py & agent.py
            ├─ Tool definition (JSON schema)
            ├─ Pydantic validation pattern
            ├─ Tool dispatcher logic
            ├─ Agent loop message accumulation
            └─ finish_reason handling

11:00-12:00 Exercise: Complete trace
            ├─ User types message in CLI
            ├─ Message → Agent loop
            ├─ LLM decides to call tool
            ├─ Tool validation & execution
            ├─ Result added to message history
            └─ Answer returned to user

12:00-13:00 LUNCH

13:00-15:00 FEATURE: Design & Implement (2 hours)
            
            Task: Add product search feature
            
            Step 1: Database Schema (15 min)
            ├─ What tables needed?
            ├─ What columns?
            ├─ What indexes for fast search?
            └─ Write CREATE TABLE statement
            
            Step 2: Service Functions (30 min)
            ├─ search_products(query: str) -> list[dict]
            ├─ Parameterized SQL query
            ├─ Error handling
            └─ Return results
            
            Step 3: Tool Definition (15 min)
            ├─ JSON schema for search_products
            ├─ Parameters: query (string, required)
            └─ Add to TOOL_DEFINITIONS
            
            Step 4: Pydantic Validation (15 min)
            ├─ Create SearchProductsInput model
            ├─ Validate query (non-empty, max 100 chars)
            └─ Convert to service call
            
            Step 5: Test Implementation (30 min)
            ├─ Unit test: search for "widget" → finds products
            ├─ Unit test: empty query → error
            ├─ Integration test: trace agent → tool → result
            └─ Verify all tests pass

15:00-16:00 FEATURE: Integration & Testing (1 hour)
            ├─ Integrate tool into agent loop
            ├─ Test via CLI: "Find all gadgets"
            ├─ Test via Web API: POST /search with query
            ├─ Write E2E test for search workflow
            └─ Verify feature works end-to-end

16:00-17:30 FEATURE: Polish & Deployment (1.5 hours)
            ├─ Code review checklist:
            │  ├─ Parameterized queries? ✓
            │  ├─ Session validation? ✓
            │  ├─ Error handling? ✓
            │  ├─ Tests passing? ✓
            │  └─ No hardcoded secrets? ✓
            ├─ Run: mypy, flake8, pytest --cov
            ├─ Database migration
            ├─ Deploy to test environment
            └─ Verify feature works

17:30-18:00 Day 1 Retrospective
            ├─ What did you build?
            ├─ What patterns did you use?
            ├─ What surprised you?
            └─ Ready for Day 2?
```

**Success Checkpoint (End of Day 1):**
- ✅ Can read entire ShopBot codebase
- ✅ Can trace user input → LLM → tool → service → database
- ✅ Built complete feature (search products)
- ✅ Feature has tests, works end-to-end
- ✅ Ready to optimize

---

### DAY 2: Performance Optimization + Advanced Patterns (8-10 hours)

**Goal:** Make the system fast, add advanced agent reasoning

```
8:00-9:00   Performance: Measure Current State
            ├─ Profile with cProfile
            ├─ Identify slow operations
            │  ├─ Search takes 500ms?
            │  ├─ Database query slow?
            │  └─ Pydantic validation slow?
            └─ Baseline established

9:00-10:00  Performance: Optimize Search Feature
            
            Optimization 1: Add Database Index
            ├─ Create index on product name/description
            ├─ Measure before/after
            ├─ Expected: 500ms → 50ms
            
            Optimization 2: Add Caching
            ├─ Cache search results (5 min TTL)
            ├─ Only cache popular searches
            ├─ Measure cache hit rate
            ├─ Expected: 50ms → 5ms for cached
            
            Optimization 3: Query Optimization
            ├─ Only SELECT needed columns
            ├─ Add LIMIT 100 (prevent huge results)
            ├─ Use LIKE '%query%' carefully
            ├─ Measure: 50ms → 20ms

10:00-11:00 Performance: Profiling Exercise
            ├─ Run cProfile on agent loop
            ├─ Identify top 5 slow functions
            ├─ For each slow function:
            │  ├─ Why is it slow?
            │  ├─ Can we optimize?
            │  └─ Measure improvement
            └─ Document findings

11:00-12:00 Exercise: Load Testing
            ├─ Simulate 10 concurrent users
            ├─ Each user searches products
            ├─ Measure throughput (requests/sec)
            ├─ Measure latency (p50, p95, p99)
            ├─ Identify bottleneck
            └─ Expected: 50+ requests/sec

12:00-13:00 LUNCH

13:00-14:30 Advanced Patterns: Tool Chaining (1.5 hours)
            
            Goal: Multi-step reasoning
            
            Example: "Find all gadgets under $100 and show reviews"
            
            Current (single tool call):
            LLM: search_products("gadgets under $100")
            
            Advanced (tool chaining):
            LLM: I need to find gadgets then get reviews
            Tool 1: search_products("gadget") → [gadget_id=1,2,3]
            LLM: Now get reviews for those gadgets
            Tool 2: get_product_reviews(product_id=1) → [reviews...]
            Tool 2: get_product_reviews(product_id=2) → [reviews...]
            Tool 2: get_product_reviews(product_id=3) → [reviews...]
            LLM: Here are gadgets under $100 with reviews
            
            Implementation:
            ├─ Extend tool system to support sequential calls
            ├─ Modify agent loop to accumulate results
            ├─ Design message format for multi-step
            ├─ Test with search + reviews workflow
            └─ Measure performance vs. single tool

14:30-16:00 Advanced Patterns: Conditional Logic (1.5 hours)
            
            Goal: LLM decides which tool to use
            
            Example: "Show me widgets or gadgets"
            
            Agent reasoning:
            LLM: User wants widgets OR gadgets, I'll use search
            Tool: search_products("widget gadget") → [results]
            
            More complex: "Show me products by category or price"
            
            LLM: Should I use search_by_category or search_by_price?
            └─ If user says "show by category" → search_by_category
            └─ If user says "show by price" → search_by_price
            
            Implementation:
            ├─ Add conditional to tool definition
            ├─ LLM decides based on user query
            ├─ Test different conditional paths
            ├─ Verify correct tool called each time
            └─ Add fallback if LLM confused

16:00-17:30 Advanced Patterns: Fallback Strategies (1.5 hours)
            
            Goal: Graceful error handling
            
            Pattern: If primary tool fails, try alternative
            
            Example: Search fails (timeout)
            ├─ Primary: search_products() → timeout
            ├─ Fallback: get_all_products() → cache
            ├─ Return cached results
            
            Implementation:
            ├─ Wrap tool in try/except
            ├─ On error, log and try fallback
            ├─ Return best-effort result to LLM
            ├─ LLM notified ("Search failed, showing cache")
            ├─ Test failure scenarios
            └─ Verify fallback works

17:30-18:00 Day 2 Retrospective & Celebration
            ├─ Performance improvements?
            │  ├─ Search: 500ms → 20ms (25x faster)
            │  └─ Throughput: 10 → 100+ requests/sec
            ├─ Advanced patterns working?
            │  ├─ Tool chaining ✓
            │  ├─ Conditional logic ✓
            │  └─ Fallback strategies ✓
            ├─ What did you learn?
            ├─ What would you do differently?
            └─ You've mastered ShopBot! 🎉
```

**Success Checkpoint (End of Day 2):**
- ✅ Can identify and fix performance bottlenecks
- ✅ Can implement tool chaining (multi-step reasoning)
- ✅ Can implement conditional tool logic
- ✅ Can implement fallback strategies
- ✅ System is 25x faster
- ✅ Feature complete with advanced patterns

---

## The Feature You'll Build: Product Search

### Requirements (Day 1)

**Database:**
```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    price DECIMAL NOT NULL,
    stock_quantity INTEGER NOT NULL
);

CREATE INDEX idx_product_name ON products(name);
CREATE INDEX idx_product_desc ON products(description);
```

**Service Functions:**
```python
def search_products(query: str, max_results: int = 100) -> dict:
    """Search products by name or description."""
    # Parameterized query
    # Full-text search or LIKE %query%
    # Return list of matching products
    
def get_product_details(product_id: int) -> dict:
    """Get full details for a product."""
    # Return name, price, stock, description, reviews
```

**Tool Definition:**
```json
{
    "name": "search_products",
    "description": "Search for products by name or description",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "max_length": 100},
            "max_results": {"type": "integer", "minimum": 1, "maximum": 100}
        },
        "required": ["query"]
    }
}
```

**Tests:**
- Unit: Search "widget" finds widgets
- Unit: Empty query returns error
- Unit: Query with special chars handled safely
- Integration: Trace agent → search → results
- E2E: User talks to bot, gets product list
- Performance: Search returns in <100ms

### Advanced (Day 2)

**Tool Chaining:**
- search_products("gadget") → returns product_ids
- For each product_id, get_product_reviews(product_id)
- Accumulate results
- Return full picture to user

**Conditional Logic:**
- User: "Show me by price" → Use price_sort tool
- User: "Show me by category" → Use category_filter tool
- LLM decides tool based on intent

**Fallback:**
- Primary search fails → Cache results
- Cache results fail → Return empty list
- Each failure logged and monitored

---

## Success Criteria

### Day 1: Feature Complete
- [ ] Source code understood (can explain any file)
- [ ] Feature designed (schema, services, tools)
- [ ] Feature implemented (working code)
- [ ] Feature tested (unit + integration + E2E)
- [ ] Feature deployed (migration runs, tests pass)
- [ ] Code review passed (security, style, performance)

### Day 2: Production Ready
- [ ] Performance measured (baseline established)
- [ ] Optimizations applied (25x+ faster)
- [ ] Tool chaining implemented (multi-step reasoning)
- [ ] Conditional logic working (LLM chooses tool)
- [ ] Fallback strategies in place (graceful degradation)
- [ ] Load tested (handles 100+ concurrent requests)
- [ ] Monitoring in place (logs, metrics, alerts)

### Overall: Master Status
- [ ] Can read entire ShopBot codebase
- [ ] Can build feature end-to-end
- [ ] Can optimize for performance
- [ ] Can implement advanced patterns
- [ ] Can deploy safely to production
- [ ] Ready to build new systems from scratch

---

## Time Allocation

```
Day 1 (10 hours)
├─ Source code deep dive:    3 hours
├─ Complete feature trace:   1 hour
├─ Feature design:          2 hours
├─ Feature implementation:   2 hours
└─ Testing & deployment:    2 hours

Day 2 (10 hours)
├─ Performance baseline:    1 hour
├─ Performance optimization: 2 hours
├─ Load testing:           1 hour
├─ Tool chaining:          2 hours
├─ Conditional logic:      2 hours
└─ Fallback strategies:    2 hours

TOTAL: 20 hours
```

---

## What's Next

**You've completed Advanced Path when:**
- You built a complete feature (search products)
- You optimized it for performance (25x faster)
- You extended it with advanced patterns (chaining, conditionals)
- You can explain every line of code
- You understand production deployment
- You can mentor others

**Now you can:**
- Build new LLM-integrated systems from scratch
- Architect for scale (thousands of concurrent users)
- Optimize for performance (profile → bottleneck → fix)
- Teach others the patterns you've learned
- Lead technical initiatives in your team

---

**Status:** Ready for 2-day intensive mastery  
**Start:** Tomorrow morning at 8 AM  
**End:** Day 2 evening with working feature + optimizations  
**Outcome:** Master of ShopBot architecture and feature development

Let's build something real. 🚀
