# Layer 2 & 3: Products, Orders & LLM Integration Specification

**Features Covered:**
- Layer 2 — FEAT-007 (Product Catalog & Browsing), FEAT-008 (Place Order with Stock Validation), FEAT-009 (Order Status & History), FEAT-010 (Cancel Order), FEAT-011 (Modify Order)
- Layer 3 — FEAT-012 (Pydantic Models), FEAT-013 (Tool Definitions), FEAT-014 (Agentic Loop)

**Layer Dependencies:** FEAT-003 (Database), FEAT-006 (Session Validation)

---

## 1. Goal

Layer 2 implements the core shopping domain: product browsing, order placement with race-safe stock validation, order status queries, cancellation, and modification. These functions are pure service-layer operations that form the "tool surface" the LLM will invoke. Every write operation uses `BEGIN IMMEDIATE` for transaction safety. Every order-scoped operation verifies ownership (the session's `user_id` must match the order's `user_id`).

Layer 3 connects the domain layer to the LLM. It defines Pydantic models for structured input validation at the application boundary (`models.py`), exposes the domain functions as LLM-callable tools via JSON Schema definitions (`tools.py`), and implements the agentic loop (`agent.py`) that orchestrates the conversation: session validation, message history loading/persistence/truncation, OpenRouter API calls with tool dispatch, and error recovery.

Together, these two layers transform ShopBot from an auth-only backend into a conversational shopping assistant.

---

## 2. Functional Requirements

### 2.1 Order State Machine

All order operations are governed by the following state machine:

```
pending  ──→  fulfilled   (terminal via external fulfillment; out of scope for MVP)
pending  ──→  cancelled   (terminal via cancel_order)
fulfilled ──→  cancelled   (forbidden — rejected with error)
cancelled ──→  any         (forbidden — idempotent: return success without state change)
```

**Terminal states:** `fulfilled`, `cancelled`. No transitions out of terminal states are permitted.
**Pending exclusivity:** `modify_order` and `cancel_order` only operate on `pending` orders.
**Idempotent cancellation:** Calling `cancel_order` on an already-cancelled order returns success (`{"success": True, "order_id": ...}`) without modifying the row or adjusting stock.

---

### 2.2 Product Catalog & Browsing (FEAT-007)

All product functions are **read-only**. They accept an optional `conn` parameter for transaction composition but never modify the database. None require authentication — product browsing is available to any user.

---

#### `list_products(conn: sqlite3.Connection | None = None) -> list[dict]`

Return all products in the catalog, ordered by `id` ascending.

**Parameters:**
- `conn`: Optional shared connection. If `None` (default), opens/closes own connection (read transaction).

**Return Value (Success):**
```python
[
    {"id": 1, "name": "Wireless Mouse", "price": 29.99, "stock_quantity": 50, "description": "Ergonomic wireless mouse"},
    {"id": 2, "name": "USB-C Hub", "price": 49.99, "stock_quantity": 30, "description": "7-in-1 USB-C hub"},
]
```

**Return Value (Empty Catalog):**
```python
[]
```

**Behavior:**
1. Execute `SELECT id, name, price, stock_quantity, description FROM products ORDER BY id`
2. Return list of dicts. Empty list if no products exist.
3. Never raises — empty catalog is a valid state, not an error.

---

#### `get_product(product_id: int, conn: sqlite3.Connection | None = None) -> dict`

Return a single product by `product_id`.

**Parameters:**
- `conn`: Optional shared connection. If `None` (default), opens/closes own connection.

**Return Value (Success):**
```python
{"success": True, "product": {"id": 1, "name": "Wireless Mouse", "price": 29.99, "stock_quantity": 50, "description": "Ergonomic wireless mouse"}}
```

**Return Value (Error):**
```python
{"success": False, "error": "product_not_found"}
```

**Behavior:**
1. Execute `SELECT id, name, price, stock_quantity, description FROM products WHERE id = ?`
2. If `product_id <= 0`, return `{"success": False, "error": "product_not_found"}` — invalid IDs are treated uniformly as not found (no enumeration).
3. If no row found, return `{"success": False, "error": "product_not_found"}`.
4. If found, return `{"success": True, "product": {product_dict}}` — consistent `{"success": True/False}` envelope used by all other Layer 2 services.

---

#### `search_products(query: str, conn: sqlite3.Connection | None = None) -> list[dict]`

Search products by name or description (case-insensitive substring match).

**Parameters:**
- `query`: Search string. Minimum 1 character; empty/whitespace-only returns empty list.
- `conn`: Optional shared connection. If `None` (default), opens/closes own connection.

**Return Value (Success):**
```python
[
    {"id": 1, "name": "Wireless Mouse", "price": 29.99, "stock_quantity": 50, "description": "Ergonomic wireless mouse"},
]
```

**Return Value (No Matches):**
```python
[]
```

**Behavior:**
1. If `not query.strip()`, return `[]` immediately (no query needed for empty string).
2. Execute `SELECT id, name, price, stock_quantity, description FROM products WHERE name LIKE ? OR description LIKE ?` with `f"%{query}%"` for both.
3. Return list of matching products. Empty list if no matches.
4. **SQL injection protection:** The `LIKE` pattern uses parameterized `?` binding for the matched value. The `query` value is bound as a parameter — never concatenated into the SQL string.

---

### 2.3 Place Order with Stock Validation (FEAT-008)

#### `place_order(user_id: int, product_id: int, quantity: int, conn: sqlite3.Connection | None = None) -> dict`

Place an order for a product. Uses `BEGIN IMMEDIATE` for race-safe stock check and decrement.

**Parameters:**
- `user_id`: The session-authenticated user's ID (from `validate_session`).
- `product_id`: The product to order.
- `quantity`: Positive integer (minimum 1).
- `conn`: Optional shared connection for transaction composition. If `None` (default), opens/closes own connection with `BEGIN IMMEDIATE`.

**Return Value (Success):**
```python
{"success": True, "order_id": 42}
```

**Return Value (Error):**
```python
{"success": False, "error": "insufficient_stock"}    # stock_quantity < quantity
{"success": False, "error": "product_not_found"}     # product_id does not exist
{"success": False, "error": "invalid_quantity"}      # quantity <= 0
```

**Behavior:**
1. If `quantity <= 0`, return `{"success": False, "error": "invalid_quantity"}` immediately (no DB query needed).
2. If `conn` is `None`: open connection, `BEGIN IMMEDIATE`. If `conn` provided: assume caller manages the transaction.
3. Fetch product via `fetch_product(product_id, conn=conn)`. If `None`, return `{"success": False, "error": "product_not_found"}`.
4. Check `product["stock_quantity"] >= quantity`. If not, return `{"success": False, "error": "insufficient_stock"}`.
5. Insert order via `insert_order(user_id, product_id, quantity, conn=conn)`.
6. Update stock via `update_stock(product_id, -quantity, conn=conn)`.
7. If `conn` was `None`: commit and close. (If `conn` was provided: commit managed by caller.)
8. Return `{"success": True, "order_id": order_id}`.
9. On any `sqlite3.Error` during steps 3-6, rollback and return `{"success": False, "error": "order_failed"}` — catch-all for connection failures, constraint violations, etc.
10. **Never expose the product's remaining stock quantity in the success response** (prevents information leakage about inventory levels to unauthorized parties).

---

### 2.4 Order Status & History (FEAT-009)

#### `get_order(order_id: int, user_id: int, conn: sqlite3.Connection | None = None) -> dict`

Return a single order by ID, with product name, verifying ownership.

**Parameters:**
- `order_id`: The order ID to look up.
- `user_id`: The session-authenticated user's ID. Used for ownership verification.
- `conn`: Optional shared connection. If `None` (default), opens/closes own connection.

**Return Value (Success):**
```python
{
    "success": True,
    "order": {
        "id": 42,
        "product_id": 1,
        "product_name": "Wireless Mouse",
        "quantity": 2,
        "status": "pending",
        "created_at": "2026-07-10 12:00:00"
    }
}
```

**Return Value (Error):**
```python
{"success": False, "error": "order_not_found"}      # order_id does not exist
{"success": False, "error": "order_not_found"}      # order exists but belongs to different user (same error — no cross-user enumeration)
```

**Behavior:**
1. Fetch order via `fetch_order(order_id, conn=conn)` with `JOIN products ON orders.product_id = products.id` to get `product_name`.
2. If no row, return `{"success": False, "error": "order_not_found"}`.
3. If `order["user_id"] != user_id`, return `{"success": False, "error": "order_not_found"}` — same error as nonexistent order to prevent cross-user enumeration.
4. Return `{"success": True, "order": {id, product_id, product_name, quantity, status, created_at}}`.

**Important:** The query should fetch product name in a single round-trip (JOIN) rather than a separate `fetch_product` call. The `db.py` function `fetch_order` returns only raw order columns; this service function should perform the JOIN or use a dedicated query helper.

---

#### `list_user_orders(user_id: int, conn: sqlite3.Connection | None = None) -> list[dict]`

Return all orders for a user, newest first, with product names.

**Parameters:**
- `user_id`: The session-authenticated user's ID.
- `conn`: Optional shared connection. If `None` (default), opens/closes own connection.

**Return Value (Success):**
```python
{
    "success": True,
    "orders": [
        {"id": 42, "product_id": 1, "product_name": "Wireless Mouse", "quantity": 2, "status": "pending", "created_at": "2026-07-10 12:00:00"},
        {"id": 41, "product_id": 2, "product_name": "USB-C Hub", "quantity": 1, "status": "cancelled", "created_at": "2026-07-09 15:30:00"},
    ]
}
```

**Return Value (Empty):**
```python
{"success": True, "orders": []}
```

