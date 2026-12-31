"""Failing (RED-phase) tests for FEAT-018 (FastAPI REST API), translating
``docs/specs/Layer_6.md`` §6 Acceptance Criteria and §3 Edge Cases into pytest.

TDD red-phase: ``shopbot.api`` and ``shopbot.schemas`` do not exist yet, and
``shopbot.auth.logout_user`` / ``shopbot.db.delete_session`` haven't been
added. The not-yet-existing modules are imported INSIDE each test's call
path (via the ``_api_client`` helper below), not at module level and not in
a fixture, so a missing module surfaces as a per-test ``FAILED`` outcome
rather than a collection ``ERROR`` — mirroring the established pattern in
``tests/test_seed.py`` (written fully failing before ``shopbot/seed.py``
existed) and ``tests/test_agent.py``.

Per CLAUDE.md §4.3: external API calls (OpenRouter) are mocked at the
boundary (``shopbot.api.process_message`` / ``shopbot.agent.client``);
the database is the real in-memory SQLite fixture from ``conftest.py``,
wired through so the not-yet-existing ``shopbot.api`` layer exercises the
*same* connection the test uses to set up preconditions and assert on
persisted state.
"""

import json
import os
import sys
import uuid
from contextlib import contextmanager
from unittest import mock

import pytest

# Ensure config can import
os.environ.setdefault("OPENROUTER_API_KEY", "test-key-for-tests")
if "shopbot.config" in sys.modules:
    del sys.modules["shopbot.config"]


MAX_BODY_SIZE_BYTES = 16_384  # mirrors spec §2.1; shopbot.config doesn't define it yet


# ---------------------------------------------------------------------------
# Helper: build a TestClient against shopbot.api.app, wired to the SAME
# shared-cache in-memory SQLite database backing the `in_memory_db` fixture.
# ---------------------------------------------------------------------------


@contextmanager
def _api_client():
    """Yield a ``fastapi.testclient.TestClient`` for ``shopbot.api.app``.

    Fails the test (FAILED, not ERROR/SKIP) with a clear message if
    ``shopbot.api`` cannot be imported yet. Once imported, patches
    ``shopbot.db.get_connection`` and ``shopbot.auth.get_connection`` so
    that any ``conn=None`` call inside the service layer opens a *new*
    connection to the shared-cache ``:memory:`` database rather than the
    real ``shopbot.config.DB_PATH`` — the same shared-cache trick
    ``conftest.py``'s ``in_memory_db`` fixture relies on, so preconditions
    set up directly against ``in_memory_db`` are visible to the API layer.
    """
    try:
        from fastapi.testclient import TestClient
        from shopbot.api import app
    except ImportError as exc:
        pytest.fail(f"shopbot.api not implemented yet ({exc!r})")
        return  # pragma: no cover - pytest.fail always raises

    from shopbot import auth as auth_module
    from shopbot import db as db_module

    original_get_connection = db_module.get_connection

    def _shared_memory_connection(*args, **kwargs):
        return original_get_connection(db_path=":memory:")

    with (
        mock.patch.object(
            db_module, "get_connection", side_effect=_shared_memory_connection
        ),
        mock.patch.object(
            auth_module, "get_connection", side_effect=_shared_memory_connection
        ),
        mock.patch.object(db_module, "init_db", return_value=None),
    ):
        yield TestClient(app)


def _no_traceback_leaked(body_text: str) -> bool:
    """True if *body_text* contains none of the tell-tale traceback markers."""
    markers = [
        "Traceback (most recent call last)",
        'File "',
        "line ",
        "Error(",
        "Exception(",
    ]
    return not any(m in body_text for m in markers)


# ---------------------------------------------------------------------------
# §6.1 POST /api/register
# ---------------------------------------------------------------------------


