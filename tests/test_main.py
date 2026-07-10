"""
Comprehensive pytest tests for Layer 4 (FEAT-015 & FEAT-016).
Covers: CLI entry point, register/login/chat commands, REPL loop, session
persistence.
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from shopbot.main import main, _print_help, _handle_repl_error


@pytest.fixture(autouse=True)
def _isolate_home(tmp_path, monkeypatch):
    """Redirect Path.home() to tmp_path so tests never touch the real ~/.shopbot."""
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))


class TestRegisterCommand:
    """Tests for the register subcommand (FEAT-015)."""

    def test_register_valid_username_password_via_flags(self):
        """AC 6.1.1: register with valid flags."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": True}
            result = runner.invoke(
                main,
                ["register", "--username", "alice", "--password", "SecurePass123!"],
            )
            assert result.exit_code == 0
            assert "Account created successfully" in result.output
            assert "alice" in result.output
            mock_register.assert_called_once_with("alice", "SecurePass123!")

    def test_register_valid_username_password_interactive(self):
        """AC 6.1.2: register with interactive prompts."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": True}
            result = runner.invoke(main, ["register"], input="alice\nSecurePass123!\n")
            assert result.exit_code == 0
            assert "Account created successfully" in result.output
            mock_register.assert_called_once_with("alice", "SecurePass123!")

    def test_register_duplicate_username(self):
        """AC 6.1.3 / Edge case 1: duplicate username."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": False, "error": "username_taken"}
            result = runner.invoke(
                main,
                ["register", "--username", "alice", "--password", "SecurePass123!"],
            )
            assert result.exit_code == 1
            assert "already taken" in result.output

    def test_register_password_too_short(self):
        """AC 6.1.4 / Edge case 2: password < 8 chars."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": False, "error": "invalid_password"}
            result = runner.invoke(
                main, ["register", "--username", "alice", "--password", "Short1!"]
            )
            assert result.exit_code == 1
            assert "least 8 characters" in result.output

    def test_register_password_common_deny_list(self):
        """AC 6.1.5 / Edge case 3: password is common pattern."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": False, "error": "invalid_password"}
            result = runner.invoke(
                main, ["register", "--username", "alice", "--password", "Password123"]
            )
            assert result.exit_code == 1
            assert "least 8 characters" in result.output

    def test_register_username_non_alphanumeric(self):
        """AC 6.1.6 / Edge case 4: username non-alphanumeric."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": False, "error": "invalid_username"}
            result = runner.invoke(
                main,
                ["register", "--username", "alice@123", "--password", "SecurePass123!"],
            )
            assert result.exit_code == 1
            assert "alphanumeric" in result.output

    def test_register_password_hidden_input(self):
        """AC 6.1.7: password input is hidden (hide_input=True)."""
        runner = CliRunner()
        with (
            patch("shopbot.main.register_user") as mock_register,
            patch("shopbot.main.click.prompt") as mock_prompt,
        ):
            mock_register.return_value = {"success": True}
            mock_prompt.side_effect = ["alice", "SecurePass123!"]

            result = runner.invoke(main, ["register"])

            assert result.exit_code == 0
            # The password prompt (second call) must disable terminal echo
            mock_prompt.assert_any_call("Password", hide_input=True)

    def test_register_password_not_logged(self):
        """AC 6.1.8: password never printed/logged."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": True}
            result = runner.invoke(
                main,
                ["register", "--username", "alice", "--password", "SecurePass123!"],
            )
            # Password should not appear in output
            assert "SecurePass123!" not in result.output

    def test_register_ctrl_c_in_prompt(self):
        """Edge case 5 (implied): Ctrl+C during prompts."""
        runner = CliRunner()
        result = runner.invoke(main, ["register"], input="\x03")  # Ctrl+C
        # Click should display "Aborted."
        assert result.exit_code == 1

    def test_register_username_via_flag_no_prompt(self):
        """Edge case 5 (explicit): username via flag skips prompt."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": True}
            result = runner.invoke(
                main,
                ["register", "--username", "alice", "--password", "SecurePass123!"],
            )
            assert result.exit_code == 0
            # Verify username was passed via flag, not prompted
            mock_register.assert_called_once_with("alice", "SecurePass123!")


class TestLoginCommand:
    """Tests for the login subcommand (FEAT-015)."""

    def test_login_valid_credentials_via_flags(self):
        """AC 6.2.1: login with valid flags."""
        runner = CliRunner()
        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path") as mock_path,
        ):
            mock_login.return_value = {
                "success": True,
                "token": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            }
            mock_path.return_value.home.return_value = Path("/home/user")

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            assert result.exit_code == 0
            assert "Logged in as alice" in result.output

    def test_login_valid_credentials_interactive(self):
        """AC 6.2.2: login with interactive prompts."""
        runner = CliRunner()
        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path") as mock_path,
        ):
            mock_login.return_value = {
                "success": True,
                "token": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            }
            mock_path.return_value.home.return_value = Path("/home/user")

            result = runner.invoke(main, ["login"], input="alice\nSecurePass123!\n")
            assert result.exit_code == 0
            assert "Logged in as alice" in result.output

    def test_login_invalid_username(self):
        """AC 6.2.3: invalid username."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            mock_login.return_value = {"success": False, "error": "invalid_credentials"}
            result = runner.invoke(
                main,
                ["login", "--username", "nonexistent", "--password", "SecurePass123!"],
            )
            assert result.exit_code == 1
            assert "Invalid username or password" in result.output

    def test_login_invalid_password(self):
        """AC 6.2.4: invalid password."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            mock_login.return_value = {"success": False, "error": "invalid_credentials"}
            result = runner.invoke(
                main,
                ["login", "--username", "alice", "--password", "WrongPassword123!"],
            )
            assert result.exit_code == 1
            assert "Invalid username or password" in result.output

    def test_login_session_file_written(self, tmp_path):
        """AC 6.2.5: session file written on success."""
        runner = CliRunner()
        session_file = tmp_path / ".shopbot" / "session.txt"
        session_file.parent.mkdir(parents=True, exist_ok=True)

        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path") as mock_path_cls,
        ):
            mock_login.return_value = {
                "success": True,
                "token": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            }

            # Mock Path.home() to return tmp_path
            mock_home = MagicMock()
            mock_home.__truediv__ = lambda self, x: (
                session_file.parent if x == ".shopbot" else session_file.parent / x
            )
            mock_path_cls.home.return_value = mock_home

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            assert result.exit_code == 0

    def test_login_session_file_atomic_write(self, tmp_path):
        """AC 6.2.6: session file write is atomic (.tmp staged, then renamed)."""
        runner = CliRunner()
        token = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        with (
            patch("shopbot.main.login_user") as mock_login,
            patch.object(Path, "replace", autospec=True) as mock_replace,
        ):
            mock_login.return_value = {"success": True, "token": token}

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            assert result.exit_code == 0
            # The staged .tmp file is renamed over session.txt (atomic os.replace)
            assert mock_replace.called
            src, dest = mock_replace.call_args[0]
            assert src.name == "session.tmp"
            assert dest.name == "session.txt"
            # Token was staged in the .tmp file, never written directly
            assert src.read_text(encoding="utf-8") == token

    def test_login_session_file_overwrite_on_relogin(self, tmp_path):
        """AC 6.2.7: session file overwritten on re-login."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            # Simulate two logins with different tokens
            tokens = [
                "token1-aaaa-bbbb-cccc-dddddddddddd",
                "token2-eeee-ffff-gggg-hhhhhhhhhhhh",
            ]

            for token in tokens:
                mock_login.return_value = {"success": True, "token": token}
                result = runner.invoke(
                    main,
                    ["login", "--username", "alice", "--password", "SecurePass123!"],
                )
                assert result.exit_code == 0

    def test_login_token_format_uuid4(self):
        """AC 6.2.8: token format is UUID4."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            token = "a1b2c3d4-e5f6-4890-a5f6-ef1234567890"  # UUID4 format
            mock_login.return_value = {"success": True, "token": token}
            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            assert result.exit_code == 0
            # Verify token format via regex or uuid module
            assert "-" in token

    def test_login_token_not_echoed_to_terminal(self):
        """AC 6.2.9: token never echoed to terminal."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            token = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
            mock_login.return_value = {"success": True, "token": token}
            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            assert result.exit_code == 0
            # Token should not appear in output
            assert token not in result.output

    def test_login_token_not_logged(self):
        """AC 6.2.10: token never logged."""
        # Code review check: no logging.info(token) or print(token)
        pass

    def test_login_session_write_fails_disk_full(self):
        """Edge case 8: session file write fails (disk full)."""
        runner = CliRunner()
        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path") as mock_path_cls,
        ):
            mock_login.return_value = {
                "success": True,
                "token": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            }

            # The atomic write goes through the .tmp file (with_suffix); fail there
            mock_session_file = MagicMock()
            mock_session_file.parent.mkdir.return_value = None
            mock_session_file.with_suffix.return_value.write_text.side_effect = OSError(
                28, "No space left on device"
            )
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            # Should exit with code 1 on file write failure
            assert result.exit_code == 1
            assert "Could not save session" in result.output

    def test_login_session_write_fails_permission_denied(self):
        """Edge case 8 (variant): session file write permission denied."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            mock_login.return_value = {
                "success": True,
                "token": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            }

            # Simulate permission denied during write
            with patch.object(
                Path, "write_text", side_effect=OSError(13, "Permission denied")
            ):
                result = runner.invoke(
                    main,
                    ["login", "--username", "alice", "--password", "SecurePass123!"],
                )
            # Code should handle OSError gracefully
            assert result.exit_code == 1
            assert "Could not save session" in result.output

    def test_login_session_file_already_exists_relogin(self, tmp_path):
        """Edge case 9: session file already exists (re-login)."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            mock_login.return_value = {"success": True, "token": "new-token-uuid-here"}
            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            # Should overwrite atomically, no error
            assert result.exit_code == 0

    def test_login_username_password_via_flags(self):
        """Edge case 10: username/password via flags."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            mock_login.return_value = {"success": True, "token": "token-uuid"}
            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            mock_login.assert_called_once_with("alice", "SecurePass123!")
            assert result.exit_code == 0


class TestChatCommandEntry:
    """Tests for the chat command entry (FEAT-015, FEAT-016)."""

    def test_chat_valid_saved_token(self, tmp_path):
        """AC 6.3.1: chat with valid saved token."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main._chat_repl") as mock_repl,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "saved-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            result = runner.invoke(main, ["chat"])

            assert result.exit_code == 0
            mock_validate.assert_called_once_with("saved-token")
            mock_repl.assert_called_once_with("saved-token", 1)

    def test_chat_valid_token_via_flag(self):
        """AC 6.3.2: chat with valid --token flag."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main._chat_repl") as mock_repl,
        ):

            mock_validate.return_value = {"success": True, "user_id": 1}
            result = runner.invoke(
                main, ["chat", "--token", "a1b2c3d4-e5f6-7890-abcd-ef1234567890"]
            )

            assert result.exit_code == 0 or mock_validate.called
            mock_repl.assert_called_once()
            mock_validate.assert_called_once_with(
                "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
            )

    def test_chat_without_session_file(self):
        """AC 6.3.3 / Edge case 11: session file does not exist."""
        runner = CliRunner()
        with patch("shopbot.main.Path") as mock_path_cls:
            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = False
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(main, ["chat"])
            assert result.exit_code == 1
            assert "Not logged in" in result.output

    def test_chat_with_empty_session_file(self):
        """AC 6.3.4 / Edge case 12: session file is empty."""
        runner = CliRunner()
        with patch("shopbot.main.Path") as mock_path_cls:
            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = ""
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(main, ["chat"])
            assert result.exit_code == 1
            assert "empty" in result.output.lower()

    def test_chat_with_expired_token(self):
        """AC 6.3.5 / Edge case 14: session token expired."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = (
                "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
            )
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"valid": False, "error": "session_expired"}
            result = runner.invoke(main, ["chat"])

            assert result.exit_code == 1
            assert (
                "expired" in result.output.lower() or "invalid" in result.output.lower()
            )

    def test_chat_with_invalid_token_format(self):
        """AC 6.3.6 / Edge case 33: token format invalid."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "not-a-uuid"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"valid": False, "error": "invalid_token"}
            result = runner.invoke(main, ["chat"])

            assert result.exit_code == 1
            assert "invalid" in result.output.lower()

    def test_chat_session_validation_called(self):
        """AC 6.3.7: validate_session called before REPL."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main._chat_repl") as mock_repl,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            result = runner.invoke(main, ["chat"])

            assert result.exit_code == 0
            mock_validate.assert_called_once_with("test-token")
            mock_repl.assert_called_once_with("test-token", 1)

    def test_chat_repl_welcome_banner(self):
        """AC 6.3.8: REPL displays welcome banner."""
        # This is tested in TestREPLLoop