**Behavior:**
1. Fetch orders via `fetch_orders_by_user(user_id, conn=conn)`.
2. For each order, perform a JOIN to include `product_name` (or use a dedicated query helper). Alternatively, batch-fetch product names with a single `SELECT id, name FROM products WHERE id IN (?)` query.
3. Return list of order dicts with product name included. Empty list if user has no orders.
4. Never raises — empty order history is a valid state, not an error.

---

### 2.5 Cancel Order (FEAT-010)

#### `cancel_order(order_id: int, user_id: int, conn: sqlite3.Connection | None = None) -> dict`

Cancel a pending order. Restores stock. Idempotent on already-cancelled orders. Rejects fulfilled orders.

**Parameters:**
- `order_id`: The order to cancel.
- `user_id`: The session-authenticated user's ID. Used for ownership verification.
- `conn`: Optional shared connection. If `None` (default), opens/closes own connection with `BEGIN IMMEDIATE`.

**Return Value (Success):**
```python
{"success": True, "order_id": 42}
```

**Return Value (Error):**
```python
{"success": False, "error": "order_not_found"}           # nonexistent or not owned by user (same error)
{"success": False, "error": "order_fulfilled"}           # fulfilled orders cannot be cancelled
{"success": False, "error": "cancel_failed"}             # generic DB error
```

**Behavior:**
1. If `conn` is `None`: open connection, `BEGIN IMMEDIATE`. If `conn` provided: assume caller manages transaction.
2. Fetch order via `fetch_order(order_id, conn=conn)`. If `None`, return `{"success": False, "error": "order_not_found"}`.
3. If `order["user_id"] != user_id`, return `{"success": False, "error": "order_not_found"}` — same error to prevent cross-user enumeration.
4. If `order["status"] == "fulfilled"`, return `{"success": False, "error": "order_fulfilled"}`.
5. If `order["status"] == "cancelled"`, return `{"success": True, "order_id": order_id}` — idempotent: success without changes.
6. If `order["status"] == "pending"`:
   a. Update status to `"cancelled"` via `update_order_status(order_id, "cancelled", conn=conn)`.
   b. Restore stock via `update_stock(order["product_id"], order["quantity"], conn=conn)` — positive delta adds back.
   c. If `conn` was `None`: commit and close.
   d. Return `{"success": True, "order_id": order_id}`.
7. On any `sqlite3.Error` during steps 2-6b, rollback and return `{"success": False, "error": "cancel_failed"}`.

---

### 2.6 Modify Order (FEAT-011)

#### `modify_order(order_id: int, user_id: int, new_quantity: int, conn: sqlite3.Connection | None = None) -> dict`

Modify the quantity of a pending order. Stock is re-checked on increase; stock is restored on decrease.

**Parameters:**
- `order_id`: The order to modify.
- `user_id`: The session-authenticated user's ID. Used for ownership verification.
- `new_quantity`: New quantity (must be >= 1).
- `conn`: Optional shared connection. If `None` (default), opens/closes own connection with `BEGIN IMMEDIATE`.

**Return Value (Success):**
```python
{"success": True, "order_id": 42, "new_quantity": 5}
```

**Return Value (Error):**
```python
{"success": False, "error": "order_not_found"}               # nonexistent or not owned by user
{"success": False, "error": "order_fulfilled"}               # fulfilled orders cannot be modified
{"success": False, "error": "invalid_quantity"}              # new_quantity <= 0
{"success": False, "error": "insufficient_stock"}            # insufficient stock for increase
{"success": False, "error": "modify_failed"}                 # generic DB error
```

**Behavior:**
1. If `new_quantity <= 0`, return `{"success": False, "error": "invalid_quantity"}` immediately.
2. If `conn` is `None`: open connection, `BEGIN IMMEDIATE`. If `conn` provided: assume caller manages transaction.
3. Fetch order via `fetch_order(order_id, conn=conn)`. If `None`, return `{"success": False, "error": "order_not_found"}`.
4. If `order["user_id"] != user_id`, return `{"success": False, "error": "order_not_found"}`.
5. If `order["status"] == "fulfilled"`, return `{"success": False, "error": "order_fulfilled"}`.
6. If `order["status"] == "cancelled"`, return `{"success": False, "error": "order_cancelled"}` — cancelled orders cannot be modified (distinct error from fulfilled, since the LLM should distinguish "already cancelled" from "already fulfilled").
7. If `status == "pending"`:
   a. Compute `quantity_delta = new_quantity - order["quantity"]`.
   b. If `quantity_delta == 0`, return `{"success": True, "order_id": order_id, "new_quantity": new_quantity}` immediately — no-op, no DB writes.
   c. If `quantity_delta > 0` (increase): fetch product via `fetch_product(order["product_id"], conn=conn)`. Check `product["stock_quantity"] >= quantity_delta`. If not, return `{"success": False, "error": "insufficient_stock"}`.
   d. Update order quantity: `UPDATE orders SET quantity = new_quantity WHERE id = order_id` (use a parameterized query).
   e. If `quantity_delta > 0`: decrease stock by `quantity_delta` via `update_stock(order["product_id"], -quantity_delta, conn=conn)`.
   f. If `quantity_delta < 0`: restore stock by `abs(quantity_delta)` via `update_stock(order["product_id"], abs(quantity_delta), conn=conn)`.
   g. If `conn` was `None`: commit and close.
   h. Return `{"success": True, "order_id": order_id, "new_quantity": new_quantity}`.
8. On any `sqlite3.Error`, rollback and return `{"success": False, "error": "modify_failed"}`.

**Stock delta logic summary:**

| Scenario | Stock Delta | Validation |
|----------|-------------|------------|
| Increase quantity | `-(new_quantity - old_quantity)` | Must have sufficient stock for the *additional* units |
| Decrease quantity | `+(old_quantity - new_quantity)` | No validation needed (removes from order, returns to stock) |
| No change (same quantity) | `0` | No DB writes; immediate success |

---

### 2.7 Pydantic Models (FEAT-012)

All models in `models.py` use Pydantic v2 syntax (`BaseModel`). Every tool function validates its parameters through a model before executing.

**Model Definitions:**

```python
from pydantic import BaseModel, Field
from datetime import datetime


class UserCreate(BaseModel):
    """Input validation for user registration."""
    username: str = Field(..., min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9]+$")
    password: str = Field(..., min_length=8, max_length=128)


class UserLogin(BaseModel):
    """Input validation for user login."""
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class SessionInfo(BaseModel):
    """Session row representation."""
    token: str
    user_id: int
    created_at: datetime
    last_used_at: datetime


class Product(BaseModel):
    """Product catalog entry."""
    id: int
    name: str
    price: float
    stock_quantity: int = Field(..., ge=0)
    description: str = ""


class OrderInput(BaseModel):
    """Input validation for place_order tool parameters."""
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)


class OrderStatus(BaseModel):
    """Order row representation with product name."""
    order_id: int
    product_name: str
    quantity: int = Field(..., gt=0)
    status: str  # one of: pending, fulfilled, cancelled
    created_at: datetime


class OrderModifyInput(BaseModel):
    """Input validation for modify_order tool parameters."""
    order_id: int = Field(..., gt=0)
    new_quantity: int = Field(..., gt=0)
```

**Validation behavior:**
- Pydantic validation runs on every tool entry point in `tools.py` before the domain function is called.
- `ValidationError` is caught in the tool wrapper and returned as `{"success": False, "error": "validation_error", "details": str(e)}`.
- `UserCreate` username pattern `^[a-zA-Z0-9]+$` matches `auth.py`'s `USERNAME_RE` validation — this is a secondary defense, not a replacement for service-layer validation.
- All order-related input models use `gt=0` (greater than zero) to reject zero/negative quantities at the boundary.

---

### 2.8 Tool Definitions (FEAT-013)

Each tool is defined as a JSON Schema entry in `TOOL_DEFINITIONS` alongside a Python function in `tools.py`. The Python function's docstring serves as the LLM tool description. Pydantic models validate parameters before execution.

Tool wrappers are thin adapters — they validate input via Pydantic, then delegate to the core implementation functions defined in sections 2.2-2.6. Those core functions live in a separate module (e.g. `shopbot/orders.py`) and are imported into `tools.py` under aliases to avoid naming collisions:

```python
from shopbot.orders import (
    list_products as _list_products,
    get_product as _get_product,
    search_products as _search_products,
    place_order as _place_order,
    get_order as _get_order,
    list_user_orders as _list_user_orders,
    cancel_order as _cancel_order,
    modify_order as _modify_order,
)
```

#### Tool: `list_products`

**Python function:**
```python
def list_products() -> list[dict]:
    """List all available products in the catalog.

    Returns an array of product objects with id, name, price, stock_quantity, and description.
    Returns an empty array if no products exist.
    """
    return _list_products()
```

**JSON Schema entry:**
```python
{
    "type": "function",
    "function": {
        "name": "list_products",
        "description": list_products.__doc__,
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
}
```

**Note:** `list_products` takes no parameters. The `parameters` object has empty `properties` and empty `required` arrays. The schema must still declare `"type": "object"` per the OpenAI tool spec.

---

#### Tool: `get_product`

**Python function:**
```python
def get_product(product_id: int) -> dict:
    """Get details for a single product by its ID.

    Returns a product dict with id, name, price, stock_quantity, and description
    wrapped in a success envelope. Returns an error dict if the product is not found.
    """
    from shopbot.orders import get_product as _get_product
    return _get_product(product_id)
```

**JSON Schema entry:**
```python
{
    "type": "function",
    "function": {
        "name": "get_product",
        "description": get_product.__doc__,
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {"type": "integer", "description": "The product ID to look up"},
            },
            "required": ["product_id"],
        },
    },
}
```

---

#### Tool: `search_products`

**Python function:**
```python
def search_products(query: str) -> list[dict]:
    """Search products by name or description (case-insensitive).

    Returns matching products with id, name, price, stock_quantity, and description.
    Returns an empty array if no matches are found.
    """
    return _search_products(query)
```