class TestRegisterEndpoint:
    """AC §6.1 (1-6) + §3 edge case 6 (duplicate registration race)."""

    def test_register_valid_new_user_returns_200_with_user_id_matching_db_row(
        self, in_memory_db
    ):
        # Arrange
        body = {"username": "newshopper1", "password": "ValidPass123!"}
        # Act
        with _api_client() as client:
            response = client.post("/api/register", json=body)
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert isinstance(data["user_id"], int)
        row = in_memory_db.execute(
            "SELECT id FROM users WHERE username = ?", ("newshopper1",)
        ).fetchone()
        assert row is not None
        assert row["id"] == data["user_id"]

    def test_register_duplicate_username_returns_409_username_taken(
        self, in_memory_db, sample_user
    ):
        # Arrange: sample_user already owns "testuser"
        body = {"username": "testuser", "password": "DifferentPass123!"}
        # Act
        with _api_client() as client:
            response = client.post("/api/register", json=body)
        # Assert
        assert response.status_code == 409
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "username_taken"
        assert data["code"] == "username_taken"

    def test_register_username_too_short_returns_422_and_skips_register_user(
        self, in_memory_db
    ):
        # Arrange: username "ab" is below RegisterRequest's min_length=3
        body = {"username": "ab", "password": "ValidPass123!"}
        # Act
        with _api_client() as client:
            with mock.patch("shopbot.api.register_user") as mock_register:
                response = client.post("/api/register", json=body)
        # Assert
        assert response.status_code == 422
        mock_register.assert_not_called()

    def test_register_password_too_short_returns_422_and_skips_register_user(
        self, in_memory_db
    ):
        # Arrange: password below RegisterRequest's min_length=8
        body = {"username": "validuser", "password": "short1"}
        # Act
        with _api_client() as client:
            with mock.patch("shopbot.api.register_user") as mock_register:
                response = client.post("/api/register", json=body)
        # Assert
        assert response.status_code == 422
        mock_register.assert_not_called()

    def test_register_password_contains_username_substring_returns_400_invalid_password(
        self, in_memory_db
    ):
        # Arrange: password is schema-valid (>=8 chars) but auth.py rejects it
        # because it contains the username as a substring.
        body = {"username": "myuser", "password": "myuser1234"}
        # Act — no mocking: this must reach the real auth.register_user
        with _api_client() as client:
            response = client.post("/api/register", json=body)
        # Assert
        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "invalid_password"
        assert data["code"] == "invalid_password"

    def test_register_missing_password_field_returns_422(self, in_memory_db):
        # Arrange
        body = {"username": "onlyusername"}
        # Act
        with _api_client() as client:
            with mock.patch("shopbot.api.register_user") as mock_register:
                response = client.post("/api/register", json=body)
        # Assert
        assert response.status_code == 422
        mock_register.assert_not_called()

    def test_register_two_sequential_calls_same_username_second_gets_username_taken(
        self, in_memory_db
    ):
        # Arrange — §3 edge case 6: simulate the "concurrent duplicate
        # registration" race with two sequential calls against the same
        # in-memory DB. The UNIQUE constraint on users.username is what's
        # actually under test, not true thread concurrency.
        body = {"username": "raceuser", "password": "ValidPass123!"}
        # Act
        with _api_client() as client:
            first = client.post("/api/register", json=body)
            second = client.post("/api/register", json=body)
        # Assert
        assert first.status_code == 200
        assert second.status_code == 409
        assert second.json()["error"] == "username_taken"


# ---------------------------------------------------------------------------
# §6.2 POST /api/login
# ---------------------------------------------------------------------------


