# Lesson 7.1: Tool System Overview

**Module:** 7 — LLM Integration & Tools  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 6.5 (Error Handling in Services), Lesson 2.3 (Third-Party Libraries)  
**Learning Outcomes:**
- Understand how LLM tool calling works
- Know ShopBot's tool architecture
- Recognize the tool → service → data flow

**Source Files:** `shopbot/tools.py`, `shopbot/agent.py`, `CLAUDE.md` (Section 3.3)

---

## Context & Prerequisites

### Why This Matters

LLM tool calling lets the AI call functions to take actions (place orders, check status). Understanding the tool system architecture prevents security holes (validate LLM output!) and enables easy feature addition.

### What You Should Know First

- Lesson 6.5: Error handling in services
- Lesson 2.3: Third-party libraries (openai SDK)

### Where This Fits in ShopBot

Tools bridge the LLM and business logic. LLM proposes tool calls → validate input → delegate to service → return result.

---

## Key Concepts

### Concept 1: Tool Calling Flow

**Sequence:**
```
1. User: "Buy 2 keyboards"
   ↓
2. LLM receives prompt + tool definitions
   ↓
3. LLM generates: {"tool_calls": [{"function": {"name": "place_order", "arguments": "{\"product_id\": 7, \"quantity\": 2}"}}]}
   ↓
4. App validates arguments (JSON → Pydantic)
   ↓
5. App calls service: place_order(product_id=7, quantity=2, user_id=...)
   ↓
6. Service returns: {"success": True, "order_id": 42}
   ↓
7. App sends result back to LLM
   ↓
8. LLM generates: "Order placed! You bought 2 keyboards for $..."
   ↓
9. User sees response
```

---

### Concept 2: Tool Definitions (JSON Schema)

**File:** `shopbot/tools.py` (lines 1–50)

```python
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "place_order",
            "description": "Place an order for a product",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "integer",
                        "description": "Product ID to order"
                    },
                    "quantity": {
                        "type": "integer",
                        "description": "Number of units",
                        "minimum": 1
                    },
                },
                "required": ["product_id", "quantity"],
            },
        },
    },
    # ... more tools ...
]
```

**Key elements:**
- `name`: Function name (LLM calls by name)
- `description`: What function does (LLM reads this)
- `parameters`: Expected input structure (JSON Schema)
- `required`: Which fields are mandatory

---

### Concept 3: Tool → Service Mapping

**File:** `shopbot/tools.py` (lines 80–110)

```python
def place_order(product_id: int, quantity: int, user_id: int) -> dict:
    """Place an order (LLM tool wrapper)."""
    # Step 1: Validate input (via Pydantic)
    try:
        input_data = OrderInput(product_id=product_id, quantity=quantity)
    except ValidationError as e:
        return {"success": False, "error": "validation_error", "details": str(e)}
    
    # Step 2: Delegate to service (service handles business logic)
    return _place_order(user_id, input_data.product_id, input_data.quantity)
```

**Pattern:**
- Tool: Validates LLM input
- Service: Executes business logic
- Tool returns: Same structure as service (dict)

---

### Concept 4: Dispatcher (agent.py)

**File:** `shopbot/agent.py` (lines 250–280)

```python
def _dispatch_tool(tool_name: str, arguments: dict, user_id: int) -> str:
    """Dispatch tool call to appropriate function."""
    
    # Map tool name to function
    tools = {
        "place_order": tools.place_order,
        "check_order_status": tools.check_order_status,
        "list_products": tools.list_products,
        # ... more tools ...
    }
    
    # Get function
    tool_fn = tools.get(tool_name)
    if tool_fn is None:
        return json.dumps({"error": f"unknown_tool: {tool_name}"})
    
    # Call function with user_id injected
    try:
        result = tool_fn(user_id=user_id, **arguments)
        return json.dumps(result)
    except Exception as e:
        logger.error(f"Tool error: {e}")
        return json.dumps({"error": "tool_execution_failed"})
```

**Responsibilities:**
- Find tool by name
- Inject user_id (from session)
- Call tool function
- Catch exceptions
- Return JSON response

