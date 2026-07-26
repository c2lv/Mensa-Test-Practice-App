"""퍼즐 데이터 -> PNG. 생성 로직은 모르고 데이터 구조만 안다.

- render_grid: 정답 포함 3x3 그리드 (클라이언트가 (2,2)를 가려서 출제)
- render_choices: 번호 붙은 1xN 보기

셀 표현이 dict면 속성 모델, frozenset이면 중첩 모델로 분기한다.
"""

from PIL import Image, ImageChops, ImageDraw

from ..common import canvas
from ..common.canvas import CELL

SIZE_PAD = {"small": 42, "medium": 30, "large": 16}
SOLID_FILL = {"outline": None, "gray": "#bbbbbb", "hatch": None}  # hatch는 별도 처리
THICKNESS = {"thin": 2, "medium": 4, "thick": 7}
HATCHABLE = ("circle", "square", "triangle", "diamond")

_COUNT_OFFSETS = [  # 중심에서 바깥 순서, 최대 9개
    (0, 0), (-30, 0), (30, 0), (0, -30), (0, 30),
    (-30, -30), (30, -30), (-30, 30), (30, 30),
]


# --- 빗금 채움 ---------------------------------------------------------------

def _hatch_tile() -> Image.Image:
    """셀 크기의 45도 빗금 타일 (선 부분만 불투명)."""
    tile = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(tile)
    for offset in range(-CELL, CELL, 9):
        tdraw.line([offset, CELL, offset + CELL, 0], fill="black", width=2)
    return tile


_HATCH_TILE = _hatch_tile()


def _paste_hatch(img: Image.Image, shape: str, l: int, t: int, r: int, b: int,
                 x: int, y: int):
    """도형 내부에만 빗금을 채운다. 테두리는 호출부에서 위에 덧그린다."""
    cx, cy = (l + r) // 2, (t + b) // 2
    mask = Image.new("L", (CELL, CELL), 0)
    mdraw = ImageDraw.Draw(mask)
    rl, rt, rr, rb = l - x, t - y, r - x, b - y  # 셀 로컬 좌표
    rcx, rcy = cx - x, cy - y
    if shape == "circle":
        mdraw.ellipse([rl, rt, rr, rb], fill=255)
    elif shape == "square":
        mdraw.rectangle([rl, rt, rr, rb], fill=255)
    elif shape == "triangle":
        mdraw.polygon([(rcx, rt), (rl, rb), (rr, rb)], fill=255)
    elif shape == "diamond":
        mdraw.polygon([(rcx, rt), (rr, rcy), (rcx, rb), (rl, rcy)], fill=255)
    else:
        raise ValueError(f"hatch not supported for shape: {shape}")
    tile = _HATCH_TILE.copy()
    tile.putalpha(ImageChops.multiply(tile.getchannel("A"), mask))
    img.paste(tile, (x, y), tile)


# --- 속성 모델 셀 ------------------------------------------------------------

def _draw_count(draw: ImageDraw.ImageDraw, cell: dict, x: int, y: int):
    """개수 규칙 셀: 단위 모양을 N개 클러스터로 그린다."""
    n = cell["count"]
    if n > len(_COUNT_OFFSETS):
        raise ValueError(f"count {n} exceeds max {len(_COUNT_OFFSETS)}")
    cx, cy = x + CELL // 2, y + CELL // 2
    r = 10
    for dx, dy in _COUNT_OFFSETS[:n]:
        px, py = cx + dx, cy + dy
        if cell["shape"] == "square":
            draw.rectangle([px - r + 1, py - r + 1, px + r - 1, py + r - 1], fill="black")
        else:
            draw.ellipse([px - r, py - r, px + r, py + r], fill="black")


def _draw_zone_glyph(draw: ImageDraw.ImageDraw, glyph: str, px: int, py: int):
    r = 11
    if glyph == "square":
        draw.rectangle([px - r, py - r, px + r, py + r], outline="black", width=3)
    elif glyph == "circle":
        draw.ellipse([px - r, py - r, px + r, py + r], fill="#bbbbbb", outline="black", width=2)
    else:
        raise ValueError(f"unknown zone glyph: {glyph}")


def _draw_zones(draw: ImageDraw.ImageDraw, cell: dict, x: int, y: int):
    """구역 규칙 셀: 공통 가로선 + 위/아래 구역의 모양 배열."""
    cy = y + CELL // 2
    draw.line([x + 14, cy, x + CELL - 14, cy], fill="black", width=3)
    for zone, dy in (("above", -24), ("below", 24)):
        glyphs = cell.get(zone) or ()
        spacing = 34
        start = x + CELL // 2 - spacing * (len(glyphs) - 1) // 2
        for k, glyph in enumerate(glyphs):
            _draw_zone_glyph(draw, glyph, start + k * spacing, cy + dy)