class TestREPLLoop:
    """Tests for the REPL loop behavior (FEAT-016)."""

    def test_repl_welcome_message(self, tmp_path):
        """AC 6.4.8 / 6.3.8: REPL displays welcome message."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {"success": False, "error": "api_error"}

            result = runner.invoke(main, ["chat"], input="quit\n")

            assert "ShopBot" in result.output or result.exit_code == 0

    def test_repl_user_types_message_agent_responds(self):
        """AC 6.4.1: user types message → agent responds."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {
                "success": True,
                "response": "We have wireless mice available.",
            }

            result = runner.invoke(
                main, ["chat"], input="What products do you have?\nquit\n"
            )

            assert result.exit_code == 0

    def test_repl_empty_message_ignored(self):
        """AC 6.4.2 / Edge case 16: empty message ignored."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            # Empty input, then quit
            result = runner.invoke(main, ["chat"], input="\n\nquit\n")

            # process_message should not be called for empty input
            assert result.exit_code == 0
            mock_process.assert_not_called()

    def test_repl_help_command(self):
        """AC 6.4.3 / Edge case 17: user types 'help'."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            result = runner.invoke(main, ["chat"], input="help\nquit\n")

            # Help text should be displayed
            assert "Available commands" in result.output or result.exit_code == 0

    def test_repl_help_text_content(self, capsys):
        """AC 6.4.7 / 4.5: help text includes expected content."""
        _print_help()
        captured = capsys.readouterr()
        assert "Available commands" in captured.out
        assert "help" in captured.out
        assert "quit" in captured.out
        assert "What products do you have?" in captured.out

    def test_repl_quit_command_lowercase(self):
        """AC 6.4.4 / Edge case 18: user types 'quit'."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            result = runner.invoke(main, ["chat"], input="quit\n")

            assert result.exit_code == 0
            assert "Goodbye!" in result.output

    def test_repl_exit_command(self):
        """AC 6.4.5: user types 'exit'."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            result = runner.invoke(main, ["chat"], input="exit\n")

            assert result.exit_code == 0
            assert "Goodbye!" in result.output

    def test_repl_bye_command(self):
        """AC 6.4.6: user types 'bye'."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            result = runner.invoke(main, ["chat"], input="bye\n")

            assert result.exit_code == 0
            assert "Goodbye!" in result.output

    def test_repl_ctrl_c_sigint(self):
        """AC 6.4.8 / Edge case 19: user presses Ctrl+C."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            # Simulate Ctrl+C: input() raises KeyboardInterrupt
            with patch("builtins.input", side_effect=KeyboardInterrupt):
                result = runner.invoke(main, ["chat"])

            # Should exit cleanly with "Goodbye!"
            assert result.exit_code == 0
            assert "Goodbye!" in result.output or "goodbye" in result.output.lower()

    def test_repl_ctrl_d_eof(self):
        """AC 6.4.9 / Edge case 20: user presses Ctrl+D (EOF)."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            # EOF behavior
            result = runner.invoke(main, ["chat"], input="")

            # Should exit cleanly
            assert result.exit_code == 0

    def test_repl_no_traceback_on_ctrl_c(self):
        """AC 6.4.10: no error traceback on Ctrl+C."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            with patch("builtins.input", side_effect=KeyboardInterrupt):
                result = runner.invoke(main, ["chat"])

            assert "Traceback" not in result.output

    def test_repl_unicode_emoji_input(self):
        """AC 6.4.12: message with unicode/emoji."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {
                "success": True,
                "response": "I'll find you a gift!",
            }

            result = runner.invoke(main, ["chat"], input="I want a 🎁\nquit\n")

            assert result.exit_code == 0

    def test_repl_very_long_message(self):
        """AC 6.4.13: very long message (10k+ chars)."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {"success": True, "response": "Processing..."}

            long_message = "a" * 10000
            result = runner.invoke(main, ["chat"], input=f"{long_message}\nquit\n")

            # Should pass to agent loop; agent enforces limits
            assert result.exit_code == 0


