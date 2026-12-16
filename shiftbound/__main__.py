"""Entry point: `python -m shiftbound` (or the `shiftbound` console script)."""

from __future__ import annotations

import argparse
import os


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="shiftbound", description="Shiftbound platformer prototype.")
    parser.add_argument(
        "--max-frames",
        type=int,
        default=None,
        metavar="N",
        help="quit automatically after N frames (for automated smoke runs)",
    )
    args = parser.parse_args(argv)

    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    from .game import Game  # imported late so the env var above takes effect

    Game().run(max_frames=args.max_frames)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