**JSON Schema entry:**
```python
{
    "type": "function",
    "function": {
        "name": "search_products",
        "description": search_products.__doc__,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search term to match against product names and descriptions"},
            },
            "required": ["query"],
        },
    },
}
```

---

#### Tool: `place_order`

**Python function:**
```python
def place_order(product_id: int, quantity: int, user_id: int) -> dict:
    """Place an order for a product. Checks stock availability before ordering.

    Uses a race-safe transaction to prevent overselling. Stock is decremented
    atomically with order creation. Requires an authenticated session.
    The user_id is automatically provided by the agent loop — not by the LLM.
    """
    input_data = OrderInput(product_id=product_id, quantity=quantity)
    return _place_order(user_id, input_data.product_id, input_data.quantity)
```

**JSON Schema entry:**
```python
{
    "type": "function",
    "function": {
        "name": "place_order",
        "description": place_order.__doc__,
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {"type": "integer", "description": "The product ID to order"},
                "quantity": {"type": "integer", "minimum": 1, "description": "Quantity to order (must be >= 1)"},
            },
            "required": ["product_id", "quantity"],
        },
    },
}
```

**Important:** `user_id` is **not** exposed as an LLM parameter. It is injected by the agent loop from the validated session. The tool signature includes it as a keyword argument from `TOOL_MAP` dispatch, but the JSON Schema only declares `product_id` and `quantity`. This prevents the LLM from impersonating other users.

---

#### Tool: `get_order`

**Python function:**
```python
def get_order(order_id: int, user_id: int) -> dict:
    """Get the status and details of a specific order.

    Returns product name, quantity, status (pending/fulfilled/cancelled),
    and creation date. Only returns orders belonging to the authenticated user.
    The user_id is automatically provided by the agent loop — not by the LLM.
    """
    return _get_order(order_id, user_id)
```

**JSON Schema entry:**
```python
{
    "type": "function",
    "function": {
        "name": "get_order",
        "description": get_order.__doc__,
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "integer", "description": "The order ID to look up"},
            },
            "required": ["order_id"],
        },
    },
}
```

**Same user_id injection pattern as `place_order`.**

---

#### Tool: `list_my_orders`

**Python function:**
```python
def list_my_orders(user_id: int) -> dict:
    """List all orders for the authenticated user, newest first.

    Returns an array of orders with product name, quantity, status,
    and creation date. Returns an empty array if no orders exist.
    The user_id is automatically provided by the agent loop — not by the LLM.
    """
    return _list_user_orders(user_id)
```

**JSON Schema entry:**
```python
{
    "type": "function",
    "function": {
        "name": "list_my_orders",
        "description": list_my__doc__,
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
}
```

**No LLM parameters; `user_id` injected by agent loop.**

---

#### Tool: `cancel_order`

**Python function:**
```python
def cancel_order(order_id: int, user_id: int) -> dict:
    """Cancel a pending order. Stock is restored to inventory.

    Only pending orders can be cancelled. Fulfilled orders are rejected.
    Already-cancelled orders return success without changes (idempotent).
    The user_id is automatically provided by the agent loop — not by the LLM.
    """
    return _cancel_order(order_id, user_id)
```

**JSON Schema entry:**
```python
{
    "type": "function",
    "function": {
        "name": "cancel_order",
        "description": cancel_order.__doc__,
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "integer", "description": "The order ID to cancel"},
            },
            "required": ["order_id"],
        },
    },
}
```

---

#### Tool: `modify_order`

**Python function:**
```python
def modify_order(order_id: int, new_quantity: int, user_id: int) -> dict:
    """Modify the quantity of a pending order.

    When increasing quantity, checks that sufficient stock exists.
    When decreasing quantity, excess stock is returned to inventory.
    Fulfilled and cancelled orders cannot be modified.
    The user_id is automatically provided by the agent loop — not by the LLM.
    """
    input_data = OrderModifyInput(order_id=order_id, new_quantity=new_quantity)
    return _modify_order(input_data.order_id, user_id, input_data.new_quantity)
```

**JSON Schema entry:**
```python
{
    "type": "function",
    "function": {
        "name": "modify_order",
        "description": modify_order.__doc__,
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "integer", "description": "The order ID to modify"},
                "new_quantity": {"type": "integer", "minimum": 1, "description": "New quantity (must be >= 1)"},
            },
            "required": ["order_id", "new_quantity"],
        },
    },
}
```

---

#### `TOOL_DEFINITIONS` list

```python
TOOL_DEFINITIONS = [
    list_products_schema,
    get_product_schema,
    search_products_schema,
    place_order_schema,
    get_order_schema,
    list_my_orders_schema,
    cancel_order_schema,
    modify_order_schema,
]
```

Defined at module level in `tools.py`. Exported for import by `agent.py`.

---

#### `TOOL_MAP` dict

```python
TOOL_MAP: dict[str, callable] = {
    "list_products": list_products,
    "get_product": get_product,
    "search_products": search_products,
    "place_order": place_order,
    "get_order": get_order,
    "list_my_orders": list_my_orders,
    "cancel_order": cancel_order,
    "modify_order": modify_order,
}
```

Maps tool name strings (matching the JSON Schema `name` field) to their Python functions. Used by the agent loop for dispatch.

---

### 2.9 Agentic Loop (FEAT-014)

#### `process_message(user_message: str, session_token: str) -> dict`

Main entry point for processing a user message through the agentic loop. Validates the session, loads history, builds messages, calls OpenRouter, dispatches tool calls, persists history, and returns the final response.

**Parameters:**
- `user_message`: The user's input text (string). Empty/whitespace-only returns immediately without API call.
- `session_token`: UUID4 session token from the authenticated session.

**Return Value (Success):**
```python
{"success": True, "response": "Here are the available products: ..."}
```

**Return Value (Session Error):**
```python
{"success": False, "error": "session_not_found"}
{"success": False, "error": "session_expired"}
```

**Return Value (API Error):**
```python
{"success": False, "error": "api_error", "details": "The AI service returned an error. Please try again."}
```

**Return Value (Tool Error — unrecoverable):**
```python
{"success": False, "error": "tool_error", "details": "Unknown tool: invalid_tool_name"}
```

**Behavior:**

1. **Input guard:** If `not user_message.strip()`, return `{"success": False, "error": "empty_message"}` immediately. No API call, no DB write.

2. **Session validation:**
   - Call `validate_session(session_token)` from `auth.py`.
   - If fails (`"session_not_found"` or `"session_expired"`), return the error dict as-is. (The CLI layer will handle re-login prompting.)
   - Extract `user_id` from the success result for injection into tool calls.

3. **Load conversation history:**
   - Path: `SESSIONS_DIR / f"{session_token}.json"`.
   - If file exists, load and parse JSON array. If JSON is malformed (e.g., truncation from a crash), **start fresh** with empty history — log a warning but never propagate the error to the user.
   - If file does not exist, start with `[]`.
   - Validate that loaded data is a `list` (defensive: reject non-list JSON silently with fresh history).

4. **Build messages array:**
   ```python
   SYSTEM_PROMPT = (
       "You are ShopBot, a helpful shopping assistant. You can browse products, "
       "place orders, check order status, cancel orders, and modify orders. "
       "Use the available tools to perform actions. Be concise and helpful. "
       "Always confirm with the user before placing, cancelling, or modifying orders. "
       "You must only use the tools provided to you. Do not attempt to access any "
       "other functions or data."
   )
   messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history + [{"role": "user", "content": user_message}]
   ```

5. **Agentic loop** (max `MAX_TOOL_ITERATIONS = 10` iterations to prevent infinite loops):
   ```python
   import inspect

   for iteration in range(MAX_TOOL_ITERATIONS):
       response = client.chat.completions.create(
           model=LLM_MODEL,
           max_tokens=LLM_MAX_TOKENS,
           tools=TOOL_DEFINITIONS,
           messages=messages,
       )
       choice = response.choices[0]

       if choice.finish_reason == "tool_calls":
           for tool_call in choice.message.tool_calls:
               # Inject user_id for tools that need it
               kwargs = json.loads(tool_call.function.arguments)
               if tool_call.function.name in USER_ID_TOOLS:
                   kwargs["user_id"] = user_id

               # Filter kwargs to only what the tool function accepts
               # Prevents TypeError when LLM sends unexpected parameters
               tool_fn = None
               try:
                   tool_fn = TOOL_MAP[tool_call.function.name]
                   sig = inspect.signature(tool_fn)
                   filtered_kwargs = {k: v for k, v in kwargs.items() if k in sig.parameters}
                   result = tool_fn(**filtered_kwargs)
               except KeyError:
                   result = {"success": False, "error": f"Unknown tool: {tool_call.function.name}"}
               except pydantic.ValidationError as e:
                   result = {"success": False, "error": "validation_error", "details": str(e)}
               except TypeError as e:
                   # Catch-all for unexpected arg mismatch even after filtering
                   result = {"success": False, "error": "tool_error", "details": str(e)}

               messages.append({
                   "role": "tool",
                   "tool_call_id": tool_call.id,
                   "content": json.dumps(result),  # serialized to string per OpenAI spec
               })
       elif choice.finish_reason == "stop":
           final_text = choice.message.content
           break
       elif choice.finish_reason == "length":
           # Token limit reached — return partial response
           final_text = choice.message.content
           break
       else:
           # Unexpected finish_reason (e.g., "content_filter")
           final_text = "I encountered an unexpected issue. Please try rephrasing your request."
           break
   else:
       # Loop executed all MAX_TOOL_ITERATIONS without a terminal finish_reason
       final_text = "I've taken too many steps to process your request. Let's start over — what would you like to do?"
   ```

6. **Append assistant response to messages:**
   ```python
   messages.append({"role": "assistant", "content": final_text})
   ```

