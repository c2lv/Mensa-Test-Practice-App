"""회전 문제 생성 CLI.

사용 예:
    python -m puzzles.rotation.generate clock_row --seed 7 --out ./problems
    python -m puzzles.rotation.generate --list
"""

from ..common.cli import run
from .presets import PRESETS
from .render import render_choices, render_grid


def main():
    run(__doc__, PRESETS, render_grid, render_choices, extra_keys=("glyph",))


if __name__ == "__main__":
    main()