class TestLoginEndpoint:
    """AC §6.2 (1-4) + §3 edge cases 7, 8b, 8c."""

    def test_login_correct_credentials_returns_200_with_valid_uuid4_token(
        self, in_memory_db, sample_user, sample_user_raw_password
    ):
        # Arrange
        body = {
            "username": "testuser",
            "password": sample_user_raw_password.decode(),
        }
        # Act
        with _api_client() as client:
            response = client.post("/api/login", json=body)
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        token = data["token"]
        parsed = uuid.UUID(token, version=4)
        assert str(parsed) == token
        # Verification per spec: response token validates via validate_session
        from shopbot.auth import validate_session

        result = validate_session(token, conn=in_memory_db)
        assert result["success"] is True
        assert result["user_id"] == sample_user["id"]

    def test_login_wrong_password_returns_401_invalid_credentials(
        self, in_memory_db, sample_user
    ):
        # Arrange
        body = {"username": "testuser", "password": "WrongPassword123!"}
        # Act
        with _api_client() as client:
            response = client.post("/api/login", json=body)
        # Assert
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "invalid_credentials"

    def test_login_nonexistent_username_returns_401_invalid_credentials_same_as_wrong_password(  # noqa: E501
        self, in_memory_db
    ):
        # Arrange
        body = {"username": "ghostuser", "password": "AnyPassword123!"}
        # Act
        with _api_client() as client:
            response = client.post("/api/login", json=body)
        # Assert — identical status/code to the wrong-password case, not a
        # distinct one, to avoid username enumeration (see auth.py, §2.3.2)
        assert response.status_code == 401
        data = response.json()
        assert data["error"] == "invalid_credentials"

    def test_login_empty_body_returns_422(self, in_memory_db):
        # Act
        with _api_client() as client:
            with mock.patch("shopbot.api.login_user") as mock_login:
                response = client.post("/api/login", json={})
        # Assert
        assert response.status_code == 422
        mock_login.assert_not_called()

    def test_login_username_with_surrounding_whitespace_not_trimmed_by_api_fails(
        self, in_memory_db, sample_user, sample_user_raw_password
    ):
        # Arrange — §3 edge case 8b: trimming is app.js's job, not the API's.
        body = {
            "username": "  testuser  ",
            "password": sample_user_raw_password.decode(),
        }
        # Act
        with _api_client() as client:
            response = client.post("/api/login", json=body)
        # Assert — exact lookup on "  testuser  " fails; API does no trimming
        assert response.status_code == 401
        assert response.json()["error"] == "invalid_credentials"

    def test_login_password_with_meaningful_whitespace_sent_verbatim_succeeds(
        self, in_memory_db
    ):
        # Arrange — §3 edge case 8c: a password whose real value has
        # meaningful leading/trailing whitespace must round-trip correctly.
        from shopbot.auth import register_user

        spaced_password = " SpacedPass123! "
        reg = register_user("spaceduser", spaced_password, conn=in_memory_db)
        assert reg["success"] is True
        # Caller owns the transaction when conn is provided (see insert_user):
        # commit so the API layer's own connection can see the precondition.
        in_memory_db.commit()
        body = {"username": "spaceduser", "password": spaced_password}
        # Act
        with _api_client() as client:
            response = client.post("/api/login", json=body)
        # Assert
        assert response.status_code == 200
        assert response.json()["success"] is True


# ---------------------------------------------------------------------------
# §6.3 POST /api/chat
# ---------------------------------------------------------------------------


class TestChatEndpoint:
    """AC §6.3 (1-7) + §3 edge cases 9, 10, 11, 12, 14."""

    def test_chat_valid_token_and_message_returns_200_with_response(self, in_memory_db):
        # Arrange
        body = {"message": "show me wireless mice", "token": "some-token"}
        # Act
        with _api_client() as client:
            with mock.patch(
                "shopbot.api.process_message",
                return_value={"success": True, "response": "Here are some mice!"},
            ) as mock_pm:
                response = client.post("/api/chat", json=body)
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert isinstance(data["response"], str)
        assert len(data["response"]) > 0
        mock_pm.assert_called_once_with("show me wireless mice", "some-token")

    def test_chat_expired_token_returns_401_session_expired(
        self, in_memory_db, expired_session_token
    ):
        # Arrange — a session row with a stale last_used_at (see §6.3.2's
        # verification hint), mapped through a mocked process_message so
        # this test stays at the API/HTTP-mapping boundary (session-expiry
        # *logic* itself is covered by tests/test_agent.py).
        body = {"message": "hello", "token": expired_session_token}
        # Act
        with _api_client() as client:
            with mock.patch(
                "shopbot.api.process_message",
                return_value={"success": False, "error": "session_expired"},
            ):
                response = client.post("/api/chat", json=body)
        # Assert
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "session_expired"
        assert data["code"] == "session_expired"

    def test_chat_unknown_token_returns_401_session_not_found(self, in_memory_db):
        # Arrange
        body = {"message": "hello", "token": str(uuid.uuid4())}
        # Act
        with _api_client() as client:
            with mock.patch(
                "shopbot.api.process_message",
                return_value={"success": False, "error": "session_not_found"},
            ):
                response = client.post("/api/chat", json=body)
        # Assert
        assert response.status_code == 401
        data = response.json()
        assert data["error"] == "session_not_found"
        assert data["code"] == "session_not_found"

    def test_chat_whitespace_only_message_returns_400_empty_message(self, in_memory_db):
        # Arrange — "   " passes ChatRequest.message's min_length=1 gate,
        # then process_message's own .strip() check rejects it (§2.3.3).
        body = {"message": "   ", "token": "some-token"}
        # Act
        with _api_client() as client:
            with mock.patch(
                "shopbot.api.process_message",
                return_value={"success": False, "error": "empty_message"},
            ) as mock_pm:
                response = client.post("/api/chat", json=body)
        # Assert
        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "empty_message"
        # Proves it reached process_message (the 422 tier didn't shadow it)
        mock_pm.assert_called_once()

    def test_chat_message_over_4000_chars_returns_422_and_skips_process_message(
        self, in_memory_db
    ):
        # Arrange
        body = {"message": "x" * 4001, "token": "some-token"}
        # Act
        with _api_client() as client:
            with mock.patch("shopbot.api.process_message") as mock_pm:
                response = client.post("/api/chat", json=body)
        # Assert
        assert response.status_code == 422
        mock_pm.assert_not_called()

    def test_chat_openrouter_failure_returns_500_api_error_with_details(
        self, in_memory_db
    ):
        # Arrange
        body = {"message": "hello", "token": "some-token"}
        # Act
        with _api_client() as client:
            with mock.patch(
                "shopbot.api.process_message",
                return_value={
                    "success": False,
                    "error": "api_error",
                    "details": "The AI service is currently overloaded.",
                },
            ):
                response = client.post("/api/chat", json=body)
        # Assert
        assert response.status_code == 500
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "api_error"
        assert data["code"] == "api_error"
        assert data.get("details")

    def test_chat_error_responses_never_leak_traceback_or_exception_class_name(
        self, in_memory_db
    ):
        # Arrange — sweep every error path this endpoint can take
        scenarios = [
            {"success": False, "error": "empty_message"},
            {"success": False, "error": "session_not_found"},
            {"success": False, "error": "session_expired"},
            {
                "success": False,
                "error": "api_error",
                "details": "RuntimeError: boom at line 42",
            },
        ]
        with _api_client() as client:
            for scenario in scenarios:
                with mock.patch("shopbot.api.process_message", return_value=scenario):
                    response = client.post(
                        "/api/chat", json={"message": "hi", "token": "t"}
                    )
                # Assert — no raw Python traceback markers anywhere in the body
                assert "Traceback (most recent call last)" not in response.text
                assert '  File "' not in response.text