7. **Truncation (before persistence):**
   - Extract history from messages (exclude system prompt). The history is a flat sequence of message dicts that must remain self-consistent for the next API call.
   - **Critical constraint:** The OpenAI API requires that every `"tool"` role message be preceded by an assistant message containing the corresponding `tool_calls` block. If this pairing is broken, the API rejects the request. Therefore, truncation must operate on entire exchanges — never split a tool-call exchange in the middle.
   - Count exchanges: scan backwards from the newest message. Each "exchange" is a user message and all subsequent messages through the next user message (or end of history). Specifically:
     - A simple exchange: `[user → assistant(text)]`
     - A tool-call exchange: `[user → assistant(tool_calls) → tool1 → tool2 → … → assistant(text)]`
   - Truncation algorithm: start from the newest message and walk backwards, collecting complete exchanges until `MESSAGE_HISTORY_LIMIT` (20) exchanges are collected or the start of history is reached. Discard anything older.
   - **Self-consistency rule:** After truncation, the persisted history must have no dangling `"tool"` messages — every tool result must have its preceding assistant `tool_calls` message in the same history slice. Implementation hint: scan backwards, count `"tool"` messages, and ensure they have a matching assistant `tool_calls` message before the boundary.
   - **System prompt:** Not persisted. It is prepended fresh by `process_message` on every call.

8. **Persist history:**
   - Serialize the truncated history (the portion of `messages` after the system prompt) to JSON.
   - Write to `SESSIONS_DIR / f"{session_token}.json"`.
   - Use atomic write pattern: write to `{path}.tmp`, then `os.replace()` to prevent partial writes on crash.
   - If write fails (disk full, permission error), log warning but **do not fail the request** — the response is still returned to the user.

9. **Return response:**
   ```python
   return {"success": True, "response": final_text}
   ```

**API Error Handling (wrapping the `client.chat.completions.create()` call):**

| Exception | Handling |
|-----------|----------|
| `openai.APITimeoutError` | Retry once after 2s sleep. If fails again, return `{"success": False, "error": "api_error", "details": "The request timed out. Please try again."}` |
| `openai.RateLimitError` (429) | Exponential backoff: sleep 2s, retry. If fails again, sleep 4s, retry. Third failure returns `{"success": False, "error": "api_error", "details": "The AI service is currently overloaded. Please wait a moment and try again."}` |
| `openai.AuthenticationError` (401) | Return `{"success": False, "error": "api_error", "details": "Authentication failed. Please contact support."}` — no retry. |
| `openai.APIConnectionError` | Retry once after 2s. If fails again, return `{"success": False, "error": "api_error", "details": "Could not connect to the AI service. Please check your internet connection."}` |
| `openai.BadRequestError` (400) | Return `{"success": False, "error": "api_error", "details": "The request was invalid. Please try again."}` — no retry (likely a prompt/tool issue). |
| Generic `Exception` | Return `{"success": False, "error": "api_error", "details": "An unexpected error occurred. Please try again."}` — catch-all; logged for debugging. |

**Session file format (`~/.shopbot/sessions/<token>.json`):**
```json
[
    {"role": "user", "content": "What products do you have?"},
    {"role": "assistant", "content": "I have the following products: ..."},
    {"role": "user", "content": "I'd like to order a Wireless Mouse"},
    {"role": "assistant", "content": "Sure! How many would you like to order?"},
    {"role": "user", "content": "2 please"},
    {"role": "assistant", "content": null, "tool_calls": [...]},
    {"role": "tool", "tool_call_id": "call_abc123", "content": "{\"success\": true, \"order_id\": 42}"},
    {"role": "assistant", "content": "I've placed your order for 2 Wireless Mice! Your order ID is 42."}
]
```

**Tool call messages in history:** When persisting, assistant messages that contain `tool_calls` (finish_reason was "tool_calls") must include the `tool_calls` array. Tool result messages include `role: "tool"` and `tool_call_id`. The full `tool_calls` block must be preserved to satisfy the OpenAI API's message sequence requirement on subsequent calls (the API expects assistant tool_call messages to precede tool result messages).

**System prompt injection mitigation:**
- The system prompt explicitly instructs the LLM to only use defined tools.
- User messages are added as `"user"` role messages, not injected into the system prompt.
- No user input is ever concatenated into the system prompt string.

---

#### `process_message` helper: `_load_history(session_token: str) -> list[dict]`

```python
def _load_history(session_token: str) -> list[dict]:
    """Load conversation history from session file."""
    path = SESSIONS_DIR / f"{session_token}.json"
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return []
        return data
    except (json.JSONDecodeError, OSError):
        return []  # Start fresh; caller logs a warning
```

#### `process_message` helper: `_persist_history(session_token: str, history: list[dict]) -> None`

```python
def _persist_history(session_token: str, history: list[dict]) -> None:
    """Atomically persist conversation history to session file."""
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    path = SESSIONS_DIR / f"{session_token}.json"
    tmp_path = path.with_suffix(".tmp")
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False)
        os.replace(tmp_path, path)
    except OSError:
        pass  # Log warning; response already returned to user
```

#### `USER_ID_TOOLS` set

```python
USER_ID_TOOLS = {
    "place_order",
    "get_order",
    "list_my_orders",
    "cancel_order",
    "modify_order",
}
```

The set of tool names that require `user_id` injection. Defined in `tools.py` and imported by `agent.py`.

---

## 3. Edge Cases & Rules

| # | Scenario | Handling |
|---|----------|----------|
| **Products (FEAT-007)** |
| 1 | **Empty product catalog** | `list_products()` returns `[]`; `search_products()` returns `[]`; `get_product(x)` returns `{"success": False, "error": "product_not_found"}` |
| 2 | **Search with empty string** | `search_products("")` / `search_products("  ")` returns `[]` immediately — no DB query |
| 3 | **Search SQL injection** | Parameterized `?` binding with `LIKE` — the query string is never concatenated into SQL |
| 4 | **Negative product_id** | `get_product(-1)` returns `{"success": False, "error": "product_not_found"}` — invalid IDs treated uniformly as not found |
| 5 | **Stock quantity = 0** | Product is listable but `place_order` will fail with `"insufficient_stock"` |
| 6 | **Stock quantity > 0 but insufficient for requested quantity** | Return `"insufficient_stock"` — do not suggest available quantity (inventory leak prevention) |
| **Place Order (FEAT-008)** |
| 7 | **quantity <= 0** | Immediate return `{"success": False, "error": "invalid_quantity"}` — no DB query |
| 8 | **Non-existent product_id** | Return `"product_not_found"` after fetch |
| 9 | **Insufficient stock** | Return `"insufficient_stock"` — check is inside `BEGIN IMMEDIATE` for race safety |
| 10 | **Concurrent orders for last in-stock item** | `BEGIN IMMEDIATE` serializes; first succeeds, second sees updated stock and fails with `"insufficient_stock"` |
| 11 | **DB constraint failure (e.g., foreign key)** | Caught in `place_order` → rollback → return `"order_failed"` |
| **Order Status (FEAT-009)** |
| 12 | **Cross-user order access** | `get_order(order, different_user_id)` returns `"order_not_found"` — same as nonexistent, no enumeration |
| 13 | **Non-existent order_id** | Return `"order_not_found"` |
| 14 | **User with zero orders** | `list_user_orders()` returns `{"success": True, "orders": []}` |
| **Cancel Order (FEAT-010)** |
| 15 | **Cancel fulfilled order** | Return `"order_fulfilled"` — terminal state cannot be cancelled |
| 16 | **Cancel already-cancelled order** | Return `{"success": True, "order_id": ...}` — idempotent; no DB changes, no stock adjustment |
| 17 | **Cancel non-existent order** | Return `"order_not_found"` |
| 18 | **Cancel other user's order** | Return `"order_not_found"` — no cross-user enumeration |
| 19 | **Stock restoration on cancel** | `update_stock(product_id, +order["quantity"])` restores the exact quantity ordered |
| 20 | **Concurrent cancel and modify collision** | `BEGIN IMMEDIATE` serializes; one wins, other sees updated status and fails |
| **Modify Order (FEAT-011)** |
| 21 | **Modify fulfilled order** | Return `"order_fulfilled"` |
| 22 | **Modify cancelled order** | Return `"order_cancelled"` — distinct from fulfilled error |
| 23 | **new_quantity <= 0** | Return `"invalid_quantity"` immediately |
| 24 | **new_quantity == current quantity (no-op)** | Return success immediately with same quantity — no DB writes |
| 25 | **Increase quantity with insufficient stock** | Return `"insufficient_stock"` — check only the delta, not the full new quantity |
| 26 | **Decrease quantity** | Excess stock restored to inventory via `update_stock(product_id, +delta)` |
| 27 | **Concurrent modify and stock-race** | `BEGIN IMMEDIATE` serializes modify; concurrent `place_order` for same product sees correct stock snapshot |
| 28 | **Modify non-existent order** | Return `"order_not_found"` |
| **Pydantic Models (FEAT-012)** |
| 29 | **Model validation failure** | `ValidationError` caught in tool wrapper → `{"success": False, "error": "validation_error", "details": str(e)}` |
| 30 | **OrderInput quantity = 0** | Pydantic `gt=0` rejects; tool wrapper returns validation error |
| 31 | **Thread safety of Pydantic models** | Models are stateless (no mutation); safe for concurrent use |
| **Tool Definitions (FEAT-013)** |
| 32 | **LLM calls tool with missing required params** | Pydantic validation catches → returns validation error as tool result |
| 33 | **LLM calls tool with extra unknown params** | Agent loop filters kwargs via `inspect.signature()` — unknown params silently dropped before dispatch; no error |
| 34 | **LLM passes wrong types (string for int)** | Pydantic model validation catches if model used; otherwise tool function raises `TypeError` → caught and returned as `"tool_error"`
| 35 | **LLM requests non-existent tool name** | `TOOL_MAP` raises `KeyError` → `{"success": False, "error": "Unknown tool: ..."}` — returned as tool result, not raised |
| 36 | **LLM injects `user_id` in tool args** | Tool JSON Schemas do not declare `user_id`; the LLM should not send it. Pydantic models will reject it (extra param is silently ignored by default in Pydantic v2). The agent loop injects `user_id` after parsing, so any user_id from the LLM is irrelevant. **However**, if the LLM somehow sends `user_id`, the agent loop's `kwargs["user_id"] = user_id` will overwrite it. |
| **Agentic Loop (FEAT-014)** |
| 37 | **Empty user message** | Return `{"success": False, "error": "empty_message"}` — no API call, no DB write |
| 38 | **Session expired during conversation** | `validate_session` fails → return error dict; CLI will re-prompt login |
| 39 | **Session file missing at startup** | `_load_history` returns `[]` — fresh conversation |
| 40 | **Session file corrupted (invalid JSON)** | `_load_history` catches `json.JSONDecodeError` and returns `[]` — logged as warning |
| 41 | **Session file write failure** | `_persist_history` silently catches `OSError` — response still returned to user |
| 42 | **API timeout** | Retry once after 2s; second failure returns user-friendly API error |
| 43 | **API rate limit (429)** | Exponential backoff (2s → 4s); third failure returns overloaded message |
| 44 | **API auth failure (401)** | No retry; return "Authentication failed. Please contact support." |
| 45 | **API connection error** | Retry once; second failure returns connectivity message |
| 46 | **Infinite tool call loop** | `MAX_TOOL_ITERATIONS = 10` hard limit; exceeded → return fallback message |
| 47 | **History too long (exceeds MESSAGE_HISTORY_LIMIT)** | Truncate to last `MESSAGE_HISTORY_LIMIT` exchanges before persistence |
| 48 | **LLM returns finish_reason = "length"** | Return partial response — the response was truncated by max_tokens. No retry. |
| 49 | **LLM returns finish_reason = "content_filter"** | Return fallback message — content was filtered. |
| 50 | **LLM hallucinates tool arguments** | Pydantic validation catches invalid params; tool wrapper returns structured error |
| 51 | **Tool function raises unexpected exception** | Caught in tool dispatch; returned as tool result with error dict (never propagates) |
| 52 | **System prompt injection attempt in user message** | User messages are separate `"user"` role entries — never concatenated into system prompt |

