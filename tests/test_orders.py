"""Tests for FEAT-007..011: Product catalog, orders, cancel & modify.

Covers AC-101 through AC-142 from ``docs/specs/Layer_2&3.md`` §7, plus the
§3 edge-case table and §6 acceptance tables.

TDD red-phase: ``shopbot.orders`` does not exist yet. Target symbols are
imported INSIDE each test (via the ``_orders`` helper) so that the missing
module surfaces as a per-test FAILURE (not a collection error, not a skip).
"""

import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

import pytest

# Ensure config can import
os.environ.setdefault("OPENROUTER_API_KEY", "test-key-for-tests")
if "shopbot.config" in sys.modules:
    del sys.modules["shopbot.config"]


def _orders():
    """Import the domain functions from shopbot.orders (fail loudly if absent)."""
    try:
        from shopbot.orders import (
            list_products,
            get_product,
            search_products,
            place_order,
            get_order,
            list_user_orders,
            cancel_order,
            modify_order,
        )
    except ImportError:
        pytest.fail("shopbot.orders not implemented yet")
    return {
        "list_products": list_products,
        "get_product": get_product,
        "search_products": search_products,
        "place_order": place_order,
        "get_order": get_order,
        "list_user_orders": list_user_orders,
        "cancel_order": cancel_order,
        "modify_order": modify_order,
    }


# ---------------------------------------------------------------------------
# Product Catalog & Browsing (FEAT-007) — AC-101..AC-110
# ---------------------------------------------------------------------------


class TestProductCatalog:
    """AC-101 through AC-110: product listing, lookup, and search."""

    def test_list_products_returns_products(self, in_memory_db, sample_products):
        # AC-101: products exist -> non-empty list of dicts
        # Arrange
        fns = _orders()
        # Act
        result = fns["list_products"](conn=in_memory_db)
        # Assert
        assert isinstance(result, list)
        assert len(result) > 0
        assert result[0]["id"] < result[1]["id"]  # ordered by id ascending

    def test_list_products_empty_catalog(self, in_memory_db):
        # AC-102: no products -> []
        # Arrange
        fns = _orders()
        # Act
        result = fns["list_products"](conn=in_memory_db)
        # Assert
        assert result == []

    def test_get_product_found(self, in_memory_db, sample_product):
        # AC-103: valid product_id -> success envelope with full product dict
        # Arrange
        fns = _orders()
        # Act
        result = fns["get_product"](sample_product["id"], conn=in_memory_db)
        # Assert
        assert result["success"] is True
        assert "name" in result["product"]
        for field in ("id", "name", "price", "stock_quantity", "description"):
            assert field in result["product"]

    def test_get_product_not_found(self, in_memory_db, sample_product):
        # AC-104: non-existent product_id -> product_not_found
        # Arrange
        fns = _orders()
        # Act
        result = fns["get_product"](999999, conn=in_memory_db)
        # Assert
        assert result["success"] is False
        assert result["error"] == "product_not_found"

    @pytest.mark.parametrize("bad_id", [0, -1])
    def test_get_product_invalid_id(self, in_memory_db, sample_product, bad_id):
        # AC-105: product_id 0 or negative -> product_not_found (uniform)
        # Arrange
        fns = _orders()
        # Act
        result = fns["get_product"](bad_id, conn=in_memory_db)
        # Assert
        assert result["success"] is False
        assert result["error"] == "product_not_found"

    def test_search_products_found(self, in_memory_db, sample_products):
        # AC-106: query matches a product name
        # Arrange
        fns = _orders()
        # Act
        result = fns["search_products"]("mouse", conn=in_memory_db)
        # Assert
        assert len(result) >= 1
        assert "mouse" in result[0]["name"].lower()

    def test_search_products_not_found(self, in_memory_db, sample_products):
        # AC-107: no matches -> []
        # Arrange
        fns = _orders()
        # Act
        result = fns["search_products"]("nonexistent-widget", conn=in_memory_db)
        # Assert
        assert result == []

    @pytest.mark.parametrize("query", ["", "   "])
    def test_search_products_empty_query(self, in_memory_db, sample_products, query):
        # AC-108: empty/whitespace query -> [] (no DB query)
        # Arrange
        fns = _orders()
        # Act
        result = fns["search_products"](query, conn=in_memory_db)
        # Assert
        assert result == []

    def test_search_products_case_insensitive(self, in_memory_db, sample_products):
        # AC-109: case mismatch still matches
        # Arrange
        fns = _orders()
        # Act
        result = fns["search_products"]("MOUSE", conn=in_memory_db)
        # Assert
        assert len(result) >= 1
        assert "mouse" in result[0]["name"].lower()

    def test_search_products_description_match(self, in_memory_db, sample_products):
        # AC-110: query matches description text
        # Arrange
        fns = _orders()
        # Act
        result = fns["search_products"]("ergonomic", conn=in_memory_db)
        # Assert
        assert len(result) >= 1
        assert "ergonomic" in result[0]["description"].lower()