# ---------------------------------------------------------------------------
# §6.4 POST /api/logout
# ---------------------------------------------------------------------------


class TestLogoutEndpoint:
    """AC §6.4 (1-5) + §3 edge case 14b (double logout idempotency)."""

    def test_logout_valid_token_returns_200_and_deletes_session_row(
        self, in_memory_db, sample_session, sample_session_token
    ):
        # Arrange
        body = {"token": sample_session_token}
        # Act
        with _api_client() as client:
            response = client.post("/api/logout", json=body)
        # Assert
        assert response.status_code == 200
        assert response.json() == {"success": True}
        from shopbot.db import fetch_session

        assert fetch_session(sample_session_token, conn=in_memory_db) is None

    def test_logout_unknown_token_returns_200_idempotent(self, in_memory_db):
        # Arrange
        body = {"token": str(uuid.uuid4())}
        # Act
        with _api_client() as client:
            response = client.post("/api/logout", json=body)
        # Assert — not 404/401; unconditionally idempotent per §2.3.4
        assert response.status_code == 200
        assert response.json() == {"success": True}

    def test_logout_already_expired_token_returns_200_idempotent(
        self, in_memory_db, expired_session_token
    ):
        # Arrange — the row is already gone once validate_session has run
        # against it once, but logout doesn't even need that: it targets
        # a token whose row was never touched by validate_session and
        # simply doesn't (or no longer) exists.
        body = {"token": expired_session_token}
        # Act
        with _api_client() as client:
            response = client.post("/api/logout", json=body)
        # Assert
        assert response.status_code == 200
        assert response.json() == {"success": True}

    def test_logout_then_chat_same_token_returns_401_session_not_found(
        self, in_memory_db, sample_session, sample_session_token
    ):
        # Arrange/Act
        with _api_client() as client:
            logout_response = client.post(
                "/api/logout", json={"token": sample_session_token}
            )
            assert logout_response.status_code == 200
            # process_message is NOT mocked here: this must exercise the
            # real service layer to prove server-side revocation actually
            # took effect (not just that the client cleared its own token).
            chat_response = client.post(
                "/api/chat",
                json={"message": "hello again", "token": sample_session_token},
            )
        # Assert
        assert chat_response.status_code == 401
        assert chat_response.json()["error"] == "session_not_found"

    def test_logout_missing_token_field_returns_422(self, in_memory_db):
        # Act
        with _api_client() as client:
            with mock.patch("shopbot.api.logout_user") as mock_logout:
                response = client.post("/api/logout", json={})
        # Assert
        assert response.status_code == 422
        mock_logout.assert_not_called()

    def test_logout_called_twice_in_a_row_both_return_200_idempotent(
        self, in_memory_db, sample_session, sample_session_token
    ):
        # Arrange/Act — §3 edge case 14b
        with _api_client() as client:
            first = client.post("/api/logout", json={"token": sample_session_token})
            second = client.post("/api/logout", json={"token": sample_session_token})
        # Assert
        assert first.status_code == 200
        assert first.json()["success"] is True
        assert second.status_code == 200
        assert second.json()["success"] is True