---

## 4. User Scenarios

### 4.1 Browse Products → Place Order → Check Status

1. User sends: "What products do you have?"
2. Agent loop: LLM calls `list_products()` → returns catalog.
3. LLM responds: "We have Wireless Mouse ($29.99, 50 in stock) and USB-C Hub ($49.99, 30 in stock)."
4. User sends: "I'd like to order 2 Wireless Mice."
5. LLM confirms: "I'll place an order for 2 Wireless Mice. Shall I proceed?"
6. User sends: "Yes, please."
7. Agent loop: LLM calls `place_order(product_id=1, quantity=2)` → success, order_id=42.
8. LLM responds: "Done! Your order #42 for 2 Wireless Mice has been placed. Your total is $59.98."
9. User sends: "What's the status of my order?"
10. Agent loop: LLM calls `get_order(order_id=42)` → returns pending status.
11. LLM responds: "Order #42 (2 Wireless Mice) is currently **pending**."
12. Conversation history persisted to `~/.shopbot/sessions/<token>.json`.

### 4.2 Cancel a Pending Order → Stock Restored

1. User sends: "Cancel my order #42."
2. LLM confirms: "You want to cancel order #42 (2 Wireless Mice for $59.98). Is that correct?"
3. User sends: "Yes."
4. Agent loop: LLM calls `cancel_order(order_id=42)` → success, stock restored.
5. LLM responds: "Order #42 has been cancelled. The stock has been returned to inventory."
6. Stock quantity for Wireless Mouse increases by 2.

### 4.3 Modify Order Quantity (Increase)

1. User sends: "Change my order #42 to 5 Wireless Mice."
2. LLM confirms: "I'll increase order #42 from 2 to 5 Wireless Mice (3 more). Shall I proceed?"
3. User sends: "Yes."
4. Agent loop: LLM calls `modify_order(order_id=42, new_quantity=5)` → checks stock delta (3), sufficient stock → success.
5. LLM responds: "Done! Order #42 now has 5 Wireless Mice."
6. Stock decreased by 3.

### 4.4 Modify Order Quantity (Decrease)

1. User sends: "Reduce my order #42 to 1."
2. LLM calls `modify_order(order_id=42, new_quantity=1)` → delta = -1, stock restored by 1.
3. LLM responds: "Done! Order #42 now has 1 Wireless Mouse. One has been returned to stock."

### 4.5 Attempt to Cancel a Fulfilled Order

1. User sends: "Cancel order #42."
2. LLM calls `cancel_order(order_id=42)` → returns `{"success": False, "error": "order_fulfilled"}`.
3. LLM responds: "Sorry, order #42 has already been fulfilled and cannot be cancelled."

### 4.6 Session Expired Mid-Conversation

1. User sends: "Place another order."
2. `process_message` calls `validate_session(token)` → "session_expired".
3. Returns `{"success": False, "error": "session_expired"}`.
4. CLI (Layer 4) prints "Session expired. Please log in again."
5. User logs in again; new session file created; conversation history lost (MVP — no session migration).

### 4.7 Empty Catalog

1. User sends: "What's available?"
2. LLM calls `list_products()` → returns `[]`.
3. LLM responds: "The catalog is currently empty. No products are available at the moment."

### 4.8 Concurrent Orders (Race Condition)

1. Two simultaneous requests place an order for the last Wireless Mouse (stock=1).
2. Request A: `BEGIN IMMEDIATE`, reads stock=1, quantity=1, passes check, inserts order, decrements stock to 0, commits.
3. Request B: `BEGIN IMMEDIATE` (blocks until A commits), reads stock=0, quantity=1, fails check → `"insufficient_stock"`.
4. Request B's LLM responds: "Sorry, the Wireless Mouse is now out of stock."

### 4.9 Full Agent Loop with Multiple Tool Calls

1. User sends: "I want to order something but first show me what's available and what I've already ordered."
2. LLM calls `list_products()` then `list_my_orders()` (two tool calls in one turn).
3. LLM synthesizes the results: "Here are the available products: ... And here are your existing orders: ..."
4. Both tool calls and results are part of the same exchange in history.

---

## 5. Boundary Rules

### 5.1 Input Validation Boundaries

| Field | Min | Max | Pattern / Notes | Reject Examples |
|-------|-----|-----|-----------------|-----------------|
| `product_id` | 1 | 2^31-1 | Must exist in `products` table | `0`, `-1`, `"abc"` |
| `quantity` (place_order) | 1 | 10000 | Must not exceed `stock_quantity` | `0`, `-5`, `"abc"` |
| `quantity` (modify_order) | 1 | 10000 | New quantity; delta-validated against stock | `0`, `-5`, `"abc"` |
| `order_id` | 1 | 2^31-1 | Must exist in `orders` table | `0`, `-1`, `"abc"` |
| `query` (search) | 1 | 200 | Unicode allowed; no regex | `""`, `"  "` |
| `user_message` | 1 | 10000 | Unicode allowed; no injection into system prompt | `""`, `"  "` |
| `session_token` | 36 | 36 | UUID4 (not pre-validated; DB is source of truth) | `""`, `"not-a-uuid"` |

### 5.2 Timeout Handling

| Layer | Operation | Timeout | Handling |
|-------|-----------|---------|----------|
| Layer 2 | SQLite reads | Default (5s) | `sqlite3.Error` → rollback → return error dict |
| Layer 2 | SQLite writes (BEGIN IMMEDIATE) | Default (5s) | `sqlite3.OperationalError` (database is locked) → retry? No — `BEGIN IMMEDIATE` fails fast; return error dict |
| Layer 3 | OpenRouter API call | 30s (default `openai` SDK) | `APITimeoutError` → retry once with 2s delay |
| Layer 3 | Pydantic validation | < 1ms | Near-instant; no timeout needed |
| Layer 3 | Session file I/O | OS default | `OSError` → catch in `_persist_history` / `_load_history` |

### 5.3 Empty States

| State | Handling |
|-------|----------|
| Empty `products` table | `list_products()` → `[]`; `search_products()` → `[]`; `get_product(x)` → `"product_not_found"` |
| Empty `orders` table for a user | `list_user_orders()` → `{"success": True, "orders": []}`; `get_order(x)` → `"order_not_found"` |
| Empty session file (new user) | `_load_history()` → `[]` — fresh conversation |
| Corrupted session file | `_load_history()` → `[]` (logged as warning) |
| Empty user message | `process_message("", token)` → `{"success": False, "error": "empty_message"}` |

### 5.4 Database Transaction Isolation

| Function | Transaction Mode | Isolation | Rationale |
|----------|-----------------|-----------|-----------|
| `list_products` | None (read) | Read committed | No writes; consistent snapshot sufficient |
| `search_products` | None (read) | Read committed | Same as above |
| `get_product` | None (read) | Read committed | Same as above |
| `place_order` | `BEGIN IMMEDIATE` | Serializable | Read-stock → check-stock → insert-order → update-stock must be atomic |
| `get_order` | None (read) | Read committed | Single row fetch; no race condition |
| `list_user_orders` | None (read) | Read committed | Same as above |
| `cancel_order` | `BEGIN IMMEDIATE` | Serializable | Read-order → check-status → update-status → restore-stock must be atomic |
| `modify_order` | `BEGIN IMMEDIATE` | Serializable | Read-order → read-product → update-order → update-stock must be atomic |

### 5.5 Agent Loop Hard Limits

