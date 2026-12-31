"""A new visitor can sign up without preparing the database first."""

import sqlite3

from fastapi.testclient import TestClient

from shopbot import auth, db
from shopbot.api import app


def test_server_start_creates_the_database(tmp_path, monkeypatch):
    path = tmp_path / "new" / "shopbot.db"
    monkeypatch.setattr(db, "DB_PATH", path)
    monkeypatch.setattr(db, "SESSIONS_DIR", tmp_path / "new" / "sessions")
    with TestClient(app) as client:
        body = {"username": "visitor", "password": "Tr33house-Kite"}
        assert client.post("/api/register", json=body).status_code == 200
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT username FROM users").fetchall() == [("visitor",)]


def test_long_password_can_register_and_log_in(in_memory_db):
    password = "Kq7-" * 25
    assert auth.register_user("longy", password, conn=in_memory_db)["success"]
    assert auth.login_user("longy", password, conn=in_memory_db)["success"]
    wrong = auth.login_user("longy", "x" + password, conn=in_memory_db)
    assert wrong["error"] == "invalid_credentials"
