# Module 7-8: Tools & Agent Loop (90 minutes)

**Module:** 7-8 — LLM Integration & Agentic Loop  
**Duration:** 90 minutes (9 lessons compressed)  
**Difficulty:** Intermediate  
**Prerequisites:** Module 0-6 (all prior modules)  
**Learning Outcomes:**
- Can define tool functions with JSON schema
- Can validate LLM input with Pydantic models
- Can implement a tool dispatcher
- Can build and trace an agentic loop
- Can handle multi-step reasoning with message history

**Source Files:** `shopbot/tools.py` (lines 1-300), `shopbot/agent.py` (lines 1-250), CLAUDE.md (Section 3.2-3.3)

---

## Core Concepts

### Concept 1: Tool Definition - JSON Schema Tells LLM What Exists

**What it is:** A tool definition is JSON schema that describes what functions the LLM can call—their names, parameters, and descriptions.

**Why it matters:** The LLM reads tool definitions to understand what it can do. Without clear definitions, the LLM makes up tools or calls with wrong parameters.

**Real Code:**

```python
# File: shopbot/tools.py (lines 10-50)
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "place_order",
            "description": "Place an order for a product. Checks stock availability, prevents overselling.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "integer",
                        "description": "ID of product to order"
                    },
                    "quantity": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 1000,
                        "description": "Number of units"
                    }
                },
                "required": ["product_id", "quantity"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_order_status",
            "description": "Check status of an order",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "integer",
                        "description": "Order ID to check"
                    }
                },
                "required": ["order_id"]
            }
        }
    }
]
```

**Key Points:**
- `name`: Function name (LLM calls this exactly)
- `description`: What function does (LLM reads to decide when to use)
- `parameters`: What input required (LLM provides values)
- `required`: Which fields are mandatory

---

### Concept 2: Pydantic Validation - Validate Before Execution

**What it is:** Pydantic models define Python data types. OpenRouter validates LLM output against the model before your code sees it.

**Why it matters:** Prevents invalid data from reaching your service. LLM might send wrong types (string instead of int), Pydantic catches it.

**Real Code:**

```python
# File: shopbot/tools.py (lines 55-90)
from pydantic import BaseModel, Field

class PlaceOrderInput(BaseModel):
    """Validated input for place_order tool."""
    product_id: int = Field(..., gt=0, description="Product ID must be positive")
    quantity: int = Field(..., gt=0, le=1000, description="Qty between 1-1000")

class CheckOrderStatusInput(BaseModel):
    """Validated input for check_order_status tool."""
    order_id: int = Field(..., gt=0, description="Order ID must be positive")

# Usage:
def place_order_wrapper(product_id: int, quantity: int, token: str) -> dict:
    """Wrapper: validates input, calls service."""
    try:
        # Pydantic validates automatically
        input_data = PlaceOrderInput(product_id=product_id, quantity=quantity)
    except ValidationError as e:
        return {"success": False, "error": f"invalid input: {e}"}
    
    # Input is guaranteed valid
    session = validate_session(token)
    if not session:
        return {"success": False, "error": "unauthorized"}
    
    # Call service with validated data
    return place_order_service(
        user_id=session["user_id"],
        product_id=input_data.product_id,
        quantity=input_data.quantity
    )
```

**Key Points:**
- Pydantic enforces types (int, str, etc.)
- Pydantic enforces constraints (gt=0, le=1000)
- Validation happens BEFORE service execution
- Invalid input caught early, returns error dict

---

### Concept 3: Agentic Loop - Message History & Tool Dispatch

**What it is:** The agentic loop is a while loop that sends messages to LLM, processes tool calls, accumulates results, and continues until LLM says "done."

**Why it matters:** The loop enables multi-step reasoning. LLM can use multiple tools in sequence, each seeing previous results.

**Real Code:**

