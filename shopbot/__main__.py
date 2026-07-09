"""ShopBot entry point — invoked as 'python -m shopbot'."""

import sys

from shopbot import __version__


def main() -> None:
    """Print usage banner and exit."""
    print(f"ShopBot v{__version__} — AI Shopping Assistant")
    print("Usage: python -m shopbot <command> [options]")
    print()
    print("Commands:")
    print("  register    Create a new account")
    print("  login       Sign in to existing account")
    print("  chat        Start a shopping session")
    print()
    print("Run `python -m shopbot <command> --help` for details.")
    sys.exit(0)


if __name__ == "__main__":
    main()
