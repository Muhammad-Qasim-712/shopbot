# Lesson 7.3: Tool Input Validation with Pydantic

**Module:** 7 — LLM Integration & Tools  
**Difficulty:** Intermediate  
**Time:** 20 minutes  
**Prerequisites:** Lesson 2.3 (Third-Party Libraries - Pydantic), Lesson 7.2 (Tool Definitions)  
**Learning Outcomes:**
- Understand why LLM input must be validated
- Know how to use Pydantic at tool boundary
- Recognize validation patterns

**Source Files:** `shopbot/tools.py` (lines 50–150), `shopbot/models.py`

---

## Context & Prerequisites

### Why This Matters

LLM output is unreliable. Tool input validation at the LLM boundary (before calling services) catches mistakes early and prevents data corruption. Pydantic makes this automatic and clear.

### What You Should Know First

- Lesson 2.3: Pydantic
- Lesson 7.2: Tool definitions

### Where This Fits in ShopBot

Every tool function validates its input before delegating to services.

---

## Key Concepts

### Concept 1: LLM Output is Unreliable

**Example: What can go wrong?**

```
LLM generates: {"function": {"name": "place_order", "arguments": "{\"product_id\": \"7\", \"quantity\": \"abc\"}"}}

App receives: product_id = "7" (string, not int), quantity = "abc" (invalid)

Without validation:
  - Can't subtract "abc" from stock
  - App crashes or behaves unpredictably

With validation (Pydantic):
  - Validation fails: "quantity must be integer"
  - Tool returns error dict to LLM
  - LLM can retry or explain error to user
```

---

### Concept 2: Pydantic Models at Tool Boundary

**File:** `shopbot/models.py` (lines 1–50)

```python
from pydantic import BaseModel, validator

class OrderInput(BaseModel):
    """Input validation for place_order tool."""
    product_id: int
    quantity: int
    
    @validator('quantity')
    def quantity_positive(cls, v):
        """Quantity must be at least 1."""
        if v < 1:
            raise ValueError('quantity must be >= 1')
        return v

class ProductSearchInput(BaseModel):
    """Input validation for search_products tool."""
    query: str
    max_results: int = 10  # Default value
    
    @validator('query')
    def query_not_empty(cls, v):
        if len(v.strip()) == 0:
            raise ValueError('query cannot be empty')
        return v
    
    @validator('max_results')
    def max_results_valid(cls, v):
        if not 1 <= v <= 50:
            raise ValueError('max_results must be 1-50')
        return v
```

**Key features:**
- Type hints: Python enforces types
- Validators: Custom business rules
- Defaults: Optional parameters with defaults
- Clear errors: Pydantic generates helpful messages

---

### Concept 3: Tool Wrapper Pattern

**File:** `shopbot/tools.py` (lines 80–110)

```python
def place_order(product_id: int, quantity: int, user_id: int) -> dict:
    """Place an order (tool wrapper with validation)."""
    
    # Step 1: Validate input (via Pydantic)
    try:
        input_data = OrderInput(product_id=product_id, quantity=quantity)
    except ValidationError as e:
        # LLM sent invalid input
        logger.warning(f"Invalid order input: {e}")
        return {
            "success": False,
            "error": "validation_error",
            "details": str(e)  # Tell LLM what went wrong
        }
    
    # Step 2: Validate business logic (service layer will also check)
    # But we can do quick checks here if needed
    
    # Step 3: Delegate to service (now safe to pass)
    return _place_order(
        user_id=user_id,
        product_id=input_data.product_id,
        quantity=input_data.quantity
    )
```

**Pattern:**
- Try: Create Pydantic model from LLM input
- Except: Catch ValidationError, return error dict
- Success: Use validated data to call service

---

## Hands-On: What To Do

### Exercise 1: Test Pydantic Validation

**Goal:** See validation in action.

**Steps:**

1. **Create Pydantic model:**
   ```python
   from pydantic import BaseModel, validator
   
   class OrderInput(BaseModel):
       product_id: int
       quantity: int
       
       @validator('quantity')
       def quantity_positive(cls, v):
           if v < 1:
               raise ValueError('quantity must be >= 1')
           return v
   ```

