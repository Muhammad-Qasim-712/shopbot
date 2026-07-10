"""Pytest fixtures — in-memory SQLite, sample data, session isolation."""

import os
import sqlite3
import sys
from pathlib import Path
from typing import Generator

import pytest

# ---------------------------------------------------------------------------
# Ensure config can import — set OPENROUTER_API_KEY before importing shopbot.config
# ---------------------------------------------------------------------------

os.environ.setdefault("OPENROUTER_API_KEY", "test-key-for-tests")

# Force config reload so module-level constants are re-evaluated
if "shopbot.config" in sys.modules:
    del sys.modules["shopbot.config"]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def in_memory_db() -> Generator[sqlite3.Connection, None, None]:
    """Initialize the database schema in an in-memory SQLite database.

    Returns a connection with the full schema applied. The connection is
    kept alive for the duration of the test so that the in-memory database
    persists across queries. Closed automatically at teardown.
    """
    from shopbot.db import get_connection
    from shopbot.db import CREATE_USERS, CREATE_SESSIONS, CREATE_PRODUCTS, CREATE_ORDERS

    conn = get_connection(db_path=":memory:")
    conn.row_factory = sqlite3.Row
    # Run DDL directly on this connection so the schema lives in it
    conn.execute(CREATE_USERS)
    conn.execute(CREATE_SESSIONS)
    conn.execute(CREATE_PRODUCTS)
    conn.execute(CREATE_ORDERS)
    conn.commit()
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture
def sample_user(in_memory_db: sqlite3.Connection) -> dict:
    """Insert a sample user with a bcrypt-hashed password. Returns user dict."""
    import bcrypt
    from shopbot.config import BCRYPT_COST

    conn = in_memory_db
    password = b"TestPass123!"
    password_hash = bcrypt.hashpw(password, bcrypt.gensalt(rounds=BCRYPT_COST))
    conn.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        ("testuser", password_hash.decode("utf-8")),
    )
    conn.commit()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ?", ("testuser",)
    ).fetchone()
    return dict(row)


@pytest.fixture
def sample_user_raw_password() -> bytes:
    """The plaintext password for the sample_user fixture."""
    return b"TestPass123!"


@pytest.fixture
def sample_session(in_memory_db: sqlite3.Connection, sample_user: dict) -> dict:
    """Insert a sample session for the sample user. Returns session dict."""
    import uuid

    conn = in_memory_db
    token = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO sessions (token, user_id) VALUES (?, ?)",
        (token, sample_user["id"]),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM sessions WHERE token = ?", (token,)).fetchone()
    return dict(row)


@pytest.fixture
def sample_session_token(sample_session: dict) -> str:
    """The token string from the sample_session fixture."""
    return sample_session["token"]


@pytest.fixture
def expired_session_token(in_memory_db: sqlite3.Connection, sample_user: dict) -> str:
    """A session token whose last_used_at is 25h old.

    Fails ``validate_session``'s 24h sliding-window check (see
    ``test_auth.py::test_validate_session_expired``). Used by Layer 6 API
    tests to exercise the ``session_expired`` path on ``POST /api/chat``
    without mocking ``process_message``'s internals.
    """
    import uuid

    conn = in_memory_db
    token = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO sessions (token, user_id, last_used_at)"
        " VALUES (?, ?, datetime('now', '-25 hours'))",
        (token, sample_user["id"]),
    )
    conn.commit()
    return token


@pytest.fixture
def temp_sessions_dir(tmp_path: Path) -> Path:
    """A temporary directory for session file persistence tests (Layer 3+)."""
    sessions_dir = tmp_path / "sessions"
    sessions_dir.mkdir(parents=True, exist_ok=True)
    return sessions_dir


@pytest.fixture
def temp_db_path(tmp_path: Path) -> Path:
    """A temporary file-based database path for file-based DB tests."""
    return tmp_path / "test.db"


# ---------------------------------------------------------------------------
# Layer 2 fixtures — products & orders (raw SQL, no service-module imports)
# ---------------------------------------------------------------------------


