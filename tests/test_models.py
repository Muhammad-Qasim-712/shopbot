"""Tests for FEAT-012: Pydantic v2 input/representation models.

Covers AC-143 through AC-149 from ``docs/specs/Layer_2&3.md`` §7, plus §6.6.

TDD red-phase: ``shopbot.models`` does not exist yet. Target symbols are
imported INSIDE each test (via the ``_models`` helper) so the missing module
surfaces as a per-test FAILURE (not a collection error, not a skip).
"""

import os
import sys

import pytest

# Ensure config can import
os.environ.setdefault("OPENROUTER_API_KEY", "test-key-for-tests")
if "shopbot.config" in sys.modules:
    del sys.modules["shopbot.config"]


def _models():
    """Import the Pydantic models from shopbot.models (fail loudly if absent)."""
    try:
        from shopbot.models import (
            UserCreate,
            UserLogin,
            SessionInfo,
            Product,
            OrderInput,
            OrderStatus,
            OrderModifyInput,
        )
    except ImportError:
        pytest.fail("shopbot.models not implemented yet")
    return {
        "UserCreate": UserCreate,
        "UserLogin": UserLogin,
        "SessionInfo": SessionInfo,
        "Product": Product,
        "OrderInput": OrderInput,
        "OrderStatus": OrderStatus,
        "OrderModifyInput": OrderModifyInput,
    }


class TestPydanticModels:
    """AC-143 through AC-149: model validation behavior."""

    def test_orderinput_valid(self):
        # AC-143: valid product_id + quantity -> model created
        # Arrange
        models = _models()
        # Act
        model = models["OrderInput"](product_id=1, quantity=5)
        # Assert
        assert model.product_id == 1
        assert model.quantity == 5

    def test_orderinput_invalid_quantity_zero(self):
        # AC-144: quantity = 0 -> ValidationError (gt=0)
        # Arrange
        from pydantic import ValidationError

        models = _models()
        # Act / Assert
        with pytest.raises(ValidationError):
            models["OrderInput"](product_id=1, quantity=0)

    def test_orderinput_invalid_quantity_negative(self):
        # AC-145: quantity = -1 -> ValidationError
        # Arrange
        from pydantic import ValidationError

        models = _models()
        # Act / Assert
        with pytest.raises(ValidationError):
            models["OrderInput"](product_id=1, quantity=-1)

    def test_ordermodifyinput_invalid_quantity(self):
        # AC-146: new_quantity = 0 -> ValidationError
        # Arrange
        from pydantic import ValidationError

        models = _models()
        # Act / Assert
        with pytest.raises(ValidationError):
            models["OrderModifyInput"](order_id=1, new_quantity=0)

    def test_usercreate_username_short(self):
        # AC-147: username "ab" (< 3 chars) -> ValidationError
        # Arrange
        from pydantic import ValidationError

        models = _models()
        # Act / Assert
        with pytest.raises(ValidationError):
            models["UserCreate"](username="ab", password="validpass123")

    def test_usercreate_password_short(self):
        # AC-148: password "short" (< 8 chars) -> ValidationError
        # Arrange
        from pydantic import ValidationError

        models = _models()
        # Act / Assert
        with pytest.raises(ValidationError):
            models["UserCreate"](username="validuser", password="short")

    def test_product_negative_stock(self):
        # AC-149: stock_quantity = -1 -> ValidationError (ge=0)
        # Arrange
        from pydantic import ValidationError

        models = _models()
        # Act / Assert
        with pytest.raises(ValidationError):
            models["Product"](id=1, name="Test", price=9.99, stock_quantity=-1)

    # --- Additional §6.6 coverage beyond §7 ------------------------------

    def test_orderinput_invalid_product_id_negative(self):
        # §6.6/4: product_id = -1 -> ValidationError (gt=0)
        # Arrange
        from pydantic import ValidationError

        models = _models()
        # Act / Assert
        with pytest.raises(ValidationError):
            models["OrderInput"](product_id=-1, quantity=1)

    def test_product_valid(self):
        # §6.6/8: valid Product model
        # Arrange
        models = _models()
        # Act
        model = models["Product"](id=1, name="Test", price=9.99, stock_quantity=10)
        # Assert
        assert model.price == 9.99
        assert model.stock_quantity == 10


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
