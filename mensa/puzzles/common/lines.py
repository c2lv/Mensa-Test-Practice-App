"""3x3 격자의 라인 정의. 두 생성 모델이 공유하는 기반 개념.

라인 = 같은 값을 공유해야 하는 셀들의 묶음 (행 / 열 / 대각선).
- wrap (diag_down, diag_up): 끊긴 대각선. 라인 3개, 각 라인에 셀 3개.
- strict (diag_down_strict, diag_up_strict): 안 끊긴 대각선. 라인 5개.
  모서리 라인에는 셀이 하나뿐이라 불변이 아니라 진행 규칙에만 쓸 수 있다.
"""

DIRECTIONS = ("row", "col", "diag_down", "diag_up")
STRICT_DIRECTIONS = ("diag_down_strict", "diag_up_strict")
ALL_DIRECTIONS = DIRECTIONS + STRICT_DIRECTIONS
N_LINES = {d: 3 for d in DIRECTIONS} | {d: 5 for d in STRICT_DIRECTIONS}

_INDEXERS = {
    "row": lambda i, j: i,
    "col": lambda i, j: j,
    "diag_down": lambda i, j: (i - j) % 3,   # 우하향, wrap
    "diag_up": lambda i, j: (i + j) % 3,     # 우상향, wrap
    "diag_down_strict": lambda i, j: i - j + 2,
    "diag_up_strict": lambda i, j: i + j,
}


def line_index(direction: str, i: int, j: int) -> int:
    """셀 (i, j)가 속한 라인 번호 (wrap 방향 0~2, strict 대각선 0~4)."""
    try:
        return _INDEXERS[direction](i, j)
    except KeyError:
        raise ValueError(f"unknown direction: {direction}") from None


def line_cells(direction: str) -> dict[int, list[tuple[int, int]]]:
    """라인 번호 -> 그 라인에 속한 셀 좌표 목록."""
    lines: dict[int, list[tuple[int, int]]] = {}
    for i in range(3):
        for j in range(3):
            lines.setdefault(line_index(direction, i, j), []).append((i, j))
    return lines