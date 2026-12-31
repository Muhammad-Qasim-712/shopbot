# Lesson 8.4: Context Window & Token Limits

**Module:** 8 — Agentic Loop  
**Difficulty:** Advanced  
**Time:** 25 minutes  
**Prerequisites:** Lesson 8.2 (Message History), Lesson 8.3 (Tool Calling Loop)  
**Learning Outcomes:**
- Understand context windows and token counting
- Know strategies to fit messages within limits
- Recognize when to truncate or summarize

**Source Files:** `shopbot/agent.py` (lines 350–400), `CLAUDE.md` (Section 1)

---

## Context & Prerequisites

### Why This Matters

LLMs have fixed context windows (e.g., 4K tokens). As conversations grow, you'll hit limits. Understanding token counting and truncation strategies prevents context overflow errors.

### What You Should Know First

- Lesson 8.2: Message history
- Lesson 8.3: Tool calling loop

### Where This Fits in ShopBot

ShopBot limits history to last 20 messages. Understanding why (token budget) helps you decide limits for your app.

---

## Key Concepts

### Concept 1: Tokens and Context Windows

**What's a token?**
- Roughly 4 characters (or 1 word)
- "Hello world" = 2 tokens
- "I want to buy 2 keyboards" = 6 tokens

**Context window:**
- Maximum tokens LLM can process in one request
- GPT-4o: 128K tokens (huge!)
- Older models: 4K tokens (very limited)
- ShopBot uses: 4K limit (for compatibility)

**Token budget breakdown (for 4K context):**
```
System prompt: ~500 tokens
Conversation history: ~2500 tokens (remaining)
Tool definitions: ~500 tokens
Buffer (for response): ~500 tokens

Total: 4000 tokens (100% used)
```

---

### Concept 2: Token Counting Approximation

**File:** `shopbot/agent.py` (lines 360–390)

```python
def _count_tokens(messages: list[dict]) -> int:
    """Approximate token count for messages."""
    
    total = 0
    
    for msg in messages:
        # Role + content
        role_tokens = len(msg.get('role', '').split()) * 1.3
        content_tokens = len(msg.get('content', '').split()) * 1.3
        
        # Overhead per message (~4 tokens for formatting)
        total += role_tokens + content_tokens + 4
    
    return int(total)

# Usage:
messages = [...]
token_count = _count_tokens(messages)
print(f"Tokens used: {token_count} / 4000")
```

**Approximation:** ~1.3 tokens per word (rough estimate)

**Accuracy:** ±10% (good enough for budgeting)

---

### Concept 3: Truncation Strategies