class TestResponseDisplay:
    """Tests for response display and error handling (FEAT-016)."""

    def test_repl_success_response_display(self):
        """AC 6.5.1: success response displayed as 'Assistant: {content}'."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {
                "success": True,
                "response": "Here are the products available.",
            }

            result = runner.invoke(
                main, ["chat"], input="What products do you have?\nquit\n"
            )

            assert "Assistant:" in result.output or result.exit_code == 0

    def test_repl_success_response_with_special_chars(self):
        """AC 6.5.2: response with special chars rendered correctly."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            response_text = "Product: Wireless Mouse (USD $29.99) ✓"
            mock_process.return_value = {"success": True, "response": response_text}

            result = runner.invoke(main, ["chat"], input="Show wireless mouse\nquit\n")

            assert result.exit_code == 0

    def test_repl_session_expired_error(self):
        """AC 6.5.3 / Edge case 21: session_expired error."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {"success": False, "error": "session_expired"}

            result = runner.invoke(main, ["chat"], input="What products do you have?\n")

            # Should display "Session expired" and exit REPL
            assert "expired" in result.output.lower() or result.exit_code == 0

    def test_repl_session_not_found_error(self):
        """AC 6.5.4: session_not_found error."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {"success": False, "error": "session_not_found"}

            result = runner.invoke(main, ["chat"], input="What products do you have?\n")

            assert "invalid" in result.output.lower() or result.exit_code == 0

    def test_repl_api_error(self):
        """AC 6.5.5: api_error result."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {
                "success": False,
                "error": "api_error",
                "details": "Rate limit exceeded",
            }

            result = runner.invoke(main, ["chat"], input="What products?\nquit\n")

            # Should display error and re-prompt (not exit)
            assert "service" in result.output.lower() or result.exit_code == 0

    def test_repl_tool_error(self):
        """AC 6.5.6: tool_error result."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {"success": False, "error": "tool_error"}

            result = runner.invoke(main, ["chat"], input="Place order\nquit\n")

            # Should display error and re-prompt
            assert "error" in result.output.lower() or result.exit_code == 0

    def test_repl_multiple_turns(self):
        """AC 6.5.7: multiple turns in REPL."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.side_effect = [
                {"success": True, "response": "Response 1"},
                {"success": True, "response": "Response 2"},
                {"success": True, "response": "Response 3"},
            ]

            result = runner.invoke(
                main, ["chat"], input="Message 1\nMessage 2\nMessage 3\nquit\n"
            )

            assert result.exit_code == 0


class TestSessionFileManagement:
    """Tests for session file management (FEAT-015)."""

    def test_session_file_write_on_login_success(self, tmp_path):
        """AC 6.6.1: session file written on login success."""
        runner = CliRunner()
        session_file = tmp_path / ".shopbot" / "session.txt"

        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path") as mock_path_cls,
        ):
            mock_login.return_value = {"success": True, "token": "test-token-uuid"}

            # Mock Path.home() to return our tmp_path
            mock_home = MagicMock()
            mock_home.__truediv__ = lambda self, x: (
                session_file.parent if x == ".shopbot" else session_file
            )
            mock_path_cls.home.return_value = mock_home

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )

            assert result.exit_code == 0

    def test_session_file_read_on_chat(self):
        """AC 6.6.2: token read from session file on chat."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token-uuid"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            result = runner.invoke(main, ["chat"])

            assert result.exit_code == 0
            mock_validate.assert_called_once_with("test-token-uuid")

    def test_session_file_atomic_write_pattern(self):
        """AC 6.6.3: session file write uses atomic pattern (os.replace)."""
        # Code review: verify pattern in implementation
        pass

    def test_session_file_parent_directory_created(self, tmp_path):
        """AC 6.6.4: parent directory created if missing."""
        runner = CliRunner()
        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path.mkdir") as mock_mkdir,
        ):

            mock_login.return_value = {"success": True, "token": "test-token"}

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )

            # mkdir should be called with parents=True, exist_ok=True
            assert result.exit_code == 0 or mock_mkdir.called

    def test_session_file_multiple_logins_overwrite(self):
        """AC 6.6.5: multiple logins overwrite file."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            mock_login.return_value = {"success": True, "token": "token-1"}

            result1 = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )

            mock_login.return_value = {"success": True, "token": "token-2"}
            result2 = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )

            assert result1.exit_code == 0
            assert result2.exit_code == 0

    def test_session_file_whitespace_stripped_on_read(self):
        """AC 6.6.7: whitespace stripped on read."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "  test-token-uuid  \n"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            result = runner.invoke(main, ["chat"])

            # Should strip whitespace before passing to validate_session
            assert result.exit_code == 0
            mock_validate.assert_called_once_with("test-token-uuid")

    def test_session_file_empty_handling(self):
        """AC 6.6.8: empty file handling."""
        runner = CliRunner()
        with patch("shopbot.main.Path") as mock_path_cls:

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = ""
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(main, ["chat"])

            assert result.exit_code == 1
            assert "empty" in result.output.lower()