# ---------------------------------------------------------------------------
# §6.5 CORS & Middleware
# ---------------------------------------------------------------------------


class TestCorsAndMiddleware:
    """AC §6.5 (1-4) + §3 edge cases 15, 16."""

    # Per spec §2.5, the default FRONTEND_ORIGIN is http://localhost:8000.
    ALLOWED_ORIGIN = "http://localhost:8000"

    def test_options_preflight_to_chat_from_allowed_origin_returns_200_with_cors_headers(  # noqa: E501
        self, in_memory_db
    ):
        # Act
        with _api_client() as client:
            response = client.request(
                "OPTIONS",
                "/api/chat",
                headers={
                    "Origin": self.ALLOWED_ORIGIN,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "Content-Type",
                },
            )
        # Assert
        assert response.status_code == 200
        assert (
            response.headers.get("access-control-allow-origin") == self.ALLOWED_ORIGIN
        )

    def test_disallowed_origin_response_lacks_cors_allow_origin_header(
        self, in_memory_db
    ):
        # Arrange — CORS is browser-enforced, not server-enforced (§3 edge
        # case 16): the server still answers, it just omits the header that
        # would let the *browser* accept the response cross-origin.
        disallowed_origin = "http://evil.example.com"
        # Act
        with _api_client() as client:
            response = client.request(
                "OPTIONS",
                "/api/chat",
                headers={
                    "Origin": disallowed_origin,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "Content-Type",
                },
            )
        # Assert
        allow_origin = response.headers.get("access-control-allow-origin")
        assert allow_origin != disallowed_origin

    def test_logging_never_includes_password_or_token_values(
        self, in_memory_db, sample_user, sample_user_raw_password, capsys
    ):
        # Arrange
        known_password = sample_user_raw_password.decode()
        # Act
        with _api_client() as client:
            login_response = client.post(
                "/api/login", json={"username": "testuser", "password": known_password}
            )
            token = login_response.json().get("token", "no-token-issued")
            with mock.patch(
                "shopbot.api.process_message",
                return_value={"success": True, "response": "ok"},
            ):
                client.post("/api/chat", json={"message": "hi", "token": token})
            client.post("/api/logout", json={"token": token})
        # Assert
        captured = capsys.readouterr()
        assert known_password not in captured.out
        assert known_password not in captured.err
        assert token not in captured.out
        assert token not in captured.err

    def test_unhandled_exception_returns_500_generic_body_no_stack_trace(
        self, in_memory_db
    ):
        # Arrange — force an exception inside a route via a monkeypatched
        # service function, per §6.5.3's verification hint.
        with _api_client() as client:
            with mock.patch(
                "shopbot.api.process_message",
                side_effect=RuntimeError("unexpected boom"),
            ):
                # Act
                response = client.post(
                    "/api/chat", json={"message": "hi", "token": "t"}
                )
        # Assert
        assert response.status_code == 500
        assert "unexpected boom" not in response.text
        assert "RuntimeError" not in response.text
        assert _no_traceback_leaked(response.text)
        data = response.json()
        assert data["success"] is False

    @pytest.mark.parametrize(
        "path,body,patched_name",
        [
            (
                "/api/register",
                {"username": "a", "password": "b"},
                "shopbot.api.register_user",
            ),
            (
                "/api/login",
                {"username": "a", "password": "b"},
                "shopbot.api.login_user",
            ),
            (
                "/api/chat",
                {"message": "hi", "token": "t"},
                "shopbot.api.process_message",
            ),
            ("/api/logout", {"token": "t"}, "shopbot.api.logout_user"),
        ],
    )
    def test_oversized_body_returns_413_and_skips_service_function(
        self, in_memory_db, path, body, patched_name
    ):
        # Arrange — pad the body past MAX_BODY_SIZE_BYTES (16 KiB) with an
        # extra field; extra fields are otherwise ignored (§3 edge case 4),
        # so only the size guard, not schema validation, can explain a 413.
        padded_body = {**body, "padding": "x" * (MAX_BODY_SIZE_BYTES + 1000)}
        raw = json.dumps(padded_body).encode("utf-8")
        assert len(raw) > MAX_BODY_SIZE_BYTES
        # Act
        with _api_client() as client:
            with mock.patch(patched_name) as mock_service:
                response = client.post(
                    path, content=raw, headers={"Content-Type": "application/json"}
                )
        # Assert
        assert response.status_code == 413
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "payload_too_large"
        mock_service.assert_not_called()