| Limit | Value | Behavior When Exceeded |
|-------|-------|------------------------|
| `MAX_TOOL_ITERATIONS` | 10 | Return fallback message: "I've taken too many steps..." |
| `MESSAGE_HISTORY_LIMIT` | 20 exchanges | Drop oldest exchanges before persistence |
| `LLM_MAX_TOKENS` | 1024 | API returns `finish_reason = "length"`; return partial response |
| API retry (timeout) | 1 retry (2s delay) | Second failure → user-friendly error |
| API retry (429) | 2 retries (2s, 4s backoff) | Third failure → "service overloaded" |
| API retry (connection) | 1 retry (2s delay) | Second failure → "connection error" |
| API retry (auth, bad request) | 0 retries | Immediate user-friendly error |

### 5.6 Session File Storage

- **Directory:** `~/.shopbot/sessions/` (from `config.SESSIONS_DIR`)
- **File naming:** `{session_token}.json` — uses UUID4 token as filename
- **Format:** JSON array of message dicts
- **Write atomicity:** Write to `.tmp` file, then `os.replace()` to final path
- **Read resilience:** Corrupted/empty/missing files start with fresh history
- **Cleanup:** Session file is deleted when session expires? **MVP does not delete session files on expiry.** A future Layer 5 maintenance command may clean up orphaned session files. The file's presence with an expired token is harmless — `_load_history` starts fresh on re-login (new token = new file path).

---

## 6. Acceptance Criteria

### 6.1 Product Catalog & Browsing (FEAT-007)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | `list_products()` returns catalog | List of product dicts | `assert isinstance(result, list); assert len(result) >= 0` |
| 2 | `list_products()` empty catalog | `[]` | `assert result == []` |
| 3 | `get_product(existing_id)` returns product | `{"success": True, "product": {dict}}` with id, name, price, stock_quantity, description | `assert result["success"]; assert "name" in result["product"]` |
| 4 | `get_product(nonexistent_id)` | `{"success": False, "error": "product_not_found"}` | `assert result["error"] == "product_not_found"` |
| 5 | `get_product(0)` / `get_product(-1)` | `{"success": False, "error": "product_not_found"}` | `assert result["error"] == "product_not_found"` |
| 6 | `search_products("mouse")` matches name | List containing the matching product | `assert len(result) >= 1; assert "mouse" in result[0]["name"].lower()` |
| 7 | `search_products("ergonomic")` matches description | List containing the matching product | `assert len(result) >= 1` |
| 8 | `search_products("nonexistent")` no matches | `[]` | `assert result == []` |
| 9 | `search_products("")` empty query | `[]` | `assert result == []` |
| 10 | `search_products("  ")` whitespace | `[]` | `assert result == []` |

### 6.2 Place Order with Stock Validation (FEAT-008)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | Place order, sufficient stock | `{"success": True, "order_id": int}` | `assert result["success"]; assert isinstance(result["order_id"], int)` |
| 2 | Stock decremented correctly | `stock_quantity` reduced by `quantity` | `assert fetch_product(pid)["stock_quantity"] == original - qty` |
| 3 | Place order, insufficient stock | `{"success": False, "error": "insufficient_stock"}` | `assert result["error"] == "insufficient_stock"` |
| 4 | Place order, non-existent product | `{"success": False, "error": "product_not_found"}` | `assert result["error"] == "product_not_found"` |
| 5 | Place order, quantity = 0 | `{"success": False, "error": "invalid_quantity"}` | `assert result["error"] == "invalid_quantity"` |
| 6 | Place order, quantity = -1 | `{"success": False, "error": "invalid_quantity"}` | `assert result["error"] == "invalid_quantity"` |
| 7 | Stock not exposed in success response | No remaining stock in return dict | `assert "stock_quantity" not in str(result)` |
| 8 | Order row inserted correctly | `user_id`, `product_id`, `quantity`, `status = "pending"` | `assert fetch_order(order_id)["status"] == "pending"` |
| 9 | Concurrent orders for last in-stock item | Exactly one succeeds | Threaded test: count successes == 1, count failures == N-1 |

### 6.3 Order Status & History (FEAT-009)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | `get_order` valid, owned by user | `{"success": True, "order": {id, product_name, quantity, status, created_at}}` | `assert result["success"]; assert result["order"]["status"] in ("pending", "fulfilled", "cancelled")` |
| 2 | `get_order` non-existent ID | `{"success": False, "error": "order_not_found"}` | `assert result["error"] == "order_not_found"` |
| 3 | `get_order` cross-user access (wrong user_id) | `{"success": False, "error": "order_not_found"}` | Same error as non-existent |
| 4 | `list_user_orders` has orders | `{"success": True, "orders": [...]}` — newest first | `assert len(result["orders"]) > 0; assert is_sorted_desc_by_id` |
| 5 | `list_user_orders` no orders | `{"success": True, "orders": []}` | `assert result["orders"] == []` |
| 6 | Order includes product name | `result["orders"][0]["product_name"]` matches product | `assert result["orders"][0]["product_name"] == expected_name` |

### 6.4 Cancel Order (FEAT-010)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | Cancel pending order | `{"success": True, "order_id": int}` | `assert result["success"]` |
| 2 | Status transitions to cancelled | `status = "cancelled"` | `assert fetch_order(order_id)["status"] == "cancelled"` |
| 3 | Stock restored on cancel | `stock_quantity` increases by order quantity | `assert new_stock == old_stock + original_quantity` |
| 4 | Cancel fulfilled order | `{"success": False, "error": "order_fulfilled"}` | `assert result["error"] == "order_fulfilled"` |
| 5 | Cancel already-cancelled order (idempotent) | `{"success": True, "order_id": int}` — no stock change | `assert result["success"]; assert stock unchanged` |
| 6 | Cancel non-existent order | `{"success": False, "error": "order_not_found"}` | `assert result["error"] == "order_not_found"` |
| 7 | Cancel other user's order | `{"success": False, "error": "order_not_found"}` | Same as non-existent |
| 8 | Cancel with `BEGIN IMMEDIATE` | Transaction isolation verified | Code review / concurrency test |

### 6.5 Modify Order (FEAT-011)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | Increase quantity, sufficient stock | `{"success": True, "order_id": int, "new_quantity": int}` | `assert result["success"]; assert result["new_quantity"] == new_qty` |
| 2 | Stock decreased by delta on increase | `stock_quantity` decreased by `(new - old)` | `assert stock == old_stock - (new_qty - old_qty)` |
| 3 | Decrease quantity | `{"success": True, ...}` | `assert result["success"]` |
| 4 | Stock increased by delta on decrease | `stock_quantity` increased by `(old - new)` | `assert stock == old_stock + (old_qty - new_qty)` |
| 5 | Modify fulfilled order | `{"success": False, "error": "order_fulfilled"}` | `assert result["error"] == "order_fulfilled"` |
| 6 | Modify cancelled order | `{"success": False, "error": "order_cancelled"}` | `assert result["error"] == "order_cancelled"` |
| 7 | Increase quantity, insufficient stock | `{"success": False, "error": "insufficient_stock"}` | `assert result["error"] == "insufficient_stock"` |
| 8 | No-op (new_quantity == current quantity) | `{"success": True, ...}` — no DB writes | `assert result["success"]; assert result["new_quantity"] == current` |
| 9 | new_quantity = 0 | `{"success": False, "error": "invalid_quantity"}` | `assert result["error"] == "invalid_quantity"` |
| 10 | new_quantity negative | `{"success": False, "error": "invalid_quantity"}` | `assert result["error"] == "invalid_quantity"` |
| 11 | Modify non-existent order | `{"success": False, "error": "order_not_found"}` | `assert result["error"] == "order_not_found"` |

### 6.6 Pydantic Models (FEAT-012)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | `OrderInput(product_id=1, quantity=5)` | Valid model | `assert model.product_id == 1; assert model.quantity == 5` |
| 2 | `OrderInput(quantity=0)` | `ValidationError` | `pytest.raises(ValidationError)` |
| 3 | `OrderInput(quantity=-1)` | `ValidationError` | `pytest.raises(ValidationError)` |
| 4 | `OrderInput(product_id=-1, quantity=1)` | `ValidationError` (`gt=0`) | `pytest.raises(ValidationError)` |
| 5 | `OrderModifyInput(new_quantity=0)` | `ValidationError` | `pytest.raises(ValidationError)` |
| 6 | `UserCreate(username="ab", password="valid123")` | `ValidationError` (username too short) | `pytest.raises(ValidationError)` |
| 7 | `UserCreate(username="valid123", password="short")` | `ValidationError` (password too short) | `pytest.raises(ValidationError)` |
| 8 | `Product(id=1, name="Test", price=9.99, stock_quantity=10)` | Valid model | `assert model.price == 9.99` |
| 9 | Product model with negative stock_quantity | `ValidationError` (`ge=0`) | `pytest.raises(ValidationError)` |

### 6.7 Tool Definitions (FEAT-013)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | `TOOL_DEFINITIONS` has 8 entries | `len(TOOL_DEFINITIONS) == 8` | `assert len(TOOL_DEFINITIONS) == 8` |
| 2 | Each tool has unique name | No duplicate tool names | `assert len(names) == len(set(names))` |
| 3 | `TOOL_MAP` has 8 entries | `len(TOOL_MAP) == 8` | `assert len(TOOL_MAP) == 8` |
| 4 | `TOOL_MAP` keys match `TOOL_DEFINITIONS` names | All schema names have a map entry | `assert set(schema_names) == set(TOOL_MAP.keys())` |
| 5 | `list_products` takes no params | `parameters["properties"] == {}` | `assert tool["parameters"]["properties"] == {}` |
| 6 | `place_order` does NOT declare `user_id` | `user_id` not in parameters | `assert "user_id" not in tool["parameters"]["properties"]` |
| 7 | `USER_ID_TOOLS` contains all order tools | 5 tool names | `assert len(USER_ID_TOOLS) == 5` |
| 8 | Unknown tool name dispatch | `KeyError` caught → error dict returned | `assert result["error"] == "Unknown tool: bad_name"` |