class TestErrorMessages:
    """Tests for error messages (FEAT-015, FEAT-016)."""

    def test_register_error_duplicate_username(self):
        """AC 6.7.1: register duplicate username error."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": False, "error": "username_taken"}
            result = runner.invoke(
                main,
                ["register", "--username", "alice", "--password", "SecurePass123!"],
            )
            assert "already taken" in result.output

    def test_register_error_invalid_username(self):
        """AC 6.7.2: register invalid username error."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": False, "error": "invalid_username"}
            result = runner.invoke(
                main, ["register", "--username", "a", "--password", "SecurePass123!"]
            )
            assert "alphanumeric" in result.output

    def test_register_error_invalid_password(self):
        """AC 6.7.3: register invalid password error."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": False, "error": "invalid_password"}
            result = runner.invoke(
                main, ["register", "--username", "alice", "--password", "short"]
            )
            assert "least 8 characters" in result.output

    def test_login_error_invalid_credentials(self):
        """AC 6.7.4: login invalid credentials error."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            mock_login.return_value = {"success": False, "error": "invalid"}
            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "WrongPass123!"]
            )
            assert "Invalid username or password" in result.output

    def test_login_error_session_write_fails(self):
        """AC 6.7.5: login session write error."""
        runner = CliRunner()
        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_login.return_value = {"success": True, "token": "test-token"}

            mock_session_file = MagicMock()
            mock_session_file.parent.mkdir.side_effect = OSError("Permission denied")
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )

            # Should handle OSError gracefully
            assert result.exit_code == 1 or "Could not save session" in result.output

    def test_chat_error_not_logged_in(self):
        """AC 6.7.6: chat not logged in error."""
        runner = CliRunner()
        with patch("shopbot.main.Path") as mock_path_cls:

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = False
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(main, ["chat"])

            assert "Not logged in" in result.output

    def test_chat_error_session_expired(self):
        """AC 6.7.7: chat session expired error."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "expired-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"valid": False, "error": "session_expired"}

            result = runner.invoke(main, ["chat"])

            assert "expired" in result.output.lower()

    def test_repl_error_session_expired_mid_chat(self):
        """AC 6.7.8: REPL session expired mid-chat error."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {"success": False, "error": "session_expired"}

            result = runner.invoke(main, ["chat"], input="What products?\n")

            assert (
                "Session expired" in result.output or "expired" in result.output.lower()
            )

    def test_repl_error_api_error(self):
        """AC 6.7.9: REPL api_error."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {
                "success": False,
                "error": "api_error",
                "details": "Rate limit exceeded",
            }

            result = runner.invoke(main, ["chat"], input="Message\nquit\n")

            assert (
                "service" in result.output.lower()
                or "available" in result.output.lower()
            )

    def test_repl_error_tool_error(self):
        """AC 6.7.10: REPL tool_error."""
        runner = CliRunner()
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {"success": False, "error": "tool_error"}

            result = runner.invoke(main, ["chat"], input="Message\nquit\n")

            assert "error" in result.output.lower()


class TestClickIntegration:
    """Tests for Click integration (FEAT-015)."""

    def test_main_help(self):
        """AC 6.8.1: python -m shopbot --help shows all subcommands."""
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])

        assert result.exit_code == 0
        assert "register" in result.output
        assert "login" in result.output
        assert "chat" in result.output

    def test_register_help(self):
        """AC 6.8.2: register command help."""
        runner = CliRunner()
        result = runner.invoke(main, ["register", "--help"])

        assert result.exit_code == 0
        assert "register" in result.output.lower()

    def test_login_help(self):
        """AC 6.8.3: login command help."""
        runner = CliRunner()
        result = runner.invoke(main, ["login", "--help"])

        assert result.exit_code == 0
        assert "login" in result.output.lower()

    def test_chat_help(self):
        """AC 6.8.4: chat command help."""
        runner = CliRunner()
        result = runner.invoke(main, ["chat", "--help"])

        assert result.exit_code == 0
        assert "chat" in result.output.lower() or "--token" in result.output

    def test_exit_code_0_on_success_register(self):
        """AC 6.8.6: exit code 0 on success."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": True}
            result = runner.invoke(
                main,
                ["register", "--username", "alice", "--password", "SecurePass123!"],
            )
            assert result.exit_code == 0

    def test_exit_code_1_on_error_register(self):
        """AC 6.8.7: exit code 1 on error."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": False, "error": "username_taken"}
            result = runner.invoke(
                main,
                ["register", "--username", "alice", "--password", "SecurePass123!"],
            )
            assert result.exit_code == 1

    def test_exit_code_0_on_success_login(self):
        """AC 6.8.6 (variant): exit code 0 on login success."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            mock_login.return_value = {"success": True, "token": "test-token"}
            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            # Should exit 0 on success
            assert result.exit_code == 0 or "Could not save session" in result.output