2. **Test valid input:**
   ```python
   # LLM sends: product_id=7, quantity=2
   try:
       data = OrderInput(product_id=7, quantity=2)
       print(f"✓ Valid: {data}")  # OrderInput(product_id=7, quantity=2)
   except ValidationError as e:
       print(f"✗ Error: {e}")
   ```

3. **Test invalid inputs:**
   ```python
   # LLM sends: product_id="7" (string instead of int)
   try:
       data = OrderInput(product_id="7", quantity=2)
       print(f"✓ Valid: {data}")  # Auto-coerces "7" to 7!
   except ValidationError as e:
       print(f"✗ Error: {e}")
   
   # LLM sends: quantity=-1 (negative)
   try:
       data = OrderInput(product_id=7, quantity=-1)
       print(f"✓ Valid: {data}")
   except ValidationError as e:
       print(f"✗ Caught: {e}")  # ✓ Validation error
   
   # LLM sends: quantity="abc" (not a number)
   try:
       data = OrderInput(product_id=7, quantity="abc")
       print(f"✓ Valid: {data}")
   except ValidationError as e:
       print(f"✗ Caught: {e}")  # ✓ Type error
   ```

**Check Your Understanding:**
- Does Pydantic auto-coerce types? (Hint: yes, "7" → 7)
- Does it catch custom validation? (Hint: yes, quantity >= 1)
- Does it give clear errors? (Hint: yes, useful messages)

---

### Exercise 2: Test Tool Wrapper with Bad Input

**Goal:** See error handling in tool function.

**Steps:**

1. **Import tool:**
   ```python
   from shopbot.tools import place_order
   ```

2. **Call with LLM-like invalid input:**
   ```python
   # LLM sends: quantity as string
   result = place_order(product_id=7, quantity="abc", user_id=1)
   print(f"Result: {result}")
   # {"success": False, "error": "validation_error", "details": "..."}
   ```

3. **Call with LLM-like but correctable input:**
   ```python
   # LLM sends: product_id as string (Pydantic auto-coerces)
   result = place_order(product_id="7", quantity=2, user_id=1)
   print(f"Result: {result}")
   # Should succeed (auto-coercion works)
   ```

**Check Your Understanding:**
- Does tool catch validation errors? (Hint: yes, returns error dict)
- Does tool return error to LLM? (Hint: yes, JSON dict)
- Does uncaught exception crash app? (Hint: no, tool function catches it)

---

### Exercise 3: Design Validation for New Tool

**Goal:** Practice validation thinking.

**Scenario:** "check_order_status" tool needs validation.

**Tool definition:**
```json
{
  "parameters": {
    "properties": {
      "order_id": {
        "type": "integer",
        "minimum": 1,
        "description": "Order ID to check"
      }
    },
    "required": ["order_id"]
  }
}
```

**Pydantic model:**
```python
from pydantic import BaseModel, validator

class OrderStatusInput(BaseModel):
    order_id: int
    
    @validator('order_id')
    def order_id_positive(cls, v):
        if v < 1:
            raise ValueError('order_id must be >= 1')
        return v
```

**Tool wrapper:**
```python
def check_order_status(order_id: int, user_id: int = None) -> dict:
    """Check order status (tool wrapper)."""
    try:
        input_data = OrderStatusInput(order_id=order_id)
    except ValidationError as e:
        return {"error": "validation_error", "details": str(e)}
    
    # Delegate to service
    return _check_order_status(input_data.order_id)
```

---

## Takeaways

**Remember:**
- LLM output: Always validate (unreliable)
- Pydantic models: Define expected structure at tool boundary
- Type hints: Auto-coerce where possible ("7" → 7)
- Validators: Custom business rules (@validator)
- Errors: Return error dict to LLM (never propagate exception)
- Pattern: Try → Except → Return error dict

**Avoid:**
- Trusting LLM input without validation (data corruption!)
- Bare except (hide bugs)
- Propagating exceptions to LLM (use error dicts)
- Validating twice (once in tool, services can trust)

**Next:** [Lesson 7.4: Tool Execution & Error Handling](lesson_7_4.md)

---

**Meta:** Validation at the LLM boundary is where trust begins. Everything after validation can assume clean data.
