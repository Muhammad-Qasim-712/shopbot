"""Product catalog, order placement, status, cancellation & modification —
Layer 2 (FEAT-007..011).

Pure service-layer functions for browsing products and managing orders. No
CLI, no LLM integration. All functions accept an optional ``conn`` parameter
for transaction composition. When ``conn`` is ``None`` (default), write
operations open/close their own connection and run in their own
``BEGIN IMMEDIATE`` transaction to prevent stock-check races.
"""

import sqlite3

from shopbot.db import (
    fetch_all_products,
    fetch_order,
    fetch_order_with_product,
    fetch_orders_by_user_with_product,
    fetch_product,
    get_connection,
    insert_order,
    search_products as _db_search_products,
    update_order_quantity,
    update_order_status,
    update_stock,
)

# ---------------------------------------------------------------------------
# Product Catalog & Browsing (FEAT-007)
# ---------------------------------------------------------------------------


def list_products(conn: sqlite3.Connection | None = None) -> list[dict[str, object]]:
    """List all products in the catalog, ordered by id ascending.

    Never raises — an empty catalog is a valid state, not an error.
    """
    return fetch_all_products(conn=conn)


def get_product(
    product_id: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Return a single product by id.

    Invalid ids (``<= 0``) are treated uniformly as not found — no
    enumeration of valid id ranges.
    """
    if product_id <= 0:
        return {"success": False, "error": "product_not_found"}

    product = fetch_product(product_id, conn=conn)
    if product is None:
        return {"success": False, "error": "product_not_found"}
    return {"success": True, "product": product}


def search_products(
    query: str,
    conn: sqlite3.Connection | None = None,
) -> list[dict[str, object]]:
    """Search products by name or description (case-insensitive substring).

    An empty or whitespace-only query returns ``[]`` immediately — no DB
    query is issued.
    """
    if not query.strip():
        return []
    return _db_search_products(query, conn=conn)


# ---------------------------------------------------------------------------
# Place Order with Stock Validation (FEAT-008)
# ---------------------------------------------------------------------------


def place_order(
    user_id: int,
    product_id: int,
    quantity: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Place an order for a product.

    Checks stock availability before inserting. Uses ``BEGIN IMMEDIATE`` to
    prevent concurrent race conditions on the last unit of inventory. Never
    exposes the product's remaining stock in the success response.
    """
    if quantity <= 0:
        return {"success": False, "error": "invalid_quantity"}

    owned = conn is None
    c: sqlite3.Connection = conn if conn is not None else get_connection()

    try:
        if owned:
            c.execute("BEGIN IMMEDIATE")

        product = fetch_product(product_id, conn=c)
        if product is None:
            if owned:
                c.rollback()
            return {"success": False, "error": "product_not_found"}

        if product["stock_quantity"] < quantity:
            if owned:
                c.rollback()
            return {"success": False, "error": "insufficient_stock"}

        order_id = insert_order(user_id, product_id, quantity, conn=c)
        update_stock(product_id, -quantity, conn=c)

        if owned:
            c.commit()
        return {"success": True, "order_id": order_id}
    except sqlite3.Error:
        if owned:
            c.rollback()
        return {"success": False, "error": "order_failed"}
    finally:
        if owned:
            c.close()


# ---------------------------------------------------------------------------
# Order Status & History (FEAT-009)
# ---------------------------------------------------------------------------


def get_order(
    order_id: int,
    user_id: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Return a single order by id, with product name, verifying ownership.

    Cross-user access returns the same error as a non-existent order — no
    enumeration.
    """
    order = fetch_order_with_product(order_id, conn=conn)
    if order is None or order["user_id"] != user_id:
        return {"success": False, "error": "order_not_found"}

    return {
        "success": True,
        "order": {
            "id": order["id"],
            "product_id": order["product_id"],
            "product_name": order["product_name"],
            "quantity": order["quantity"],
            "status": order["status"],
            "created_at": order["created_at"],
        },
    }


def list_user_orders(
    user_id: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Return all orders for a user, newest first, with product names.

    Never raises — an empty order history is a valid state, not an error.
    """
    orders = fetch_orders_by_user_with_product(user_id, conn=conn)
    return {
        "success": True,
        "orders": [
            {
                "id": o["id"],
                "product_id": o["product_id"],
                "product_name": o["product_name"],
                "quantity": o["quantity"],
                "status": o["status"],
                "created_at": o["created_at"],
            }
            for o in orders
        ],
    }


# ---------------------------------------------------------------------------
# Cancel Order (FEAT-010)
# ---------------------------------------------------------------------------


def cancel_order(
    order_id: int,
    user_id: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Cancel a pending order. Restores stock. Idempotent on already-
    cancelled orders. Rejects fulfilled orders.
    """
    owned = conn is None
    c: sqlite3.Connection = conn if conn is not None else get_connection()

    try:
        if owned:
            c.execute("BEGIN IMMEDIATE")

        order = fetch_order(order_id, conn=c)
        if order is None or order["user_id"] != user_id:
            if owned:
                c.rollback()
            return {"success": False, "error": "order_not_found"}

        if order["status"] == "fulfilled":
            if owned:
                c.rollback()
            return {"success": False, "error": "order_fulfilled"}

        if order["status"] == "cancelled":
            if owned:
                c.rollback()
            return {"success": True, "order_id": order_id}

        update_order_status(order_id, "cancelled", conn=c)
        update_stock(order["product_id"], order["quantity"], conn=c)

        if owned:
            c.commit()
        return {"success": True, "order_id": order_id}
    except sqlite3.Error:
        if owned:
            c.rollback()
        return {"success": False, "error": "cancel_failed"}
    finally:
        if owned:
            c.close()


# ---------------------------------------------------------------------------
# Modify Order (FEAT-011)
# ---------------------------------------------------------------------------


def modify_order(
    order_id: int,
    user_id: int,
    new_quantity: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Modify the quantity of a pending order.

    Stock is re-checked on increase (only the delta, not the full new
    quantity); stock is restored on decrease. A no-op (unchanged quantity)
    performs no DB writes.
    """
    if new_quantity <= 0:
        return {"success": False, "error": "invalid_quantity"}

    owned = conn is None
    c: sqlite3.Connection = conn if conn is not None else get_connection()

    try:
        if owned:
            c.execute("BEGIN IMMEDIATE")

        order = fetch_order(order_id, conn=c)
        if order is None or order["user_id"] != user_id:
            if owned:
                c.rollback()
            return {"success": False, "error": "order_not_found"}

        if order["status"] == "fulfilled":
            if owned:
                c.rollback()
            return {"success": False, "error": "order_fulfilled"}

        if order["status"] == "cancelled":
            if owned:
                c.rollback()
            return {"success": False, "error": "order_cancelled"}

        delta = new_quantity - order["quantity"]
        if delta == 0:
            if owned:
                c.rollback()
            return {
                "success": True,
                "order_id": order_id,
                "new_quantity": new_quantity,
            }

        if delta > 0:
            product = fetch_product(order["product_id"], conn=c)
            if product is None or product["stock_quantity"] < delta:
                if owned:
                    c.rollback()
                return {"success": False, "error": "insufficient_stock"}

        update_order_quantity(order_id, new_quantity, conn=c)
        update_stock(order["product_id"], -delta, conn=c)

        if owned:
            c.commit()
        return {"success": True, "order_id": order_id, "new_quantity": new_quantity}
    except sqlite3.Error:
        if owned:
            c.rollback()
        return {"success": False, "error": "modify_failed"}
    finally:
        if owned:
            c.close()