def _draw_attr_cell(img: Image.Image, draw: ImageDraw.ImageDraw, cell: dict, x: int, y: int):
    """속성 모델 셀. 구역/개수 규칙이면 전용 렌더러로 넘긴다."""
    if cell.get("above") is not None or cell.get("below") is not None:
        _draw_zones(draw, cell, x, y)
        return
    if cell.get("count"):
        _draw_count(draw, cell, x, y)
        return

    pad = SIZE_PAD[cell["size"]]
    w = THICKNESS[cell["thickness"]]
    fill = SOLID_FILL[cell["fill"]]
    l, t = x + pad, y + pad
    r, b = x + CELL - pad, y + CELL - pad
    cx, cy = (l + r) // 2, (t + b) // 2
    shape = cell["shape"]

    if cell["fill"] == "hatch" and shape in HATCHABLE:
        _paste_hatch(img, shape, l, t, r, b, x, y)  # 빗금 먼저, 테두리는 그 위에

    if shape == "circle":
        draw.ellipse([l, t, r, b], outline="black", width=w, fill=fill)
    elif shape == "square":
        draw.rectangle([l, t, r, b], outline="black", width=w, fill=fill)
    elif shape == "triangle":
        draw.polygon([(cx, t), (l, b), (r, b)], outline="black", width=w, fill=fill)
    elif shape == "diamond":
        draw.polygon([(cx, t), (r, cy), (cx, b), (l, cy)], outline="black", width=w, fill=fill)
    elif shape == "cross":  # 선 모양이라 채움 없음
        draw.line([cx, t, cx, b], fill="black", width=w)
        draw.line([l, cy, r, cy], fill="black", width=w)
    elif shape == "x":
        draw.line([l, t, r, b], fill="black", width=w)
        draw.line([l, b, r, t], fill="black", width=w)
    else:
        raise ValueError(f"unknown shape: {shape}")


# --- 중첩 모델 셀 ------------------------------------------------------------

def _draw_element(draw: ImageDraw.ImageDraw, element: str, x: int, y: int):
    """중첩 모델의 요소 하나를 고정 좌표계로 그린다. 요소끼리 자연스럽게 겹친다."""
    w = 3
    cx, cy = x + CELL // 2, y + CELL // 2
    if element == "outer_square":
        draw.rectangle([x + 14, y + 14, x + CELL - 14, y + CELL - 14], outline="black", width=w)
    elif element == "outer_circle":
        draw.ellipse([x + 14, y + 14, x + CELL - 14, y + CELL - 14], outline="black", width=w)
    elif element == "outer_diamond":
        draw.polygon([(cx, y + 8), (x + CELL - 8, cy), (cx, y + CELL - 8), (x + 8, cy)],
                     outline="black", width=w)
    elif element == "four_dots":
        r = 7
        for dx, dy in [(30, 30), (CELL - 30, 30), (30, CELL - 30), (CELL - 30, CELL - 30)]:
            draw.ellipse([x + dx - r, y + dy - r, x + dx + r, y + dy + r], fill="black")
    elif element == "small_circle":
        draw.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], outline="black", width=w)
    elif element == "small_square":
        draw.rectangle([cx - 15, cy - 15, cx + 15, cy + 15], outline="black", width=w)
    elif element == "small_diamond":
        draw.polygon([(cx, cy - 18), (cx + 18, cy), (cx, cy + 18), (cx - 18, cy)],
                     outline="black", width=w)
    elif element == "small_cross":
        draw.line([cx, cy - 16, cx, cy + 16], fill="black", width=w)
        draw.line([cx - 16, cy, cx + 16, cy], fill="black", width=w)
    elif element == "dot":
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill="black")
    elif element == "h_line":
        draw.line([x + 20, cy, x + CELL - 20, cy], fill="black", width=w)
    elif element == "double_h":
        draw.line([x + 20, cy - 12, x + CELL - 20, cy - 12], fill="black", width=w)
        draw.line([x + 20, cy + 12, x + CELL - 20, cy + 12], fill="black", width=w)
    elif element == "v_line":
        draw.line([cx, y + 20, cx, y + CELL - 20], fill="black", width=w)
    elif element == "slash":
        draw.line([x + 24, y + CELL - 24, x + CELL - 24, y + 24], fill="black", width=w)
    elif element == "backslash":
        draw.line([x + 24, y + 24, x + CELL - 24, y + CELL - 24], fill="black", width=w)
    elif element == "chevron_up":
        draw.line([(x + 24, y + CELL - 40), (cx, y + 40), (x + CELL - 24, y + CELL - 40)],
                  fill="black", width=w, joint="curve")
    elif element == "chevron_down":
        draw.line([(x + 24, y + 40), (cx, y + CELL - 40), (x + CELL - 24, y + 40)],
                  fill="black", width=w, joint="curve")
    elif element == "arc":  # 아래로 열린 호
        draw.arc([x + 22, y + 30, x + CELL - 22, y + CELL + 20], start=195, end=345,
                 fill="black", width=w)
    elif element == "corner":  # ㄴ자 꺾임
        draw.line([(x + 36, y + 30), (x + 36, y + 90), (x + 94, y + 90)],
                  fill="black", width=w, joint="curve")
    else:
        raise ValueError(f"unknown element: {element}")


# --- 출력 --------------------------------------------------------------------

def _draw_cell(img: Image.Image, draw: ImageDraw.ImageDraw, cell, x: int, y: int):
    """셀 타입으로 모델을 분기한다: dict=속성 모델, 집합=중첩 모델."""
    if isinstance(cell, dict):
        _draw_attr_cell(img, draw, cell, x, y)
    else:
        for element in sorted(cell):
            _draw_element(draw, element, x, y)


def render_grid(grid: list[list], path: str):
    """정답 포함 3x3 그리드 PNG 저장."""
    canvas.render_grid(grid, path, _draw_cell)


def render_choices(choices: list, path: str):
    """번호 붙은 1xN 보기 PNG 저장."""
    canvas.render_choices(choices, path, _draw_cell)


def render_sheet(puzzle: dict, path: str):
    """4x3 시트 PNG 저장 (1~3행 = 그리드, 4행 = 정답 뺀 보기 3개)."""
    canvas.render_sheet(puzzle, path, _draw_cell)