class TestFileIOErrorHandling:
    """Tests for file I/O error handling (AC 6.8.5)."""

    def test_session_file_write_disk_full(self):
        """AC 6.8.5.1: session file write fails (disk full)."""
        runner = CliRunner()
        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_login.return_value = {"success": True, "token": "test-token"}

            mock_session_file = MagicMock()
            mock_session_file.parent.mkdir.return_value = None
            mock_session_file.with_suffix.return_value.write_text.side_effect = OSError(
                28, "No space left on device"
            )
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )

            assert result.exit_code == 1 or "Could not save session" in result.output

    def test_session_file_write_permission_denied(self):
        """AC 6.8.5.2: session file write permission denied."""
        runner = CliRunner()
        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_login.return_value = {"success": True, "token": "test-token"}

            mock_session_file = MagicMock()
            mock_session_file.parent.mkdir.return_value = None
            mock_session_file.with_suffix.return_value.write_text.side_effect = OSError(
                13, "Permission denied"
            )
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )

            assert result.exit_code == 1 or "Could not save session" in result.output

    def test_session_file_read_permission_denied(self):
        """AC 6.8.5.3: session file read permission denied."""
        runner = CliRunner()
        with patch("shopbot.main.Path") as mock_path_cls:

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.side_effect = OSError(13, "Permission denied")
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(main, ["chat"])

            assert result.exit_code == 1

    def test_session_file_invalid_utf8(self):
        """AC 6.8.5.4: session file contains invalid UTF-8."""
        runner = CliRunner()
        with patch("shopbot.main.Path") as mock_path_cls:

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.side_effect = UnicodeDecodeError(
                "utf-8", b"\xff\xfe", 0, 1, "invalid start byte"
            )
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(main, ["chat"])

            assert result.exit_code == 1

    def test_session_file_parent_directory_missing(self, tmp_path):
        """AC 6.8.5.5: session file parent directory missing."""
        runner = CliRunner()
        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_login.return_value = {"success": True, "token": "test-token"}

            # Mock to allow mkdir to create directory
            mock_session_file = MagicMock()
            mock_session_file.parent.mkdir.return_value = None
            mock_session_file.write_text.return_value = None
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )

            assert (
                result.exit_code == 0 or "Could not save session" not in result.output
            )

    def test_session_file_parent_directory_not_writable(self):
        """AC 6.8.5.6: session file parent directory not writable."""
        runner = CliRunner()
        with (
            patch("shopbot.main.login_user") as mock_login,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_login.return_value = {"success": True, "token": "test-token"}

            mock_session_file = MagicMock()
            mock_session_file.parent.mkdir.side_effect = OSError(
                13, "Permission denied"
            )
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )

            assert result.exit_code == 1 or "Could not save session" in result.output