### 6.8 Agentic Loop (FEAT-014)

| # | Scenario | Expected Result | Verification |
|---|----------|-----------------|--------------|
| 1 | `process_message("hello", valid_token)` | `{"success": True, "response": str}` | `assert result["success"]; assert isinstance(result["response"], str)` |
| 2 | `process_message("", valid_token)` | `{"success": False, "error": "empty_message"}` | `assert result["error"] == "empty_message"` |
| 3 | `process_message("  ", valid_token)` | `{"success": False, "error": "empty_message"}` | `assert result["error"] == "empty_message"` |
| 4 | `process_message(msg, expired_token)` | `{"success": False, "error": "session_expired"}` | `assert result["error"] == "session_expired"` |
| 5 | `process_message(msg, invalid_token)` | `{"success": False, "error": "session_not_found"}` | `assert result["error"] == "session_not_found"` |
| 6 | Tool dispatch routes to correct function | `list_products` → `list_products()` called | Mock `list_products`; assert it was called |
| 7 | Unknown tool name in API response | Error tool result appended to messages | Assert tool result contains "Unknown tool" |
| 8 | Loop terminates on `stop` reason | Returns response, no infinite loop | Mock API returns `stop` immediately; assert single API call |
| 9 | Loop terminates on `length` reason | Returns partial response without error | Mock API returns `length`; assert response contains partial content |
| 10 | Loop terminates at `MAX_TOOL_ITERATIONS` | Returns fallback message after 10 iterations | Mock API returns `tool_calls` every time; assert fallback after 10 iterations |
| 11 | History persisted to session file | File exists and contains correct JSON | `assert session_file.exists(); assert valid_json` |
| 12 | History loaded from session file | Previous messages included in API call | Mock API; assert history messages sent |
| 13 | History truncated when exceeding limit | Only last `MESSAGE_HISTORY_LIMIT` exchanges kept | Create 25 exchanges; assert persisted file has ≤ 20 exchanges |
| 14 | Corrupted session file starts fresh | `_load_history` returns `[]` | Create invalid JSON file; assert history == `[]` |
| 15 | API timeout → retry → success | Retry succeeds; response returned | Mock first call raises `APITimeoutError`, second succeeds |
| 16 | API timeout → retry → failure | `{"success": False, "error": "api_error"}` | Mock both calls raise `APITimeoutError` |
| 17 | API 429 → backoff → success | Retry after 2s succeeds | Mock first call raises `RateLimitError`, second succeeds |
| 18 | API 429 → 2 backoffs → failure | `{"success": False, "error": "api_error"}` | Mock 3 consecutive `RateLimitError` |
| 19 | API 401 (auth error) → no retry | Immediate error; no retry calls | Mock `AuthenticationError`; assert only 1 API call |
| 20 | API connection error → retry → failure | `{"success": False, "error": "api_error"}` | Mock 2 consecutive `APIConnectionError` |
| 21 | Session file not created when no API call | Empty message creates no file | `process_message("", token)`; assert no session file written |
| 22 | Tool result JSON serialization | All tool results serialized as strings | Assert `messages` contains `"content": json.dumps(result)` for tool messages |

### 6.9 Concurrency Requirements

| # | Scenario | Expected Behavior |
|---|----------|-------------------|
| 1 | Concurrent `place_order` for same product, last item | One succeeds, all others get `"insufficient_stock"` |
| 2 | Concurrent `cancel_order` and `modify_order` for same order | `BEGIN IMMEDIATE` serializes; one wins, other sees updated status |
| 3 | Concurrent `process_message` for same session (different tokens = separate files) | Independent; no lock contention on different files |
| 4 | Concurrent `process_message` for same session token | Last writer wins for history file (see §8 Out of Scope for a proper fix) |
| 5 | Concurrent `search_products` (read-only) | No locking; both succeed, same result |

### 6.10 Performance Benchmarks (Local SQLite, SSD, Python 3.12)

| Operation | P95 Target | Measurement Method |
|-----------|------------|-------------------|
| `list_products` (100 products) | < 20 ms | `timeit` median over 100 runs |
| `get_product` (single lookup) | < 10 ms | `timeit` median over 1000 runs |
| `search_products` (fuzzy match) | < 20 ms | `timeit` median over 100 runs |
| `place_order` (stock check + insert + update) | < 30 ms | `timeit` median over 100 runs |
| `get_order` (with JOIN) | < 15 ms | `timeit` median over 1000 runs |
| `list_user_orders` (10 orders) | < 15 ms | `timeit` median over 100 runs |
| `cancel_order` (status check + update + stock restore) | < 30 ms | `timeit` median over 100 runs |
| `modify_order` (increase, stock check) | < 35 ms | `timeit` median over 100 runs |
| Pydantic model validation (`OrderInput`) | < 1 ms | `timeit` median over 10000 runs |
| `process_message` (no tool calls, mock API) | < 50 ms (excluding API call) | `timeit` median over 100 runs (API call mocked to 0ms) |

---

## 7. Programmatic Acceptance Criteria (Definition of Done)

The following table defines the **exact test cases a junior dev must implement** to consider Layers 2 and 3 complete.