@pytest.fixture
def sample_product(in_memory_db: sqlite3.Connection) -> dict:
    """Insert a single product (stock 10). Returns the product dict."""
    conn = in_memory_db
    conn.execute(
        "INSERT INTO products (name, price, stock_quantity, description)"
        " VALUES (?, ?, ?, ?)",
        ("Wireless Mouse", 29.99, 10, "Ergonomic wireless mouse"),
    )
    conn.commit()
    row = conn.execute(
        "SELECT * FROM products WHERE name = ?", ("Wireless Mouse",)
    ).fetchone()
    return dict(row)


@pytest.fixture
def sample_products(in_memory_db: sqlite3.Connection) -> list[dict]:
    """Insert several products for catalog/search tests. Returns list of dicts."""
    conn = in_memory_db
    rows_to_insert = [
        ("Wireless Mouse", 29.99, 50, "Ergonomic wireless mouse"),
        ("USB-C Hub", 49.99, 30, "7-in-1 USB-C hub"),
        ("Mechanical Keyboard", 89.99, 20, "RGB mechanical keyboard"),
    ]
    conn.executemany(
        "INSERT INTO products (name, price, stock_quantity, description)"
        " VALUES (?, ?, ?, ?)",
        rows_to_insert,
    )
    conn.commit()
    rows = conn.execute("SELECT * FROM products ORDER BY id").fetchall()
    return [dict(r) for r in rows]


@pytest.fixture
def other_user(in_memory_db: sqlite3.Connection) -> dict:
    """Insert a second user for cross-user ownership tests. Returns user dict."""
    import bcrypt
    from shopbot.config import BCRYPT_COST

    conn = in_memory_db
    password_hash = bcrypt.hashpw(b"OtherPass123!", bcrypt.gensalt(rounds=BCRYPT_COST))
    conn.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        ("otheruser", password_hash.decode("utf-8")),
    )
    conn.commit()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ?", ("otheruser",)
    ).fetchone()
    return dict(row)


@pytest.fixture
def sample_order(
    in_memory_db: sqlite3.Connection, sample_user: dict, sample_product: dict
) -> dict:
    """Insert a pending order (quantity 2) for sample_user. Returns order dict."""
    conn = in_memory_db
    conn.execute(
        "INSERT INTO orders (user_id, product_id, quantity, status)"
        " VALUES (?, ?, ?, 'pending')",
        (sample_user["id"], sample_product["id"], 2),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 1").fetchone()
    return dict(row)


@pytest.fixture
def fulfilled_order(
    in_memory_db: sqlite3.Connection, sample_user: dict, sample_product: dict
) -> dict:
    """Insert a fulfilled order (quantity 2) for sample_user. Returns order dict."""
    conn = in_memory_db
    conn.execute(
        "INSERT INTO orders (user_id, product_id, quantity, status)"
        " VALUES (?, ?, ?, 'fulfilled')",
        (sample_user["id"], sample_product["id"], 2),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 1").fetchone()
    return dict(row)


@pytest.fixture
def cancelled_order(
    in_memory_db: sqlite3.Connection, sample_user: dict, sample_product: dict
) -> dict:
    """Insert a cancelled order (quantity 2) for sample_user. Returns order dict."""
    conn = in_memory_db
    conn.execute(
        "INSERT INTO orders (user_id, product_id, quantity, status)"
        " VALUES (?, ?, ?, 'cancelled')",
        (sample_user["id"], sample_product["id"], 2),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 1").fetchone()
    return dict(row)


# ---------------------------------------------------------------------------
# Session-scoped fixtures for concurrency tests
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for async tests if needed."""
    import asyncio

    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# ---------------------------------------------------------------------------
# Test configuration
# ---------------------------------------------------------------------------


def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (e.g., concurrency tests)"
    )
    config.addinivalue_line(
        "markers", "benchmark: marks tests as performance benchmarks"
    )


def pytest_collection_modifyitems(config, items):
    """Auto-mark slow and benchmark tests."""
    for item in items:
        if "concurrent" in item.nodeid.lower() or "concurrent" in item.name.lower():
            item.add_marker(pytest.mark.slow)
        if "benchmark" in item.nodeid.lower() or "benchmark" in item.name.lower():
            item.add_marker(pytest.mark.benchmark)
            item.add_marker(pytest.mark.slow)
