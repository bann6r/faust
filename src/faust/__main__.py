"""Command-line entry point for Faust."""

from __future__ import annotations

import argparse
import sys

from .config import EngineConfig
from .preflight import run_preflight


def main(argv: list[str] | None = None) -> int:
    """Start the Faust runtime."""
    parser = argparse.ArgumentParser(prog="faust")
    parser.add_argument(
        "--debug",
        action="store_true",
        help="enable Vulkan validation layers for debugging",
    )
    arguments = parser.parse_args(argv)

    if run_preflight(debug=arguments.debug) != 0:
        return 1

    try:
        from .engine import Engine

        Engine(EngineConfig(debug=arguments.debug)).run()
    except KeyboardInterrupt:
        print("\n[Faust] Interrupted; shutting down.")
        return 130
    except (ImportError, RuntimeError) as error:
        print(f"[Faust] Could not start: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