| ID | Test Function Name | Scenario | Expected Result | Verification |
|----|-------------------|----------|-----------------|--------------|
| **Product Catalog & Browsing** |
| AC-101 | `test_list_products_returns_products` | Products exist in DB | List of product dicts | `assert isinstance(result, list); assert len(result) > 0` |
| AC-102 | `test_list_products_empty_catalog` | No products in DB | `[]` | `assert result == []` |
| AC-103 | `test_get_product_found` | Valid product_id | `{"success": True, "product": {dict}}` with all fields | `assert result["success"]; assert "name" in result["product"]` |
| AC-104 | `test_get_product_not_found` | Non-existent product_id | `{"success": False, "error": "product_not_found"}` | `assert result["error"] == "product_not_found"` |
| AC-105 | `test_get_product_invalid_id` | product_id = 0 or negative | `{"success": False, "error": "product_not_found"}` | `assert result["error"] == "product_not_found"` |
| AC-106 | `test_search_products_found` | Query matches name | List with matching products | `assert len(result) >= 1` |
| AC-107 | `test_search_products_not_found` | No matches | `[]` | `assert result == []` |
| AC-108 | `test_search_products_empty_query` | Empty or whitespace query | `[]` | `assert result == []` |
| AC-109 | `test_search_products_case_insensitive` | Case mismatch | Matching products returned | `assert len(result) >= 1` |
| AC-110 | `test_search_products_description_match` | Query matches description | Matching products returned | `assert len(result) >= 1` |
| **Place Order** |
| AC-111 | `test_place_order_success` | Valid product, sufficient stock | `{"success": True, "order_id": int}` | `assert result["success"]; assert isinstance(result["order_id"], int)` |
| AC-112 | `test_place_order_stock_decremented` | After successful order | Stock decreased by quantity | `assert fetch_product(pid)["stock_quantity"] == original - qty` |
| AC-113 | `test_place_order_insufficient_stock` | quantity > stock | `{"success": False, "error": "insufficient_stock"}` | `assert result["error"] == "insufficient_stock"` |
| AC-114 | `test_place_order_product_not_found` | Non-existent product_id | `{"success": False, "error": "product_not_found"}` | `assert result["error"] == "product_not_found"` |
| AC-115 | `test_place_order_invalid_quantity_zero` | quantity = 0 | `{"success": False, "error": "invalid_quantity"}` | `assert result["error"] == "invalid_quantity"` |
| AC-116 | `test_place_order_invalid_quantity_negative` | quantity = -1 | `{"success": False, "error": "invalid_quantity"}` | `assert result["error"] == "invalid_quantity"` |
| AC-117 | `test_place_order_stock_not_exposed` | Check success return dict | No stock info in response | `assert "stock_quantity" not in str(result)` |
| AC-118 | `test_place_order_status_pending` | Order inserted | `status == "pending"` | `assert fetch_order(order_id)["status"] == "pending"` |
| AC-119 | `test_place_order_begin_immediate_used` | Transaction isolation | Code review: `BEGIN IMMEDIATE` before read-write sequence | Static analysis |
| AC-120 | `test_concurrent_place_order_last_item` | 10 threads for last unit | 1 success, 9 insufficient_stock, no exceptions | Threaded test |
| **Order Status & History** |
| AC-121 | `test_get_order_success` | Valid order, correct user | `{"success": True, "order": {...}}` with product_name | `assert result["success"]; assert "product_name" in result["order"]` |
| AC-122 | `test_get_order_not_found` | Non-existent order_id | `{"success": False, "error": "order_not_found"}` | `assert result["error"] == "order_not_found"` |
| AC-123 | `test_get_order_wrong_user` | Other user's order_id | `{"success": False, "error": "order_not_found"}` | Same error as non-existent |
| AC-124 | `test_list_user_orders_has_orders` | User has orders | `{"success": True, "orders": [...]}` | `assert len(result["orders"]) > 0` |
| AC-125 | `test_list_user_orders_newest_first` | Multiple orders | IDs in descending order | `assert all(a >= b for a,b in zip(ids, ids[1:]))` |
| AC-126 | `test_list_user_orders_empty` | User has no orders | `{"success": True, "orders": []}` | `assert result["orders"] == []` |
| **Cancel Order** |
| AC-127 | `test_cancel_order_pending_success` | Cancel pending order | `{"success": True, "order_id": int}`; status = "cancelled" | `assert result["success"]; assert order.status == "cancelled"` |
| AC-128 | `test_cancel_order_stock_restored` | After cancellation | Stock restored by order quantity | `assert stock == original_stock + order_qty` |
| AC-129 | `test_cancel_order_fulfilled_rejected` | Fulfilled order | `{"success": False, "error": "order_fulfilled"}` | `assert result["error"] == "order_fulfilled"` |
| AC-130 | `test_cancel_order_already_cancelled_idempotent` | Already cancelled | `{"success": True, "order_id": int}`; no stock change | `assert result["success"]; assert stock unchanged` |
| AC-131 | `test_cancel_order_not_found` | Non-existent order | `{"success": False, "error": "order_not_found"}` | `assert result["error"] == "order_not_found"` |
| AC-132 | `test_cancel_order_wrong_user` | Other user's order | `{"success": False, "error": "order_not_found"}` | Same as non-existent |
| **Modify Order** |
| AC-133 | `test_modify_order_increase_quantity` | Increase, sufficient stock | `{"success": True, "new_quantity": 5}` | `assert result["new_quantity"] == 5` |
| AC-134 | `test_modify_order_increase_stock_decremented` | Stock decreased by delta | `assert stock == original - (5 - 2)` | Delta-specific check |
| AC-135 | `test_modify_order_decrease_quantity` | Decrease, stock restored | `{"success": True, "new_quantity": 1}`; stock increased | `assert stock == original + (2 - 1)` |
| AC-136 | `test_modify_order_increase_insufficient_stock` | Stock can't cover delta | `{"success": False, "error": "insufficient_stock"}` | `assert result["error"] == "insufficient_stock"` |
| AC-137 | `test_modify_order_fulfilled_rejected` | Fulfilled order | `{"success": False, "error": "order_fulfilled"}` | `assert result["error"] == "order_fulfilled"` |
| AC-138 | `test_modify_order_cancelled_rejected` | Cancelled order | `{"success": False, "error": "order_cancelled"}` | `assert result["error"] == "order_cancelled"` |
| AC-139 | `test_modify_order_noop_same_quantity` | new_quantity == current | `{"success": True, "new_quantity": same}`; no DB writes | `assert result["success"]; assert result["new_quantity"] == current` |
| AC-140 | `test_modify_order_invalid_quantity_zero` | new_quantity = 0 | `{"success": False, "error": "invalid_quantity"}` | `assert result["error"] == "invalid_quantity"` |
| AC-141 | `test_modify_order_not_found` | Non-existent order | `{"success": False, "error": "order_not_found"}` | `assert result["error"] == "order_not_found"` |
| AC-142 | `test_modify_order_wrong_user` | Other user's order | `{"success": False, "error": "order_not_found"}` | Same as non-existent |
| **Pydantic Models** |
| AC-143 | `test_orderinput_valid` | Valid product_id, quantity | Model created | `assert model.product_id == 1; assert model.quantity == 5` |
| AC-144 | `test_orderinput_invalid_quantity_zero` | quantity = 0 | `ValidationError` | `pytest.raises(ValidationError)` |
| AC-145 | `test_orderinput_invalid_quantity_negative` | quantity = -1 | `ValidationError` | `pytest.raises(ValidationError)` |
| AC-146 | `test_ordermodifyinput_invalid_quantity` | new_quantity = 0 | `ValidationError` | `pytest.raises(ValidationError)` |
| AC-147 | `test_usercreate_username_short` | "ab" | `ValidationError` | `pytest.raises(ValidationError)` |
| AC-148 | `test_usercreate_password_short` | "short" | `ValidationError` | `pytest.raises(ValidationError)` |
| AC-149 | `test_product_negative_stock` | stock_quantity = -1 | `ValidationError` | `pytest.raises(ValidationError)` |
| **Tool Definitions** |
| AC-150 | `test_tool_definitions_count` | All 8 tools defined | `len(TOOL_DEFINITIONS) == 8` | Simple assertion |
| AC-151 | `test_tool_definitions_unique_names` | No duplicate names | All names unique | `assert len(names) == len(set(names))` |
| AC-152 | `test_tool_map_matches_definitions` | All schemas have function | `TOOL_MAP` keys = schema names | `assert set(keys) == set(names)` |
| AC-153 | `test_list_products_no_parameters` | No required params | Empty properties | `assert tool["parameters"]["properties"] == {}` |
| AC-154 | `test_place_order_no_user_id_in_schema` | user_id not exposed to LLM | `"user_id" not in properties` | `assert "user_id" not in tool["parameters"]["properties"]` |
| AC-155 | `test_user_id_tools_count` | 5 tools need user_id | `len(USER_ID_TOOLS) == 5` | Simple assertion |
| AC-156 | `test_unknown_tool_name_handled` | Dispatch nonexistent tool | Error dict returned | `assert "Unknown tool" in str(result)` |
| AC-157 | `test_tool_catches_exception` | Tool raises unexpectedly | Error dict, not exception | Mock function raises; assert error returned |
| **Agent Loop** |
| AC-158 | `test_process_message_basic_response` | Valid session, no tool calls | `{"success": True, "response": str}` | `assert result["success"]; assert isinstance(result["response"], str)` |
| AC-159 | `test_process_message_empty_input` | Empty or whitespace | `{"success": False, "error": "empty_message"}` | `assert result["error"] == "empty_message"` |
| AC-160 | `test_process_message_session_expired` | Expired token | `{"success": False, "error": "session_expired"}` | `assert result["error"] == "session_expired"` |
| AC-161 | `test_process_message_session_not_found` | Invalid token | `{"success": False, "error": "session_not_found"}` | `assert result["error"] == "session_not_found"` |
| AC-162 | `test_tool_dispatch_correct_function` | list_products called | Mock called with no args | `mock_list_products.assert_called_once()` |
| AC-163 | `test_tool_dispatch_user_id_injected` | place_order gets user_id | user_id in kwargs | `mock_place_order.assert_called_with(product_id=1, quantity=2, user_id=42)` |
| AC-164 | `test_unknown_tool_in_api_response` | Unknown tool name | Tool result contains error | `assert "Unknown tool" in tool_result_content` |
| AC-165 | `test_loop_terminates_on_stop` | finish_reason = "stop" | Returns response; single API call | Mock stops after one call |
| AC-166 | `test_loop_terminates_on_length` | finish_reason = "length" | Returns partial response | `assert "response" in result` |
| AC-167 | `test_loop_max_iterations_guard` | 10 tool_calls in a row | Returns fallback message | `assert "too many steps" in result["response"].lower()` |
| AC-168 | `test_history_persistence` | After process_message | Session file exists with correct JSON | `assert session_file.exists(); assert json.loads(session_file.read_text())` |
| AC-169 | `test_history_loaded_on_subsequent_call` | Second call includes history | Previous messages in API call | Mock API; assert messages contain history |
| AC-170 | `test_history_truncation` | Exceeds MESSAGE_HISTORY_LIMIT | Last 20 exchanges preserved | `assert len(persisted) <= 20` |
| AC-171 | `test_corrupted_session_file_starts_fresh` | Invalid JSON in session file | Empty history | `assert history == []` |
| AC-172 | `test_api_timeout_retry_success` | First call times out, second succeeds | Response returned | `assert result["success"]` |
| AC-173 | `test_api_timeout_retry_failure` | Both calls time out | Error dict returned | `assert result["error"] == "api_error"` |
| AC-174 | `test_api_rate_limit_backoff` | 429 then success | Response returned after retry | `assert result["success"]` |
| AC-175 | `test_api_rate_limit_exhausted` | 3x 429 | Error dict returned | `assert result["error"] == "api_error"` |
| AC-176 | `test_api_auth_error_no_retry` | 401 | Error dict; 1 API call only | `assert result["error"] == "api_error"; assert api_calls == 1` |
| AC-177 | `test_api_connection_error` | Connection fails twice | Error dict returned | `assert result["error"] == "api_error"` |
| AC-178 | `test_atomic_session_file_write` | Crash during write | Original file intact (tmp not swapped) | Test by simulating failure before os.replace |
| AC-179 | `test_tool_result_appended_as_json_string` | Tool result in messages | `isinstance(msg["content"], str)` | `assert isinstance(tool_msg["content"], str)` |
| AC-180 | `test_system_prompt_not_leaked` | User message not in system prompt | No user content concatenation | Code review |

---

## 8. Out of Scope

The following are **explicitly excluded** from Layers 2 and 3 and belong to later layers:

| Feature | Layer | Spec Document |
|---------|-------|---------------|
| CLI commands (`register`, `login`, `chat`, REPL) | Layer 4 | `Layer_4.md` |
| `getpass` password input / token file persistence | Layer 4 | `Layer_4.md` |
| Order fulfillment (transition `pending → fulfilled`) | Layer 5 (external integration) | `Layer_5.md` |
| Seed data script (`seed.py`) | Layer 5 | `Layer_5.md` |
| Admin functions (restock, user management) | Layer 5 | `Layer_5.md` |
| Session file cleanup on expiry | Layer 5 | `Layer_5.md` |
| Concurrent session file writes (locking/mutex for same token) | Layer 5 | `Layer_5.md` |
| Conversation history export / clearing | Layer 5 | `Layer_5.md` |
| Multi-turn tool call confirmation (LLM already confirms) | Layer 3 | (LLM behavior, not code) |
| Order filtering/pagination | Layer 5 | `Layer_5.md` |
| Product categories, sorting, filtering | Layer 5 | `Layer_5.md` |
| Price calculations, totals, tax | Layer 5 | `Layer_5.md` |
| Web/API server mode | Layer 6+ | Future |
| Streaming responses from LLM | Layer 4 | `Layer_4.md` |
| Authentication tests (`test_auth.py`) | Layer 6 | `Layer_6.md` |
| Tools tests (`test_tools.py`) | Layer 6 | `Layer_6.md` |
| Agent tests (`test_agent.py`) | Layer 6 | `Layer_6.md` |
| Test fixtures (`conftest.py`) | Layer 6 | `Layer_6.md` |
| Database tests (`test_db.py`) | Layer 6 | `Layer_6.md` |

---

*End of Layer 2 & 3 Specification*