**Strategy 1: Simple count-based (ShopBot's approach)**
```python
# Keep last 20 messages
if len(messages) > 20:
    messages = messages[:1] + messages[-20:]  # Keep system + recent
```

**Pros:** Simple, predictable  
**Cons:** Wastes context if messages are short

---

**Strategy 2: Token-based**
```python
# Keep messages until 70% context used
token_limit = int(4000 * 0.7)
total_tokens = 0

kept_messages = [messages[0]]  # Always keep system prompt
for msg in messages[1:]:
    msg_tokens = _count_tokens([msg])
    if total_tokens + msg_tokens <= token_limit:
        kept_messages.append(msg)
        total_tokens += msg_tokens
    # else: skip old messages

messages = kept_messages
```

**Pros:** Optimal token usage  
**Cons:** More complex

---

**Strategy 3: Summary-based**
```python
# When hitting limit, summarize old messages
# "User previously asked about keyboards. System recommended product 7."
# Replace 10 messages with 1 summary message
```

**Pros:** Retain more context  
**Cons:** Requires LLM call to summarize

---

### Concept 4: When Truncation Matters

**Short conversations:** Usually don't hit limit (2-3 turns)

**Long conversations:** After 20-50 user turns, history grows

**Multi-session:** Persistent history across days/weeks (definitely truncate)

**File:** `CLAUDE.md` (Section 1)

```python
# ShopBot configuration
MAX_TOKENS = 4096
MAX_HISTORY_SIZE = 20  # Truncate to recent 20 messages
```

---

## Hands-On: What To Do

### Exercise 1: Estimate Token Usage

**Goal:** Understand token counting.

**Steps:**

1. **Count tokens in sample message:**
   ```python
   message = {
       "role": "user",
       "content": "I want to buy 2 keyboards and a mouse. What's the total price?"
   }
   
   # Rough count
   tokens = len("user".split()) * 1.3 + len(message["content"].split()) * 1.3 + 4
   print(f"Tokens: {tokens}")  # Roughly 18-20 tokens
   ```

2. **Estimate conversation with 5 user turns:**
   ```python
   turns = [
       "What products do you have?",  # ~8 tokens
       "How much is a keyboard?",     # ~7 tokens
       "Buy 2 keyboards",             # ~5 tokens
       "Check my order status",       # ~6 tokens
       "Cancel my last order"         # ~6 tokens
   ]
   
   total = sum(len(turn.split()) * 1.3 for turn in turns) + 5 * 4
   print(f"Total tokens: {total}")  # ~100-120 tokens
   ```

3. **Estimate with tool results:**
   ```python
   # Each tool result (JSON) = ~50-200 tokens depending on data
   # 5 turns × 2 tool results per turn × 100 tokens = 1000 tokens
   # Plus system prompt (~500 tokens)
   # Total: ~1500 tokens / 4000 (37% context used)
   ```

**Check Your Understanding:**
- How many tokens per word? (Hint: ~1.3)
- Is 4K enough for ShopBot? (Hint: yes, typical conversations use <2K)

---

### Exercise 2: Observe Truncation in Action

**Goal:** See history truncation.

**Steps:**

1. **Simulate long conversation:**
   ```python
   messages = [
       {"role": "system", "content": SYSTEM_PROMPT},
       # Add 50 user/assistant messages (simulating 25 turns)
       {"role": "user", "content": "Turn 1"},
       {"role": "assistant", "content": "Response 1"},
       {"role": "user", "content": "Turn 2"},
       {"role": "assistant", "content": "Response 2"},
       # ... repeat ...
   ]
   
   print(f"Before: {len(messages)} messages")  # 101 (system + 50 turns)
   ```

2. **Apply truncation:**
   ```python
   def truncate_messages(messages, max_recent=20):
       return messages[:1] + messages[-(max_recent*2):]
   
   truncated = truncate_messages(messages)
   print(f"After: {len(truncated)} messages")  # 41 (system + 20 recent turns)
   ```

3. **Observe what's lost:**
   ```python
   # Messages 2-60 are discarded
   # LLM loses context of early conversation
   # But keeps recent 20 turns (usually sufficient)
   ```

**Check Your Understanding:**
- Does truncation lose information? (Hint: yes, early turns)
- Is it necessary? (Hint: yes, prevents context overflow)

---

### Exercise 3: Design Context Strategy

**Goal:** Choose truncation for your app.

**Scenario A: Customer support chatbot (long sessions)**
```
Requirements:
- Users talk for hours (>50 turns)
- Need to reference old issues
- API supports 8K context

Strategy:
- Token-based truncation (60% limit)
- Keeps ~40 turns of history
- Summarize old sessions if needed
```

**Scenario B: Simple task assistant (short sessions)**
```
Requirements:
- Users interact briefly (~5 turns)
- No need for long history
- API supports 4K context

Strategy:
- Simple count-based (keep last 10 turns)
- Cheap, fast, sufficient
```

**Scenario C: ShopBot (educational, real)**
```
Requirements:
- Brief interactions (2-5 turns typical)
- Single-user sessions
- 4K context limit

Strategy:
- Keep last 20 messages
- Hits ~1.5K tokens typical
- Plenty of room for tool results
```

**Check Your Understanding:**
- How would you choose a limit? (Hint: context size × token budget)
- When would you use summarization? (Hint: very long sessions)

---

## Takeaways

**Remember:**
- Token: ~4 characters or ~1 word
- Context window: Maximum tokens per request (LLM-specific)
- Approximation: 1.3 tokens per word (rough)
- Truncation: Essential for long conversations
- Strategies: Count-based (simple), token-based (optimal), summary-based (complex)
- Buffer: Always reserve tokens for response

**Avoid:**
- Ignoring context limits (hits error when over)
- Exact token counting (approximation is fine)
- No truncation strategy (will hit limit eventually)
- Wasting tokens on system prompt overhead (compress if needed)

**Next:** [Lesson 9.1: CLI User Interface](../module_9/lesson_9_1.md) (Module 9)

---

**Meta:** Context windows are real constraints. Understanding them helps you design systems that scale and stay reliable.

---

## Module 8 Complete ✅

You now understand:
- ✓ Agentic loop overview (flow, lifecycle, termination)
- ✓ Message history & context management (persistence, truncation)
- ✓ Tool calling loop (execution, multiple calls, error handling)
- ✓ Context window & token limits (counting, strategies)

**Ready for:** Module 9 (User Interfaces) or any other module
