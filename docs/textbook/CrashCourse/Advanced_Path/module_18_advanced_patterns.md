# Module 18: Advanced Patterns (180 minutes)

**Module:** 18 — Advanced Agent Patterns  
**Duration:** 3 hours (180 min)  
**Difficulty:** Expert  
**Prerequisites:** Modules 0-17  
**Learning Outcomes:**
- Can implement tool chaining (multi-step reasoning)
- Can add conditional tool logic
- Can implement fallback strategies
- Can build production-grade agents

**Source Files:** shopbot/agent.py, shopbot/tools.py

---

## Pattern 1: Tool Chaining (Multi-Step Reasoning)

**Problem:** Current agent can only call one tool per turn

```
User: "Find all gadgets under $100 and show their reviews"

Current (single tool):
LLM: search_products("gadgets under $100")
│
└─ Search returns: [gadget_1, gadget_2, gadget_3]
└─ But no reviews!
└─ User: "Now show reviews"
└─ Second turn (inefficient)
```

**Solution: Tool Chaining**

```
LLM: I need to find gadgets, then get their reviews

Step 1: search_products("gadget")
├─ Returns: [product_id=1, product_id=2, product_id=3]

Step 2: get_product_reviews(product_id=1)
├─ Returns: [{"rating": 5, "comment": "Great!"}, ...]

Step 3: get_product_reviews(product_id=2)
├─ Returns: [{"rating": 4, "comment": "Good"}, ...]

Step 4: get_product_reviews(product_id=3)
├─ Returns: [{"rating": 5, "comment": "Excellent"}, ...]

LLM: Here are gadgets with reviews...
```

### Implementation

**Step 1: Add `get_product_reviews` tool**

```python
def get_product_reviews(product_id: int) -> dict:
    """Get reviews for a product."""
    if not isinstance(product_id, int) or product_id < 1:
        return {"success": False, "error": "invalid product_id"}
    
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.execute(
            "SELECT rating, comment, created_at FROM reviews WHERE product_id = ? ORDER BY created_at DESC",
            (product_id,)
        )
        reviews = [
            {"rating": row[0], "comment": row[1], "date": row[2]}
            for row in cursor.fetchall()
        ]
        return {"success": True, "reviews": reviews}
    finally:
        conn.close()

# Add to TOOL_DEFINITIONS
{
    "name": "get_product_reviews",
    "description": "Get reviews for a product",
    "parameters": {
        "type": "object",
        "properties": {
            "product_id": {"type": "integer", "minimum": 1}
        },
        "required": ["product_id"]
    }
}
```

**Step 2: Agent loop already supports chaining**

The agent loop naturally chains tools:
```python
# Current agent.py already does this!
while True:
    response = client.chat.completions.create(...)
    
    if finish_reason == "tool_calls":
        for tool_call in choice.message.tool_calls:
            # Execute tool
            result = dispatch_tool(tool_call.function.name, args)
            # Add result to messages
            messages.append({"role": "tool", "content": result})
    else:
        # Done, return answer
        break
```

**Why it works:**
- LLM sees all previous tool results
- LLM can decide to call another tool based on results
- Process repeats until LLM is satisfied

### Test Tool Chaining

```python
def test_tool_chaining(agent_client):
    """Test multi-step: search then get reviews."""
    response = agent_client.chat("Find gadgets and show their reviews")
    
    # Should contain:
    # 1. Search results (gadget names, prices)
    # 2. Reviews (ratings, comments)
    assert "gadget" in response.lower()
    assert ("review" in response.lower() or "rating" in response.lower())
    
    # Verify it took multiple turns
    # (Tool chaining should show multiple tool calls in logs)
```

---

## Pattern 2: Conditional Tool Logic

**Problem:** LLM always uses search, but different queries need different tools

```
User: "Show me products by price"
LLM: Calls search_products (generic)
│
└─ Should have called: search_by_price (specialized)

User: "Group products by category"
LLM: Calls search_products (generic)
│
└─ Should have called: get_products_by_category (specialized)
```

**Solution: Multiple tools, LLM chooses**

### Step 1: Add Specialized Search Tools

