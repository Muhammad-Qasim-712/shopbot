"""Database layer — connection management, schema initialization, and query functions.

All query functions accept an optional ``conn`` parameter to support
transaction-safe composition. See ``docs/specs/Layer_0.md`` for full docs.
"""

import sqlite3
from pathlib import Path
from typing import Any

from shopbot.config import DB_PATH, SESSIONS_DIR, SESSION_MAX_AGE_HOURS

# ---------------------------------------------------------------------------
# Schema DDL
# ---------------------------------------------------------------------------

CREATE_USERS = """\
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
)
"""

CREATE_SESSIONS = """\
CREATE TABLE IF NOT EXISTS sessions (
    token        TEXT PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id),
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    last_used_at TEXT NOT NULL DEFAULT (datetime('now'))
)
"""

CREATE_PRODUCTS = """\
CREATE TABLE IF NOT EXISTS products (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL,
    price          REAL    NOT NULL,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    description    TEXT    DEFAULT ''
)
"""

CREATE_ORDERS = """\
CREATE TABLE IF NOT EXISTS orders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    status     TEXT    NOT NULL DEFAULT 'pending'
                         CHECK (status IN ('pending', 'fulfilled', 'cancelled')),
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
)
"""


# ---------------------------------------------------------------------------
# Connection management
# ---------------------------------------------------------------------------


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Open a new connection to *db_path* (default ``config.DB_PATH``).

    Enables:
    - WAL journal mode: ``PRAGMA journal_mode=WAL``
    - Foreign keys: ``PRAGMA foreign_keys=ON``
    - Row factory: ``sqlite3.Row`` (dict-like access)

    For in-memory databases (``:memory:``), uses a shared cache URI
    so multiple connections see the same database (required for
    concurrency tests).
    """
    path = Path(db_path) if db_path else DB_PATH
    # Use shared in-memory database URI for :memory: to allow
    # multiple connections to see the same database
    if str(path) == ":memory:":
        conn = sqlite3.connect("file::memory:?cache=shared", uri=True)
    else:
        conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


# ---------------------------------------------------------------------------
# Schema initialization
# ---------------------------------------------------------------------------


def init_db(db_path: Path | str | None = None) -> None:
    """Create the database directory, connect, and run all DDL statements.

    Args:
        db_path: Override path. When ``":memory:"`` (test mode), skips
            directory creation and uses an ephemeral in-memory database.

    The internal connection is closed before returning — the caller does
    not receive a connection handle.
    """
    path = db_path if db_path else DB_PATH

    # Skip directory creation for :memory: mode
    if str(path) != ":memory:":
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)

    conn = get_connection(db_path=path)
    try:
        conn.execute(CREATE_USERS)
        conn.execute(CREATE_SESSIONS)
        conn.execute(CREATE_PRODUCTS)
        conn.execute(CREATE_ORDERS)
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    """Convert a ``sqlite3.Row`` to a plain dict, or return *None*."""
    if row is None:
        return None
    return dict(row)


def _ensure_conn(
    conn: sqlite3.Connection | None,
) -> tuple[sqlite3.Connection, bool]:
    """Return a connection and a flag indicating whether it was created here."""
    if conn is not None:
        return conn, False
    return get_connection(), True


def _close_if_owned(conn: sqlite3.Connection, owned: bool) -> None:
    """Close *conn* only if it was created by ``_ensure_conn``."""
    if owned:
        conn.close()


# ---------------------------------------------------------------------------
# User queries
# ---------------------------------------------------------------------------


def insert_user(
    username: str,
    password_hash: str,
    conn: sqlite3.Connection | None = None,
) -> int:
    """Insert a new user. Returns the new user's id.

    Raises ``sqlite3.IntegrityError`` on duplicate username.
    """
    c, owned = _ensure_conn(conn)
    try:
        c.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash),
        )
        if owned:
            c.commit()
        return int(c.execute("SELECT last_insert_rowid()").fetchone()[0])
    except sqlite3.IntegrityError:
        if owned:
            c.rollback()
        raise
    finally:
        _close_if_owned(c, owned)


def fetch_user_by_username(
    username: str,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any] | None:
    """Return user dict ``(id, username, password_hash, created_at)`` or *None*."""
    c, owned = _ensure_conn(conn)
    try:
        row = c.execute(
            "SELECT id, username, password_hash, created_at"
            " FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        return _row_to_dict(row)
    finally:
        _close_if_owned(c, owned)


def fetch_user_by_id(
    user_id: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any] | None:
    """Return user dict or *None*."""
    c, owned = _ensure_conn(conn)
    try:
        row = c.execute(
            "SELECT id, username, password_hash, created_at" " FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return _row_to_dict(row)
    finally:
        _close_if_owned(c, owned)


# ---------------------------------------------------------------------------
# Session queries
# ---------------------------------------------------------------------------


def insert_session(
    token: str,
    user_id: int,
    conn: sqlite3.Connection | None = None,
) -> None:
    """Insert a new session row."""
    c, owned = _ensure_conn(conn)
    try:
        c.execute(
            "INSERT INTO sessions (token, user_id) VALUES (?, ?)",
            (token, user_id),
        )
        if owned:
            c.commit()
    finally:
        _close_if_owned(c, owned)


def fetch_session(
    token: str,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any] | None:
    """Return session dict ``(token, user_id, created_at, last_used_at)`` or *None*."""
    c, owned = _ensure_conn(conn)
    try:
        row = c.execute(
            "SELECT token, user_id, created_at, last_used_at"
            " FROM sessions WHERE token = ?",
            (token,),
        ).fetchone()
        return _row_to_dict(row)
    finally:
        _close_if_owned(c, owned)


def update_session_activity(
    token: str,
    conn: sqlite3.Connection | None = None,
) -> None:
    """UPDATE last_used_at = datetime('now') WHERE token = ?."""
    c, owned = _ensure_conn(conn)
    try:
        c.execute(
            "UPDATE sessions SET last_used_at = datetime('now') WHERE token = ?",
            (token,),
        )
        if owned:
            c.commit()
    finally:
        _close_if_owned(c, owned)


def delete_session(
    token: str,
    conn: sqlite3.Connection | None = None,
) -> None:
    """Delete a single session row by token.

    A DELETE matching zero rows (unknown/already-removed token) is not an
    error — the desired end state ("this token is not valid") already holds.
    """
    c, owned = _ensure_conn(conn)
    try:
        c.execute("DELETE FROM sessions WHERE token = ?", (token,))
        if owned:
            c.commit()
    finally:
        _close_if_owned(c, owned)


def delete_expired_sessions(
    max_age_hours: int | None = None,
    conn: sqlite3.Connection | None = None,
) -> int:
    """Delete sessions idle longer than *max_age_hours*. Returns count deleted.

    Default *max_age_hours* is ``config.SESSION_MAX_AGE_HOURS`` (24).
    """
    if max_age_hours is None:
        max_age_hours = SESSION_MAX_AGE_HOURS
    c, owned = _ensure_conn(conn)
    try:
        cursor = c.execute(
            "DELETE FROM sessions WHERE last_used_at < datetime('now', ?)",
            (f"-{max_age_hours} hours",),
        )
        if owned:
            c.commit()
        return cursor.rowcount
    finally:
        _close_if_owned(c, owned)


# ---------------------------------------------------------------------------
# Product queries
# ---------------------------------------------------------------------------


def fetch_product(
    product_id: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any] | None:
    """Return product dict or *None*."""
    c, owned = _ensure_conn(conn)
    try:
        row = c.execute(
            "SELECT id, name, price, stock_quantity, description"
            " FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()
        return _row_to_dict(row)
    finally:
        _close_if_owned(c, owned)


def fetch_all_products(
    conn: sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Return list of all product dicts. Empty list if no products."""
    c, owned = _ensure_conn(conn)
    try:
        rows = c.execute(
            "SELECT id, name, price, stock_quantity, description"
            " FROM products ORDER BY id"
        ).fetchall()
        return [r for r in (_row_to_dict(rr) for rr in rows) if r is not None]
    finally:
        _close_if_owned(c, owned)


