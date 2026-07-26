"""칸내이동 퍼즐 데이터 -> PNG. 생성 로직은 모르고 셀 dict의 모양만 안다.

셀 = {"space", "pos"}. space가 공간의 생김새를, pos가 토큰 위치(또는 칠 단계)를 정한다.

- render_grid: 정답 포함 3x3 그리드 (클라이언트가 (2,2)를 가려서 출제)
- render_choices: 번호 붙은 1xN 보기
"""

import math

from ..common import canvas
from ..common.canvas import CELL

W = 3          # 공간 윤곽선 두께


# --- 공간별 렌더러 -----------------------------------------------------------

def _draw_grid9(draw, pos, x, y):
    """3x3 미니격자 + 검정 토큰 (Ex1)."""
    unit, ox, oy = 28, x + 18, y + 18
    for k in range(4):
        draw.line([ox + k * unit, oy, ox + k * unit, oy + 3 * unit], fill="black", width=2)
        draw.line([ox, oy + k * unit, ox + 3 * unit, oy + k * unit], fill="black", width=2)
    mr, mc = divmod(pos, 3)
    l, t = ox + mc * unit + 5, oy + mr * unit + 5
    draw.rectangle([l, t, l + unit - 10, t + unit - 10], fill="black")


def _strip_boxes(x, y):
    """가로 1x4 띠의 각 칸 좌표."""
    unit, ox, oy = 26, x + 8, y + (CELL - 26) // 2
    return [(ox + k * unit, oy, ox + (k + 1) * unit, oy + unit) for k in range(4)]


def _draw_strip4(draw, pos, x, y):
    """1x4 띠 + 검정 토큰 하나."""
    for k, box in enumerate(_strip_boxes(x, y)):
        draw.rectangle(box, outline="black", width=2)
        if k == pos:
            draw.rectangle([box[0] + 4, box[1] + 4, box[2] - 4, box[3] - 4], fill="black")


def _draw_bar4(draw, pos, x, y):
    """1x4 막대: 왼쪽부터 pos칸 색칠 (0=빈 막대)."""
    for k, box in enumerate(_strip_boxes(x, y)):
        if k < pos:
            draw.rectangle(box, fill="black")
        draw.rectangle(box, outline="black", width=2)


def _draw_ring8(draw, pos, x, y):
    """원 둘레 8지점을 도는 구슬. pos 0 = 12시, 시계방향."""
    cx, cy, radius = x + CELL / 2, y + CELL / 2, 38
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline="black", width=W)
    a = math.radians(pos * 45)
    px, py = cx + radius * math.sin(a), cy - radius * math.cos(a)
    draw.ellipse([px - 8, py - 8, px + 8, py + 8], fill="black")


def _draw_corners4(draw, pos, x, y):
    """사각형 윤곽 + 네 모서리를 도는 토큰. pos 0 = 좌상, 시계방향."""
    l, t, r, b = x + 24, y + 24, x + CELL - 24, y + CELL - 24
    draw.rectangle([l, t, r, b], outline="black", width=W)
    cx, cy = ((l, t), (r, t), (r, b), (l, b))[pos]
    draw.rectangle([cx - 9, cy - 9, cx + 9, cy + 9], fill="black")


def _draw_pie4(draw, pos, x, y):
    """원 4분면: 12시부터 시계방향으로 pos칸 색칠 (0=빈 원)."""
    cx, cy, radius = x + CELL / 2, y + CELL / 2, 38
    bbox = [cx - radius, cy - radius, cx + radius, cy + radius]
    for k in range(pos):  # PIL 각도는 3시 기준 시계방향 -> 12시 = -90
        draw.pieslice(bbox, start=-90 + k * 90, end=-90 + (k + 1) * 90, fill="black")
    draw.line([cx, cy - radius, cx, cy + radius], fill="black", width=2)
    draw.line([cx - radius, cy, cx + radius, cy], fill="black", width=2)
    draw.ellipse(bbox, outline="black", width=W)


_SPACES = {
    "grid9": _draw_grid9,
    "strip4": _draw_strip4,
    "ring8": _draw_ring8,
    "corners4": _draw_corners4,
    "bar4_paint": _draw_bar4,
    "pie4_paint": _draw_pie4,
}


# --- 출력 --------------------------------------------------------------------

def _draw_cell(img, draw, cell: dict, x: int, y: int):
    try:
        space_fn = _SPACES[cell["space"]]
    except KeyError:
        raise ValueError(f"unknown space: {cell['space']}") from None
    space_fn(draw, cell["pos"], x, y)


def render_grid(grid: list[list], path: str):
    """정답 포함 3x3 그리드 PNG 저장."""
    canvas.render_grid(grid, path, _draw_cell)


def render_choices(choices: list, path: str):
    """번호 붙은 1xN 보기 PNG 저장."""
    canvas.render_choices(choices, path, _draw_cell)


def render_sheet(puzzle: dict, path: str):
    """4x3 시트 PNG 저장 (1~3행 = 그리드, 4행 = 정답 뺀 보기 3개)."""
    canvas.render_sheet(puzzle, path, _draw_cell)