```python
# File: shopbot/agent.py (lines 10-150)
import json
from openai import OpenAI

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"]
)

def run_agent(user_token: str, user_input: str) -> str:
    """Run agent loop: accumulate messages, dispatch tools."""
    
    # Validate session first
    session = validate_session(user_token)
    if not session:
        return "Error: Invalid session"
    
    user_id = session["user_id"]
    
    # Initialize message history
    messages = [
        {
            "role": "user",
            "content": user_input
        }
    ]
    
    # Loop until LLM says it's done
    while True:
        # Call LLM with tool definitions
        response = client.chat.completions.create(
            model="openai/gpt-4o",
            messages=messages,
            tools=TOOL_DEFINITIONS,  # LLM sees available tools
            max_tokens=1024
        )
        
        choice = response.choices[0]
        
        # Check what LLM wants to do
        if choice.finish_reason == "tool_calls":
            # LLM decided to use a tool
            for tool_call in choice.message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)
                
                # Execute tool with user_id (validated)
                result = dispatch_tool(tool_name, tool_args, user_id=user_id)
                
                # Add LLM response to history
                messages.append({
                    "role": "assistant",
                    "content": choice.message.content
                })
                
                # Add tool result to history
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result)
                })
        
        else:
            # finish_reason == "end_turn" or similar
            # LLM done, return its response
            return choice.message.content


def dispatch_tool(tool_name: str, arguments: dict, user_id: int) -> dict:
    """Route tool calls to correct functions."""
    
    if tool_name == "place_order":
        return place_order_wrapper(
            product_id=arguments["product_id"],
            quantity=arguments["quantity"],
            user_id=user_id
        )
    
    elif tool_name == "check_order_status":
        return check_order_status_wrapper(
            order_id=arguments["order_id"],
            user_id=user_id
        )
    
    else:
        return {"success": False, "error": f"unknown tool: {tool_name}"}
```

**Key Points:**
- `messages` array accumulates conversation
- LLM sees all previous tool results (context)
- `finish_reason == "tool_calls"` → dispatch tools
- `finish_reason == "end_turn"` → LLM done, return response
- Tool results added to messages (LLM reads them next turn)

---

## How It Works in ShopBot

### Pattern 1: Multi-Step Order Flow

**Scenario:** User asks "How much are widgets and can I order 5?"

```
messages = [{"role": "user", "content": "How much are widgets and can I order 5?"}]

Turn 1:
  LLM reads: "I need to check widget price, then place order"
  Calls: get_product(product_id=1) → {"name": "Widget", "price": 29.99}
  Calls: place_order(product_id=1, quantity=5) → {"success": True, "order_id": 42}
  messages.append({"role": "tool", "content": tool results})

Turn 2:
  LLM reads: "User asked for price and order"
  LLM reads: "Widget is $29.99, order #42 placed"
  LLM responds: "Widgets cost $29.99. Your order #42 for 5 widgets is confirmed!"
  finish_reason = "end_turn" → exit loop

Return: "Widgets cost $29.99. Your order #42 for 5 widgets is confirmed!"
```

---

## Common Pitfalls to Avoid

### ✗ Mistake 1: Not Including Tool Results in Message History

**What happens:**
- When: You call tool but don't add result to messages
- Result: LLM can't read the result, makes decisions blindly
- Why: Message history is LLM's only context

**The wrong way:**
```python
# WRONG - Tool result not added to messages
for tool_call in response.choices[0].message.tool_calls:
    result = dispatch_tool(tool_call.function.name, args, user_id)
    # ← Missing: messages.append({"role": "tool", "content": result})

# Next iteration, LLM doesn't know tool result
# LLM makes decisions without information
```

**The right way:**
```python
# RIGHT - Tool result added to messages
for tool_call in response.choices[0].message.tool_calls:
    result = dispatch_tool(tool_call.function.name, args, user_id)
    # Add result to history
    messages.append({
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(result)
    })

# Next iteration, LLM sees result, can reason based on it
```

**Why it matters:** Without results in history, LLM is operating on stale information.

---

### ✗ Mistake 2: Not Validating Session in Tool Wrappers

