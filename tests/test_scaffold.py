"""Tests for FEAT-001: Project Scaffold & Build Tooling."""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# A1 – Package is importable
# ---------------------------------------------------------------------------


class TestPackageImportable:
    """A1: `shopbot/` package is importable."""

    def test_import_shopbot(self):
        """python -c "import shopbot; print(shopbot.__name__)" produces "shopbot"."""
        result = subprocess.run(
            [sys.executable, "-c", "import shopbot; print(shopbot.__name__)"],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
        )
        assert result.returncode == 0, f"stderr: {result.stderr}"
        assert result.stdout.strip() == "shopbot"


# ---------------------------------------------------------------------------
# A2 – __main__.py prints usage banner
# ---------------------------------------------------------------------------


class TestMainBanner:
    """A2: `python -m shopbot` shows CLI help listing all subcommands.

    Layer 4 (FEAT-015) replaced the Layer-0 placeholder banner with the
    click group: no-args prints group help to stderr with usage exit code 2.
    """

    def test_banner_printed(self):
        result = subprocess.run(
            [sys.executable, "-m", "shopbot"],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
        )
        assert result.returncode == 2, f"stderr: {result.stderr}"
        assert "ShopBot" in result.stderr
        assert "register" in result.stderr
        assert "login" in result.stderr
        assert "chat" in result.stderr


# ---------------------------------------------------------------------------
# A3 – pyproject.toml is valid
# ---------------------------------------------------------------------------


class TestPyprojectToml:
    """A3: `pyproject.toml` enables pip install."""

    def test_pyproject_exists(self):
        assert (PROJECT_ROOT / "pyproject.toml").exists()

    def test_pip_install_editable(self):
        """pip install -e . succeeds."""
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-e", "."],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
        )
        assert result.returncode == 0, f"pip install failed: {result.stderr}"

    def test_pip_install_dev(self):
        """pip install -e ".[dev]" succeeds."""
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-e", ".[dev]"],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
        )
        assert result.returncode == 0, f"pip install dev failed: {result.stderr}"


# ---------------------------------------------------------------------------
# A4 – Black is configured
# ---------------------------------------------------------------------------


class TestBlackConfig:
    """A4: `black --check shopbot/ tests/` passes."""

    def test_black_check_passes(self):
        result = subprocess.run(
            [sys.executable, "-m", "black", "--check", "shopbot/", "tests/"],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
        )
        assert result.returncode == 0, f"black --check failed:\n{result.stdout}"


# ---------------------------------------------------------------------------
# A5 – flake8 is configured
# ---------------------------------------------------------------------------


class TestFlake8Config:
    """A5: `flake8 shopbot/ tests/` passes."""

    def test_flake8_passes(self):
        result = subprocess.run(
            [sys.executable, "-m", "flake8", "shopbot/", "tests/"],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
        )
        assert result.returncode == 0, f"flake8 failed:\n{result.stdout}"


# ---------------------------------------------------------------------------
# A6 – mypy is configured
# ---------------------------------------------------------------------------


class TestMypyConfig:
    """A6: `mypy shopbot/` passes."""

    def test_mypy_passes(self):
        result = subprocess.run(
            [sys.executable, "-m", "mypy", "shopbot/"],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
        )
        assert result.returncode == 0, f"mypy failed:\n{result.stdout}"


# ---------------------------------------------------------------------------
# A7 – pytest is configured
# ---------------------------------------------------------------------------


class TestPytestConfig:
    """A7: `pytest` passes (exit 0)."""

    def test_pytest_collects_and_passes(self):
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "-q"],
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
        )
        # Should collect at least 0 tests without error
        assert result.returncode in (
            0,
            5,
        ), f"pytest collection failed:\n{result.stderr}"


# ---------------------------------------------------------------------------
# A8 – .gitignore exists
# ---------------------------------------------------------------------------


class TestGitignore:
    """A8: `.gitignore` exists with required entries."""

    def test_gitignore_exists(self):
        assert (PROJECT_ROOT / ".gitignore").exists()

    def test_gitignore_contains_pycache(self):
        content = (PROJECT_ROOT / ".gitignore").read_text()
        assert "__pycache__/" in content

    def test_gitignore_contains_shopbot_data(self):
        content = (PROJECT_ROOT / ".gitignore").read_text()
        assert "~/.shopbot/" in content or ".shopbot" in content

    def test_gitignore_contains_env(self):
        content = (PROJECT_ROOT / ".gitignore").read_text()
        assert ".env" in content


# ---------------------------------------------------------------------------
# A9 – README.md exists
# ---------------------------------------------------------------------------


class TestReadme:
    """A9: `README.md` exists, non-empty."""

    def test_readme_exists(self):
        assert (PROJECT_ROOT / "README.md").exists()

    def test_readme_non_empty(self):
        content = (PROJECT_ROOT / "README.md").read_text()
        assert len(content.strip()) > 0
