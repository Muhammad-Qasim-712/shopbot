# Lesson 7.4: Tool Execution & Error Handling

**Module:** 7 — LLM Integration & Tools  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 7.3 (Tool Input Validation)  
**Learning Outcomes:**
- Understand tool dispatcher patterns
- Know how to route tool calls in agent loop
- Recognize error recovery strategies

**Source Files:** `shopbot/agent.py` (lines 250–350), `shopbot/tools.py`

---

## Context & Prerequisites

### Why This Matters

The dispatcher bridges LLM tool calls to actual functions. Clean dispatching ensures tools execute reliably and LLM gets meaningful feedback on success or failure.

### What You Should Know First

- Lesson 7.3: Tool input validation

### Where This Fits in ShopBot

Agent.py dispatches tool calls by name and injects user_id automatically.

---

## Key Concepts

### Concept 1: Tool Dispatcher Pattern

**File:** `shopbot/agent.py` (lines 250–310)

```python
def _dispatch_tool(tool_name: str, arguments: dict, user_id: int) -> str:
    """Dispatch tool call to appropriate function."""
    
    # Step 1: Map tool name to function
    tools = {
        "place_order": tools_module.place_order,
        "check_order_status": tools_module.check_order_status,
        "list_products": tools_module.list_products,
        "cancel_order": tools_module.cancel_order,
    }
    
    # Step 2: Look up tool
    tool_fn = tools.get(tool_name)
    if tool_fn is None:
        return json.dumps({"error": f"unknown_tool: {tool_name}"})
    
    # Step 3: Call tool (inject user_id)
    try:
        result = tool_fn(user_id=user_id, **arguments)
        return json.dumps(result)
    except Exception as e:
        logger.error(f"Tool {tool_name} failed: {e}")
        return json.dumps({"error": "tool_execution_failed"})
```

**Key responsibilities:**
- **Lookup:** Find function by name
- **Injection:** Add user_id (from session)
- **Execution:** Call function safely
- **Serialization:** Return JSON string
- **Error handling:** Catch exceptions, return error dict

---

### Concept 2: Error Recovery for LLM

**Pattern: Tool returns error → LLM retries**

```
User: "Buy 999 keyboards"
    ↓
LLM: place_order(product_id=7, quantity=999)
    ↓
Tool: {"success": False, "error": "insufficient_stock"}
    ↓
LLM (sees error): "I tried to buy 999 keyboards but there's not enough stock. Let me check what's available..."
    ↓
LLM: list_products()
    ↓
Tool: [{"id": 7, "name": "Keyboard", "stock": 10, "price": 99.99}]
    ↓
LLM: place_order(product_id=7, quantity=10)  # Retry with correct quantity
    ↓
User: "I found 10 keyboards in stock at $99.99 each. Placed order for 10."
```

**Key:** Tool errors are information, not failures. LLM learns and retries.

---

### Concept 3: Injecting Context (user_id)

**Problem:** Tools need to know who's calling.

```python
# ✗ WRONG: Tool requires user_id but LLM doesn't provide it
def place_order(product_id, quantity, user_id):
    # LLM calls: place_order(product_id=7, quantity=2)
    # user_id is missing!
```

**Solution: Dispatcher injects context**

```python
# ✓ RIGHT: Dispatcher provides user_id
def _dispatch_tool(tool_name, arguments, user_id):
    result = tool_fn(user_id=user_id, **arguments)
    # Now user_id is always available
```

**Benefits:**
- LLM doesn't need to provide user_id (it's implicit)
- Dispatcher enforces user context (security)
- Services always know who's making requests

---

## Hands-On: What To Do

### Exercise 1: Trace Tool Dispatch

**Goal:** Understand dispatch flow.

**Scenario:** LLM calls place_order

**Steps:**

1. **LLM generates:**
   ```json
   {
     "tool_calls": [{
       "id": "call_abc123",
       "function": {
         "name": "place_order",
         "arguments": "{\"product_id\": 7, \"quantity\": 2}"
       }
     }]
   }
   ```

