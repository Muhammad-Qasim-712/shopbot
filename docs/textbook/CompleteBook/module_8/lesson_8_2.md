# Lesson 8.2: Message History & Context Management

**Module:** 8 — Agentic Loop  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 8.1 (Agentic Loop Overview)  
**Learning Outcomes:**
- Understand conversation history persistence
- Know how to manage message state across sessions
- Recognize context truncation strategies

**Source Files:** `shopbot/agent.py` (lines 300–400), `shopbot/main.py`

---

## Context & Prerequisites

### Why This Matters

Conversation history enables multi-turn interactions. Users can reference prior messages ("what did I order last?"). Understanding how to persist and load history ensures consistent behavior across sessions.

### What You Should Know First

- Lesson 8.1: Agentic loop overview

### Where This Fits in ShopBot

Agent.py loads history at start of session, appends to it during loop, persists at end.

---

## Key Concepts

### Concept 1: Conversation History Flow

**File:** `shopbot/agent.py` (lines 140–200)

```python
def process_message(user_message: str, session_token: str) -> dict:
    """Process message with conversation history."""
    
    # Step 1: Validate session
    session_result = validate_session(session_token)
    user_id = session_result["user_id"]
    
    # Step 2: LOAD history from file
    history = _load_history(session_token)
    # history is list of prior messages: [{"role": "user", "content": "..."}, ...]
    
    # Step 3: Build messages array (system + history + new message)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,  # Unpack prior messages
        {"role": "user", "content": user_message}
    ]
    
    # Step 4: Run agentic loop (messages grow with tool results)
    while True:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            tools=TOOL_DEFINITIONS,
        )
        
        # ... loop body (handle tool calls) ...
        
        if response.choices[0].finish_reason == "end_turn":
            final_text = response.choices[0].message.content
            
            # Step 5: PERSIST history to file
            # Save all messages except system prompt (for next session)
            _persist_history(session_token, messages[1:])  # Skip system prompt
            
            return {"success": True, "response": final_text}
```

**Flow:**
1. Load history (from file)
2. Build messages (system + history + user input)
3. Run loop (messages grow)
4. Persist history (save for next session)

---

### Concept 2: History Persistence (File-Based)

**File:** `shopbot/agent.py` (lines 420–470)

```python
def _load_history(session_token: str) -> list[dict]:
    """Load conversation history from file."""
    history_file = SESSIONS_DIR / f"{session_token}.json"
    
    if not history_file.exists():
        return []  # New session, no prior history
    
    try:
        with open(history_file) as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load history: {e}")
        return []  # On error, start fresh

def _persist_history(session_token: str, messages: list[dict]) -> None:
    """Save conversation history to file."""
    history_file = SESSIONS_DIR / f"{session_token}.json"
    history_file.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(history_file, 'w') as f:
            json.dump(messages, f)
    except Exception as e:
        logger.error(f"Failed to save history: {e}")
        # Don't crash; history loss is non-critical
```

**File structure:**
```
~/.shopbot/sessions/
├── abc123-token.json  # {"role": "user", "content": "..."}, ...
├── def456-token.json
└── ...
```

---

### Concept 3: Context Truncation

**Problem:** History grows indefinitely, context window fills up.

**Solution: Truncate old messages**

**File:** `shopbot/agent.py` (lines 340–370)

```python
def _truncate_history(messages: list[dict], max_messages: int = 20) -> list[dict]:
    """Keep only recent messages (discard old ones)."""
    
    # Always keep system prompt (index 0)
    system = messages[0:1]
    
    # Keep recent messages (skip system, take last N)
    recent = messages[1:-max_messages] if len(messages) > max_messages else messages[1:]
    
    return system + recent

# Usage:
history = _load_history(session_token)
if len(history) > MAX_HISTORY_SIZE:
    history = _truncate_history(history, max_messages=20)
```

**Trade-off:**
- **Keep all:** Full context, but token usage grows
- **Truncate:** Less context, but cheaper, faster responses
- **ShopBot's approach:** Keep last 20 messages (balance)

---

### Concept 4: Multi-Turn Conversations

**Turn 1:**
```
User: "What products do you have?"
LLM: "We have keyboards, mice, monitors..."
(History: [user_msg, assistant_response])
```

