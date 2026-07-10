"""Application configuration — single source of truth for all environment-driven
settings.

All environment variable access happens here. No other module reads os.environ
for configuration values. Import directly::

    from shopbot.config import DB_PATH, OPENROUTER_API_KEY, ...
"""

import os
from pathlib import Path


class ConfigurationError(Exception):
    """Raised when a required configuration value is missing or invalid."""


def _get_required(key: str, help_msg: str | None = None) -> str:
    """Read a required environment variable; raise ConfigurationError if absent.

    Empty strings and whitespace-only values are treated as missing.
    """
    value = os.environ.get(key, "")
    stripped = value.strip()
    if not stripped:
        msg = f"{key} is not set. {help_msg}" if help_msg else f"{key} is not set."
        raise ConfigurationError(msg)
    return stripped


def _get_optional(key: str, default: str) -> str:
    """Read an optional environment variable; return default if absent."""
    value = os.environ.get(key, "").strip()
    return value if value else default


# ---------------------------------------------------------------------------
# Required — raises ConfigurationError if missing
# ---------------------------------------------------------------------------

OPENROUTER_API_KEY: str = _get_required(
    "OPENROUTER_API_KEY",
    "Set it via 'export OPENROUTER_API_KEY=sk-or-v1-...'",
)

# ---------------------------------------------------------------------------
# API base URL (optional override)
# ---------------------------------------------------------------------------

OPENAI_BASE_URL: str = _get_optional(
    "OPENAI_BASE_URL",
    "https://openrouter.ai/api/v1",
)

# ---------------------------------------------------------------------------
# Paths (optional overrides)
# ---------------------------------------------------------------------------

DB_PATH: Path = Path(
    _get_optional(
        "SHOPBOT_DB_PATH",
        str(Path.home() / ".shopbot" / "shopbot.db"),
    )
)

SESSIONS_DIR: Path = Path(
    _get_optional(
        "SHOPBOT_SESSION_DIR",
        str(Path.home() / ".shopbot" / "sessions"),
    )
)

# ---------------------------------------------------------------------------
# Security constants
# ---------------------------------------------------------------------------

BCRYPT_COST: int = 12
SESSION_MAX_AGE_HOURS: int = 24

# ---------------------------------------------------------------------------
# LLM constants
# ---------------------------------------------------------------------------

LLM_MODEL: str = "gpt-4o"
LLM_MAX_TOKENS: int = 1024
MESSAGE_HISTORY_LIMIT: int = 20

# ---------------------------------------------------------------------------
# Web API constants (Layer 6: FEAT-018)
# ---------------------------------------------------------------------------

FRONTEND_ORIGIN: str = _get_optional("SHOPBOT_FRONTEND_ORIGIN", "http://localhost:8000")
MAX_BODY_SIZE_BYTES: int = 16_384
