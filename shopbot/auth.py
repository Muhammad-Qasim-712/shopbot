"""Authentication & Session Management — Layer 1.

Pure service-layer functions for user registration, login, session validation,
and expiry cleanup. No CLI, no session file persistence, no LLM integration.

All functions accept an optional ``conn`` parameter for transaction composition.
When ``conn`` is ``None`` (default), the function opens/closes its own connection
and runs in its own ``BEGIN IMMEDIATE`` transaction.
"""

import re
import sqlite3
import uuid
import bcrypt

from shopbot.config import BCRYPT_COST, SESSION_MAX_AGE_HOURS
from shopbot.db import (
    get_connection,
    insert_user,
    fetch_user_by_username,
    insert_session,
    fetch_session,
    delete_session,
)

# ---------------------------------------------------------------------------
# Username / Password Validation
# ---------------------------------------------------------------------------

USERNAME_RE = re.compile(r"^[a-zA-Z0-9]{3,32}$")

# Common password deny-list (case-insensitive substring match)
COMMON_PASSWORDS = {
    "password",
    "123456",
    "12345678",
    "qwerty",
    "admin",
    "letmein",
    "welcome",
    "monkey",
    "dragon",
    "111111",
    "abc123",
    "password1",
    "qwerty123",
}

# Sequential patterns to reject
SEQUENTIAL_PATTERNS = [
    "12345",
    "abcde",
    "qwert",
]


def _validate_username(username: str) -> str | None:
    """Validate username format. Returns error code or None if valid."""
    if not USERNAME_RE.match(username):
        return "invalid_username"
    return None


def _validate_password(password: str, username: str) -> str | None:
    """Validate password strength. Returns error code or None if valid."""
    # Length check FIRST (fastest)
    if len(password) < 8:
        return "invalid_password"

    lower_pw = password.lower()
    lower_user = username.lower()

    # Password contains username as substring (case-insensitive)
    if lower_user in lower_pw:
        return "invalid_password"

    # Check common passwords (substring match, case-insensitive)
    for common in COMMON_PASSWORDS:
        if common in lower_pw:
            return "invalid_password"

    # Check sequential patterns
    for pattern in SEQUENTIAL_PATTERNS:
        if pattern in lower_pw:
            return "invalid_password"

    return None


