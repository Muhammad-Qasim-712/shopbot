"""Pydantic v2 models — input validation and structured representations
for the shopping domain and LLM tool boundary (FEAT-012).

All order-related input models use ``gt=0`` (greater than zero) to reject
zero/negative quantities and IDs at the boundary, before any domain logic
or database access runs.
"""

from datetime import datetime

from pydantic import BaseModel, Field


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
    status: str
    created_at: datetime


class OrderModifyInput(BaseModel):
    """Input validation for modify_order tool parameters."""

    order_id: int = Field(..., gt=0)
    new_quantity: int = Field(..., gt=0)
