"""ShopBot CLI entry point and command dispatcher (Layer 4: FEAT-015 & FEAT-016)."""

import sys
from pathlib import Path
from typing import cast

import click

from shopbot import db
from shopbot.agent import process_message
from shopbot.auth import login_user, register_user, validate_session


@click.group()
def main() -> None:
    """ShopBot — AI Shopping Assistant CLI.

    Register a new account, log in, or start an interactive shopping session.
    """
    db.init_db()  # creates the database on first use


@main.command()
@click.option("--username", default=None, help="Alphanumeric, 3-32 chars")
@click.option("--password", default=None, help="Minimum 8 chars")
def register(username: str | None, password: str | None) -> None:
    """Register a new account.

    Prompts for username and password if not provided via options.
    Password input is hidden (terminal echo disabled).
    """
    if username is None:
        username = click.prompt("Username")
    if password is None:
        password = click.prompt("Password", hide_input=True)

    result = register_user(username, password)
    if result.get("success"):
        click.echo(f"✓ Account created successfully. Username: {username}")
        return

    error = result.get("error", "")
    if error == "username_taken":
        message = f"Error: Username {username} is already taken."
    elif error == "invalid_username":
        message = "Error: Username must be 3-32 alphanumeric characters."
    elif error == "invalid_password":
        message = (
            "Error: Password must be at least 8 characters " "and not a common pattern."
        )
    else:
        message = "Error: An unexpected error occurred. Please try again."
    click.echo(message, err=True)
    sys.exit(1)


def _session_file() -> Path:
    """Return the path of the persisted session token file."""
    return Path.home().joinpath(".shopbot", "session.txt")


@main.command()
@click.option("--username", default=None, help="Your username")
@click.option("--password", default=None, help="Your password")
def login(username: str | None, password: str | None) -> None:
    """Authenticate and create a session token.

    Prompts for username and password if not provided via options.
    Stores the session token to ~/.shopbot/session.txt for reuse.
    """
    if username is None:
        username = click.prompt("Username")
    if password is None:
        password = click.prompt("Password", hide_input=True)

    result = login_user(username, password)
    if not result.get("success"):
        click.echo("Error: Invalid username or password.", err=True)
        sys.exit(1)

    token = cast(str, result["token"])
    session_file = _session_file()
    try:
        session_file.parent.mkdir(parents=True, exist_ok=True)
        # Atomic write: stage in a .tmp file, then rename over the target
        tmp_file = session_file.with_suffix(".tmp")
        tmp_file.write_text(token, encoding="utf-8")
        tmp_file.replace(session_file)
    except OSError as exc:
        reason = exc.strerror or str(exc)
        click.echo(f"Error: Could not save session. {reason}", err=True)
        sys.exit(1)

    click.echo(f"✓ Logged in as {username}. Session token saved.")


@main.command()
@click.option(
    "--token",
    default=None,
    help="Session token (uses saved token if not provided)",
)
def chat(token: str | None) -> None:
    """Start an interactive shopping assistant session.

    If --token is not provided, uses the saved session token from
    ~/.shopbot/session.txt. Starts a REPL loop for multi-turn conversation.
    """
    if token is None:
        session_file = _session_file()
        if not session_file.exists():
            click.echo("Error: Not logged in. Run 'shopbot login' first.", err=True)
            sys.exit(1)
        try:
            token = session_file.read_text(encoding="utf-8").strip()
        except UnicodeDecodeError:
            click.echo(
                "Error: Session file is corrupted. Please log in again.", err=True
            )
            sys.exit(1)
        except OSError as exc:
            reason = exc.strerror or str(exc)
            click.echo(f"Error: Could not read session file. {reason}", err=True)
            sys.exit(1)
        if not token:
            click.echo("Error: Session file is empty. Please log in again.", err=True)
            sys.exit(1)

    result = validate_session(token)
    if not result.get("success"):
        error = result.get("error", "unknown")
        if error == "session_expired":
            click.echo("Session expired. Please log in again.", err=True)
        elif error == "session_not_found":
            click.echo("Session not found. Please log in again.", err=True)
        else:
            click.echo("Session invalid. Please log in again.", err=True)
        sys.exit(1)

    _chat_repl(token, cast(int, result["user_id"]))


def _chat_repl(session_token: str, user_id: int) -> None:
    """Interactive REPL loop for multi-turn chat."""
    click.echo("\nShopBot — Type 'help' for commands or 'quit' to exit.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            click.echo("\nGoodbye!")
            return

        if not user_input:
            continue  # Empty input, re-prompt

        command = user_input.lower()
        if command in ("quit", "exit", "bye"):
            click.echo("Goodbye!")
            return
        if command == "help":
            _print_help()
            continue

        # Layer 3 (agent.py) re-validates the session before tool execution
        response = process_message(user_input, session_token)

        if response.get("success"):
            click.echo(f"\nAssistant: {response['response']}\n")
            continue

        should_exit = _handle_repl_error(
            response.get("error", "unknown_error"), response.get("details", "")
        )
        if should_exit:
            return  # Exit REPL; CLI exits with code 0


def _print_help() -> None:
    """Display help text in REPL."""
    click.echo(
        "Available commands:\n"
        "  help         Show this message\n"
        "  quit / exit  Leave the chat\n"
        "\n"
        "Example queries:\n"
        '  "What products do you have?"\n'
        '  "Show me the wireless mouse"\n'
        '  "Place an order for 2 USB-C hubs"\n'
        '  "Cancel my last order"\n'
        '  "What\'s the status of order #42?"'
    )


def _handle_repl_error(error_code: str, details: str = "") -> bool:
    """Display error message and decide whether to exit REPL.

    Args:
        error_code: Error code from process_message (e.g., "session_expired")
        details: Optional details string (e.g., API error message)

    Returns:
        True if REPL should exit (session-related errors)
        False if REPL should re-prompt (transient errors)
    """
    error_messages = {
        "session_expired": "Session expired. Please log in again.",
        "session_not_found": "Session invalid. Please log in again.",
        "api_error": f"The AI service is temporarily unavailable. {details}".strip(),
        "tool_error": "An error occurred processing your request. Please try again.",
    }

    message = error_messages.get(
        error_code, "An unexpected error occurred. Please try again."
    )
    print(f"\n{message}\n")

    # Exit REPL for session errors; continue for transient errors
    return error_code in ("session_expired", "session_not_found")


if __name__ == "__main__":
    main()