# ---------------------------------------------------------------------------
# Place Order (FEAT-008) — AC-111..AC-120
# ---------------------------------------------------------------------------


class TestPlaceOrder:
    """AC-111 through AC-120: order placement with stock validation."""

    def test_place_order_success(self, in_memory_db, sample_user, sample_product):
        # AC-111: valid product + sufficient stock -> success with order_id
        # Arrange
        fns = _orders()
        # Act
        result = fns["place_order"](
            sample_user["id"], sample_product["id"], 3, conn=in_memory_db
        )
        # Assert
        assert result["success"] is True
        assert isinstance(result["order_id"], int)

    def test_place_order_stock_decremented(
        self, in_memory_db, sample_user, sample_product
    ):
        # AC-112: stock decreased by ordered quantity
        # Arrange
        from shopbot.db import fetch_product

        fns = _orders()
        original = sample_product["stock_quantity"]
        # Act
        fns["place_order"](
            sample_user["id"], sample_product["id"], 4, conn=in_memory_db
        )
        # Assert
        remaining = fetch_product(sample_product["id"], conn=in_memory_db)
        assert remaining["stock_quantity"] == original - 4

    def test_place_order_insufficient_stock(
        self, in_memory_db, sample_user, sample_product
    ):
        # AC-113: quantity > stock -> insufficient_stock
        # Arrange
        fns = _orders()
        # Act
        result = fns["place_order"](
            sample_user["id"], sample_product["id"], 9999, conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "insufficient_stock"

    def test_place_order_product_not_found(self, in_memory_db, sample_user):
        # AC-114: non-existent product_id -> product_not_found
        # Arrange
        fns = _orders()
        # Act
        result = fns["place_order"](sample_user["id"], 999999, 1, conn=in_memory_db)
        # Assert
        assert result["success"] is False
        assert result["error"] == "product_not_found"

    def test_place_order_invalid_quantity_zero(
        self, in_memory_db, sample_user, sample_product
    ):
        # AC-115: quantity = 0 -> invalid_quantity (no DB query)
        # Arrange
        fns = _orders()
        # Act
        result = fns["place_order"](
            sample_user["id"], sample_product["id"], 0, conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "invalid_quantity"

    def test_place_order_invalid_quantity_negative(
        self, in_memory_db, sample_user, sample_product
    ):
        # AC-116: quantity = -1 -> invalid_quantity
        # Arrange
        fns = _orders()
        # Act
        result = fns["place_order"](
            sample_user["id"], sample_product["id"], -1, conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "invalid_quantity"

    def test_place_order_stock_not_exposed(
        self, in_memory_db, sample_user, sample_product
    ):
        # AC-117: success response never leaks remaining stock
        # Arrange
        fns = _orders()
        # Act
        result = fns["place_order"](
            sample_user["id"], sample_product["id"], 1, conn=in_memory_db
        )
        # Assert
        assert result["success"] is True
        assert "stock_quantity" not in str(result)

    def test_place_order_status_pending(
        self, in_memory_db, sample_user, sample_product
    ):
        # AC-118: inserted order has status "pending"
        # Arrange
        from shopbot.db import fetch_order

        fns = _orders()
        # Act
        result = fns["place_order"](
            sample_user["id"], sample_product["id"], 1, conn=in_memory_db
        )
        # Assert
        order = fetch_order(result["order_id"], conn=in_memory_db)
        assert order["status"] == "pending"

    def test_place_order_begin_immediate_used(self):
        # AC-119: static analysis — place_order uses BEGIN IMMEDIATE for the
        # read-then-write stock sequence.
        # Arrange
        _orders()  # fail if module missing
        import shopbot.orders as orders_mod

        source = __import__("inspect").getsource(orders_mod.place_order)
        # Act / Assert
        assert "BEGIN IMMEDIATE" in source

    @pytest.mark.slow
    def test_concurrent_place_order_last_item(self, tmp_path, monkeypatch):
        # AC-120: 10 threads race for the last unit -> exactly 1 success,
        # 9 insufficient_stock, no exceptions.
        # Arrange
        fns = _orders()
        place_order = fns["place_order"]

        import shopbot.db as db_mod
        from shopbot.db import (
            get_connection,
            CREATE_USERS,
            CREATE_SESSIONS,
            CREATE_PRODUCTS,
            CREATE_ORDERS,
        )

        db_file = tmp_path / "concurrent.db"
        monkeypatch.setattr(db_mod, "DB_PATH", db_file)

        setup = get_connection(db_path=db_file)
        setup.execute(CREATE_USERS)
        setup.execute(CREATE_SESSIONS)
        setup.execute(CREATE_PRODUCTS)
        setup.execute(CREATE_ORDERS)
        setup.execute(
            "INSERT INTO users (username, password_hash) VALUES ('racer', 'x')"
        )
        setup.execute(
            "INSERT INTO products (name, price, stock_quantity) VALUES ('Last', 1.0, 1)"
        )
        setup.commit()
        user_id = setup.execute("SELECT id FROM users").fetchone()["id"]
        product_id = setup.execute("SELECT id FROM products").fetchone()["id"]
        setup.close()

        results = []
        errors = []

        def attempt():
            try:
                results.append(place_order(user_id, product_id, 1))
            except Exception as exc:  # noqa: BLE001
                errors.append(exc)

        # Act
        with ThreadPoolExecutor(max_workers=10) as pool:
            futures = [pool.submit(attempt) for _ in range(10)]
            for f in as_completed(futures):
                pass

        # Assert
        assert errors == []
        successes = [r for r in results if r.get("success")]
        insufficient = [r for r in results if r.get("error") == "insufficient_stock"]
        assert len(successes) == 1
        assert len(insufficient) == 9


# ---------------------------------------------------------------------------
# Order Status & History (FEAT-009) — AC-121..AC-126
# ---------------------------------------------------------------------------


class TestOrderStatus:
    """AC-121 through AC-126: order lookup and history."""

    def test_get_order_success(self, in_memory_db, sample_user, sample_order):
        # AC-121: valid order owned by user -> success with product_name
        # Arrange
        fns = _orders()
        # Act
        result = fns["get_order"](
            sample_order["id"], sample_user["id"], conn=in_memory_db
        )
        # Assert
        assert result["success"] is True
        assert "product_name" in result["order"]
        assert result["order"]["status"] in ("pending", "fulfilled", "cancelled")

    def test_get_order_not_found(self, in_memory_db, sample_user):
        # AC-122: non-existent order_id -> order_not_found
        # Arrange
        fns = _orders()
        # Act
        result = fns["get_order"](999999, sample_user["id"], conn=in_memory_db)
        # Assert
        assert result["success"] is False
        assert result["error"] == "order_not_found"

    def test_get_order_wrong_user(self, in_memory_db, sample_order, other_user):
        # AC-123: another user's order -> order_not_found (no enumeration)
        # Arrange
        fns = _orders()
        # Act
        result = fns["get_order"](
            sample_order["id"], other_user["id"], conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "order_not_found"

    def test_list_user_orders_has_orders(self, in_memory_db, sample_user, sample_order):
        # AC-124: user has orders -> success with non-empty list
        # Arrange
        fns = _orders()
        # Act
        result = fns["list_user_orders"](sample_user["id"], conn=in_memory_db)
        # Assert
        assert result["success"] is True
        assert len(result["orders"]) > 0

    def test_list_user_orders_newest_first(
        self, in_memory_db, sample_user, sample_product
    ):
        # AC-125: orders returned newest-first (descending id)
        # Arrange
        conn = in_memory_db
        for _ in range(3):
            conn.execute(
                "INSERT INTO orders (user_id, product_id, quantity, status)"
                " VALUES (?, ?, 1, 'pending')",
                (sample_user["id"], sample_product["id"]),
            )
        conn.commit()
        fns = _orders()
        # Act
        result = fns["list_user_orders"](sample_user["id"], conn=in_memory_db)
        # Assert
        ids = [o["id"] for o in result["orders"]]
        assert all(a >= b for a, b in zip(ids, ids[1:]))

    def test_list_user_orders_empty(self, in_memory_db, sample_user):
        # AC-126: user with no orders -> success with empty list
        # Arrange
        fns = _orders()
        # Act
        result = fns["list_user_orders"](sample_user["id"], conn=in_memory_db)
        # Assert
        assert result["success"] is True
        assert result["orders"] == []

    def test_get_order_includes_product_name(
        self, in_memory_db, sample_user, sample_order, sample_product
    ):
        # §6.3/6: product_name matches the ordered product
        # Arrange
        fns = _orders()
        # Act
        result = fns["get_order"](
            sample_order["id"], sample_user["id"], conn=in_memory_db
        )
        # Assert
        assert result["order"]["product_name"] == sample_product["name"]


# ---------------------------------------------------------------------------
# Cancel Order (FEAT-010) — AC-127..AC-132
# ---------------------------------------------------------------------------


class TestCancelOrder:
    """AC-127 through AC-132: cancellation semantics."""

    def test_cancel_order_pending_success(
        self, in_memory_db, sample_user, sample_order
    ):
        # AC-127: cancel pending -> success + status becomes cancelled
        # Arrange
        from shopbot.db import fetch_order

        fns = _orders()
        # Act
        result = fns["cancel_order"](
            sample_order["id"], sample_user["id"], conn=in_memory_db
        )
        # Assert
        assert result["success"] is True
        order = fetch_order(sample_order["id"], conn=in_memory_db)
        assert order["status"] == "cancelled"

    def test_cancel_order_stock_restored(
        self, in_memory_db, sample_user, sample_order, sample_product
    ):
        # AC-128: cancelling restores stock by the ordered quantity
        # Arrange
        from shopbot.db import fetch_product

        fns = _orders()
        original_stock = sample_product["stock_quantity"]
        # Act
        fns["cancel_order"](sample_order["id"], sample_user["id"], conn=in_memory_db)
        # Assert
        product = fetch_product(sample_product["id"], conn=in_memory_db)
        assert product["stock_quantity"] == original_stock + sample_order["quantity"]

    def test_cancel_order_fulfilled_rejected(
        self, in_memory_db, sample_user, fulfilled_order
    ):
        # AC-129: fulfilled order cannot be cancelled
        # Arrange
        fns = _orders()
        # Act
        result = fns["cancel_order"](
            fulfilled_order["id"], sample_user["id"], conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "order_fulfilled"

    def test_cancel_order_already_cancelled_idempotent(
        self, in_memory_db, sample_user, cancelled_order, sample_product
    ):
        # AC-130: cancelling an already-cancelled order is idempotent (no stock change)
        # Arrange
        from shopbot.db import fetch_product

        fns = _orders()
        stock_before = fetch_product(sample_product["id"], conn=in_memory_db)[
            "stock_quantity"
        ]
        # Act
        result = fns["cancel_order"](
            cancelled_order["id"], sample_user["id"], conn=in_memory_db
        )
        # Assert
        assert result["success"] is True
        stock_after = fetch_product(sample_product["id"], conn=in_memory_db)[
            "stock_quantity"
        ]
        assert stock_after == stock_before

    def test_cancel_order_not_found(self, in_memory_db, sample_user):
        # AC-131: non-existent order -> order_not_found
        # Arrange
        fns = _orders()
        # Act
        result = fns["cancel_order"](999999, sample_user["id"], conn=in_memory_db)
        # Assert
        assert result["success"] is False
        assert result["error"] == "order_not_found"

    def test_cancel_order_wrong_user(self, in_memory_db, sample_order, other_user):
        # AC-132: another user's order -> order_not_found
        # Arrange
        fns = _orders()
        # Act
        result = fns["cancel_order"](
            sample_order["id"], other_user["id"], conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "order_not_found"


# ---------------------------------------------------------------------------
# Modify Order (FEAT-011) — AC-133..AC-142
# ---------------------------------------------------------------------------


class TestModifyOrder:
    """AC-133 through AC-142: quantity modification semantics."""

    def test_modify_order_increase_quantity(
        self, in_memory_db, sample_user, sample_order
    ):
        # AC-133: increase with sufficient stock -> success with new_quantity
        # Arrange
        fns = _orders()
        # Act
        result = fns["modify_order"](
            sample_order["id"], sample_user["id"], 5, conn=in_memory_db
        )
        # Assert
        assert result["success"] is True
        assert result["new_quantity"] == 5

    def test_modify_order_increase_stock_decremented(
        self, in_memory_db, sample_user, sample_order, sample_product
    ):
        # AC-134: stock decreased by the delta only (new - old)
        # Arrange
        from shopbot.db import fetch_product

        fns = _orders()
        original = sample_product["stock_quantity"]
        old_qty = sample_order["quantity"]
        # Act
        fns["modify_order"](sample_order["id"], sample_user["id"], 5, conn=in_memory_db)
        # Assert
        product = fetch_product(sample_product["id"], conn=in_memory_db)
        assert product["stock_quantity"] == original - (5 - old_qty)

    def test_modify_order_decrease_quantity(
        self, in_memory_db, sample_user, sample_order, sample_product
    ):
        # AC-135: decrease -> success + excess stock restored
        # Arrange
        from shopbot.db import fetch_product

        fns = _orders()
        original = sample_product["stock_quantity"]
        old_qty = sample_order["quantity"]
        # Act
        result = fns["modify_order"](
            sample_order["id"], sample_user["id"], 1, conn=in_memory_db
        )
        # Assert
        assert result["success"] is True
        assert result["new_quantity"] == 1
        product = fetch_product(sample_product["id"], conn=in_memory_db)
        assert product["stock_quantity"] == original + (old_qty - 1)

    def test_modify_order_increase_insufficient_stock(
        self, in_memory_db, sample_user, sample_order
    ):
        # AC-136: increase beyond available stock -> insufficient_stock
        # Arrange
        fns = _orders()
        # Act
        result = fns["modify_order"](
            sample_order["id"], sample_user["id"], 100000, conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "insufficient_stock"

    def test_modify_order_fulfilled_rejected(
        self, in_memory_db, sample_user, fulfilled_order
    ):
        # AC-137: fulfilled order cannot be modified
        # Arrange
        fns = _orders()
        # Act
        result = fns["modify_order"](
            fulfilled_order["id"], sample_user["id"], 3, conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "order_fulfilled"

    def test_modify_order_cancelled_rejected(
        self, in_memory_db, sample_user, cancelled_order
    ):
        # AC-138: cancelled order cannot be modified (distinct error)
        # Arrange
        fns = _orders()
        # Act
        result = fns["modify_order"](
            cancelled_order["id"], sample_user["id"], 3, conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "order_cancelled"

    def test_modify_order_noop_same_quantity(
        self, in_memory_db, sample_user, sample_order
    ):
        # AC-139: new_quantity == current -> success, no DB writes
        # Arrange
        fns = _orders()
        current = sample_order["quantity"]
        # Act
        result = fns["modify_order"](
            sample_order["id"], sample_user["id"], current, conn=in_memory_db
        )
        # Assert
        assert result["success"] is True
        assert result["new_quantity"] == current

    @pytest.mark.parametrize("bad_qty", [0, -3])
    def test_modify_order_invalid_quantity_zero(
        self, in_memory_db, sample_user, sample_order, bad_qty
    ):
        # AC-140: new_quantity <= 0 -> invalid_quantity
        # Arrange
        fns = _orders()
        # Act
        result = fns["modify_order"](
            sample_order["id"], sample_user["id"], bad_qty, conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "invalid_quantity"

    def test_modify_order_not_found(self, in_memory_db, sample_user):
        # AC-141: non-existent order -> order_not_found
        # Arrange
        fns = _orders()
        # Act
        result = fns["modify_order"](999999, sample_user["id"], 3, conn=in_memory_db)
        # Assert
        assert result["success"] is False
        assert result["error"] == "order_not_found"

    def test_modify_order_wrong_user(self, in_memory_db, sample_order, other_user):
        # AC-142: another user's order -> order_not_found
        # Arrange
        fns = _orders()
        # Act
        result = fns["modify_order"](
            sample_order["id"], other_user["id"], 3, conn=in_memory_db
        )
        # Assert
        assert result["success"] is False
        assert result["error"] == "order_not_found"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
