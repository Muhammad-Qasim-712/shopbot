# Lesson 8.1: Agentic Loop Overview

**Module:** 8 — Agentic Loop  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 7.1 (Tool System Overview), Lesson 2.3 (Third-Party Libraries)  
**Learning Outcomes:**
- Understand the agentic loop structure
- Know how the LLM interacts with tools iteratively
- Recognize the loop termination conditions

**Source Files:** `shopbot/agent.py` (lines 100–250), `CLAUDE.md` (Section 3.2)

---

## Context & Prerequisites

### Why This Matters

The agentic loop is where everything comes together. Understanding how messages flow, tools execute, and results feed back to the LLM helps you debug issues and extend the system.

### What You Should Know First

- Lesson 7.1: Tool system overview
- Lesson 2.3: Third-party libraries (openai SDK)

### Where This Fits in ShopBot

Agent.py implements the agentic loop. It's the orchestration layer between the LLM and business logic.

---

## Key Concepts

### Concept 1: Loop Lifecycle

**Flow:**
```
1. User input arrives
   ↓
2. Initialize messages array with system prompt + user message
   ↓
3. Call LLM API with messages + tool definitions
   ↓
4. LLM responds with either:
   a) Tool calls (continue loop)
   b) Text response (end loop)
   ↓
5. If tool calls: Execute each tool, collect results
   ↓
6. Append tool results to messages
   ↓
7. Go back to step 3 (call LLM again with updated messages)
   ↓
8. Repeat until LLM responds with text (no tool calls)
   ↓
9. Return text response to user
```

---

### Concept 2: The Loop Implementation

**File:** `shopbot/agent.py` (lines 100–180)

```python
def process_message(user_message: str, session_token: str) -> dict[str, Any]:
    """Process user message through agentic loop."""
    
    # Step 1: Validate session
    session_result = validate_session(session_token)
    if not session_result["success"]:
        return {"success": False, "error": "invalid_session"}
    
    user_id = session_result["user_id"]
    
    # Step 2: Initialize messages (system prompt + conversation history)
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT  # Instructions for LLM
        },
        # ... load conversation history ...
        {
            "role": "user",
            "content": user_message
        }
    ]
    
    # Step 3: Loop until LLM responds with text
    while True:
        # Call LLM
        response = client.chat.completions.create(
            model=LLM_MODEL,
            max_tokens=1024,
            tools=TOOL_DEFINITIONS,
            messages=messages,
        )
        
        choice = response.choices[0]
        
        # Step 4: Check finish reason
        if choice.finish_reason == "tool_calls":
            # Step 5: Execute tools
            for tool_call in choice.message.tool_calls:
                tool_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)
                
                # Dispatch tool
                result = _dispatch_tool(tool_name, arguments, user_id)
                
                # Step 6: Append result to messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })
            
            # Step 7: Continue loop (call LLM again)
        
        else:
            # Step 8: LLM responded with text (finish_reason == "end_turn")
            final_text = choice.message.content
            
            # Step 9: Persist conversation history
            _persist_history(session_token, messages)
            
            return {
                "success": True,
                "response": final_text
            }
```

---

### Concept 3: Loop Termination

**Conditions to stop:**
- LLM responds with text (finish_reason == "end_turn")
- Max iterations reached (prevent infinite loops)
- Error occurs (exception handling)

**Conditions to continue:**
- LLM calls tools (finish_reason == "tool_calls")
- Still within iteration limit

---

### Concept 4: System Prompt Guides LLM

**File:** `shopbot/agent.py` (lines 1–50)

```python
SYSTEM_PROMPT = """
You are ShopBot, an AI shopping assistant.

Your capabilities:
- Browse products using list_products()
- Place orders using place_order()
- Check order status using check_order_status()
- Cancel orders using cancel_order()

Guidelines:
- Always confirm before taking actions
- Be helpful and polite
- If unsure, ask for clarification
- Use tools to get information before making decisions

Available tools will be provided for each conversation.
"""
```