def _password_bytes(password: str) -> bytes:
    """Encode a password for bcrypt, which only uses the first 72 bytes.

    Recent bcrypt releases raise ValueError for longer input instead of
    ignoring the rest, so cut it here, the same way for hashing and checking.
    """
    return password.encode("utf-8")[:72]


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register_user(
    username: str,
    password: str,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Register a new user account.

    Args:
        username: Alphanumeric, 3-32 characters.
        password: Minimum 8 chars, not in common deny-list, not equal to username.
        conn: Optional shared connection for transaction composition.

    Returns:
        On success: {"success": True, "user_id": int}
        On error: {"success": False, "error": "invalid_username" |
            "invalid_password" | "username_taken"}
    """
    # Password-first validation to avoid username enumeration via error order
    pw_error = _validate_password(password, username)
    if pw_error:
        return {"success": False, "error": pw_error}

    user_error = _validate_username(username)
    if user_error:
        return {"success": False, "error": user_error}

    # Hash password with bcrypt
    password_hash = bcrypt.hashpw(
        _password_bytes(password), bcrypt.gensalt(rounds=BCRYPT_COST)
    ).decode("utf-8")

    # Insert user (handles own transaction if conn is None)
    try:
        user_id = insert_user(username, password_hash, conn=conn)
        return {"success": True, "user_id": user_id}
    except sqlite3.IntegrityError:
        return {"success": False, "error": "username_taken"}


# ---------------------------------------------------------------------------
# Login & Session Creation
# ---------------------------------------------------------------------------


def login_user(
    username: str,
    password: str,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Authenticate user and create a new session token.

    Args:
        username: Existing username.
        password: Plaintext password.
        conn: Optional shared connection for transaction composition.

    Returns:
        On success: {"success": True, "token": "uuid4-string"}
        On error: {"success": False, "error": "invalid_credentials"}
    """
    if not username or not password:
        return {"success": False, "error": "invalid_credentials"}

    # Look up user
    user = fetch_user_by_username(username, conn=conn)
    if user is None:
        return {"success": False, "error": "invalid_credentials"}

    # Verify password
    try:
        if not bcrypt.checkpw(
            _password_bytes(password), user["password_hash"].encode("utf-8")
        ):
            return {"success": False, "error": "invalid_credentials"}
    except (ValueError, TypeError):
        # bcrypt hash corruption or format error -> treat as invalid credentials
        return {"success": False, "error": "invalid_credentials"}

    # Generate UUID4 token
    token = str(uuid.uuid4())

    # Insert session (handles own transaction if conn is None)
    # insert_session will commit if conn is None
    insert_session(token, user["id"], conn=conn)

    # Opportunistic cleanup of expired sessions (only when managing own transaction)
    if conn is None:
        c = get_connection()
        try:
            c.execute("BEGIN IMMEDIATE")
            c.execute(
                "DELETE FROM sessions WHERE last_used_at < datetime('now', '-24 hours')"
            )
            c.commit()
        finally:
            c.close()

    return {"success": True, "token": token}


# ---------------------------------------------------------------------------
# Session Validation & Expiry
# ---------------------------------------------------------------------------


def validate_session(
    token: str,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Validate a session token and update last_used_at (sliding window).

    Args:
        token: Session token (UUID4 string).
        conn: Optional shared connection. **Critical:** If provided, caller MUST
              have an active BEGIN IMMEDIATE transaction on this connection.
              validate_session performs check-then-update (read last_used_at,
              then DELETE or UPDATE) — both must be atomic.

    Returns:
        On success: {"success": True, "user_id": int}
        On error: {"success": False, "error": "session_not_found" | "session_expired"}
    """
    owned = False
    if conn is None:
        conn = get_connection()
        owned = True

    try:
        if owned:
            conn.execute("BEGIN IMMEDIATE")

        session = fetch_session(token, conn=conn)
        if session is None:
            return {"success": False, "error": "session_not_found"}

        # Check expiry: last_used_at < datetime('now', '-24 hours')
        # Use SQLite datetime for comparison
        expiry_check = conn.execute(
            """
            SELECT 1 FROM sessions
            WHERE token = ?
            AND last_used_at < datetime('now', '-24 hours')
            """,
            (token,),
        ).fetchone()

        if expiry_check is not None:
            # Expired — delete row
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            if owned:
                conn.commit()
            return {"success": False, "error": "session_expired"}

        # Valid — update last_used_at to now with microsecond precision
        # to ensure sliding window advances even within same second
        conn.execute(
            "UPDATE sessions SET last_used_at = "
            "strftime('%Y-%m-%d %H:%M:%f', 'now') WHERE token = ?",
            (token,),
        )
        if owned:
            conn.commit()

        return {"success": True, "user_id": session["user_id"]}

    finally:
        if owned:
            conn.close()


def logout_user(
    token: str,
    conn: sqlite3.Connection | None = None,
) -> dict[str, object]:
    """Revoke a session by deleting its row. Unconditionally idempotent.

    Always returns {"success": True} — an unknown, expired, or
    already-logged-out token trivially satisfies the caller's intent
    ("this token must not be valid anymore"), and reporting a distinction
    would leak whether a token ever existed. See Layer_6.md §2.3.4.
    """
    delete_session(token, conn=conn)
    return {"success": True}


def delete_expired_sessions(
    max_age_hours: int | None = None,
    conn: sqlite3.Connection | None = None,
) -> int:
    """Remove all expired sessions from the database.

    Args:
        max_age_hours: Hours of inactivity before expiry.
            Defaults to config.SESSION_MAX_AGE_HOURS (24).
        conn: Optional shared connection. **Critical:** If provided, caller MUST
              have an active BEGIN IMMEDIATE transaction.

    Returns:
        Number of deleted rows (int).
    """
    if max_age_hours is None:
        max_age_hours = SESSION_MAX_AGE_HOURS

    owned = False
    if conn is None:
        conn = get_connection()
        owned = True

    try:
        if owned:
            conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute(
            "DELETE FROM sessions WHERE last_used_at < datetime('now', ?)",
            (f"-{max_age_hours} hours",),
        )

        if owned:
            conn.commit()
        return cursor.rowcount
    finally:
        if owned:
            conn.close()
