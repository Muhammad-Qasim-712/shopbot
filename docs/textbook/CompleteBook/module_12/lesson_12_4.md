# Lesson 12.4: End-to-End Testing

**Module:** 12 — Testing Strategies  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 12.3 (Integration Testing), Lesson 8.1 (Agentic Loop)  
**Learning Outcomes:**
- Test full system from CLI/API to database
- Mock LLM to control tool dispatch
- Test agent loop message handling
- Understand when E2E is worth the cost

**Source Files:** `tests/test_agent.py`, `shopbot/agent.py`, `shopbot/main.py`, `CLAUDE.md` (Section 3.2)

---

## Context & Prerequisites

### Why This Matters

E2E tests verify the full system works (CLI → agent → services → database → response). They're slow and brittle, so the testing pyramid uses few of them. But they catch integration bugs unit/integration tests miss.

### What You Should Know First

- Lesson 12.3: Integration testing
- Lesson 8.1: Agentic loop lifecycle

### Where This Fits in ShopBot

ShopBot's E2E tests simulate user interactions through the CLI, verify agent handles tool dispatch, and confirm orders are placed.

---

## Key Concepts

### Concept 1: E2E Test Structure

**Unit test:** Single function, mocked deps  
**Integration test:** Multiple functions, real DB, mocked external APIs  
**E2E test:** Entire system, real CLI/API, mocked LLM only

```python
# E2E test: User → CLI → Agent → Tools → Services → DB
def test_place_order_via_cli_e2e(in_memory_db, monkeypatch):
    """End-to-end: CLI input → agent loop → order in database."""
    
    # ARRANGE: Mock only the LLM (expensive external API)
    mock_llm_response = {
        "finish_reason": "tool_calls",
        "tool_calls": [
            MagicMock(
                function=MagicMock(name="place_order", arguments='{"product_id": 1, "quantity": 3}')
            )
        ]
    }
    
    with patch("shopbot.agent.openai.OpenAI") as mock_openai:
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(message=MagicMock(), finish_reason="tool_calls", message.tool_calls=mock_llm_response["tool_calls"])]
        )
        
        # ACT: Run full agent loop
        result = run_agent("I want to buy 3 widgets")
        
        # ASSERT: Order was placed in database
        orders = fetch_all_orders()
        assert len(orders) == 1
        assert orders[0]["quantity"] == 3
```

---

### Concept 2: Mocking the LLM for Deterministic Testing

**File:** `shopbot/agent.py` (lines 100-250)

**Without mocking (brittle):**
```python
# Real LLM might return different tool each time
# Test is flaky, depends on OpenRouter availability
response = client.chat.completions.create(...)
```

**With mocking (deterministic):**
```python
# Mock LLM to return specific tool call
@patch("shopbot.agent.openai.OpenAI")
def test_agent_places_order(mock_openai):
    # Control what LLM returns
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    # Return place_order tool call
    mock_client.chat.completions.create.return_value = MagicMock(
        choices=[MagicMock(
            finish_reason="tool_calls",
            message=MagicMock(tool_calls=[
                MagicMock(
                    function=MagicMock(
                        name="place_order",
                        arguments='{"product_id": 1, "quantity": 3}'
                    )
                )
            ])
        )]
    )
    
    result = run_agent("I want to buy widgets")
    assert result["order_id"] is not None
```

---

### Concept 3: Testing Agent Tool Dispatch

**Verify agent correctly routes tool calls:**

```python
def test_agent_dispatch_place_order(in_memory_db):
    """Agent receives place_order tool, executes it, returns result."""
    # ARRANGE
    in_memory_db.execute(
        "INSERT INTO products (id, name, stock_quantity) VALUES (1, 'Widget', 10)"
    )
    in_memory_db.commit()
    
    # Mock LLM to return place_order
    with patch("shopbot.agent.openai.OpenAI") as mock_openai:
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(
                finish_reason="tool_calls",
                message=MagicMock(tool_calls=[
                    MagicMock(
                        id="call_123",
                        function=MagicMock(
                            name="place_order",
                            arguments='{"product_id": 1, "quantity": 3}'
                        )
                    )
                ])
            )]
        )
        
        # ACT
        result = run_agent_loop("I want to order")
        
        # ASSERT: Tool was dispatched and executed
        assert result["success"] is True
        orders = fetch_all_orders()
        assert len(orders) == 1
```

---

### Concept 4: Testing CLI Interface

**Test user input through Click command:**