# ---------------------------------------------------------------------------
# §3 Edge Cases — Request Shape (generic across endpoints)
# ---------------------------------------------------------------------------


class TestRequestShapeEdgeCases:
    """§3 edge cases 1-5: malformed/incomplete/mistyped request bodies."""

    def test_empty_request_body_returns_422(self, in_memory_db):
        # Arrange/Act — §3 edge case 1
        with _api_client() as client:
            with mock.patch("shopbot.api.login_user") as mock_login:
                response = client.post(
                    "/api/login",
                    content=b"",
                    headers={"Content-Type": "application/json"},
                )
        # Assert
        assert response.status_code == 422
        mock_login.assert_not_called()

    def test_malformed_json_body_returns_422(self, in_memory_db):
        # Arrange/Act — §3 edge case 2
        with _api_client() as client:
            with mock.patch("shopbot.api.register_user") as mock_register:
                response = client.post(
                    "/api/register",
                    content=b"{not valid json",
                    headers={"Content-Type": "application/json"},
                )
        # Assert
        assert response.status_code == 422
        mock_register.assert_not_called()

    def test_missing_required_field_returns_422(self, in_memory_db):
        # Arrange/Act — §3 edge case 3: username present, password absent
        with _api_client() as client:
            with mock.patch("shopbot.api.login_user") as mock_login:
                response = client.post("/api/login", json={"username": "bob"})
        # Assert
        assert response.status_code == 422
        mock_login.assert_not_called()

    def test_extra_unknown_fields_in_body_are_ignored(self, in_memory_db):
        # Arrange/Act — §3 edge case 4
        body = {
            "username": "extrafielduser",
            "password": "ValidPass123!",
            "is_admin": True,
            "unexpected_field": "should be dropped, not rejected",
        }
        with _api_client() as client:
            response = client.post("/api/register", json=body)
        # Assert — succeeds; extra fields are silently dropped, not a 422
        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_wrong_field_type_returns_422(self, in_memory_db):
        # Arrange/Act — §3 edge case 5: password as an int, not a string
        with _api_client() as client:
            with mock.patch("shopbot.api.login_user") as mock_login:
                response = client.post(
                    "/api/login", json={"username": "bob", "password": 12345}
                )
        # Assert
        assert response.status_code == 422
        mock_login.assert_not_called()


# ---------------------------------------------------------------------------
# §3 Edge Cases — documented (not asserted) MVP race limitations
# ---------------------------------------------------------------------------


class TestDocumentedRaceConditions:
    """§3 edge cases 13 and 14c are accepted MVP limitations with no single
    correct outcome to assert on (last-write-wins / commit-order-dependent).
    These are recorded as explicit skips so the spec's edge cases remain
    traceable in the suite without pinning a specific race outcome."""

    @pytest.mark.skip(
        reason=(
            "Documented MVP limitation (Layer_6.md §3, edge case 13): "
            "concurrent /api/chat calls sharing one token race on "
            "last-write-wins session-file persistence. No single correct "
            "outcome to assert; not a crash risk. Requires true concurrency "
            "(threads/async) to even exercise, which is out of scope for "
            "this backend-only pass."
        )
    )
    def test_concurrent_same_token_chat_requests_race_documented_as_mvp_limitation(
        self,
    ): ...

    @pytest.mark.skip(
        reason=(
            "Documented MVP limitation (Layer_6.md §3, edge case 14c): "
            "/api/logout racing a concurrent /api/chat call for the same "
            "token is commit-order-dependent by design — whichever request's "
            "SQLite statement commits first wins, and an in-flight chat "
            "request is not cancelled by a concurrent logout. No single "
            "correct outcome to assert."
        )
    )
    def test_logout_racing_chat_request_race_documented_as_mvp_limitation(self): ...


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