```python
def search_products(query: str, max_results: int = 10) -> dict:
    """Generic search by keyword."""
    # Current implementation
    pass

def search_by_price(min_price: float, max_price: float) -> dict:
    """Search products within price range."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.execute(
            "SELECT id, name, price FROM products WHERE price BETWEEN ? AND ? ORDER BY price",
            (min_price, max_price)
        )
        products = [{"id": row[0], "name": row[1], "price": row[2]} for row in cursor.fetchall()]
        return {"success": True, "products": products}
    finally:
        conn.close()

def get_products_by_category(category: str) -> dict:
    """Get products in a category."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.execute(
            "SELECT id, name, price FROM products WHERE category = ? ORDER BY name",
            (category,)
        )
        products = [{"id": row[0], "name": row[1], "price": row[2]} for row in cursor.fetchall()]
        return {"success": True, "products": products, "category": category}
    finally:
        conn.close()
```

### Step 2: Add Tools to Definitions

```python
TOOL_DEFINITIONS = [
    # Generic search
    {
        "name": "search_products",
        "description": "Search products by keyword or phrase",
        "parameters": {...}
    },
    # Specialized: Price search
    {
        "name": "search_by_price",
        "description": "Find products within a price range",
        "parameters": {
            "type": "object",
            "properties": {
                "min_price": {"type": "number", "minimum": 0},
                "max_price": {"type": "number", "minimum": 0}
            },
            "required": ["min_price", "max_price"]
        }
    },
    # Specialized: Category search
    {
        "name": "get_products_by_category",
        "description": "Get all products in a category",
        "parameters": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "enum": ["electronics", "clothing", "books", "toys"]}
            },
            "required": ["category"]
        }
    }
]
```

### Step 3: LLM Decides Which Tool

```
User: "Show me products under $50"
LLM sees: search_products, search_by_price, get_products_by_category
LLM reasons: "User wants price range, should use search_by_price"
LLM calls: search_by_price(min_price=0, max_price=50)

User: "Show me toys"
LLM reasons: "User wants category, should use get_products_by_category"
LLM calls: get_products_by_category(category="toys")

User: "Find something blue"
LLM reasons: "User wants keyword search, should use search_products"
LLM calls: search_products(query="blue")
```

### Test Conditional Logic

```python
def test_conditional_tool_selection(agent_client):
    """Test LLM chooses correct tool based on query."""
    
    # Test 1: Price query
    response1 = agent_client.chat("Show me products under $50")
    # Should use search_by_price (not generic search)
    
    # Test 2: Category query
    response2 = agent_client.chat("Show me toys")
    # Should use get_products_by_category
    
    # Test 3: Keyword query
    response3 = agent_client.chat("Find something blue")
    # Should use search_products
    
    # Log which tool was called for each
    print("Price query used:", extract_tool_used(response1))
    print("Category query used:", extract_tool_used(response2))
    print("Keyword query used:", extract_tool_used(response3))
```

---

## Pattern 3: Fallback Strategies

**Problem:** Tool calls can fail (timeout, database error, etc.)

```
User: "Find gadgets"

Normal flow:
search_products("gadget")
│
├─ SUCCESS: Returns results
└─ FAILURE: Database timeout, returns error
   └─ User: "Sorry, search failed"
   └─ User frustration

Better: Fallback to alternate approach
```

**Solution: Try primary, fallback to alternate**

### Step 1: Primary + Fallback Strategy

```python
def search_products_with_fallback(query: str, max_results: int = 10) -> dict:
    """Search with fallback to cache on failure."""
    
    # Try primary: Live database search
    try:
        result = search_products(query, max_results)
        if result["success"]:
            return result  # Success!
    except Exception as e:
        print(f"Primary search failed: {e}")
    
    # Fallback 1: Return cached results
    cached = get_cached_search_results(query)
    if cached:
        return {"success": True, "products": cached, "source": "cache"}
    
    # Fallback 2: Return popular products
    popular = get_popular_products(limit=max_results)
    return {"success": True, "products": popular, "source": "popular_fallback"}
```

### Step 2: Communicate Fallback to LLM

```python
# Tool result includes source
{
    "success": True,
    "products": [{"id": 1, "name": "Gadget"}],
    "source": "live_database"  # or "cache" or "popular_fallback"
}

# LLM sees source and can communicate:
# "Here are gadgets (from cache, live search temporarily unavailable)"
# vs
# "Here are popular products (specific search unavailable)"
```