def update_stock(
    product_id: int,
    delta: int,
    conn: sqlite3.Connection | None = None,
) -> None:
    """Adjust stock by *delta* (positive to increase, negative to decrease).

    WARNING: When called without *conn*, this function uses its own connection
    and the UPDATE auto-commits independently. This is SAFE only for standalone
    adjustments (e.g., admin restock). For read-then-write sequences (e.g., order
    placement), the caller MUST provide *conn* and wrap both the read and write
    in a ``BEGIN IMMEDIATE`` / ``COMMIT`` block.
    """
    c, owned = _ensure_conn(conn)
    try:
        c.execute(
            "UPDATE products SET stock_quantity = stock_quantity + ? WHERE id = ?",
            (delta, product_id),
        )
        if owned:
            c.commit()
    finally:
        _close_if_owned(c, owned)


# ---------------------------------------------------------------------------
# Order queries
# ---------------------------------------------------------------------------


def insert_order(
    user_id: int,
    product_id: int,
    quantity: int,
    conn: sqlite3.Connection | None = None,
) -> int:
    """Insert an order. Returns the new order id.

    WARNING: When called without *conn*, this function opens its own connection
    and auto-commits outside any application-level transaction. For read-then-write
    sequences, the caller MUST provide *conn* and wrap the operation in
    a ``BEGIN IMMEDIATE`` / ``COMMIT`` block.
    """
    c, owned = _ensure_conn(conn)
    try:
        c.execute(
            "INSERT INTO orders (user_id, product_id, quantity) VALUES (?, ?, ?)",
            (user_id, product_id, quantity),
        )
        if owned:
            c.commit()
        return int(c.execute("SELECT last_insert_rowid()").fetchone()[0])
    except sqlite3.IntegrityError:
        if owned:
            c.rollback()
        raise
    finally:
        _close_if_owned(c, owned)