**What happens:**
- When: Tool wrapper doesn't check session
- Result: Attacker can call tools without logging in
- Why: No guard on tool execution

**The wrong way:**
```python
# WRONG - No session validation
def place_order_wrapper(product_id, quantity, token):
    # ← Missing validation!
    return place_order_service(user_id=1, ...)  # ← Hardcoded user_id!
    # Attacker can call this without token
```

**The right way:**
```python
# RIGHT - Validate session first
def place_order_wrapper(product_id, quantity, token):
    session = validate_session(token)
    if not session:
        return {"success": False, "error": "unauthorized"}
    
    user_id = session["user_id"]  # ← From validated session
    return place_order_service(user_id=user_id, ...)
```

**Why it matters:** Session validation is your authorization check.

---

### ✗ Mistake 3: Not Handling Invalid JSON from LLM

**What happens:**
- When: json.loads() fails (LLM sent malformed JSON)
- Result: Exception propagates, crashes loop
- Why: LLM might make mistakes

**The wrong way:**
```python
# WRONG - No error handling
tool_args = json.loads(tool_call.function.arguments)  # ← Can throw
result = dispatch_tool(tool_name, tool_args, user_id)
```

**The right way:**
```python
# RIGHT - Handle JSON errors
try:
    tool_args = json.loads(tool_call.function.arguments)
except json.JSONDecodeError:
    result = {"success": False, "error": "invalid arguments"}
else:
    result = dispatch_tool(tool_name, tool_args, user_id)

# Add result to messages and continue
messages.append({"role": "tool", "content": json.dumps(result)})
```

**Why it matters:** Resilience—loop continues even if LLM makes mistakes.

---

## Hands-On Exercises

### Exercise 1: Create a Tool Definition (5 minutes)

**Goal:** Learn JSON schema

**Task:**
1. Design a new tool: `search_products(query: str, max_results: int = 10) -> list`
2. Write the JSON schema for it
3. Include: name, description, parameters, required fields

**Expected schema:**
```json
{
  "type": "function",
  "function": {
    "name": "search_products",
    "description": "Search products by name or keyword",
    "parameters": {
      "type": "object",
      "properties": {
        "query": {"type": "string", "description": "Search term"},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 100}
      },
      "required": ["query"]
    }
  }
}
```

---

### Exercise 2: Trace an Agentic Loop (5 minutes)

**Goal:** Understand message accumulation

**Task:**
1. Write pseudocode for user query: "Show me cheap widgets under $50"
2. Show what gets added to messages array at each step
3. Show what LLM sees at each iteration

**Expected trace:**
```
Turn 1:
  messages = [{"role": "user", "content": "Show me cheap widgets under $50"}]
  LLM thinks: Use search_products
  Tool call: search_products(query="widget", max_results=10)
  Result: [Widget1 $29.99, Widget2 $45.00, ...]
  messages.append({"role": "tool", "content": json.dumps(result)})

Turn 2:
  messages = [user msg, tool result]
  LLM thinks: All cheap widgets shown
  Response: "Here are widgets under $50: ..."
  finish_reason = "end_turn" → exit
```

---

## Success Criteria

After this module, you should be able to:

- [ ] Define tools with JSON schema
- [ ] Validate tool input with Pydantic
- [ ] Implement a tool dispatcher
- [ ] Trace agentic loop (message history)
- [ ] Handle multi-step reasoning

**If you can check all boxes → You understand the tool system.**

---

## Takeaways

**Remember these 3 things:**

1. **Tools are JSON schema + Python function** → LLM reads schema, calls function, gets result dict

2. **Message history is LLM's context** → Each tool result goes into messages array. LLM reads entire history to reason about next step.

3. **Dispatcher routes tool names to functions** → Mapping from "place_order" (string LLM uses) to place_order_wrapper (actual Python function)

**Next modules build on:** Module 9 (Interfaces) - same tools work for CLI and Web

⏱️ **Time: 90 min**
