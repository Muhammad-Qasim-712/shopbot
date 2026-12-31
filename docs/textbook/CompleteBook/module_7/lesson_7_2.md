# Lesson 7.2: Defining Tool Functions & JSON Schema

**Module:** 7 — LLM Integration & Tools  
**Difficulty:** Intermediate  
**Time:** 25 minutes  
**Prerequisites:** Lesson 7.1 (Tool System Overview)  
**Learning Outcomes:**
- Understand JSON Schema for tool parameters
- Know how to write clear tool descriptions
- Recognize schema constraints that guide LLM behavior

**Source Files:** `shopbot/tools.py` (lines 1–150), `CLAUDE.md` (Section 3.3)

---

## Context & Prerequisites

### Why This Matters

Tool definitions tell the LLM what it can do and what parameters are valid. Clear schemas prevent the LLM from sending invalid data. Good descriptions help the LLM decide when to use each tool.

### What You Should Know First

- Lesson 7.1: Tool system overview

### Where This Fits in ShopBot

ShopBot defines tools in tools.py with both JSON Schema (for LLM) and Python functions (for app).

---

## Key Concepts

### Concept 1: JSON Schema Basics

**File:** `shopbot/tools.py` (lines 1–60)

```python
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "place_order",
            "description": "Place an order for a product. Checks stock availability before inserting.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "integer",
                        "description": "ID of the product to order"
                    },
                    "quantity": {
                        "type": "integer",
                        "description": "Number of units to order",
                        "minimum": 1  # Constraint: LLM won't send 0 or negative
                    },
                },
                "required": ["product_id", "quantity"],
            },
        },
    },
]
```

**JSON Schema elements:**
- `type`: Data type (string, integer, boolean, object, array)
- `description`: What the parameter is (LLM reads this)
- `minimum`/`maximum`: Numeric constraints
- `enum`: Allowed values
- `required`: Which fields are mandatory

---

### Concept 2: Common Schema Types

**String with enum (restrict choices):**
```json
{
  "type": "string",
  "enum": ["pending", "fulfilled", "cancelled"],
  "description": "Order status filter"
}
```

**Array (list of items):**
```json
{
  "type": "array",
  "items": {"type": "string"},
  "description": "List of product names to search",
  "minItems": 1
}
```

**Nested object:**
```json
{
  "type": "object",
  "properties": {
    "start_date": {"type": "string", "format": "date"},
    "end_date": {"type": "string", "format": "date"}
  },
  "required": ["start_date"]
}
```

---

### Concept 3: Tool Description Quality

**Bad (unclear):**
```python
"description": "Do the thing"
```

**Good (specific, actionable):**
```python
"description": "Place an order for a product. Checks stock availability. Returns order ID on success or error message if out of stock."
```

**Pattern:**
- What does it do? (One sentence)
- What does it check? (Side effects, validations)
- What does it return? (Success case and error cases)

---

### Concept 4: Guiding LLM Behavior with Constraints

**Example: Quantity constraints**

```json
{
  "type": "integer",
  "minimum": 1,
  "maximum": 100,
  "description": "Quantity to order (1-100 units per order)"
}
```

**Effect:**
- LLM reads constraints
- LLM learns that negative quantities are invalid
- LLM learns there's a max per order
- LLM won't send "quantity": -1 or "quantity": 1000

---

## Hands-On: What To Do

### Exercise 1: Inspect Real Tool Definitions

**Goal:** Understand schema structure.

**Steps:**

1. **View all tools:**
   ```python
   from shopbot.tools import TOOL_DEFINITIONS
   import json
   
   for tool in TOOL_DEFINITIONS:
       print(f"\n{tool['function']['name']}:")
       print(f"  Description: {tool['function']['description']}")
       print(f"  Parameters: {list(tool['function']['parameters']['properties'].keys())}")
       print(f"  Required: {tool['function']['parameters']['required']}")
   ```

2. **Examine one tool deeply:**
   ```python
   tool = TOOL_DEFINITIONS[0]
   print(json.dumps(tool, indent=2))
   # Observe:
   # - How description guides LLM
   # - What constraints exist
   # - What types are expected
   ```

**Check Your Understanding:**
- What does "required" field mean? (Hint: LLM must provide these)
- Can LLM send extra parameters? (Hint: typically yes, app ignores them)

---

### Exercise 2: Design Schema for New Tool

**Goal:** Practice schema design.

**Scenario:** Add "check_product_price" tool.

**Requirements:**
- Input: product_id (integer, required)
- Output: product info with price
- Constraints: product_id must be positive

**Design:**

```python
{
    "type": "function",
    "function": {
        "name": "check_product_price",
        "description": "Check the current price of a product. Returns product name, price, and stock availability.",
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "integer",
                    "description": "ID of the product to check",
                    "minimum": 1
                }
            },
            "required": ["product_id"]
        }
    }
}
```

**Implementation:**

```python
def check_product_price(product_id: int, user_id: int = None) -> dict:
    """Check product price (LLM tool wrapper)."""
    try:
        input_data = ProductIdInput(product_id=product_id)
    except ValidationError:
        return {"error": "invalid_product_id"}
    
    product = _fetch_product(product_id)
    if product is None:
        return {"error": "product_not_found"}
    
    return {
        "success": True,
        "product_id": product["id"],
        "name": product["name"],
        "price": product["price"],
        "in_stock": product["stock_quantity"] > 0
    }
```

**Check Your Understanding:**
- Does schema constrain LLM? (Hint: yes, minimum: 1)
- Does app validate anyway? (Hint: yes, via Pydantic)

---

### Exercise 3: Identify Poor Tool Descriptions

**Goal:** Recognize quality issues.

**Examples (what NOT to do):**

```python
# ✗ TOO VAGUE
"description": "Order tool"

# ✗ NO PARAMETERS EXPLAINED
"description": "Place order"

# ✗ NO ERROR CASES
"description": "Place order for product"

# ✓ GOOD
"description": "Place an order for a product. Requires valid product_id and positive quantity. Returns order ID on success. Fails if product doesn't exist or stock insufficient."
```

**Questions:**
- Would LLM know when to use vague descriptions? (Hint: no)
- Would LLM know what errors to handle? (Hint: no)

---

## Takeaways

**Remember:**
- JSON Schema: Defines tool parameters for LLM
- Types: string, integer, boolean, array, object
- Constraints: minimum, maximum, enum, minItems, etc.
- Descriptions: Clear, actionable, explain success + failure
- Required: Which parameters are mandatory
- Schema guides LLM: Good constraints = better tool usage

**Avoid:**
- Vague descriptions (LLM won't understand when to use)
- Missing constraints (LLM sends invalid data)
- Too many parameters (LLM gets confused)
- Unclear error cases (LLM doesn't recover gracefully)

**Next:** [Lesson 7.3: Tool Input Validation with Pydantic](lesson_7_3.md)

---

**Meta:** JSON Schema is a contract between LLM and app. Good schemas make LLMs smarter and reduce validation errors.
