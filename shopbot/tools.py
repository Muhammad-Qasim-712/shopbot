"""LLM-callable tool wrappers, JSON Schema definitions, and dispatch map —
Layer 3 (FEAT-013).

Tool wrappers are thin adapters: they validate LLM-proposed parameters via
Pydantic, then delegate to the core domain functions in ``shopbot.orders``.
``user_id`` is never exposed as an LLM-visible parameter — it is injected by
the agent loop from the validated session (see ``USER_ID_TOOLS``).
"""

from typing import Any, Callable

import pydantic

from shopbot.models import OrderInput, OrderModifyInput
from shopbot.orders import (
    cancel_order as _cancel_order,
    get_order as _get_order,
    get_product as _get_product,
    list_products as _list_products,
    list_user_orders as _list_user_orders,
    modify_order as _modify_order,
    place_order as _place_order,
    search_products as _search_products,
)

# ---------------------------------------------------------------------------
# Tool functions
# ---------------------------------------------------------------------------


def list_products() -> list[dict[str, object]]:
    """List all available products in the catalog.

    Returns an array of product objects with id, name, price, stock_quantity,
    and description. Returns an empty array if no products exist.
    """
    return _list_products()


def get_product(product_id: int) -> dict[str, object]:
    """Get details for a single product by its ID.

    Returns a product dict with id, name, price, stock_quantity, and
    description wrapped in a success envelope. Returns an error dict if the
    product is not found.
    """
    return _get_product(product_id)


def search_products(query: str) -> list[dict[str, object]]:
    """Search products by name or description (case-insensitive).

    Returns matching products with id, name, price, stock_quantity, and
    description. Returns an empty array if no matches are found.
    """
    return _search_products(query)


def place_order(product_id: int, quantity: int, user_id: int) -> dict[str, object]:
    """Place an order for a product. Checks stock availability before ordering.

    Uses a race-safe transaction to prevent overselling. Stock is decremented
    atomically with order creation. Requires an authenticated session. The
    user_id is automatically provided by the agent loop — not by the LLM.
    """
    try:
        input_data = OrderInput(product_id=product_id, quantity=quantity)
    except pydantic.ValidationError as e:
        return {"success": False, "error": "validation_error", "details": str(e)}
    return _place_order(user_id, input_data.product_id, input_data.quantity)


def get_order(order_id: int, user_id: int) -> dict[str, object]:
    """Get the status and details of a specific order.

    Returns product name, quantity, status (pending/fulfilled/cancelled),
    and creation date. Only returns orders belonging to the authenticated
    user. The user_id is automatically provided by the agent loop — not by
    the LLM.
    """
    return _get_order(order_id, user_id)


def list_my_orders(user_id: int) -> dict[str, object]:
    """List all orders for the authenticated user, newest first.

    Returns an array of orders with product name, quantity, status, and
    creation date. Returns an empty array if no orders exist. The user_id is
    automatically provided by the agent loop — not by the LLM.
    """
    return _list_user_orders(user_id)


def cancel_order(order_id: int, user_id: int) -> dict[str, object]:
    """Cancel a pending order. Stock is restored to inventory.

    Only pending orders can be cancelled. Fulfilled orders are rejected.
    Already-cancelled orders return success without changes (idempotent).
    The user_id is automatically provided by the agent loop — not by the
    LLM.
    """
    return _cancel_order(order_id, user_id)


def modify_order(order_id: int, new_quantity: int, user_id: int) -> dict[str, object]:
    """Modify the quantity of a pending order.

    When increasing quantity, checks that sufficient stock exists. When
    decreasing quantity, excess stock is returned to inventory. Fulfilled
    and cancelled orders cannot be modified. The user_id is automatically
    provided by the agent loop — not by the LLM.
    """
    try:
        input_data = OrderModifyInput(order_id=order_id, new_quantity=new_quantity)
    except pydantic.ValidationError as e:
        return {"success": False, "error": "validation_error", "details": str(e)}
    return _modify_order(input_data.order_id, user_id, input_data.new_quantity)


# ---------------------------------------------------------------------------
# Tool registry
# ---------------------------------------------------------------------------

TOOL_DEFINITIONS: list[dict[str, Any]] = [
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
    },
    {
        "type": "function",
        "function": {
            "name": "get_product",
            "description": get_product.__doc__,
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "integer",
                        "description": "The product ID to look up",
                    },
                },
                "required": ["product_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": search_products.__doc__,
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "Search term to match against product names "
                            "and descriptions"
                        ),
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "place_order",
            "description": place_order.__doc__,
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "integer",
                        "description": "The product ID to order",
                    },
                    "quantity": {
                        "type": "integer",
                        "minimum": 1,
                        "description": "Quantity to order (must be >= 1)",
                    },
                },
                "required": ["product_id", "quantity"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_order",
            "description": get_order.__doc__,
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "integer",
                        "description": "The order ID to look up",
                    },
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_my_orders",
            "description": list_my_orders.__doc__,
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_order",
            "description": cancel_order.__doc__,
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "integer",
                        "description": "The order ID to cancel",
                    },
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "modify_order",
            "description": modify_order.__doc__,
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "integer",
                        "description": "The order ID to modify",
                    },
                    "new_quantity": {
                        "type": "integer",
                        "minimum": 1,
                        "description": "New quantity (must be >= 1)",
                    },
                },
                "required": ["order_id", "new_quantity"],
            },
        },
    },
]

TOOL_MAP: dict[str, Callable[..., Any]] = {
    "list_products": list_products,
    "get_product": get_product,
    "search_products": search_products,
    "place_order": place_order,
    "get_order": get_order,
    "list_my_orders": list_my_orders,
    "cancel_order": cancel_order,
    "modify_order": modify_order,
}

# Tools that change an order. The agent loop runs them only after the customer
# has seen the details and replied (see ``agent._needs_confirmation``).
CONFIRM_TOOLS = {"place_order", "cancel_order", "modify_order"}

USER_ID_TOOLS = {
    "place_order",
    "get_order",
    "list_my_orders",
    "cancel_order",
    "modify_order",
}
