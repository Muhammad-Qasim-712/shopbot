# Lesson 8.3: Tool Calling Loop

**Module:** 8 — Agentic Loop  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 8.1 (Agentic Loop Overview), Lesson 7.4 (Tool Execution)  
**Learning Outcomes:**
- Understand tool execution within the loop
- Know how to handle multiple tool calls
- Recognize error handling in tool execution

**Source Files:** `shopbot/agent.py` (lines 180–250)

---

## Context & Prerequisites

### Why This Matters

Tool execution is where the agent actually does work. Understanding how tools integrate into the loop (call → execute → collect results → feed back to LLM) ensures reliable agentic behavior.

### What You Should Know First

- Lesson 8.1: Agentic loop overview
- Lesson 7.4: Tool execution & dispatcher

### Where This Fits in ShopBot

Agent.py iterates tool calls within the main loop, executing each one and accumulating results.

---

## Key Concepts

### Concept 1: Tool Call Iteration Pattern

**File:** `shopbot/agent.py` (lines 180–250)

```python
def _run_agentic_loop(messages: list[dict], user_id: int) -> str:
    """Run tool-calling loop until LLM responds with text."""
    
    while True:
        # Call LLM with messages + tool definitions
        response = client.chat.completions.create(
            model=LLM_MODEL,
            max_tokens=1024,
            tools=TOOL_DEFINITIONS,
            messages=messages,
        )
        
        choice = response.choices[0]
        
        # Check finish reason
        if choice.finish_reason == "end_turn":
            # LLM responded with text (no tool calls)
            return choice.message.content
        
        elif choice.finish_reason == "tool_calls":
            # LLM called tools, execute them
            for tool_call in choice.message.tool_calls:
                tool_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)
                
                # Execute tool
                result = _dispatch_tool(tool_name, arguments, user_id)
                
                # Add result to messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result  # JSON string
                })
            
            # Continue loop (call LLM again with tool results)
```

**Key pattern:**
- Call LLM
- Check finish_reason
- If tool_calls: execute each tool, add results, loop
- If end_turn: return text

---

### Concept 2: Multiple Tool Calls in One Iteration

**Scenario:** LLM wants to check multiple things at once.

```
LLM generates:
{
  "tool_calls": [
    {"id": "call_1", "function": {"name": "check_product_price", "arguments": "{\"product_id\": 7}"}},
    {"id": "call_2", "function": {"name": "check_product_price", "arguments": "{\"product_id\": 8}"}},
    {"id": "call_3", "function": {"name": "check_product_price", "arguments": "{\"product_id\": 9}"}}
  ]
}

Agent executes all three:
1. check_product_price(7) → {"price": 99.99}
2. check_product_price(8) → {"price": 49.99}
3. check_product_price(9) → {"price": 299.99}

Messages array after:
[
  {"role": "system", ...},
  {"role": "user", "content": "Which is cheapest?"},
  {"role": "tool", "tool_call_id": "call_1", "content": "{\"price\": 99.99}"},
  {"role": "tool", "tool_call_id": "call_2", "content": "{\"price\": 49.99}"},
  {"role": "tool", "tool_call_id": "call_3", "content": "{\"price\": 299.99}"}
]

LLM (seeing all results): "Product 8 is cheapest at $49.99"
```

---

### Concept 3: Error Handling in Tool Execution

**What can go wrong:**
1. Tool doesn't exist (dispatcher error)
2. Tool validation fails (Pydantic error)
3. Tool service error (business logic error)
4. Tool execution exception (unexpected crash)

**Handling strategy:**
```python
def _dispatch_tool(tool_name, arguments, user_id):
    """Dispatch tool (error handling)."""
    
    # Check tool exists
    tool_fn = TOOLS.get(tool_name)
    if tool_fn is None:
        return json.dumps({"error": f"unknown_tool: {tool_name}"})
    
    # Execute tool (catches all exceptions)
    try:
        result = tool_fn(user_id=user_id, **arguments)
        return json.dumps(result)
    except Exception as e:
        logger.error(f"Tool {tool_name} error: {e}")
        return json.dumps({"error": "tool_execution_failed"})
```

**Key:** Never let exceptions escape. Always return JSON error dict.

---

### Concept 4: Max Iterations Safeguard

**Problem:** Loop could run forever if something goes wrong.

