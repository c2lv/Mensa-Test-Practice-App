"""회전 퍼즐 데이터 -> PNG. 생성 로직은 모르고 셀 dict의 모양만 안다.

셀 = {"glyph", "angle", ...부가 속성}. 각도 0 = 위(12시), 시계방향.
글리프는 전방(f)/우측(r) 단위벡터 좌표계로 그려서 회전이 자연스럽게 적용된다.

- render_grid: 정답 포함 3x3 그리드 (클라이언트가 (2,2)를 가려서 출제)
- render_choices: 번호 붙은 1xN 보기
"""

import math

from PIL import Image, ImageChops, ImageDraw

from ..common import canvas
from ..common.canvas import CELL

W = 3          # 글리프 선 두께


def _dir(angle: float) -> tuple[float, float]:
    """각도(0=위, 시계방향) -> 화면 좌표 단위벡터 (y는 아래로 증가)."""
    a = math.radians(angle)
    return (math.sin(a), -math.cos(a))


def _pt(c, f, r, df: float, dr: float) -> tuple[float, float]:
    """중심 c에서 전방 df, 우측 dr 만큼 이동한 점."""
    return (c[0] + f[0] * df + r[0] * dr, c[1] + f[1] * df + r[1] * dr)


def _frame(angle: float):
    """전방/우측 단위벡터 쌍."""
    f = _dir(angle)
    return f, (-f[1], f[0])


# --- 글리프 -----------------------------------------------------------------

def _draw_clock(img, draw, cell, c):
    """원 + 중심에서 뻗는 바늘 (Ex17)."""
    f, _ = _frame(cell["angle"])
    draw.ellipse([c[0] - 38, c[1] - 38, c[0] + 38, c[1] + 38], outline="black", width=W)
    draw.line([c, (c[0] + f[0] * 32, c[1] + f[1] * 32)], fill="black", width=W)
    draw.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], fill="white", outline="black", width=2)


def _draw_prongs(img, draw, cell, c):
    """피벗 점에서 두 갈래로 뻗는 선 (Ex27)."""
    a = cell["angle"]
    for da in (-18, 18):
        d = _dir(a + da)
        draw.line([c, (c[0] + d[0] * 50, c[1] + d[1] * 50)], fill="black", width=W)
    draw.ellipse([c[0] - 7, c[1] - 7, c[0] + 7, c[1] + 7], fill="white", outline="black", width=2)


def _draw_hammer(img, draw, cell, c):
    """선 + 선 위를 움직이는 블록 (Ex4). marker 0/1/2 = 뒤끝/중간/앞끝."""
    f, r = _frame(cell["angle"])
    draw.line([_pt(c, f, r, -44, 0), _pt(c, f, r, 44, 0)], fill="black", width=W)
    m = _pt(c, f, r, (cell["marker"] - 1) * 32, 0)
    draw.polygon([_pt(m, f, r, 8, 12), _pt(m, f, r, 8, -12),
                  _pt(m, f, r, -8, -12), _pt(m, f, r, -8, 12)], fill="black")


def _draw_arrow(img, draw, cell, c):
    """화살표 + 꼬리 장식 (Ex5). plain=촉만, barred=촉+가로대, forked=촉 없이 갈래꼬리."""
    a = cell["angle"]
    f, r = _frame(a)
    tip, tail = _pt(c, f, r, 40, 0), _pt(c, f, r, -40, 0)
    draw.line([tail, tip], fill="black", width=W)
    if cell["tail"] in ("plain", "barred"):
        for da in (-28, 28):
            d = _dir(a + 180 + da)
            draw.line([tip, (tip[0] + d[0] * 18, tip[1] + d[1] * 18)], fill="black", width=W)
    if cell["tail"] == "barred":
        draw.line([_pt(c, f, r, -8, -11), _pt(c, f, r, -8, 11)], fill="black", width=W)
    elif cell["tail"] == "forked":
        # 갈래는 꼬리 끝에서 바깥쪽으로 뻗는다. 안쪽(진행 방향)으로 그리면
        # 반대 방향 plain 화살표와 똑같이 보여 답이 모호해진다.
        for da in (-25, 25):
            d = _dir(a + 180 + da)
            draw.line([tail, (tail[0] + d[0] * 18, tail[1] + d[1] * 18)], fill="black", width=W)