def fetch_order(
    order_id: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any] | None:
    """Return order dict or *None*."""
    c, owned = _ensure_conn(conn)
    try:
        row = c.execute(
            "SELECT id, user_id, product_id, quantity, status, created_at"
            " FROM orders WHERE id = ?",
            (order_id,),
        ).fetchone()
        return _row_to_dict(row)
    finally:
        _close_if_owned(c, owned)


def fetch_orders_by_user(
    user_id: int,
    conn: sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Return list of order dicts, newest first (ORDER BY created_at DESC)."""
    c, owned = _ensure_conn(conn)
    try:
        rows = c.execute(
            "SELECT id, user_id, product_id, quantity, status, created_at "
            "FROM orders WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
        return [r for r in (_row_to_dict(rr) for rr in rows) if r is not None]
    finally:
        _close_if_owned(c, owned)


def update_order_status(
    order_id: int,
    new_status: str,
    conn: sqlite3.Connection | None = None,
) -> None:
    """UPDATE status = ? WHERE id = ?.

    Caller is responsible for ``BEGIN IMMEDIATE`` / ``COMMIT`` and CHECK
    constraint validation.
    """
    c, owned = _ensure_conn(conn)
    try:
        c.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (new_status, order_id),
        )
        if owned:
            c.commit()
    finally:
        _close_if_owned(c, owned)


def update_order_quantity(
    order_id: int,
    quantity: int,
    conn: sqlite3.Connection | None = None,
) -> None:
    """UPDATE quantity = ? WHERE id = ?.

    Caller is responsible for ``BEGIN IMMEDIATE`` / ``COMMIT`` and stock
    delta validation.
    """
    c, owned = _ensure_conn(conn)
    try:
        c.execute(
            "UPDATE orders SET quantity = ? WHERE id = ?",
            (quantity, order_id),
        )
        if owned:
            c.commit()
    finally:
        _close_if_owned(c, owned)


def search_products(
    query: str,
    conn: sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Return products whose name or description contains *query* (LIKE).

    Caller is responsible for rejecting empty/whitespace-only queries before
    calling this function. The *query* value is bound as a parameter — never
    concatenated into the SQL string.
    """
    c, owned = _ensure_conn(conn)
    try:
        pattern = f"%{query}%"
        rows = c.execute(
            "SELECT id, name, price, stock_quantity, description"
            " FROM products WHERE name LIKE ? OR description LIKE ?"
            " ORDER BY id",
            (pattern, pattern),
        ).fetchall()
        return [r for r in (_row_to_dict(rr) for rr in rows) if r is not None]
    finally:
        _close_if_owned(c, owned)


def fetch_order_with_product(
    order_id: int,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any] | None:
    """Return order dict joined with the product name, or *None*."""
    c, owned = _ensure_conn(conn)
    try:
        row = c.execute(
            "SELECT orders.id, orders.user_id, orders.product_id,"
            " products.name AS product_name, orders.quantity,"
            " orders.status, orders.created_at"
            " FROM orders JOIN products ON orders.product_id = products.id"
            " WHERE orders.id = ?",
            (order_id,),
        ).fetchone()
        return _row_to_dict(row)
    finally:
        _close_if_owned(c, owned)


def fetch_orders_by_user_with_product(
    user_id: int,
    conn: sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Return a user's orders joined with product name, newest first."""
    c, owned = _ensure_conn(conn)
    try:
        rows = c.execute(
            "SELECT orders.id, orders.user_id, orders.product_id,"
            " products.name AS product_name, orders.quantity,"
            " orders.status, orders.created_at"
            " FROM orders JOIN products ON orders.product_id = products.id"
            " WHERE orders.user_id = ? ORDER BY orders.id DESC",
            (user_id,),
        ).fetchall()
        return [r for r in (_row_to_dict(rr) for rr in rows) if r is not None]
    finally:
        _close_if_owned(c, owned)
