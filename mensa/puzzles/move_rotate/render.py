"""이동+회전 퍼즐 데이터 -> PNG. 생성 로직은 모르고 셀 dict의 모양만 안다.

셀 = {"space", "pos", "glyph", "angle"}. 공간의 틀을 그리고, pos가 정하는
앵커 좌표에 글리프를 angle만큼 회전시켜 그린다. 각도 0 = 위(12시), 시계방향.

- render_grid: 정답 포함 3x3 그리드 (클라이언트가 (2,2)를 가려서 출제)
- render_choices: 번호 붙은 1xN 보기
"""

import math

from ..common import canvas
from ..common.canvas import CELL

W = 3  # 선 두께


def _dir(angle: float) -> tuple[float, float]:
    """각도(0=위, 시계방향) -> 화면 좌표 단위벡터 (y는 아래로 증가)."""
    a = math.radians(angle)
    return (math.sin(a), -math.cos(a))


# --- 글리프 (앵커 중심, 반지름 s 크기로 회전해 그림) -------------------------

def _draw_arrow(draw, cx, cy, angle, s):
    """화살표: 축 + 촉. 8방향이 전부 구분된다."""
    f = _dir(angle)
    tip = (cx + f[0] * s, cy + f[1] * s)
    draw.line([(cx - f[0] * s, cy - f[1] * s), tip], fill="black", width=W)
    for da in (-28, 28):
        d = _dir(angle + 180 + da)
        draw.line([tip, (tip[0] + d[0] * s * 0.55, tip[1] + d[1] * s * 0.55)],
                  fill="black", width=W)


def _draw_wedge(draw, cx, cy, angle, s):
    """쐐기 삼각형(검정): 꼭짓점이 진행 방향. 8방향이 전부 구분된다."""
    f = _dir(angle)
    r = (-f[1], f[0])
    tip = (cx + f[0] * s, cy + f[1] * s)
    back_l = (cx - f[0] * s - r[0] * s * 0.62, cy - f[1] * s - r[1] * s * 0.62)
    back_r = (cx - f[0] * s + r[0] * s * 0.62, cy - f[1] * s + r[1] * s * 0.62)
    draw.polygon([tip, back_l, back_r], fill="black")


_GLYPHS = {"arrow": _draw_arrow, "wedge": _draw_wedge}


# --- 공간: 틀 + pos별 앵커 좌표 + 글리프 크기 --------------------------------

def _quad4(draw, x, y):
    """2x2 사분면 틀. 앵커는 좌상부터 시계방향."""
    l, t, r, b = x + 8, y + 8, x + CELL - 8, y + CELL - 8
    cx, cy = x + CELL // 2, y + CELL // 2
    draw.rectangle([l, t, r, b], outline="black", width=2)
    draw.line([cx, t, cx, b], fill="black", width=2)
    draw.line([l, cy, r, cy], fill="black", width=2)
    d = 26
    return [(cx - d, cy - d), (cx + d, cy - d), (cx + d, cy + d), (cx - d, cy + d)], 17


def _ring4(draw, x, y):
    """원 틀. 앵커는 12시부터 시계방향(12/3/6/9시)."""
    cx, cy, radius = x + CELL / 2, y + CELL / 2, 38
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                 outline="black", width=2)
    return [(cx, cy - radius), (cx + radius, cy), (cx, cy + radius), (cx - radius, cy)], 14


_SPACES = {"quad4": _quad4, "ring4": _ring4}


# --- 출력 --------------------------------------------------------------------

def _draw_cell(img, draw, cell: dict, x: int, y: int):
    try:
        space_fn = _SPACES[cell["space"]]
        glyph_fn = _GLYPHS[cell["glyph"]]
    except KeyError:
        raise ValueError(f"unknown space/glyph: {cell['space']}/{cell['glyph']}") from None
    anchors, size = space_fn(draw, x, y)
    ax, ay = anchors[cell["pos"]]
    glyph_fn(draw, ax, ay, cell["angle"], size)


def render_grid(grid: list[list], path: str):
    """정답 포함 3x3 그리드 PNG 저장."""
    canvas.render_grid(grid, path, _draw_cell)


def render_choices(choices: list, path: str):
    """번호 붙은 1xN 보기 PNG 저장."""
    canvas.render_choices(choices, path, _draw_cell)


def render_sheet(puzzle: dict, path: str):
    """4x3 시트 PNG 저장 (1~3행 = 그리드, 4행 = 정답 뺀 보기 3개)."""
    canvas.render_sheet(puzzle, path, _draw_cell)