```python
def _run_agentic_loop(messages, user_id, max_iterations=5):
    """Run loop with safety limit."""
    
    iterations = 0
    
    while iterations < max_iterations:
        iterations += 1
        
        response = client.chat.completions.create(...)
        
        choice = response.choices[0]
        
        if choice.finish_reason == "end_turn":
            return choice.message.content
        
        elif choice.finish_reason == "tool_calls":
            # ... execute tools ...
        
        else:
            # Unknown finish_reason
            return "Error: Unexpected LLM response"
    
    # Hit max iterations
    return "I've tried too many times. Please try again with simpler request."
```

**Typical iterations per request:** 1-3  
**Max iterations:** 5 (very conservative, catches runaway loops)

---

## Hands-On: What To Do

### Exercise 1: Trace Tool Execution in Loop

**Goal:** See full tool execution flow.

**Scenario:** User asks "Which is cheaper: keyboard or mouse?"

**Expected flow:**

```
Iteration 1:
  LLM input: "Which is cheaper: keyboard or mouse?"
  LLM output: tool_calls [check_price(keyboard), check_price(mouse)]
  Agent executes:
    - check_price(keyboard) → {price: 99.99}
    - check_price(mouse) → {price: 29.99}
  Messages: [system, user_msg, tool_result_1, tool_result_2]

Iteration 2:
  LLM input: messages with both prices
  LLM output: "Mouse is cheaper at $29.99"
  Agent returns: "Mouse is cheaper at $29.99"
  
Total: 2 iterations
```

**Check Your Understanding:**
- Does LLM see tool results? (Hint: yes, in messages)
- Can loop call multiple tools at once? (Hint: yes)

---

### Exercise 2: Test Error Recovery

**Goal:** Verify loop handles tool errors gracefully.

**Steps:**

1. **Trigger invalid tool call:**
   ```python
   # LLM tries to call non-existent tool
   # (Simulate by checking _dispatch_tool response)
   
   from shopbot.agent import _dispatch_tool
   
   result = _dispatch_tool("nonexistent_tool", {}, user_id=1)
   print(f"Result: {result}")
   # Should be: {"error": "unknown_tool: nonexistent_tool"}
   ```

2. **Trigger validation error:**
   ```python
   result = _dispatch_tool("place_order", {"product_id": "bad", "quantity": 2}, user_id=1)
   print(f"Result: {result}")
   # Should be error dict (not exception)
   ```

3. **Verify loop continues:**
   ```python
   # After error, loop should append error result to messages
   # and continue (LLM retries or explains error to user)
   ```

**Check Your Understanding:**
- Does error stop loop? (Hint: no, continues)
- Is error returned to LLM? (Hint: yes, in tool result)

---

### Exercise 3: Analyze Iteration Count

**Goal:** Recognize typical iteration patterns.

**Simple query:**
```
"What's the price of product 7?"
Iteration 1: LLM calls check_product_price(7)
Iteration 2: LLM responds with price
Total: 2 iterations
```

**Complex reasoning:**
```
"Find the cheapest product I can buy with $50"
Iteration 1: LLM calls list_products()
Iteration 2: LLM analyzes prices, calls place_order()
Iteration 3: LLM confirms order
Total: 3 iterations
```

**Conversational:**
```
"Show me available products"
Iteration 1: LLM calls list_products()
Iteration 2: LLM responds with list (doesn't need more info)
Total: 2 iterations

User: "I'll take 2 keyboards"
Iteration 1: LLM calls place_order()
Iteration 2: LLM confirms order
Total: 2 iterations (separate conversation turn)
```

**Check Your Understanding:**
- What's typical iteration count? (Hint: 2-4)
- When does it exceed 5? (Hint: complex reasoning or mistakes)

---

## Takeaways

**Remember:**
- Tool call iteration: LLM proposes → agent executes → results added to messages → loop continues
- Multiple tools: LLM can call multiple tools in one iteration (agent executes all)
- Error handling: Never propagate exceptions (always return error dict)
- Max iterations: Set safety limit (prevent infinite loops)
- Typical count: 2-4 iterations per user request

**Avoid:**
- Letting exceptions escape tool execution
- Forgetting to add tool results to messages (breaks loop context)
- No max iteration limit (runaway loops)
- Synchronous timeouts on long-running tools (use async)

**Next:** [Lesson 8.4: Context Window & Token Limits](lesson_8_4.md)

---

**Meta:** Tool execution within the loop is where the agent's hands are. Get it right, and tools become natural extensions of thought.
