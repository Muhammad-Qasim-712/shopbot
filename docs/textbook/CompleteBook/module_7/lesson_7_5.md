# Lesson 7.5: Building Custom Tools

**Module:** 7 — LLM Integration & Tools  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 7.1-7.4 (All prior LLM/Tools lessons)  
**Learning Outcomes:**
- Understand end-to-end tool development workflow
- Know how to add new tools to ShopBot
- Recognize best practices for tool design

**Source Files:** `shopbot/tools.py`, `shopbot/models.py`, `shopbot/orders.py`, `shopbot/agent.py`

---

## Context & Prerequisites

### Why This Matters

Adding tools is how you extend LLM capabilities. Understanding the full workflow (define → validate → implement → register) ensures consistency and prevents bugs.

### What You Should Know First

- Lessons 7.1-7.4: Tool system, definitions, validation, execution

### Where This Fits in ShopBot

Every feature ShopBot offers (orders, products, status checks) is a tool. Understanding how to add tools lets you extend the system indefinitely.

---

## Key Concepts

### Concept 1: End-to-End Tool Development Workflow

**Step 1: Define JSON Schema (what LLM can send)**
```json
{
  "type": "function",
  "function": {
    "name": "submit_feedback",
    "description": "Submit feedback about a product you ordered",
    "parameters": {
      "type": "object",
      "properties": {
        "order_id": {"type": "integer", "description": "Your order ID"},
        "rating": {"type": "integer", "minimum": 1, "maximum": 5},
        "comment": {"type": "string", "description": "Your feedback (optional)"}
      },
      "required": ["order_id", "rating"]
    }
  }
}
```

**Step 2: Create Pydantic model (validation)**
```python
class FeedbackInput(BaseModel):
    order_id: int
    rating: int
    
    @validator('rating')
    def rating_valid(cls, v):
        if not 1 <= v <= 5:
            raise ValueError('rating must be 1-5')
        return v
```

**Step 3: Implement service function**
```python
# orders.py
def submit_feedback(order_id: int, rating: int, comment: str = None, conn=None) -> dict:
    """Submit feedback on order."""
    # Business logic: check order exists, user owns it, etc.
    pass
```

**Step 4: Create tool wrapper**
```python
# tools.py
def submit_feedback(order_id: int, rating: int, comment: str = "", user_id: int = None) -> dict:
    """Submit feedback (tool wrapper)."""
    try:
        input_data = FeedbackInput(order_id=order_id, rating=rating)
    except ValidationError as e:
        return {"error": "validation_error"}
    return _submit_feedback(user_id, input_data.order_id, input_data.rating, comment)
```

**Step 5: Register in dispatcher**
```python
# agent.py
tools = {
    # ... existing tools ...
    "submit_feedback": tools_module.submit_feedback,
}
```

**Step 6: Add to LLM tool definitions**
```python
# agent.py
TOOL_DEFINITIONS = [
    # ... existing tools ...
    {
        "type": "function",
        "function": {
            "name": "submit_feedback",
            "description": "Submit feedback about a product you ordered",
            "parameters": { ... }
        }
    }
]
```

---

### Concept 2: Best Practices

**Keep tool responsibilities small:**
- ✓ place_order: Create order
- ✓ check_order_status: Get order info
- ✗ do_everything: Place, track, cancel, feedback (too broad!)

**Clear descriptions guide LLM:**
- ✓ "Check the status of an order you placed"
- ✗ "Get info"

**Consistent error messages:**
- ✓ "invalid_product_id", "insufficient_stock", "order_not_found"
- ✗ "bad", "error", "oops"

**Always validate LLM input:**
- ✓ Tool has try-except-ValidationError
- ✗ Tool assumes LLM sends correct types

---

### Concept 3: Common Tool Types

**Query tools (read-only, safe):**
```python
def list_products() -> dict:
    """List all products (safe, no side effects)."""
    return {"products": fetch_all_products()}

def check_order_status(order_id: int, user_id: int) -> dict:
    """Check status of order (read-only)."""
    order = fetch_order(order_id)
    return {"order": order}
```

**Action tools (write, require validation):**
```python
def place_order(product_id: int, quantity: int, user_id: int) -> dict:
    """Place order (write, requires validation)."""
    # Check stock, deduct inventory, create order
    pass

def cancel_order(order_id: int, user_id: int) -> dict:
    """Cancel order (write, state transition)."""
    # Check order status, refund inventory, mark cancelled
    pass
```

**Best practice:** Query tools first, action tools after validation.

---

## Hands-On: What To Do

### Exercise 1: Add Simple Query Tool

**Goal:** Implement a new read-only tool end-to-end.

