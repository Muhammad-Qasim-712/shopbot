"""Pydantic request models for the FastAPI layer (Layer 6: FEAT-018).

Syntax-tier validation only (see ``docs/specs/Layer_6.md`` §2.2): malformed
shapes are rejected with HTTP 422 before any service function runs. Business
rules (username_taken, invalid_credentials, session expiry, password
strength) remain the service layer's sole responsibility.
"""

from pydantic import BaseModel, Field

from shopbot.models import UserCreate


class RegisterRequest(UserCreate):
    """Request body for POST /api/register.

    Aliases ``models.UserCreate`` (username 3-32 alphanumeric, password
    8-128) so the format rule has a single source of truth.
    """


class LoginRequest(BaseModel):
    """Request body for POST /api/login.

    Deliberately looser than RegisterRequest: login performs a
    lookup-then-bcrypt check regardless of username format, so rejecting a
    malformed username here would leak the registration format (§2.2).
    """

    username: str = Field(..., min_length=1, max_length=128)
    password: str = Field(..., min_length=1, max_length=128)


class ChatRequest(BaseModel):
    """Request body for POST /api/chat.

    ``message`` max_length=4000 is an API-layer-only guard against
    pathological payloads reaching the LLM; whitespace-only messages pass
    this gate and are rejected by process_message's own .strip() check.
    """

    message: str = Field(..., min_length=1, max_length=4000)
    token: str = Field(..., min_length=1, max_length=200)


class LogoutRequest(BaseModel):
    """Request body for POST /api/logout."""

    token: str = Field(..., min_length=1, max_length=200)