**Role of system prompt:**
- Tells LLM what it is (ShopBot, shopping assistant)
- Lists available capabilities (tools)
- Provides behavioral guidelines
- Sets tone and expectations

---

## Hands-On: What To Do

### Exercise 1: Trace One Complete Loop

**Goal:** Understand entire loop cycle.

**Scenario:** User says "Buy 2 keyboards"

**Expected loop:**

```
Iteration 1:
  User: "Buy 2 keyboards"
  LLM sees: SYSTEM_PROMPT + user message + tool definitions
  LLM decides: "I need to find keyboards first"
  LLM calls: list_products()
  
Iteration 2:
  Agent executes: list_products() → returns product list
  LLM sees: previous messages + tool result
  LLM decides: "Found keyboards (product_id=7). Let me check stock."
  LLM calls: place_order(product_id=7, quantity=2)
  
Iteration 3:
  Agent executes: place_order() → returns order_id
  LLM sees: previous messages + order result
  LLM decides: "Order placed successfully"
  LLM responds: "Order placed! You bought 2 keyboards for $199.98"
  
Loop terminates: LLM responded with text
```

**Check Your Understanding:**
- Does loop always terminate? (Hint: yes, when LLM responds with text)
- Can loop call multiple tools in one iteration? (Hint: yes, but one at a time in ShopBot's design)

---

### Exercise 2: Understand Message Accumulation

**Goal:** See how messages grow during loop.

**Steps:**

1. **Initial state:**
   ```python
   messages = [
       {"role": "system", "content": SYSTEM_PROMPT},
       {"role": "user", "content": "Buy 2 keyboards"}
   ]
   # 2 messages
   ```

2. **After iteration 1 (list_products):**
   ```python
   messages.append({"role": "tool", "tool_call_id": "...", "content": "[products...]"})
   # 3 messages now
   ```

3. **After iteration 2 (place_order):**
   ```python
   messages.append({"role": "tool", "tool_call_id": "...", "content": "{order_id: 42}"})
   # 4 messages now
   ```

4. **LLM sees all history:**
   ```
   Message 1: System prompt (context)
   Message 2: User input (goal)
   Message 3: list_products result (tool output)
   Message 4: place_order result (tool output)
   ```

**Check Your Understanding:**
- Does LLM context grow? (Hint: yes, accumulates)
- Can LLM see tool results? (Hint: yes, in messages array)

---

### Exercise 3: Identify Loop vs. Non-Loop Scenarios

**Goal:** Recognize when loop is needed.

**Scenario 1: Simple query**
```
User: "What's the price of product 7?"
Iteration 1: LLM calls check_product_price(7)
Iteration 2: LLM responds with price
Total iterations: 2 (minimal)
```

**Scenario 2: Complex decision**
```
User: "Buy 2 of the cheapest product"
Iteration 1: LLM calls list_products()
Iteration 2: LLM calls place_order()
Iteration 3: LLM responds with confirmation
Total iterations: 3
```

**Scenario 3: Conversational**
```
User: "I want to cancel my last order"
Iteration 1: LLM calls get_user_orders()
Iteration 2: LLM asks: "You have 3 orders. Which one to cancel?"
Total iterations: 2 (loop doesn't help; user input needed)
```

**Check Your Understanding:**
- Does every interaction need loop? (Hint: no, simple queries might not call tools)
- Can loop handle complex reasoning? (Hint: yes, iteratively)

---

## Takeaways

**Remember:**
- Loop: LLM call → tool execution → result → LLM call (repeat)
- Termination: Stops when LLM responds with text (no tool calls)
- Messages: Accumulate, LLM sees full history
- System prompt: Guides LLM behavior and capabilities
- Iterations: Typically 1-5 per user interaction

**Avoid:**
- Infinite loops (set max iterations, catch exceptions)
- Losing context (persist messages)
- Trusting LLM without tools (always validate)
- Complex logic in system prompt (keep it simple)

**Next:** [Lesson 8.2: Message History & Context Management](lesson_8_2.md)

---

**Meta:** The agentic loop is where autonomy lives. Get the loop right, and the LLM becomes a reliable agent. Get it wrong, and you get chaos.