**Turn 2:**
```
User: "Buy a keyboard"
LLM: (can see Turn 1 history!) "Purchasing keyboard..."
(History: [user_msg_1, assistant_resp_1, user_msg_2, assistant_resp_2])
```

**Turn 3:**
```
User: "What did I just buy?"
LLM: (can see Turn 2 history!) "You just bought a keyboard"
(History: [..., user_msg_3, assistant_resp_3])
```

**Key:** Each turn has full context of prior turns.

---

## Hands-On: What To Do

### Exercise 1: Test History Persistence

**Goal:** Verify history survives across sessions.

**Steps:**

1. **Start session 1:**
   ```python
   from shopbot.auth import login_user
   from shopbot.agent import process_message
   
   login_result = login_user("alice", "SecurePass123!")
   token = login_result["token"]
   
   # First message
   result1 = process_message("Buy 2 keyboards", token)
   print(f"Response 1: {result1['response']}")
   ```

2. **Simulate session 2 (new session, same user, same token):**
   ```python
   # In a new Python process/session (simulate new CLI invocation)
   from shopbot.agent import process_message
   
   token = "..."  # Same token from step 1
   
   # Second message (should have access to history)
   result2 = process_message("What did I order?", token)
   print(f"Response 2: {result2['response']}")
   # LLM should remember "You ordered 2 keyboards"
   ```

3. **Check history file:**
   ```bash
   cat ~/.shopbot/sessions/{token}.json
   # Should contain both turn 1 and turn 2 messages
   ```

**Check Your Understanding:**
- Does history persist between sessions? (Hint: yes, in JSON file)
- Can LLM reference prior turns? (Hint: yes, sees history)

---

### Exercise 2: Observe Context Growth

**Goal:** See messages accumulate during loop.

**Steps:**

1. **Before loop:**
   ```python
   messages = [
       {"role": "system", "content": SYSTEM_PROMPT},
       {"role": "user", "content": "What's the cheapest product?"}
   ]
   print(f"Initial: {len(messages)} messages")  # 2
   ```

2. **Iteration 1 (list_products):**
   ```python
   # LLM calls list_products()
   messages.append({"role": "tool", "tool_call_id": "...", "content": "[products]"})
   print(f"After tool 1: {len(messages)} messages")  # 3
   ```

3. **Iteration 2 (final response):**
   ```python
   # LLM responds with text
   # No more messages added (loop ends)
   print(f"Final: {len(messages)} messages")  # 3
   ```

**Check Your Understanding:**
- Does context grow during loop? (Hint: yes, each tool call adds message)
- Does system prompt stay? (Hint: yes, always first)

---

### Exercise 3: Design Truncation Strategy

**Goal:** Choose when to truncate history.

**Scenario:** User has been chatting for 2 hours. History has 100 messages. Context window is 4096 tokens.

**Challenges:**
- 100 messages → ~2000 tokens (half context window)
- Should we truncate? If so, which messages?

**Strategy 1: Time-based**
```python
# Keep messages from last 1 hour
cutoff_time = now - timedelta(hours=1)
messages = [m for m in messages if m.get('timestamp', 0) > cutoff_time]
```

**Strategy 2: Count-based (ShopBot's approach)**
```python
# Keep last 20 messages
messages = messages[-20:]
```

**Strategy 3: Token-based**
```python
# Keep messages until 70% context used
token_count = sum(len(m['content'].split()) * 1.3 for m in messages)
while token_count > 0.7 * MAX_TOKENS and len(messages) > 5:
    messages.pop(1)  # Remove oldest (keep system prompt)
    token_count = ...
```

**Which is best?** Depends on use case. ShopBot uses count-based (simple, predictable).

---

## Takeaways

**Remember:**
- History: Loaded at session start, persisted at session end
- File-based: Each session has JSON file in ~/.shopbot/sessions/
- Multi-turn: LLM sees full history, can reference prior turns
- Truncation: Remove old messages when history grows
- Trade-off: More history = better context but higher cost

**Avoid:**
- Losing history (always persist)
- Infinite history growth (truncate when needed)
- Assuming new sessions have history (check if file exists)
- Including system prompt in persisted history (wastes tokens)

**Next:** [Lesson 8.3: Tool Calling Loop](lesson_8_3.md)

---

**Meta:** History is the LLM's memory. Without it, each message is isolated. With it, multi-turn conversations work.