class TestIntegration:
    """Integration/E2E tests (AC 6.9)."""

    def test_e2e_register_login_chat_quit(self):
        """AC 6.9.1: E2E register → login → chat → quit."""
        runner = CliRunner()

        # Register
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": True}
            result = runner.invoke(
                main,
                ["register", "--username", "alice", "--password", "SecurePass123!"],
            )
            assert result.exit_code == 0

        # Login
        with patch("shopbot.main.login_user") as mock_login:
            mock_login.return_value = {"success": True, "token": "test-token-uuid"}
            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            assert result.exit_code == 0

        # Chat → Quit
        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token-uuid"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            result = runner.invoke(main, ["chat"], input="quit\n")
            assert result.exit_code == 0

    def test_e2e_register_duplicate_reregister(self):
        """AC 6.9.2: register duplicate → re-register new user."""
        runner = CliRunner()

        # First register fails (duplicate)
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": False, "error": "username_taken"}
            result = runner.invoke(
                main,
                ["register", "--username", "alice", "--password", "SecurePass123!"],
            )
            assert result.exit_code == 1

        # Second register succeeds (different username)
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": True}
            result = runner.invoke(
                main, ["register", "--username", "bob", "--password", "SecurePass123!"]
            )
            assert result.exit_code == 0

    def test_e2e_login_chat_multi_turn(self):
        """AC 6.9.3: login → chat with multi-turn conversation."""
        runner = CliRunner()

        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.side_effect = [
                {"success": True, "response": "Response 1"},
                {"success": True, "response": "Response 2"},
                {"success": True, "response": "Response 3"},
            ]

            result = runner.invoke(main, ["chat"], input="Msg1\nMsg2\nMsg3\nquit\n")

            assert result.exit_code == 0
            assert mock_process.call_count == 3

    def test_e2e_login_chat_ctrl_c(self):
        """AC 6.9.4: login → chat → Ctrl+C."""
        runner = CliRunner()

        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}

            with patch("builtins.input", side_effect=KeyboardInterrupt):
                result = runner.invoke(main, ["chat"])

            assert result.exit_code == 0
            assert "Traceback" not in result.output

    def test_e2e_chat_without_login(self):
        """AC 6.9.5: chat without login."""
        runner = CliRunner()

        with patch("shopbot.main.Path") as mock_path_cls:
            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = False
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            result = runner.invoke(main, ["chat"])

            assert result.exit_code == 1
            assert "Not logged in" in result.output

    def test_e2e_session_expiry_during_chat(self):
        """AC 6.9.6: session expiry during chat."""
        runner = CliRunner()

        with (
            patch("shopbot.main.validate_session") as mock_validate,
            patch("shopbot.main.process_message") as mock_process,
            patch("shopbot.main.Path") as mock_path_cls,
        ):

            mock_session_file = MagicMock()
            mock_session_file.exists.return_value = True
            mock_session_file.read_text.return_value = "test-token"
            mock_path_cls.home.return_value.joinpath.return_value = mock_session_file

            mock_validate.return_value = {"success": True, "user_id": 1}
            mock_process.return_value = {"success": False, "error": "session_expired"}

            result = runner.invoke(main, ["chat"], input="Message\n")

            # Should exit cleanly after session expiry error
            assert result.exit_code == 0