### Step 3: Retry Logic

```python
def dispatch_tool_with_retry(tool_name: str, arguments: dict, max_retries: int = 3) -> dict:
    """Execute tool with retry logic."""
    
    for attempt in range(1, max_retries + 1):
        try:
            result = dispatch_tool(tool_name, arguments)
            if result["success"]:
                return result
        except Exception as e:
            print(f"Attempt {attempt} failed: {e}")
            
            if attempt < max_retries:
                time.sleep(0.5 * attempt)  # Exponential backoff
                continue
            else:
                # All retries failed, use fallback
                return fallback_result(tool_name, arguments)
    
    return {"success": False, "error": "all retries failed"}
```

### Test Fallback Strategies

```python
def test_search_fallback_on_failure(agent_client, mock_db_timeout):
    """Test fallback when primary search fails."""
    
    # Simulate database timeout
    with mock_db_timeout():
        response = agent_client.chat("Find gadgets")
    
    # Should still return results (from cache or fallback)
    assert "gadget" in response.lower() or "popular" in response.lower() or "cache" in response.lower()
    assert "error" not in response.lower()  # Graceful, not error

def test_retry_with_backoff(agent_client, flaky_database):
    """Test retry logic with exponential backoff."""
    # Flaky DB: fails first attempt, succeeds second
    response = agent_client.chat("Find gadgets")
    # Should eventually succeed via retry
```

---

## Combining All Patterns

**Advanced Flow:**

```
User: "Find electronic gadgets under $100 and show their reviews"

LLM reasoning:
"This is complex. Let me:
1. Use search_by_price for electronics under $100
2. Then get reviews for each product"

Step 1: Conditional logic
├─ LLM sees: search_products, search_by_price, get_products_by_category
├─ Chooses: search_by_price (most specific)
├─ Calls: search_by_price(min_price=0, max_price=100)

Step 2: Tool chaining
├─ Results: [product_id=1, product_id=2, product_id=3]
├─ LLM decides to get reviews for top product
├─ Calls: get_product_reviews(product_id=1)
├─ Calls: get_product_reviews(product_id=2)
├─ Calls: get_product_reviews(product_id=3)

Step 3: Fallback (if any tool fails)
├─ If get_product_reviews times out
├─ Fallback: Return cached reviews
├─ Or: Skip reviews, just show prices

Result: Complete answer in one interaction
```

---

## Exercises

### Exercise 1: Design Tool Chain (60 min)

Feature: "Search, compare prices, recommend"

Tool chain:
1. search_products(query)
2. get_prices(product_id) - multiple vendors
3. calculate_best_deal()
4. place_order(best_option)

Show execution order and message history.

### Exercise 2: Implement Fallback (60 min)

Tool: modify_order

Fallbacks:
1. Order doesn't exist → suggest searching
2. Already shipped → suggest return instead
3. DB error → queue for retry

---

## Success Criteria

- [ ] Implement 3+ tool chains
- [ ] Add conditional logic to 2+ tools
- [ ] Implement 3 fallback strategies
- [ ] E2E test all patterns
- [ ] Explain multi-step LLM reasoning

**If checked → You master production agents**

---

## Takeaways

**3 things:**

1. **Tool chaining** → LLM reads tool results in message history. Enables multi-step reasoning.
2. **Conditional logic** → Tools check state (pending vs shipped). Guards prevent invalid transitions.
3. **Fallback strategies** → Primary fails? Try alternative. DB error? Queue for retry.

---

## 🎉 Mastery Complete

You've finished all 18 modules (94-111 hours):

**Beginner Path:** Architecture, database, auth, testing  
**Intermediate Path:** Stack, config, production, scaling  
**Advanced Path:** Codebase, features, performance, patterns

**You can now:**
- Understand ShopBot end-to-end
- Build production features safely
- Optimize for performance (25x speedup)
- Deploy with zero downtime
- Build advanced agent patterns
- Architect new systems

⏱️ **Time: 180 min** | **Total: 94-111 hours**

🎓 **You're a system architect.**
