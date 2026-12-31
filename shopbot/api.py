"""FastAPI service layer — HTTP IO surface for ShopBot (Layer 6: FEAT-018).

An IO-layer sibling of ``main.py`` (the CLI): translates HTTP requests into
calls against the same service functions the CLI uses, and translates their
return dicts into HTTP status codes and JSON envelopes. No business logic
lives here — see ``docs/specs/Layer_6.md`` §2.1's layering rule.
"""

import time
import traceback
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Awaitable, Callable, MutableMapping

from fastapi import FastAPI, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from shopbot import db
from shopbot.agent import process_message
from shopbot.auth import login_user, logout_user, register_user
from shopbot.config import FRONTEND_ORIGIN, MAX_BODY_SIZE_BYTES
from shopbot.schemas import ChatRequest, LoginRequest, LogoutRequest, RegisterRequest

__all__ = [
    "app",
    "process_message",
    "login_user",
    "logout_user",
    "register_user",
]


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Create the database on first start, so sign-up works straight away."""
    db.init_db()
    yield


app = FastAPI(title="ShopBot API", version="1.0", lifespan=_lifespan)

# Frontend assets live at the repo root (Layer_6.md §8.1), not inside the
# package, so anchor paths at this file's parent's parent.
_REPO_ROOT = Path(__file__).resolve().parent.parent
_STATIC_DIR = _REPO_ROOT / "static"
_INDEX_HTML = _REPO_ROOT / "templates" / "index.html"

_Scope = MutableMapping[str, Any]
_Receive = Callable[[], Awaitable[MutableMapping[str, Any]]]
_Send = Callable[[MutableMapping[str, Any]], Awaitable[None]]


class _BodyTooLarge(Exception):
    """Internal signal: a chunked request body exceeded the size cap."""


_PAYLOAD_TOO_LARGE = {
    "success": False,
    "error": "payload_too_large",
    "code": "payload_too_large",
}


class BodySizeLimitMiddleware:
    """Reject request bodies over MAX_BODY_SIZE_BYTES before parsing (§2.1).

    Checks Content-Length first (cheap, no body read). When the header is
    absent (chunked transfer), counts bytes incrementally via a wrapped
    receive channel and aborts as soon as the cap is exceeded, rather than
    buffering an unbounded stream.
    """

    def __init__(self, app: Any, max_body_size: int) -> None:
        self.app = app
        self.max_body_size = max_body_size

    async def __call__(self, scope: _Scope, receive: _Receive, send: _Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        content_length: int | None = None
        for name, value in scope.get("headers", []):
            if name == b"content-length":
                try:
                    content_length = int(value)
                except ValueError:
                    pass
                break

        if content_length is not None and content_length > self.max_body_size:
            response = JSONResponse(status_code=413, content=_PAYLOAD_TOO_LARGE)
            await response(scope, receive, send)
            return

        received_bytes = 0

        async def limited_receive() -> MutableMapping[str, Any]:
            nonlocal received_bytes
            message = await receive()
            if message["type"] == "http.request":
                received_bytes += len(message.get("body", b""))
                if received_bytes > self.max_body_size:
                    raise _BodyTooLarge()
            return message

        try:
            await self.app(scope, limited_receive, send)
        except _BodyTooLarge:
            # The app reads the full body before responding, so no
            # response has started yet when the overflow is detected.
            response = JSONResponse(status_code=413, content=_PAYLOAD_TOO_LARGE)
            await response(scope, receive, send)


@app.middleware("http")
async def catch_unhandled_exceptions(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Innermost middleware: generic 500 envelope for uncaught exceptions.

    Implemented as middleware rather than @app.exception_handler(Exception)
    because Starlette's ServerErrorMiddleware re-raises after responding,
    which surfaces as a raw exception under TestClient. The traceback is
    logged server-side only — never sent to the client (§2.1).
    """
    try:
        return await call_next(request)
    except _BodyTooLarge:
        raise  # BodySizeLimitMiddleware (outermost) converts this to 413
    except Exception:
        traceback.print_exc(file=sys.stderr)
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": "internal_error",
                "code": "internal_error",
            },
        )


@app.middleware("http")
async def log_requests(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Log method, path, status, and duration. Never bodies, passwords,
    or tokens (Security Rules #2, #3)."""
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    print(
        f"{request.method} {request.url.path} "
        f"{response.status_code} {duration_ms:.1f}ms"
    )
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

# Added last = outermost: the size guard runs before everything else (§2.1).
app.add_middleware(BodySizeLimitMiddleware, max_body_size=MAX_BODY_SIZE_BYTES)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """FastAPI's default 422 detail array, wrapped in the error envelope
    with code="validation_error" (§2.3.1)."""
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "validation_error",
            "code": "validation_error",
            "detail": jsonable_encoder(exc.errors()),
        },
    )


def _error_response(
    result: dict[str, object], status_map: dict[str, int]
) -> JSONResponse:
    """Map a service-layer error dict to a JSON error envelope.

    ``code`` duplicates ``error`` so the frontend can key off a stable field
    even if ``error``'s prose ever changes (Layer_6.md §2.4).
    """
    error = str(result.get("error", "unknown_error"))
    status = status_map.get(error, 500)
    return JSONResponse(status_code=status, content={**result, "code": error})


@app.post("/api/register")
def register(body: RegisterRequest) -> JSONResponse:
    """Register a new user; delegates entirely to auth.register_user."""
    result = register_user(body.username, body.password)
    if result["success"]:
        return JSONResponse(status_code=200, content=result)
    return _error_response(
        result,
        {
            "invalid_username": 400,
            "invalid_password": 400,
            "username_taken": 409,
        },
    )


@app.post("/api/login")
def login(body: LoginRequest) -> JSONResponse:
    """Authenticate and create a session; delegates to auth.login_user."""
    result = login_user(body.username, body.password)
    if result["success"]:
        return JSONResponse(status_code=200, content=result)
    return _error_response(result, {"invalid_credentials": 401})


@app.post("/api/chat")
def chat(body: ChatRequest) -> JSONResponse:
    """Process a chat message; delegates to agent.process_message.

    process_message validates the session internally as its first step,
    so no redundant validate_session call happens here (Layer_6.md §2.3.3).
    """
    result = process_message(body.message, body.token)
    if result["success"]:
        return JSONResponse(status_code=200, content=result)
    return _error_response(
        result,
        {
            "empty_message": 400,
            "session_not_found": 401,
            "session_expired": 401,
            "api_error": 500,
        },
    )


@app.post("/api/logout")
def logout(body: LogoutRequest) -> JSONResponse:
    """Revoke a session server-side; delegates to auth.logout_user.

    Unconditionally 200 — logout_user is idempotent by design and has no
    failure mode to report (Layer_6.md §2.3.4).
    """
    result = logout_user(body.token)
    return JSONResponse(status_code=200, content=result)


@app.get("/")
def index() -> FileResponse:
    """Serve the single-page chat client. Plain static HTML — no Jinja
    templating (Layer_6.md §2.6)."""
    return FileResponse(_INDEX_HTML)


app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")