---

## Hands-On: What To Do

### Exercise 1: Understand Tool Definition Structure

**Goal:** See how LLM reads tool definitions.

**Steps:**

1. **View tool definitions:**
   ```python
   from shopbot.tools import TOOL_DEFINITIONS
   import json
   
   # Print first tool
   tool = TOOL_DEFINITIONS[0]
   print(json.dumps(tool, indent=2))
   ```

2. **Observe:**
   - Tool name (what LLM sees)
   - Description (LLM reads to understand what tool does)
   - Parameters (constraints on input)

3. **LLM perspective:**
   ```
   LLM reads: "place_order: Place an order for a product"
   LLM sees: "product_id: integer (required), quantity: integer >= 1 (required)"
   LLM decides: "I'll call place_order with product_id=7, quantity=2"
   ```

**Check Your Understanding:**
- Can LLM call undefined tools? (Hint: no, only defined ones)
- What happens if LLM sends wrong type? (Hint: validation error)

---

### Exercise 2: Trace Tool Call Flow

**Goal:** Follow a request end-to-end.

**Scenario:** User: "Buy 2 keyboards"

**Steps:**

1. **LLM receives prompt:**
   ```
   System: You're ShopBot. Tools available: [place_order, ...]
   User: Buy 2 keyboards
   ```

2. **LLM generates response:**
   ```json
   {
     "tool_calls": [{
       "id": "call_123",
       "function": {
         "name": "place_order",
         "arguments": "{\"product_id\": 7, \"quantity\": 2}"
       }
     }]
   }
   ```

3. **Agent dispatches:**
   ```python
   tool_name = "place_order"
   arguments = {"product_id": 7, "quantity": 2}
   
   result = dispatch_tool(tool_name, arguments, user_id=1)
   # Returns: {"success": True, "order_id": 42}
   ```

4. **Agent sends back to LLM:**
   ```
   [{"role": "tool", "tool_call_id": "call_123", "content": "{\"success\": true, \"order_id\": 42}"}]
   ```

5. **LLM responds to user:**
   ```
   "Order placed! You bought 2 keyboards for $199.98"
   ```

**Check Your Understanding:**
- Does LLM control tool calls? (Hint: yes, via tool_calls in response)
- Does app validate LLM input? (Hint: yes, in tool wrapper)

---

### Exercise 3: Design New Tool

**Goal:** Practice tool thinking.

**Scenario:** Add "search_products" tool.

**Tool definition (JSON Schema):**
```json
{
  "type": "function",
  "function": {
    "name": "search_products",
    "description": "Search for products by name",
    "parameters": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "Search query (e.g., 'keyboard', 'monitor')"
        },
        "max_results": {
          "type": "integer",
          "description": "Maximum results to return",
          "minimum": 1,
          "maximum": 50
        }
      },
      "required": ["query"]
    }
  }
}
```

**Tool wrapper:**
```python
def search_products(query: str, max_results: int = 10, user_id: int = None) -> dict:
    """Search products (LLM tool wrapper)."""
    try:
        input_data = SearchInput(query=query, max_results=max_results)
    except ValidationError as e:
        return {"error": "validation_error"}
    
    # Delegate to service
    return _search_products(input_data.query, input_data.max_results)
```

**Check Your Understanding:**
- What does JSON Schema define? (Hint: structure LLM must follow)
- What does tool wrapper do? (Hint: validate, then delegate)

---

## Takeaways

**Remember:**
- Tool calling: LLM proposes function calls
- Tool definition: JSON Schema tells LLM what tools exist
- Tool wrapper: Validates input, delegates to service
- Dispatcher: Routes tool calls to functions
- Never trust LLM output: Always validate at tool boundary

**Avoid:**
- Calling services directly from LLM (no validation layer)
- Undefined tools (LLM can't call what you don't define)
- Exposing internal logic in descriptions (keep descriptions simple)

**Next:** [Lesson 7.2: Defining Tool Functions & JSON Schema](lesson_7_2.md)

---

**Meta:** Tool calling is how an LLM interacts with your app. The tool system is the boundary where trust ends—validate everything.