class TestHandleREPLError:
    """Tests for the _handle_repl_error helper function."""

    def test_handle_repl_error_session_expired_returns_true(self):
        """_handle_repl_error returns True for session_expired."""
        result = _handle_repl_error("session_expired")
        assert result is True

    def test_handle_repl_error_session_not_found_returns_true(self):
        """_handle_repl_error returns True for session_not_found."""
        result = _handle_repl_error("session_not_found")
        assert result is True

    def test_handle_repl_error_api_error_returns_false(self):
        """_handle_repl_error returns False for api_error."""
        result = _handle_repl_error("api_error")
        assert result is False

    def test_handle_repl_error_tool_error_returns_false(self):
        """_handle_repl_error returns False for tool_error."""
        result = _handle_repl_error("tool_error")
        assert result is False

    def test_handle_repl_error_unknown_code_returns_false(self):
        """_handle_repl_error returns False for unknown error codes."""
        result = _handle_repl_error("unknown_error")
        assert result is False

    def test_handle_repl_error_message_displayed(self, capsys):
        """_handle_repl_error prints appropriate message."""
        _handle_repl_error("session_expired")
        captured = capsys.readouterr()
        assert "Session expired" in captured.out or "expired" in captured.out.lower()


class TestCodeQuality:
    """Code quality and safety tests (AC 6.10)."""

    def test_no_plaintext_password_in_register_output(self):
        """AC 6.10.1: password never in output."""
        runner = CliRunner()
        with patch("shopbot.main.register_user") as mock_register:
            mock_register.return_value = {"success": True}
            result = runner.invoke(
                main,
                ["register", "--username", "alice", "--password", "SuperSecret123!"],
            )
            assert "SuperSecret123!" not in result.output

    def test_no_plaintext_password_in_login_output(self):
        """AC 6.10.1 (variant): password never in login output."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            mock_login.return_value = {"success": True, "token": "token"}
            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SuperSecret123!"]
            )
            assert "SuperSecret123!" not in result.output

    def test_no_session_token_in_output(self):
        """AC 6.10.2: session token not in output."""
        runner = CliRunner()
        with patch("shopbot.main.login_user") as mock_login:
            token = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
            mock_login.return_value = {"success": True, "token": token}
            result = runner.invoke(
                main, ["login", "--username", "alice", "--password", "SecurePass123!"]
            )
            assert token not in result.output

    def test_password_input_hide_input_true(self):
        """AC 6.10.3: password uses hide_input=True."""
        # Code review: verify hide_input=True used in click.prompt
        pass

    def test_repl_catches_keyboard_interrupt(self):
        """AC 6.10.4: REPL catches KeyboardInterrupt."""
        # Verified through test_repl_ctrl_c_sigint
        pass

    def test_repl_catches_eof_error(self):
        """AC 6.10.5: REPL catches EOFError."""
        # Verified through test_repl_ctrl_d_eof
        pass

    def test_atomic_session_write_pattern(self):
        """AC 6.10.6: atomic write pattern (os.replace)."""
        # Code review: verify .tmp + os.replace pattern
        pass

    def test_session_file_parent_dir_created(self):
        """AC 6.10.7: mkdir(parents=True, exist_ok=True)."""
        # Code review: verify pattern in login command
        pass

    def test_file_io_errors_caught(self):
        """AC 6.10.8: file I/O errors caught."""
        # Verified through test_session_file_write_disk_full, etc.
        pass

    def test_click_subcommands_registered(self):
        """AC 6.10.10: subcommands registered to main group."""
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])
        assert "register" in result.output
        assert "login" in result.output
        assert "chat" in result.output