def _draw_dart(img, draw, cell, c):
    """오목한 화살촉, 반쪽만 검정 (Ex10). fill_side = 진행 방향 기준 왼/오른쪽."""
    f, r = _frame(cell["angle"])
    tip = _pt(c, f, r, 42, 0)
    wing_l, wing_r = _pt(c, f, r, -34, -30), _pt(c, f, r, -34, 30)
    notch = _pt(c, f, r, -14, 0)
    half = [tip, wing_l, notch] if cell["fill_side"] == "left" else [tip, wing_r, notch]
    draw.polygon(half, fill="black")
    draw.polygon([tip, wing_l, notch, wing_r], outline="black", width=2)
    draw.line([tip, notch], fill="black", width=2)


_DOT_OFFSETS = {  # (전방, 우측) 오프셋 — 꺾쇠 입 안쪽에 놓인다
    1: [(4, 0)],
    2: [(8, -8), (8, 8)],
    3: [(14, 0), (2, -8), (2, 8)],
    4: [(12, -8), (12, 8), (0, -8), (0, 8)],
}


def _draw_chevron_dots(img, draw, cell, c):
    """꺾쇠(열린 V) + 안쪽 점 count개 (Ex15)."""
    f, r = _frame(cell["angle"])
    apex = _pt(c, f, r, 38, 0)
    for dr in (-33, 33):
        draw.line([apex, _pt(c, f, r, -28, dr)], fill="black", width=W)
    for df, dr in _DOT_OFFSETS[cell["count"]]:
        p = _pt(c, f, r, df, dr)
        draw.ellipse([p[0] - 4.5, p[1] - 4.5, p[0] + 4.5, p[1] + 4.5], fill="black")


def _hatch_polygon(img, pts, vertical: bool):
    """다각형 내부에만 빗금(세로/가로 줄무늬)을 칠한다."""
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ldraw = ImageDraw.Draw(layer)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    l, t = int(min(xs)), int(min(ys))
    right, b = int(max(xs)) + 1, int(max(ys)) + 1
    if vertical:
        for x in range(l, right, 7):
            ldraw.line([x, t, x, b], fill="black", width=2)
    else:
        for y in range(t, b, 7):
            ldraw.line([l, y, right, y], fill="black", width=2)
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
    img.paste(layer, (0, 0), layer)


def _draw_umbrella(img, draw, cell, c):
    """손잡이 선 + 반원 갓 (Ex16). fill = outline/black/hatch_v/hatch_h."""
    a = cell["angle"]
    f, r = _frame(a)
    draw.line([_pt(c, f, r, -44, 0), _pt(c, f, r, 14, 0)], fill="black", width=W)
    top = _pt(c, f, r, 14, 0)
    pts = [(top[0] + _dir(a + da)[0] * 27, top[1] + _dir(a + da)[1] * 27)
           for da in range(-90, 91, 15)]
    if cell["fill"] == "black":
        draw.polygon(pts, fill="black")
    elif cell["fill"] in ("hatch_v", "hatch_h"):
        _hatch_polygon(img, pts, vertical=(cell["fill"] == "hatch_v"))
    draw.polygon(pts, outline="black", width=W)


_GLYPHS = {
    "clock": _draw_clock,
    "prongs": _draw_prongs,
    "hammer": _draw_hammer,
    "arrow": _draw_arrow,
    "dart": _draw_dart,
    "chevron_dots": _draw_chevron_dots,
    "umbrella": _draw_umbrella,
}


# --- 출력 --------------------------------------------------------------------

def _draw_cell(img, draw, cell: dict, x: int, y: int):
    try:
        glyph_fn = _GLYPHS[cell["glyph"]]
    except KeyError:
        raise ValueError(f"unknown glyph: {cell['glyph']}") from None
    glyph_fn(img, draw, cell, (x + CELL / 2, y + CELL / 2))


def render_grid(grid: list[list], path: str):
    """정답 포함 3x3 그리드 PNG 저장."""
    canvas.render_grid(grid, path, _draw_cell)


def render_choices(choices: list, path: str):
    """번호 붙은 1xN 보기 PNG 저장."""
    canvas.render_choices(choices, path, _draw_cell)


def render_sheet(puzzle: dict, path: str):
    """4x3 시트 PNG 저장 (1~3행 = 그리드, 4행 = 정답 뺀 보기 3개)."""
    canvas.render_sheet(puzzle, path, _draw_cell)
