"""행내불변 문제 생성 CLI.

사용 예:
    python -m puzzles.invariance.generate frame_center --seed 7 --out ./problems
    python -m puzzles.invariance.generate --list
"""

from ..common.cli import run
from .presets import PRESETS
from .render import render_choices, render_grid


def main():
    run(__doc__, PRESETS, render_grid, render_choices)


if __name__ == "__main__":
    main()