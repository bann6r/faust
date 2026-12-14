"""Command-line entry point for Faust."""

from __future__ import annotations

import sys

from .engine import Engine


def main() -> int:
    """Start the Faust runtime."""
    try:
        Engine().run()
    except KeyboardInterrupt:
        print("\n[Faust] Interrupted; shutting down.")
        return 130
    except (ImportError, RuntimeError) as error:
        print(f"[Faust] Could not start: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
