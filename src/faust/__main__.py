"""Command-line entry point for Faust."""

from __future__ import annotations

import sys

from .engine import Engine


def main() -> int:
    """Start the Faust runtime."""
    try:
        Engine().run()
    except (ImportError, RuntimeError) as error:
        print(f"Faust could not start: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