2. **Agent extracts and dispatches:**
   ```python
   tool_name = "place_order"
   arguments = {"product_id": 7, "quantity": 2}
   user_id = session_result["user_id"]  # From earlier validation
   
   result_str = _dispatch_tool(tool_name, arguments, user_id)
   # Returns: '{"success": true, "order_id": 42}'
   ```

3. **Agent sends back to LLM:**
   ```python
   messages.append({
       "role": "tool",
       "tool_call_id": "call_abc123",
       "content": result_str
   })
   ```

4. **LLM reads result and responds:**
   ```
   "Order placed! Order ID: 42. You bought 2 keyboards for $199.98."
   ```

**Check Your Understanding:**
- Does dispatcher lookup tool by name? (Hint: yes)
- Does dispatcher inject user_id? (Hint: yes)
- Does dispatcher return JSON? (Hint: yes)

---

### Exercise 2: Test Error Handling

**Goal:** Verify dispatcher catches errors.

**Steps:**

1. **Call with unknown tool:**
   ```python
   from shopbot.agent import _dispatch_tool
   
   result = _dispatch_tool("unknown_tool", {}, user_id=1)
   print(f"Result: {result}")
   # {"error": "unknown_tool: unknown_tool"}
   ```

2. **Call with exception in tool:**
   ```python
   # Simulate tool that raises exception
   # (Real tools handle errors gracefully, but dispatcher catches them anyway)
   
   result = _dispatch_tool("place_order", {"product_id": "bad", "quantity": 2}, user_id=1)
   print(f"Result: {result}")
   # Should be error dict, not exception
   ```

3. **Call valid tool:**
   ```python
   result = _dispatch_tool("list_products", {}, user_id=1)
   print(f"Result: {result}")
   # Should be valid JSON with products
   ```

**Check Your Understanding:**
- Does dispatcher handle unknown tools? (Hint: yes, error dict)
- Does dispatcher crash on tool errors? (Hint: no, catches them)

---

### Exercise 3: Design Dispatcher for New Tool

**Goal:** Practice adding tools.

**Scenario:** Add "get_user_orders" tool.

**Steps:**

1. **Implement tool:**
   ```python
   # In tools.py
   def get_user_orders(user_id: int) -> dict:
       """Get all orders for user."""
       orders = _fetch_user_orders(user_id)
       return {"success": True, "orders": orders}
   ```

2. **Register in dispatcher:**
   ```python
   # In agent.py, _dispatch_tool
   tools = {
       "place_order": tools_module.place_order,
       "check_order_status": tools_module.check_order_status,
       "list_products": tools_module.list_products,
       "cancel_order": tools_module.cancel_order,
       "get_user_orders": tools_module.get_user_orders,  # ADD THIS
   }
   ```

3. **Test:**
   ```python
   result = _dispatch_tool("get_user_orders", {}, user_id=1)
   print(f"Result: {result}")
   # Should return user's orders
   ```

**Check Your Understanding:**
- Do you need to modify LLM tool definitions? (Hint: yes, separate step)
- Does dispatcher automatically work? (Hint: yes, after registration)

---

## Takeaways

**Remember:**
- Dispatcher: Routes tool calls by name
- Injection: Adds context (user_id) automatically
- Error handling: Catches exceptions, returns error dict to LLM
- JSON: Tool results are always JSON strings (for LLM)
- Recovery: LLM retries on error (tools inform, don't fail)

**Avoid:**
- Unknown tool → crash (always check tool exists)
- Exceptions propagate to LLM (catch and return error dict)
- Forgetting to inject user_id (security issue)
- Synchronous timeouts (use async for long operations)

**Next:** [Lesson 7.5: Building Custom Tools](lesson_7_5.md)

---

**Meta:** The dispatcher is the engine of the agentic loop. Get it right, and tools become a natural extension of the LLM.