**Scenario:** Add "get_total_orders" tool (show user how many orders they've placed).

**Steps:**

1. **Define JSON Schema (in tools.py, TOOL_DEFINITIONS):**
   ```python
   {
       "type": "function",
       "function": {
           "name": "get_total_orders",
           "description": "Get total number of orders you've placed",
           "parameters": {
               "type": "object",
               "properties": {},
               "required": []
           }
       }
   }
   ```

2. **Create Pydantic model (models.py):**
   ```python
   class NoInput(BaseModel):
       """No input required."""
       pass
   ```

3. **Implement service (orders.py):**
   ```python
   def get_user_order_count(user_id: int, conn=None) -> dict:
       owned_conn = conn is None
       if conn is None:
           conn = get_connection()
       try:
           count = conn.execute(
               "SELECT COUNT(*) as count FROM orders WHERE user_id = ?",
               (user_id,)
           ).fetchone()["count"]
           return {"success": True, "total_orders": count}
       finally:
           if owned_conn:
               conn.close()
   ```

4. **Create tool wrapper (tools.py):**
   ```python
   def get_total_orders(user_id: int = None) -> dict:
       """Get total orders (tool wrapper)."""
       try:
           # No input to validate, call service directly
           return _get_user_order_count(user_id)
       except Exception as e:
           return {"error": "fetch_failed"}
   ```

5. **Register in dispatcher (agent.py):**
   ```python
   tools = {
       # ...
       "get_total_orders": tools_module.get_total_orders,
   }
   ```

6. **Test:**
   ```python
   from shopbot.agent import _dispatch_tool
   result = _dispatch_tool("get_total_orders", {}, user_id=1)
   print(f"Result: {result}")  # {"success": True, "total_orders": N}
   ```

**Check Your Understanding:**
- Is validation needed for no-input tool? (Hint: less critical, but yes)
- Does dispatcher inject user_id? (Hint: yes, automatically)

---

### Exercise 2: Audit Existing Tools

**Goal:** Verify all tools follow best practices.

**Checklist for each tool:**

```python
# 1. JSON Schema defined?
TOOL_DEFINITIONS = [...check place_order...]

# 2. Pydantic model for validation?
OrderInput = BaseModel(...)

# 3. Service implementation?
_place_order() in orders.py

# 4. Tool wrapper with validation?
def place_order(...) with try-except-ValidationError

# 5. Registered in dispatcher?
tools = {"place_order": tools_module.place_order, ...}

# 6. Clear error messages?
return {"error": "insufficient_stock"}  # Not just "error"

# 7. User context injected?
Dispatcher passes user_id automatically
```

**Run this checklist for 3 tools and verify all pass.**

---

### Exercise 3: Design Tool for New Feature

**Goal:** Practice tool thinking from scratch.

**Scenario:** Add "get_product_reviews" tool (show reviews for a product).

**Design:**

1. **JSON Schema:**
   ```json
   {
     "name": "get_product_reviews",
     "description": "Get customer reviews for a product",
     "parameters": {
       "type": "object",
       "properties": {
         "product_id": {"type": "integer", "minimum": 1},
         "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5}
       },
       "required": ["product_id"]
     }
   }
   ```

2. **Pydantic model:**
   ```python
   class ProductReviewsInput(BaseModel):
       product_id: int
       limit: int = 5
       
       @validator('product_id')
       def product_id_valid(cls, v):
           if v < 1:
               raise ValueError('product_id must be >= 1')
           return v
   ```

3. **Service implementation:**
   ```python
   def get_product_reviews(product_id: int, limit: int = 5) -> dict:
       reviews = fetch_reviews(product_id, limit)
       if not reviews:
           return {"error": "product_not_found"}
       return {"success": True, "reviews": reviews}
   ```

4. **Tool wrapper:**
   ```python
   def get_product_reviews(product_id: int, limit: int = 5, user_id: int = None) -> dict:
       try:
           data = ProductReviewsInput(product_id=product_id, limit=limit)
       except ValidationError as e:
           return {"error": "validation_error"}
       return _get_product_reviews(data.product_id, data.limit)
   ```

---

## Takeaways

**Remember:**
- Workflow: Schema → Pydantic → Service → Tool wrapper → Dispatcher
- Schema: Guides LLM on what parameters to send
- Validation: Catches LLM mistakes before they propagate
- Service: Contains business logic
- Tool wrapper: Validates, then delegates
- Dispatcher: Routes by name, injects context
- Testing: Verify all 6 steps are complete

**Avoid:**
- Skipping JSON schema (LLM won't know tool exists)
- Skipping validation (garbage in, garbage out)
- Mixing validation + business logic in one function (separation!)
- Forgetting to register in dispatcher (tool won't be callable)
- Unclear error messages (LLM can't learn from vague errors)

**Next:** [Lesson 8.1: Agentic Loop Overview](../module_8/lesson_8_1.md) (Module 8)

---

**Meta:** Tool development is a workflow, not an afterthought. Follow all 6 steps consistently, and new tools become as natural as existing ones.

---

## Module 7 Complete ✅

You now understand:
- ✓ Tool system overview (flow, architecture)
- ✓ Defining tool functions & JSON Schema (guiding LLM)
- ✓ Tool input validation with Pydantic (catching mistakes)
- ✓ Tool execution & error handling (dispatcher pattern)
- ✓ Building custom tools (end-to-end workflow)

**Ready for:** Module 8 (Agentic Loop) or any other module