```python
from click.testing import CliRunner

def test_cli_place_order_e2e(in_memory_db):
    """Test CLI: $ shopbot order --product 1 --qty 3"""
    # ARRANGE
    runner = CliRunner()
    in_memory_db.execute(
        "INSERT INTO products (id, name, stock_quantity) VALUES (1, 'Widget', 10)"
    )
    in_memory_db.commit()
    
    with patch("shopbot.main.run_agent") as mock_agent:
        mock_agent.return_value = {"order_id": 42}
        
        # ACT: Simulate CLI input
        result = runner.invoke(place_order_cmd, ["--product", "1", "--qty", "3"])
        
        # ASSERT
        assert result.exit_code == 0
        assert "order" in result.output.lower()
        orders = fetch_all_orders()
        assert len(orders) == 1
```

---

## Hands-On: What To Do

### Exercise 1: Write E2E Test for Agent Loop

**Goal:** Test full agent workflow.

**Steps:**

```python
# tests/test_agent.py
from unittest.mock import patch, MagicMock

def test_agent_loop_place_order_e2e(in_memory_db):
    # ARRANGE
    in_memory_db.execute(
        "INSERT INTO products (id, name, stock_quantity) VALUES (1, 'Widget', 10)"
    )
    in_memory_db.commit()
    
    with patch("shopbot.agent.openai.OpenAI") as mock_openai:
        # Mock LLM to return place_order tool call
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(
                finish_reason="tool_calls",
                message=MagicMock(tool_calls=[
                    MagicMock(
                        id="call_1",
                        function=MagicMock(
                            name="place_order",
                            arguments='{"product_id": 1, "quantity": 3}'
                        )
                    )
                ])
            )]
        )
        
        # ACT
        messages = [{"role": "user", "content": "I want to buy 3 widgets"}]
        result = agent_loop(messages)
        
        # ASSERT
        assert result["success"] is True
        orders = fetch_all_orders()
        assert len(orders) == 1
        assert orders[0]["quantity"] == 3
```

**Run it:**
```bash
pytest tests/test_agent.py::test_agent_loop_place_order_e2e -v
```

**Check Your Understanding:**
- Why mock the LLM? (Hint: expensive, slow, external)
- Could you test without mocking? (Hint: yes, but flaky and slow)

---

### Exercise 2: Test Error Recovery

**Goal:** Agent handles tool execution errors gracefully.

**Steps:**

```python
def test_agent_handles_tool_error_gracefully(in_memory_db):
    """Agent should handle tool errors, not crash."""
    # ARRANGE: Product doesn't exist
    
    with patch("shopbot.agent.openai.OpenAI") as mock_openai:
        # LLM returns tool call for non-existent product
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(
                finish_reason="tool_calls",
                message=MagicMock(tool_calls=[
                    MagicMock(
                        id="call_1",
                        function=MagicMock(
                            name="place_order",
                            arguments='{"product_id": 999, "quantity": 3}'  # Non-existent
                        )
                    )
                ])
            )]
        )
        
        # ACT
        result = agent_loop([{"role": "user", "content": "Order product 999"}])
        
        # ASSERT: Should return error, not crash
        assert result["success"] is False
        assert "product" in result["error"].lower() or "not found" in result["error"].lower()
```

**Check Your Understanding:**
- What happens if tool raises exception? (Hint: should be caught, not crash)
- How does agent communicate error back to user? (Hint: tool_result message)

---

### Exercise 3: Test CLI Input/Output

**Goal:** Verify CLI displays results correctly.

**Steps:**

```python
from click.testing import CliRunner

def test_cli_shows_order_result(in_memory_db):
    """CLI should display order confirmation to user."""
    runner = CliRunner()
    
    with patch("shopbot.main.run_agent_loop") as mock_agent:
        mock_agent.return_value = {"order_id": 42, "success": True}
        
        # ACT: Run CLI command
        result = runner.invoke(chat_cmd, input="place order\n")
        
        # ASSERT: Output includes order ID
        assert result.exit_code == 0
        assert "42" in result.output  # Order ID shown
        assert "success" in result.output.lower()
```

**Check Your Understanding:**
- Why test CLI output? (Hint: user sees it first)
- Is CliRunner a real CLI? (Hint: simulates it, no subprocess needed)

---

## Takeaways

**Remember:**
- E2E tests verify full system, not just single function
- Mock only external boundaries (LLM API), not system internals
- Use CliRunner for CLI testing (no subprocess overhead)
- E2E tests are slow, so write few (focus on critical paths)
- Agent loop testing: Mock LLM, assert tool dispatch works

**Avoid:**
- Mocking too much (defeats E2E purpose)
- Real LLM calls in tests (slow, flaky, expensive)
- E2E tests for every code path (use unit/integration instead)
- Ignoring error cases (agent should handle them gracefully)

**Next:** [Lesson 12.5: Test Organization & Best Practices](lesson_12_5.md)

---

**Meta:** E2E tests are expensive but valuable. They catch integration bugs unit tests miss. Write few, make them count.
