# Module 16: Building Features End-to-End (240 minutes)

**Module:** 16 — Feature Implementation  
**Duration:** 4 hours (240 min)  
**Difficulty:** Expert  
**Prerequisites:** Modules 0-15  
**Learning Outcomes:**
- Can implement features end-to-end
- Can follow the layered architecture throughout
- Can build and test production features

**Source Files:** All shopbot/*.py, tests/test_*.py

---

## Core Concepts

### Concept 1: Feature Development Process - BDUF (Bottom-Up Design First)

**What it is:** Design from database up to CLI to ensure consistency.

**Feature:** Product search with filters

**Process:**

```
1. DATABASE (Layer 2)
   ├─ Design schema
   │  CREATE TABLE products_search (
   │    id INTEGER PRIMARY KEY,
   │    product_id INTEGER,
   │    name TEXT,
   │    category TEXT,
   │    indexed_at TIMESTAMP
   │  )
   │  CREATE INDEX idx_name ON products_search(name)
   │  CREATE INDEX idx_category ON products_search(category)
   └─ Write db.py helpers:
      - search_products(query, category)

2. SERVICE LAYER (Layer 3b)
   ├─ Design business logic
   │  def search_products_service(query, category, user_id, ...)
   ├─ Validate inputs (Pydantic)
   │  - query: 1-100 chars
   │  - category: valid enum
   ├─ Implement business rules
   │  - Paginate results (max 50)
   │  - Filter by user preferences
   └─ Test with mocks (no DB)

3. TOOL LAYER (Layer 3a)
   ├─ Define JSON schema for tool
   │  {
   │    "name": "search_products",
   │    "parameters": {
   │      "query": {"type": "string"},
   │      "category": {"type": "string"}
   │    }
   │  }
   ├─ Create wrapper
   │  def search_products_tool(query, category, token)
   ├─ Validate session
   ├─ Call service_layer
   └─ Test with integration tests

4. AGENT (Layer 4)
   ├─ No changes needed (already routes to tools)
   ├─ LLM learns new tool from TOOL_DEFINITIONS
   └─ Trace agentic loop in tests

5. CLI/API (Layer 5)
   ├─ CLI: No direct change (agent handles it)
   ├─ API: POST /search with query, category
   └─ Test E2E

6. VERIFY
   ├─ Full stack test (E2E)
   ├─ Load test (100 req/sec)
   ├─ Security review
   └─ Deploy
```

---

### Concept 2: Test-Driven Development - Write Tests First

**What it is:** Write test for feature before implementing.

```python
# tests/test_search.py (WRITE FIRST)
def test_search_products_success():
    result = search_products_service(
        query="widget",
        category="tools",
        user_id=1,
        fetch_fn=mock_fetch
    )
    assert result["success"] is True
    assert len(result["products"]) > 0

def test_search_products_invalid_query_too_long():
    result = search_products_service(
        query="x" * 101,  # > 100 chars
        category="tools",
        user_id=1
    )
    assert result["success"] is False
    assert "too long" in result["error"]

# NOW IMPLEMENT to make tests pass
# tools.py
def search_products_service(query, category, user_id, fetch_fn):
    if len(query) > 100:
        return {"success": False, "error": "query too long"}
    # ... implement ...
```

---

### Concept 3: Progressive Feature Rollout - Zero Downtime

**What it is:** Deploy features gradually, monitor, rollback if needed.

```
Day 1 (0% traffic):
  Deploy feature to staging
  Run full test suite
  Manual QA testing

Day 2 (5% traffic):
  Route 5% of real users to new feature
  Monitor: errors, latency, crashes
  Alert if issues

Day 3 (25% traffic):
  Increase to 25% of users
  Continue monitoring

Day 4 (100% traffic):
  All users get feature
  Keep monitoring for 1 week

Rollback (anytime):
  Route back to old version
  Investigate issue
  Fix and redeploy
```

---

## How It Works

### Building Search Feature - Complete Example

```python
# 1. DATABASE - shopbot/db.py
def init_search_index():
    conn = get_connection()
    conn.execute("CREATE FULLTEXT INDEX idx_product_search ON products(name, category)")
    conn.commit()

# 2. SERVICE - shopbot/tools.py
def search_products_service(query, category, user_id, page=1, limit=50, fetch_fn=None):
    # Validate
    if not query or len(query) > 100:
        return {"success": False, "error": "query length 1-100"}
    
    # Fetch results
    results = fetch_fn(query, category, limit=limit, offset=(page-1)*limit)
    
    return {"success": True, "products": results, "count": len(results)}

# 3. TOOL - shopbot/tools.py
TOOL_DEFINITIONS.append({
    "type": "function",
    "function": {
        "name": "search_products",
        "description": "Search for products by name or category",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search term"},
                "category": {"type": "string", "description": "Product category"}
            }
        }
    }
})

def search_products_tool(query, category, token):
    session = validate_session(token)
    if not session:
        return {"success": False, "error": "unauthorized"}
    
    result = search_products_service(query, category, user_id=session["user_id"])
    return result

# 4. TEST - tests/test_search.py
def test_search_widgets():
    result = search_products_service("widget", "tools", user_id=1, fetch_fn=mock_fetch)
    assert result["success"]
    assert len(result["products"]) >= 0
```

---

## Exercises

### Exercise 1: Design a Feature (60 min)

Feature: "Product recommendations based on order history"

Design:
1. Database schema changes
2. Service logic (pure Python)
3. Tool definition (JSON schema)
4. API endpoint (if needed)
5. Tests (unit + integration + E2E)

### Exercise 2: Implement Feature (120 min)

Pick a small feature. Implement start-to-finish following BDUF pattern.

---

## Success Criteria

- [ ] Design feature with BDUF pattern
- [ ] Write tests before implementation
- [ ] Implement all 5 layers
- [ ] Full E2E test passes
- [ ] Can explain progressive rollout

**If checked → You can build production features**

---

## Takeaways

**3 things:**

1. **BDUF** → Start at database, work up to CLI. Ensures consistency.
2. **TDD** → Write test first. Implementation follows.
3. **Progressive rollout** → Deploy to 5% users, monitor, increase gradually, rollback if needed.

⏱️ **Time: 240 min**
