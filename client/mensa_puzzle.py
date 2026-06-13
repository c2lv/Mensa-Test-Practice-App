"""
멘사 퍼즐 생성기
JS 위젯과 동일한 로직으로 SVG를 생성합니다.
"""

import copy
import math
import random
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Literal

# ── 타입 정의 ──────────────────────────────────────────────
ShapeType = Literal['circle', 'rect', 'triangle', 'hline', 'vline']
AlignType = Literal['center', 'left', 'right', 'top', 'bottom']
PlacementType = Literal['x', 'y', 'ld', 'rd']
FillType = Literal['none', 'dot-sparse', 'dot-dense', 'solid', 'gray']  # 도형 채움 단계
BgType = Literal['white', 'hatch-light', 'solid']  # 셀 배경 음영 단계
LineStyleType = Literal['solid', 'dashed', 'zigzag']  # 선 종류

@dataclass
class Layer:
    type: ShapeType
    align: AlignType
    qty: list[int]           # [셀1개수, 셀2개수, 셀3개수]
    placement: PlacementType
    pidx: int
    on: bool = True
    grid_fixed: int = 0      # 0=자동, 2=2×2, 3=3×3
    fill: list[FillType] = field(default_factory=lambda: ['none', 'none', 'none'])  # [셀1채움, 셀2채움, 셀3채움]
    line_style: LineStyleType = 'solid'  # 선(hline/vline) 그리기 방식 — 도형 레이어에서는 무시됨
    rotation: list[int] = field(default_factory=lambda: [0, 0, 0])  # 셀별 회전 각도(도). 양수=시계 방향


@dataclass
class BgLayer:
    """
    셀 배경 음영을 placement/pidx로 지정된 3개 셀에 단계적으로 적용.
    grid_n으로 셀을 grid_n×grid_n 구역으로 나누고, region으로 칠할 구역의 (row, col) 좌표를
    지정하면 셀의 일부 구역에만 패턴이 적용됨. region이 None이면 셀 전체에 적용.
    """
    pattern: list[BgType]    # [셀1배경, 셀2배경, 셀3배경]
    placement: PlacementType
    pidx: int
    on: bool = True
    grid_n: int = 1                              # 셀 분할 그리드 크기 (1=분할 없이 전체)
    region: list[tuple[int, int]] | None = None  # 칠할 구역 좌표 [(row, col), ...]; None=전체

# ── 유틸 함수들 ────────────────────────────────────────────

def is_line(t: ShapeType) -> bool:
    return t in ('hline', 'vline')


def get_placed_cells(placement: PlacementType, pidx: int) -> list[tuple[int, int]]:
    """
    placement+pidx로 3개 셀의 좌표를 정한다.
    - 'x'/'y': pidx는 고정된 행/열 인덱스 (0~2)
    - 'rd'/'ld': pidx는 0행에서의 시작 열 좌표. 그 좌표에서 행이 1씩 늘어날 때마다
      열 좌표를 우하향('rd')이면 +1, 좌하향('ld')이면 -1 씩 (mod 3) 옮겨가며 3칸을 잡는다.
      pidx 값에 따라 중앙 칸 (1,1)을 지나는 대각선뿐 아니라, 지나지 않는
      대각선(랩어라운드 대각선)도 모두 표현할 수 있다.
        rd: pidx=0 → (0,0)(1,1)(2,2)  [중앙 통과]
            pidx=1 → (0,1)(1,2)(2,0)  [중앙 미통과]
            pidx=2 → (0,2)(1,0)(2,1)  [중앙 미통과]
        ld: pidx=0 → (0,0)(1,2)(2,1)  [중앙 미통과]
            pidx=1 → (0,1)(1,0)(2,2)  [중앙 미통과]
            pidx=2 → (0,2)(1,1)(2,0)  [중앙 통과]
    """
    if placement == 'x':
        return [(pidx, 0), (pidx, 1), (pidx, 2)]
    if placement == 'y':
        return [(0, pidx), (1, pidx), (2, pidx)]
    if placement == 'rd':
        return [(r, (pidx + r) % 3) for r in range(3)]
    if placement == 'ld':
        return [(r, (pidx - r) % 3) for r in range(3)]
    return []


def resolve_grid_n(t: ShapeType, count: int, fixed: int) -> int:
    if fixed == 2:
        return 2
    if fixed == 3:
        return 3
    # 자동
    if is_line(t):
        return 2 if count % 2 == 1 else 3
    return 2 if count % 2 == 0 else 3


def get_shape_positions(count: int, grid_n: int, align: AlignType) -> list[tuple[int, int]]:
    """
    도형 위치 생성 순서.
    - left/right: 기준이 되는 열(왼쪽/오른쪽)부터 세로로 한 칸씩 채운 뒤 다음 열로 이동
    - top/bottom/center: 기준이 되는 행(위/아래)부터 가로로 한 칸씩 채운 뒤 다음 행으로 이동
    """
    if count <= 0:
        return []
    if align == 'left':
        ordered = [(r, c) for c in range(grid_n) for r in range(grid_n)]
    elif align == 'right':
        ordered = [(r, c) for c in range(grid_n - 1, -1, -1) for r in range(grid_n)]
    elif align == 'bottom':
        ordered = [(r, c) for r in range(grid_n - 1, -1, -1) for c in range(grid_n)]
    else:  # top / center → 위쪽부터 가로로
        ordered = [(r, c) for r in range(grid_n) for c in range(grid_n)]
    return ordered[:count]


def center_out(total: int) -> list[int]:
    """중앙 인덱스부터 바깥 방향으로 정렬된 인덱스 리스트"""
    mid = (total - 1) / 2
    return sorted(range(total), key=lambda i: (abs(i - mid), i))


def get_border_indices(count: int, grid_n: int, align: AlignType, is_horizontal: bool) -> list[int]:
    """
    경계선 인덱스 선택.
    N×N 그리드 → 경계 0..N (총 N+1개)
    """
    if count <= 0:
        return []
    total = grid_n + 1
    if is_horizontal:
        if align in ('top', 'left'):
            ordered = list(range(total))
        elif align in ('bottom', 'right'):
            ordered = list(range(total - 1, -1, -1))
        else:  # center
            ordered = center_out(total)
    else:
        if align in ('left', 'top'):
            ordered = list(range(total))
        elif align in ('right', 'bottom'):
            ordered = list(range(total - 1, -1, -1))
        else:
            ordered = center_out(total)
    return sorted(ordered[:count])


def compute_cell_specs(layers: list[Layer], bg_layers: list[BgLayer] | None = None
                       ) -> tuple[list[list[list[dict]]], list[list[dict | None]]]:
    """레이어 목록을 3×3 셀별 도형/배경 사양으로 변환 (cell_layers, cell_bg)"""
    cell_layers: list[list[list]] = [[[] for _ in range(3)] for _ in range(3)]
    for layer in layers:
        if not layer.on:
            continue
        cells = get_placed_cells(layer.placement, layer.pidx)
        for (r, c), qty, fill, rotation in zip(cells, layer.qty, layer.fill, layer.rotation):
            if 0 <= r < 3 and 0 <= c < 3:
                cell_layers[r][c].append({
                    'type': layer.type,
                    'align': layer.align,
                    'count': qty,
                    'fill': fill,
                    'grid_fixed': layer.grid_fixed,
                    'line_style': layer.line_style,
                    'rotation': rotation,
                })

    cell_bg: list[list[dict | None]] = [[None for _ in range(3)] for _ in range(3)]
    for bgl in (bg_layers or []):
        if not bgl.on:
            continue
        cells = get_placed_cells(bgl.placement, bgl.pidx)
        for (r, c), pattern in zip(cells, bgl.pattern):
            if 0 <= r < 3 and 0 <= c < 3:
                cell_bg[r][c] = {
                    'pattern': pattern,
                    'grid_n': max(1, bgl.grid_n),
                    'region': bgl.region,
                }
    return cell_layers, cell_bg


# ── SVG 드로잉 ─────────────────────────────────────────────

S = 100       # viewBox 크기
PAD = 10      # 셀 패딩
SW = 2.5      # stroke-width
COLOR = '#1a1a1a'

# 도형/배경 채움 단계 → SVG fill 값 매핑 (패턴은 build_defs()에서 정의)
SHAPE_FILL_MAP = {
    'none': 'none',
    'dot-sparse': 'url(#dot-sparse)',
    'dot-dense': 'url(#dot-dense)',
    'solid': COLOR,
    'gray': '#9e9e9e',
}
BG_FILL_MAP = {
    'white': '#ffffff',
    'hatch-light': 'url(#hatch-light)',
    'hatch-full': 'url(#hatch-full)',
    'solid': COLOR,
}


def build_defs() -> ET.Element:
    """배경/도형 채움에 쓰이는 해칭·점무늬 패턴 정의 (<defs>)"""
    defs = ET.Element('defs')

    hatch_light = svg_elem('pattern', id='hatch-light', patternUnits='userSpaceOnUse',
                           width=10, height=10, patternTransform='rotate(45)')
    hatch_light.append(svg_elem('rect', x=0, y=0, width=10, height=10, fill='#ffffff'))  # 투명 방지용 바탕
    hatch_light.append(svg_elem('line', x1=0, y1=0, x2=0, y2=10, stroke=COLOR, stroke_width=1.2))
    defs.append(hatch_light)

    hatch_full = svg_elem('pattern', id='hatch-full', patternUnits='userSpaceOnUse',
                          width=6, height=6, patternTransform='rotate(45)')
    hatch_full.append(svg_elem('rect', x=0, y=0, width=6, height=6, fill='#ffffff'))  # 투명 방지용 바탕
    hatch_full.append(svg_elem('line', x1=0, y1=0, x2=0, y2=6, stroke=COLOR, stroke_width=1.8))
    defs.append(hatch_full)

    dot_sparse = svg_elem('pattern', id='dot-sparse', patternUnits='userSpaceOnUse', width=6, height=6)
    dot_sparse.append(svg_elem('circle', cx=5, cy=5, r=1.3, fill=COLOR))
    defs.append(dot_sparse)

    dot_dense = svg_elem('pattern', id='dot-dense', patternUnits='userSpaceOnUse', width=8, height=8)
    dot_dense.append(svg_elem('circle', cx=4, cy=4, r=1.3, fill=COLOR))
    defs.append(dot_dense)

    return defs


def svg_elem(tag, **attrs):
    el = ET.Element(tag)
    for k, v in attrs.items():
        el.set(k.replace('_', '-'), str(v))
    return el


def draw_shapes(parent: ET.Element, t: ShapeType, align: AlignType, count: int, grid_n: int,
                fill_style: FillType = 'none'):
    if count <= 0:
        return
    cw = (S - PAD * 2) / grid_n
    ch = (S - PAD * 2) / grid_n
    positions = get_shape_positions(count, grid_n, align)
    r = min(cw, ch) * 0.33
    fill_value = SHAPE_FILL_MAP.get(fill_style, 'none')

    for (gr, gc) in positions:
        cx = PAD + gc * cw + cw / 2
        cy = PAD + gr * ch + ch / 2

        if t == 'circle':
            el = svg_elem('circle', cx=cx, cy=cy, r=r,
                          fill=fill_value, stroke=COLOR, stroke_width=SW)
        elif t == 'rect':
            el = svg_elem('rect', x=cx - r, y=cy - r, width=r * 2, height=r * 2,
                          fill=fill_value, stroke=COLOR, stroke_width=SW)
        elif t == 'triangle':
            pts = f"{cx},{cy - r} {cx + r * 0.866:.2f},{cy + r * 0.5:.2f} {cx - r * 0.866:.2f},{cy + r * 0.5:.2f}"
            el = svg_elem('polygon', points=pts,
                          fill=fill_value, stroke=COLOR, stroke_width=SW)
        else:
            continue
        parent.append(el)


def _zigzag_path_d(x1: float, y1: float, x2: float, y2: float,
                   amplitude: float = 2.4, wavelength: float = 7.0) -> str:
    """(x1,y1)→(x2,y2)를 잇는 지그재그 꺾은선의 SVG <path> d 속성 문자열을 만든다.
    진행 방향에 수직인 방향으로 번갈아 흔들리는 점들을 잇는 직선 구간들로 표현하며,
    양 끝점은 흔들림 없이 원래 좌표를 유지해 칸 경계와 맞아떨어지게 한다."""
    length = math.hypot(x2 - x1, y2 - y1)
    segments = max(2, round(length / wavelength))
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    nx, ny = -uy, ux
    pts = []
    for i in range(segments + 1):
        t = i / segments
        bx, by = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        side = 0 if i in (0, segments) else (amplitude if i % 2 else -amplitude)
        pts.append((bx + nx * side, by + ny * side))
    return 'M ' + ' L '.join(f'{px:.2f},{py:.2f}' for px, py in pts)


def draw_lines(parent: ET.Element, t: ShapeType, align: AlignType, count: int, grid_n: int,
               line_style: LineStyleType = 'solid'):
    if count <= 0:
        return
    span = S - PAD * 2
    step = span / grid_n
    is_h = (t == 'hline')
    indices = get_border_indices(count, grid_n, align, is_h)

    for bi in indices:
        pos = PAD + bi * step
        if is_h:
            x1, y1, x2, y2 = PAD, pos, S - PAD, pos
        else:
            x1, y1, x2, y2 = pos, PAD, pos, S - PAD

        if line_style == 'zigzag':
            el = svg_elem('path', d=_zigzag_path_d(x1, y1, x2, y2),
                          fill='none', stroke=COLOR, stroke_width=SW, stroke_linejoin='round')
        else:
            el = svg_elem('line', x1=x1, x2=x2, y1=y1, y2=y2, stroke=COLOR, stroke_width=SW)
            if line_style == 'dashed':
                el.set('stroke-dasharray', '5,3.5')
        parent.append(el)


def _draw_cell_content(root: ET.Element, ox: float, oy: float,
                       layers_in_cell: list[dict], bg_spec: dict | None) -> None:
    """한 칸의 흰 바탕 + 배경 음영 + 도형/선을 캔버스의 (ox, oy) 위치에 그립니다."""
    cell_rect = svg_elem('rect',
        x=ox, y=oy, width=CELL_PX, height=CELL_PX,
        rx=4, fill='#ffffff', stroke='#cccccc', stroke_width=0.5)
    root.append(cell_rect)

    if bg_spec:
        gn = bg_spec['grid_n']
        regions = bg_spec['region'] if bg_spec['region'] is not None else \
            [(rr, cc) for rr in range(gn) for cc in range(gn)]
        fill_value = BG_FILL_MAP.get(bg_spec['pattern'], '#ffffff')
        rw = CELL_PX / gn
        rh = CELL_PX / gn
        bg_g = svg_elem('g', transform=f'translate({ox},{oy})', clip_path='url(#cell-clip)')
        for (rr, cc) in regions:
            if 0 <= rr < gn and 0 <= cc < gn:
                bg_g.append(svg_elem('rect',
                    x=cc * rw, y=rr * rh, width=rw, height=rh, fill=fill_value))
        root.append(bg_g)

    if not layers_in_cell:
        return

    g = ET.Element('g', transform=f'translate({ox},{oy}) scale({CELL_PX / S})')
    shape_layers = [l for l in layers_in_cell if not is_line(l['type'])]
    line_layers  = [l for l in layers_in_cell if is_line(l['type'])]

    for l in shape_layers:
        gn = resolve_grid_n(l['type'], l['count'], l['grid_fixed'])
        sg = ET.Element('g')
        if l['rotation']:
            sg.set('transform', f"rotate({l['rotation']} {S / 2} {S / 2})")
        draw_shapes(sg, l['type'], l['align'], l['count'], gn, fill_style=l['fill'])
        g.append(sg)

    for l in line_layers:
        gn = resolve_grid_n(l['type'], l['count'], l['grid_fixed'])
        sg = ET.Element('g')
        if l['rotation']:
            sg.set('transform', f"rotate({l['rotation']} {S / 2} {S / 2})")
        draw_lines(sg, l['type'], l['align'], l['count'], gn, line_style=l['line_style'])
        g.append(sg)

    root.append(g)


# ── 퍼즐 생성 ──────────────────────────────────────────────

CELL_PX = 120    # 출력 셀 크기(px)
GAP = 4          # 셀 간격
BORDER = 3       # 외곽 테두리 두께
PUZZLE_PAD = 6   # 퍼즐 외곽 패딩


def generate_puzzle_svg(layers: list[Layer], bg_layers: list[BgLayer] | None = None,
                        show_answer: bool = True) -> str:
    """
    3×3 퍼즐 전체를 하나의 SVG로 생성합니다.
    마지막 칸(2,2)은 ? 칸으로 표시.
    bg_layers: 셀 배경 음영(해칭/점/단색) 진행을 지정하는 레이어 목록
    """
    cell_layers, cell_bg = compute_cell_specs(layers, bg_layers)

    # SVG 캔버스 크기
    total = PUZZLE_PAD * 2 + CELL_PX * 3 + GAP * 2 + BORDER * 2
    root = ET.Element('svg', {
        'xmlns': 'http://www.w3.org/2000/svg',
        'width': str(total),
        'height': str(total),
        'viewBox': f'0 0 {total} {total}',
    })
    defs_el = build_defs()
    # 셀 구역 채색 시 둥근 모서리를 보존하기 위한 클리핑 패스
    cell_clip = svg_elem('clipPath', id='cell-clip')
    cell_clip.append(svg_elem('rect', x=0, y=0, width=CELL_PX, height=CELL_PX, rx=4))
    defs_el.append(cell_clip)
    root.append(defs_el)

    # 외곽 테두리
    root.append(svg_elem('rect',
        x=BORDER / 2, y=BORDER / 2,
        width=total - BORDER, height=total - BORDER,
        rx=8, fill='none', stroke='#1a1a1a', stroke_width=BORDER))

    # 각 셀
    for r in range(3):
        for c in range(3):
            ox = PUZZLE_PAD + BORDER + c * (CELL_PX + GAP)
            oy = PUZZLE_PAD + BORDER + r * (CELL_PX + GAP)

            is_answer_cell = (r == 2 and c == 2 and show_answer)

            if is_answer_cell:
                # 정답 칸은 회색 바탕에 ? 표시 (배경 음영은 가림)
                cell_rect = svg_elem('rect',
                    x=ox, y=oy, width=CELL_PX, height=CELL_PX,
                    rx=4, fill='#f4f4f4', stroke='#cccccc', stroke_width=0.5)
                root.append(cell_rect)
                txt = ET.Element('text')
                txt.set('x', str(ox + CELL_PX / 2))
                txt.set('y', str(oy + CELL_PX / 2 + 9))
                txt.set('text-anchor', 'middle')
                txt.set('font-size', '28')
                txt.set('font-family', 'Arial, sans-serif')
                txt.set('fill', '#999999')
                txt.text = '?'
                root.append(txt)
                continue

            _draw_cell_content(root, ox, oy, cell_layers[r][c], cell_bg[r][c])

    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='unicode', xml_declaration=False)


# ── 보기(선택지) 생성 ──────────────────────────────────────
#
# 정답 칸(2,2)의 사양을 기준으로, 속성 하나만 살짝 바꾼 "그럴듯한 오답" 3개를
# 만들어 정답 1개와 함께 무작위로 섞는다. 이렇게 하면 보기들이 서로 닮아 있어
# (개수/정렬/도형 종류/채움/배경 음영 중 하나만 다름) 단순 비교만으로는
# 정답을 가려내기 어렵고, 실제로 규칙을 이해해야 풀 수 있게 된다.

ALIGN_OPTIONS: list[AlignType] = ['center', 'left', 'right', 'top', 'bottom']
FILL_OPTIONS: list[FillType] = ['none', 'dot-sparse', 'dot-dense', 'solid', 'gray']
BG_OPTIONS: list[BgType] = ['white', 'hatch-light', 'hatch-full', 'solid']
LINE_STYLE_OPTIONS: list[LineStyleType] = ['solid', 'dashed', 'zigzag']
ROTATION_OPTIONS = [-315, -270, -225, -180, -135, -90, -45, 0, 45, 90, 135, 180, 225, 270, 315]

# 도형 종류를 바꿀 때 자연스러운 대상(도형↔도형). hline/vline은 방향만 다른
# 같은 '선'으로 취급하므로 여기서 제외한다 — 가로선을 세로선으로 바꾼 오답은
# "종류가 다르다"기보다 "방향만 다르다"에 가까워, align 변형과 같은 이유로
# 정답처럼 보이는 보기를 만들 위험이 있다.
SHAPE_SWAP: dict[ShapeType, tuple[ShapeType, ...]] = {
    'circle': ('rect', 'triangle'),
    'rect': ('circle', 'triangle'),
    'triangle': ('circle', 'rect'),
}

def _visual_rotation(t: ShapeType, rotation: int) -> int:
    """
    회전 각도를 도형의 대칭 주기로 정규화해, 실제로 다르게 보이는 회전만 구분되게 한다.
    원은 어떻게 돌려도 같아 보이고, 정사각형/정삼각형/직선도 각각 90/120/180도
    주기로 모양이 반복되므로, 그 나머지가 같으면 렌더링도 같다 — 이렇게 정규화해야
    "회전 값만 다른" 보기가 정답과 구분 안 되는 채로 끼어드는 것을 막을 수 있다.
    """
    period = {'circle': 1, 'rect': 90, 'triangle': 120, 'hline': 180, 'vline': 180}.get(t, 360)
    return rotation % period


def _cell_signature(layers_in_cell: list[dict], bg_spec: dict | None):
    """
    두 칸이 시각적으로 같은지 비교하기 위한 식별자.
    align 같은 속성값이 달라도 실제로 그려지는 위치가 같으면 (예: count=1일 때
    'center'와 'left'가 같은 칸을 가리키는 경우) 동일한 식별자가 나오도록,
    스펙 값이 아니라 실제 렌더링 좌표를 기준으로 비교한다. 회전 역시 스펙 값이
    아니라 도형 대칭을 고려한 _visual_rotation 값으로 비교한다.
    """
    parts = []
    for l in layers_in_cell:
        gn = resolve_grid_n(l['type'], l['count'], l['grid_fixed'])
        vrot = _visual_rotation(l['type'], l['rotation'])
        if is_line(l['type']):
            indices = tuple(get_border_indices(l['count'], gn, l['align'], l['type'] == 'hline'))
            parts.append(('line', l['type'], gn, indices, l['line_style'], vrot))
        else:
            positions = tuple(sorted(get_shape_positions(l['count'], gn, l['align'])))
            parts.append(('shape', l['type'], gn, positions, l['fill'], vrot))
    layer_sig = tuple(sorted(parts))

    if bg_spec is None:
        bg_sig = None
    else:
        region = tuple(sorted(bg_spec['region'])) if bg_spec['region'] else None
        bg_sig = (bg_spec['pattern'], bg_spec['grid_n'], region)
    return (layer_sig, bg_sig)


def _mutate_count(layers: list[dict], rng: random.Random) -> list[dict] | None:
    if not layers:
        return None
    new = copy.deepcopy(layers)
    idx = rng.randrange(len(new))
    new[idx]['count'] = max(1, new[idx]['count'] + rng.choice([-1, 1]))
    return new


def _mutate_rotation(layers: list[dict], rng: random.Random) -> list[dict] | None:
    if not layers:
        return None
    new = copy.deepcopy(layers)
    idx = rng.randrange(len(new))
    new[idx]['rotation'] = rng.choice([r for r in ROTATION_OPTIONS if r != new[idx]['rotation']])
    return new


def _mutate_line_style(layers: list[dict], rng: random.Random) -> list[dict] | None:
    candidates = [i for i, l in enumerate(layers) if is_line(l['type'])]
    if not candidates:
        return None
    new = copy.deepcopy(layers)
    idx = rng.choice(candidates)
    new[idx]['line_style'] = rng.choice([s for s in LINE_STYLE_OPTIONS if s != new[idx]['line_style']])
    return new


def _mutate_shape_type(layers: list[dict], rng: random.Random,
                       puzzle_types: set[ShapeType] | None = None) -> list[dict] | None:
    """
    도형 종류를 하나 바꾼다. 이때 문제에 전혀 등장하지 않는 새 종류를 끌어오기보다는,
    문제 안에서 이미 쓰인 종류(puzzle_types) 중 자연스럽게 바꿀 수 있는 것을 우선한다 —
    예: 문제에 삼각형/네모만 나왔다면 굳이 동그라미를 보기에 새로 등장시키지 않는다.
    그런 후보가 전혀 없을 때만(=정말 다른 선택지가 없을 때만) 전체 SHAPE_SWAP 풀에서 고른다.
    """
    candidates = [i for i, l in enumerate(layers) if l['type'] in SHAPE_SWAP]
    if not candidates:
        return None
    new = copy.deepcopy(layers)
    idx = rng.choice(candidates)
    cur = new[idx]['type']
    swap_pool = SHAPE_SWAP[cur]
    preferred = [t for t in swap_pool if puzzle_types and t in puzzle_types]
    new[idx]['type'] = rng.choice(preferred or list(swap_pool))
    return new


def _mutate_fill(layers: list[dict], rng: random.Random) -> list[dict] | None:
    candidates = [i for i, l in enumerate(layers) if not is_line(l['type'])]
    if not candidates:
        return None
    new = copy.deepcopy(layers)
    idx = rng.choice(candidates)
    new[idx]['fill'] = rng.choice([f for f in FILL_OPTIONS if f != new[idx]['fill']])
    return new


def _mutate_bg(bg_spec: dict | None, rng: random.Random) -> dict | None:
    if bg_spec is None:
        return None
    new = copy.deepcopy(bg_spec)
    new['pattern'] = rng.choice([p for p in BG_OPTIONS if p != new['pattern']])
    return new


def generate_choice_set(correct_layers: list[dict], correct_bg: dict | None, rng: random.Random,
                        puzzle_types: set[ShapeType] | None = None
                        ) -> tuple[list[tuple[list[dict], dict | None]], int]:
    """
    정답 칸 사양을 기준으로 보기 4개(정답 1 + 그럴듯한 오답 3)를 만들어 섞는다.
    오답은 정답에서 속성 하나(개수/정렬/도형 종류/채움/배경 음영)만 바꿔 생성하며,
    서로 그리고 정답과 시각적으로 겹치지 않도록 _cell_signature로 중복을 거른다.

    puzzle_types: 문제(3×3 격자)에 실제로 등장한 도형/선 종류 모음. 도형 종류를
    바꾸는 오답을 만들 때 이 안에 있는 종류를 우선 사용해, 문제에 전혀 없던
    종류가 불필요하게 보기에 끼어들지 않도록 한다.

    Returns: (보기 4개 [(layers_in_cell, bg_spec), ...], 정답 인덱스)
    """
    # 정렬(align)만 바뀐 보기는 만들지 않는다 — 정렬은 그룹별로 일정하게 유지되는
    # 속성이라 오답에 슬쩍 끼워 넣으면 정답처럼 보이는 보기가 둘 생길 수 있다.
    mutators = [
        _mutate_count,
        lambda layers, rng: _mutate_shape_type(layers, rng, puzzle_types),
        _mutate_fill,
        _mutate_line_style,
        _mutate_rotation,
    ] if correct_layers else []

    seen = {_cell_signature(correct_layers, correct_bg)}
    distractors: list[tuple[list[dict], dict | None]] = []

    attempts = 0
    while len(distractors) < 3 and attempts < 300:
        attempts += 1
        # 도형이 없는 칸이거나, 가끔은 배경 음영 쪽을 바꿔 다양성을 준다
        use_bg_mutation = correct_bg is not None and (not mutators or rng.random() < 0.3)

        if use_bg_mutation:
            new_layers = copy.deepcopy(correct_layers)
            new_bg = _mutate_bg(correct_bg, rng)
        else:
            if not mutators:
                break
            new_layers = rng.choice(mutators)(correct_layers, rng)
            new_bg = copy.deepcopy(correct_bg)
            if new_layers is None:
                continue

        sig = _cell_signature(new_layers, new_bg)
        if sig in seen:
            continue
        seen.add(sig)
        distractors.append((new_layers, new_bg))

    # 정답 칸이 비어 있는 등, 변형만으로 3개를 못 채운 경우 도형으로 보충 —
    # 이때도 문제에 등장한 종류(도형 한정)를 우선하고, 없을 때만 기본 풀을 쓴다.
    fallback_types = [t for t in (puzzle_types or ()) if not is_line(t)] or ['circle', 'rect', 'triangle']
    while len(distractors) < 3:
        filler = [{
            'type': rng.choice(fallback_types),
            'align': rng.choice(ALIGN_OPTIONS),
            'count': rng.randint(1, 3),
            'fill': 'none',
            'grid_fixed': 0,
            'line_style': 'solid',
            'rotation': 0,
        }]
        sig = _cell_signature(filler, correct_bg)
        if sig in seen:
            continue
        seen.add(sig)
        distractors.append((filler, copy.deepcopy(correct_bg)))

    choices = [(correct_layers, correct_bg)] + distractors
    order = list(range(4))
    rng.shuffle(order)
    return [choices[i] for i in order], order.index(0)


# ── 무작위 퍼즐 생성 ────────────────────────────────────────
# 매 실행마다 다른 퍼즐이 나오되, 그 안의 규칙(겹치지 않는 분할 + 등차수열 진행)은
# 항상 보존되도록 한다 — 무작위로 고르는 것은 '배치 방향 / 도형 종류 / 개수 진행'뿐이다.

# 종류를 고를 때의 단위는 '도형 셋(원/네모/세모) + 선' 네 가지뿐이다 — hline/vline은
# 가로/세로 방향 차이일 뿐인 같은 '선'으로 보고, 어느 방향으로 그릴지는 종류와
# 무관하게 따로 무작위로 정한다(아래 _resolve_type_category). 그래야 일관성 비교
# ("종류가 모두 같다/다르다")에서 hline-vline 차이가 엉뚱하게 끼어들지 않는다.
RANDOM_TYPE_CATEGORIES: list[str] = ['circle', 'rect', 'triangle', 'line']
RANDOM_ALIGNS: list[AlignType] = ['center', 'left', 'right', 'top', 'bottom']
RANDOM_PLACEMENTS: list[PlacementType] = ['x', 'y', 'ld', 'rd']
RANDOM_GRID_FIXED_OPTIONS = [2, 3]
RANDOM_QTY_MIN = 1
RANDOM_SHAPE_QTY_MAX = 6
RANDOM_DIFFS = [0, 1, 2]                              # 등차수열의 공차(폭) 후보
RANDOM_PERMS = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]      # 순환 순열만: 시작점만 다르고 증가 방향은 유지
ROTATION_DIFF_OPTIONS = [-90, -45, 0, 45, 90]         # 회전 공차 후보 (셀 간 회전 변화량)


def _resolve_type_category(rng: random.Random, category: str) -> ShapeType:
    """카테고리 'line'을 실제로 그릴 hline/vline 중 하나로 무작위 해소한다.
    방향은 순전히 그리기 방식일 뿐 '종류'의 일부가 아니므로, 일관성 비교에는
    관여하지 않고 여기서 독립적으로 정한다."""
    if category == 'line':
        return rng.choice(['hline', 'vline'])
    return category  # type: ignore[return-value]
RANDOM_FILLS: list[FillType] = ['none', 'dot-sparse', 'dot-dense', 'solid', 'gray']  # 도형 채움 후보
RANDOM_LINE_STYLES: list[LineStyleType] = ['solid', 'dashed', 'zigzag']              # 선 종류 후보


def _pick_grouped(rng: random.Random, types: list[ShapeType], pool: list,
                  predicate, consistent: bool) -> list:
    """
    types[i]가 predicate를 만족하는 그룹에 한해서만 pool에서 값을 고르고,
    나머지는 영향이 없는 기본값(pool[0])으로 채운다. predicate를 만족하는
    그룹이 둘 이상이면 consistent 모드에 따라 '모두 같거나 모두 다르게' /
    '서로 독립적으로' 값을 정한다 — fill(도형 전용)·line_style(선 전용)처럼
    레이어 종류에 따라 적용 여부가 갈리는 속성에 공통으로 쓴다.
    """
    idxs = [i for i, t in enumerate(types) if predicate(t)]
    result = [pool[0]] * len(types)
    if not idxs:
        return result
    if consistent:
        chosen = _pick_same_or_different(rng, [pool] * len(idxs))
    else:
        chosen = [rng.choice(pool) for _ in idxs]
    for i, v in zip(idxs, chosen):
        result[i] = v
    return result


def _layer_grid_and_cap(t: ShapeType, align: AlignType, grid_fixed: int) -> tuple[int, int]:
    """
    이 레이어가 실제로 사용할 (grid_fixed, 칸당 최대 개수)를 정한다.
    가운데 정렬된 선(hline/vline + align='center')은 grid_fixed를 자동(0)으로
    둬야 한다 — resolve_grid_n의 자동 규칙이 "홀수 개수 → 2×2(경계 3개),
    짝수 개수 → 3×3(경계 4개)"로 정확히 대칭을 맞춰 주기 때문에, 퍼즐의
    고정 grid_fixed를 그대로 쓰면 가운데 정렬이 비대칭으로 보일 수 있다.
    이 경우 칸당 최대 개수도 자동 해상도가 다루는 범위인 4로 둔다.
    """
    if is_line(t) and align == 'center':
        return 0, 4
    max_count = (grid_fixed + 1) if is_line(t) else min(grid_fixed * grid_fixed, RANDOM_SHAPE_QTY_MAX)
    return grid_fixed, max_count


def _valid_diffs(t: ShapeType, align: AlignType, grid_fixed: int) -> list[int]:
    """
    grid_fixed 안에서 시각적으로 구별되는 등차수열을 만들 수 있는 공차 후보.
    가운데 정렬된 선은 자동 그리드를 쓰므로(아래 _layer_grid_and_cap 참고),
    칸마다 자동 선택되는 내부 그리드(2×2/3×3)가 흔들리지 않도록 개수를
    일정하게(공차 0) 유지해야 한다 — 그래서 0만 후보로 둔다.
    """
    if is_line(t) and align == 'center':
        return [0]
    _, max_count = _layer_grid_and_cap(t, align, grid_fixed)
    return [d for d in RANDOM_DIFFS if 2 * d <= max_count - RANDOM_QTY_MIN]


def _pick_same_or_different(rng: random.Random, per_layer_options: list[list]) -> list:
    """
    레이어마다 허용되는 후보 목록(per_layer_options)에서 값을 하나씩 고르되,
    결과가 '모두 같다' 또는 '모두 다르다' 중 하나로만 귀결되게 한다 —
    셋 중 둘만 같고 하나만 다른 어중간한 조합은 만들지 않는다. 그래야
    "이 속성은 항상 같다" / "이 속성은 항상 다르다"처럼 패턴이 분명한
    규칙으로 읽힌다 (사용자 표현: "같으면 모두 같게, 다르면 모두 다르게").
    """
    n = len(per_layer_options)
    if rng.random() < 0.5:
        common = set(per_layer_options[0]).intersection(*per_layer_options[1:])
        if common:
            v = rng.choice(sorted(common, key=str))
            return [v] * n
    for _ in range(200):
        cand = [rng.choice(opts) for opts in per_layer_options]
        if len(set(cand)) == n:
            return cand
    # 후보가 부족해 n개를 서로 다르게 만들 수 없는 극단적인 경우 → '모두 같게'로 마무리
    common = set(per_layer_options[0]).intersection(*per_layer_options[1:])
    v = rng.choice(sorted(common, key=str)) if common else rng.choice(per_layer_options[0])
    return [v] * n


def generate_random_layers(rng: random.Random, consistent: bool = True) -> list[Layer]:
    """
    실행할 때마다 다른, 그러나 규칙은 일관된 3×3 퍼즐 레이어 3개를 무작위로 만든다.

    - 배치(placement)는 9칸을 겹침 없이 정확히 3등분하는 네 가지 스킴
      (행 'x' / 열 'y' / 두 방향 대각선 'ld','rd') 중 하나를 고르고, pidx=0,1,2를
      모두 사용해 그 3개 그룹 각각에 도형(또는 선) 종류를 하나씩 배정한다.
      → "어떤 칸에도 두 규칙이 겹치지 않는다"는 분할 규칙은 항상 보존된다.
    - 그룹별 개수는 '시작값 + 공차(diff)를 갖는 등차수열 {a, a+d, a+2d}'라는
      값 집합 자체가 규칙이며, 그 값들이 꼭 칸 순서대로(인덱스 정렬 순으로)
      들어갈 필요는 없다 — 예를 들어 1,2,3이 아니라 2,3,1처럼 같은 등차수열을
      순열(perm)로 뒤섞어 배치해도 "이 줄엔 같은 간격의 세 값이 들어간다"는
      규칙은 그대로 유지된다.
    - 셀 내부 그리드(grid_fixed)는 2×2/3×3 중 무작위로 고르되, 퍼즐 전체에
      하나로 통일해 적용한다 — 칸마다 그리드 크기가 들쭉날쭉하면 "개수가 규칙대로
      늘고 준다"는 핵심 패턴이 그리드 크기 차이에 묻혀 버리기 때문이다.

    consistent=True(기본값) — '일관성 모드'. 도형 종류 / 정렬 / 공차 / 순열처럼
    세 그룹에 걸쳐 비교되는 속성들을 "모두 같거나 모두 다르게"만 나오게 고른다.
    예: 세 그룹의 공차가 0,1,2로 전부 다르면서 값-칸 순열은 셋 다 동일한 경우,
    또는 반대로 세 그룹이 같은 도형·같은 정렬을 쓰고 공차만 서로 다른 경우 등.
    이렇게 하면 "이 속성은 늘 같다 / 늘 다르다"가 그 자체로 식별 가능한 규칙이 된다.
    consistent=False — 각 그룹의 속성을 서로 완전히 독립적으로 무작위 추출한다
    (둘만 우연히 같고 하나만 다른, 의도가 불분명해 보이는 조합도 나올 수 있음).
    """
    placement = rng.choice(RANDOM_PLACEMENTS)
    grid_fixed = rng.choice(RANDOM_GRID_FIXED_OPTIONS)

    if consistent:
        categories = _pick_same_or_different(rng, [RANDOM_TYPE_CATEGORIES] * 3)
        types = [_resolve_type_category(rng, c) for c in categories]
        aligns = _pick_same_or_different(rng, [RANDOM_ALIGNS] * 3)
        diffs = _pick_same_or_different(
            rng, [_valid_diffs(t, a, grid_fixed) for t, a in zip(types, aligns)])
        perms = _pick_same_or_different(rng, [RANDOM_PERMS] * 3)
    else:
        categories = rng.sample(RANDOM_TYPE_CATEGORIES, 3)
        types = [_resolve_type_category(rng, c) for c in categories]
        aligns = [rng.choice(RANDOM_ALIGNS) for _ in range(3)]
        diffs = [rng.choice(_valid_diffs(t, a, grid_fixed)) for t, a in zip(types, aligns)]
        perms = [rng.choice(RANDOM_PERMS) for _ in range(3)]

    # 회전 공차: qty의 diff처럼 "그룹 내 셀마다 얼마씩 회전이 달라지는가"를 정한다.
    # 일관성 모드에서는 세 그룹의 공차가 '모두 같거나 모두 다르게'만 나오도록 고른다.
    # 시작값(rot_start)은 그룹마다 독립적으로 무작위 — qty의 start와 같은 원리다.
    if consistent:
        rot_diffs = _pick_same_or_different(rng, [ROTATION_DIFF_OPTIONS] * 3)
    else:
        rot_diffs = [rng.choice(ROTATION_DIFF_OPTIONS) for _ in range(3)]

    # 채움(fill)은 도형 레이어에만, 선 종류(line_style)는 선 레이어에만 의미가 있다.
    # 둘 다 같은 그룹화 규칙(_pick_grouped)을 써서 "해당 속성이 적용되는 레이어들 사이에서는
    # 모두 같거나 모두 다르게"가 되도록 하여, type/align과 마찬가지로 그 자체로
    # 식별 가능한 규칙이 되게 한다 (그래야 오답으로 슬쩍 바꿔치기해도 정답과 헷갈리지 않는다).
    fills = _pick_grouped(rng, types, RANDOM_FILLS, lambda t: not is_line(t), consistent)
    line_styles = _pick_grouped(rng, types, RANDOM_LINE_STYLES, is_line, consistent)

    layers = []
    for pidx, (t, align, d, perm, fill, line_style, rot_diff) in enumerate(
            zip(types, aligns, diffs, perms, fills, line_styles, rot_diffs)):
        layer_grid_fixed, max_count = _layer_grid_and_cap(t, align, grid_fixed)
        start = rng.randint(RANDOM_QTY_MIN, max_count - 2 * d)
        canonical = [start + d * i for i in range(3)]   # 오름차순 등차수열 {a, a+d, a+2d}
        qty = [canonical[perm[i]] for i in range(3)]    # 순열로 칸에 배정하는 순서를 정함
        rot_start = rng.choice(ROTATION_DIFF_OPTIONS)
        rotation = [rot_start + rot_diff * i for i in range(3)]
        layers.append(Layer(type=t, align=align, qty=qty, placement=placement, pidx=pidx,
                            on=True, grid_fixed=layer_grid_fixed,
                            fill=[fill, fill, fill], line_style=line_style, rotation=rotation))
    return layers


# ── 해설 생성 ──────────────────────────────────────────────

TYPE_NAMES = {'circle': '동그라미', 'rect': '네모', 'triangle': '세모',
              'hline': '가로선', 'vline': '세로선'}
ALIGN_NAMES = {'center': '가운데', 'left': '왼쪽', 'right': '오른쪽', 'top': '위', 'bottom': '아래'}
FILL_NAMES = {'dot-sparse': '듬성한 점무늬 채움', 'dot-dense': '빽빽한 점무늬 채움',
              'solid': '꽉 채움', 'gray': '회색 채움'}  # 'none'은 따로 언급하지 않음
LINE_STYLE_NAMES = {'dashed': '점선', 'zigzag': '지그재그선'}  # 'solid'(실선)는 기본값이라 언급하지 않음


def _describe_progression(qty: list[int]) -> str:
    """
    한 그룹의 칸별 개수(qty)가 따르는 규칙을 문장으로 설명한다.
    qty는 항상 등차수열 {a, a+d, a+2d}를 어떤 순서로 배치한 값이므로, 정렬한
    값에서 공차 d를 그대로 복원할 수 있다 — 만들 때 쓴 순열을 따로 몰라도 된다.
    """
    s = sorted(qty)
    d = s[1] - s[0]
    seq = f"{qty[0]}→{qty[1]}→{qty[2]}"
    if d == 0:
        return f"개수는 항상 {qty[0]}개로 일정"
    if qty == s:
        return f"개수가 {seq}로 {d}씩 늘어남"
    if qty == s[::-1]:
        return f"개수가 {seq}로 {d}씩 줄어듦"
    return f"개수가 {seq} 순으로 나타나며, 공차 {d}인 등차수열({s[0]},{s[1]},{s[2]})을 뒤섞어 배치"


def _describe_rotation(rotation: list[int]) -> str | None:
    def _rfmt(r: int) -> str:
        return str(r) if r == 0 else f"{r:+d}"
    if all(r == 0 for r in rotation):
        return None
    if len(set(rotation)) == 1:
        return f"항상 {_rfmt(rotation[0])}도 회전"
    d = rotation[1] - rotation[0]
    seq = '→'.join(_rfmt(r) for r in rotation)
    return f"회전 {seq}도 (매 칸 {d:+d}도씩)"


def explain_puzzle(layers: list[Layer]) -> str:
    """
    퍼즐에 적용된 규칙을 그룹(행/열/대각선)별로 한 줄씩 정리한 해설 문자열을 만든다.
    형식: (칸a→칸b→칸c: 규칙 설명) — 칸 번호는 1~9, 왼쪽 위부터 가로로 읽는 순서로
    매긴다(맨 오른쪽 아래 '?' 칸이 9). 한 줄에 그 그룹의 도형/선 종류, 개수 진행
    규칙, 정렬, (있다면) 채움/선 모양/회전까지 모아서 보여준다.
    """
    lines = []
    for layer in layers:
        if not layer.on:
            continue
        cells = get_placed_cells(layer.placement, layer.pidx)
        path = '→'.join(str(r * 3 + c + 1) for (r, c) in cells)

        notes = [f"{TYPE_NAMES[layer.type]}, {_describe_progression(layer.qty)}",
                 f"{ALIGN_NAMES[layer.align]} 정렬"]
        if is_line(layer.type):
            style_note = LINE_STYLE_NAMES.get(layer.line_style)
            if style_note:
                notes.append(style_note)
        else:
            fill_note = FILL_NAMES.get(layer.fill[0])
            if fill_note:
                notes.append(fill_note)
        rot_note = _describe_rotation(layer.rotation)
        if rot_note:
            notes.append(rot_note)

        lines.append(f"({path}: {', '.join(notes)})")
    return '\n'.join(lines)


def generate_random_puzzle_with_choices_svg(seed: int | None = None, consistent: bool = True
                                            ) -> tuple[str, int, str]:
    """
    호출할 때마다 규칙은 일관되지만 내용은 무작위인 3×3 퍼즐과 보기 4개를
    하나의 정사각형 SVG로 생성한다. seed를 주면 같은 결과가 그대로 재현된다.

    consistent: True면(기본값) 도형 종류/정렬/공차/순열 같은 속성들이 세 그룹에
    걸쳐 "모두 같거나 모두 다르게"만 나오는 일관성 모드로 생성한다 (자세한 설명은
    generate_random_layers 참고). False면 그런 제약 없이 완전히 독립적으로 뽑는다.

    Returns: (svg_string, correct_index, explanation) — explanation은 explain_puzzle이
    만든, 퍼즐에 적용된 규칙을 그룹별로 정리한 해설 문자열.
    """
    rng = random.Random(seed)
    layers = generate_random_layers(rng, consistent=consistent)
    choice_seed = rng.randint(0, 2 ** 31 - 1)
    svg, correct_index = generate_puzzle_with_choices_svg(layers, seed=choice_seed)
    return svg, correct_index, explain_puzzle(layers)


def generate_puzzle_with_choices_svg(layers: list[Layer], bg_layers: list[BgLayer] | None = None,
                                     seed: int | None = None) -> tuple[str, int]:
    """
    3×3 퍼즐과 그 정답에 대한 4지선다 보기를 하나의 정사각형 SVG로 합쳐서 생성합니다.

    전체 캔버스는 4×4 격자 크기(정사각형)로 잡되, 실제로 그려지는 칸은 다음 두 그룹뿐이고
    나머지 칸((3,0)~(3,2) 위치, 퍼즐 우측 상단)은 아무것도 그리지 않아 투명하게 비워둡니다 —
    그 결과 이미지 전체 비율은 정사각형을 유지하면서 불필요한 흰 칸은 생기지 않습니다.

      - (0,0)~(2,2): 기존과 동일한 3×3 퍼즐 (마지막 칸은 ?, 자체 외곽 테두리 포함)
      - (0,3)~(3,3): 보기 4칸 — 그중 하나는 ?의 정답, 나머지 3개는 그럴듯한 오답

    Returns: (svg_string, correct_index) — correct_index는 보기 4개 중 정답 위치(0~3)
    """
    rng = random.Random(seed)
    cell_layers, cell_bg = compute_cell_specs(layers, bg_layers)
    puzzle_types = {l.type for l in layers}
    choice_specs, correct_index = generate_choice_set(cell_layers[2][2], cell_bg[2][2], rng, puzzle_types)

    grid_n = 4  # 정사각형 캔버스 크기를 4×4 격자 기준으로 산정
    total = PUZZLE_PAD * 2 + CELL_PX * grid_n + GAP * (grid_n - 1) + BORDER * 2
    root = ET.Element('svg', {
        'xmlns': 'http://www.w3.org/2000/svg',
        'width': str(total),
        'height': str(total),
        'viewBox': f'0 0 {total} {total}',
    })
    defs_el = build_defs()
    cell_clip = svg_elem('clipPath', id='cell-clip')
    cell_clip.append(svg_elem('rect', x=0, y=0, width=CELL_PX, height=CELL_PX, rx=4))
    defs_el.append(cell_clip)
    root.append(defs_el)

    # 외곽 테두리 (정사각형 전체를 감쌈)
    root.append(svg_elem('rect',
        x=BORDER / 2, y=BORDER / 2,
        width=total - BORDER, height=total - BORDER,
        rx=8, fill='none', stroke=COLOR, stroke_width=BORDER))

    def cell_origin(col: int, row: int) -> tuple[float, float]:
        return (PUZZLE_PAD + BORDER + col * (CELL_PX + GAP),
                PUZZLE_PAD + BORDER + row * (CELL_PX + GAP))

    # 3×3 퍼즐 — (col, row) = (0..2, 0..2)
    for r in range(3):
        for c in range(3):
            ox, oy = cell_origin(c, r)
            if r == 2 and c == 2:
                cell_rect = svg_elem('rect',
                    x=ox, y=oy, width=CELL_PX, height=CELL_PX,
                    rx=4, fill='#f4f4f4', stroke='#cccccc', stroke_width=0.5)
                root.append(cell_rect)
                txt = ET.Element('text')
                txt.set('x', str(ox + CELL_PX / 2))
                txt.set('y', str(oy + CELL_PX / 2 + 9))
                txt.set('text-anchor', 'middle')
                txt.set('font-size', '28')
                txt.set('font-family', 'Arial, sans-serif')
                txt.set('fill', '#999999')
                txt.text = '?'
                root.append(txt)
            else:
                _draw_cell_content(root, ox, oy, cell_layers[r][c], cell_bg[r][c])

    # (col, row) = (3, 0..2) 위치는 그리지 않고 투명하게 비워둠

    # 보기 4칸 — (col, row) = (0..3, 3)
    for idx, (ch_layers, ch_bg) in enumerate(choice_specs):
        ox, oy = cell_origin(idx, 3)
        _draw_cell_content(root, ox, oy, ch_layers, ch_bg)

    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='unicode', xml_declaration=False), correct_index


# ── 개별 셀 SVG ────────────────────────────────────────────

def generate_cell_svg(layers_in_cell: list[dict], size: int = 200) -> str:
    """단일 셀 SVG 생성 (디버깅/미리보기용)"""
    root = ET.Element('svg', {
        'xmlns': 'http://www.w3.org/2000/svg',
        'width': str(size), 'height': str(size),
        'viewBox': f'0 0 {S} {S}',
    })
    root.append(build_defs())
    shape_layers = [l for l in layers_in_cell if not is_line(l['type'])]
    line_layers  = [l for l in layers_in_cell if is_line(l['type'])]

    for l in shape_layers:
        gn = resolve_grid_n(l['type'], l['count'], l['grid_fixed'])
        g = ET.Element('g')
        draw_shapes(g, l['type'], l['align'], l['count'], gn, fill_style=l.get('fill', 'none'))
        root.append(g)
    for l in line_layers:
        gn = resolve_grid_n(l['type'], l['count'], l['grid_fixed'])
        g = ET.Element('g')
        draw_lines(g, l['type'], l['align'], l['count'], gn)
        root.append(g)

    return ET.tostring(root, encoding='unicode')

# ── 예시 데이터 ──────────────
EXAMPLE_LAYERS = [
    Layer(type='hline', align='center',   qty=[3, 3, 3], placement='y', pidx=0, on=True,  grid_fixed=0),
    Layer(type='hline', align='center',   qty=[2, 2, 2], placement='y', pidx=1, on=True,  grid_fixed=0),
    Layer(type='hline', align='center',   qty=[1, 1, 1], placement='y', pidx=2, on=True,  grid_fixed=0),
    Layer(type='vline',  align='center', qty=[1, 1, 1], placement='x', pidx=0, on=True,  grid_fixed=0),
    Layer(type='vline',  align='center',  qty=[2, 2, 2], placement='x', pidx=1, on=True,  grid_fixed=0),
    Layer(type='vline', align='center',   qty=[3, 3, 3], placement='x', pidx=2, on=True, grid_fixed=0),
]
# EXAMPLE_LAYERS = [
#     Layer(type='circle', align='left',   qty=[4, 4, 4], placement='x', pidx=0, on=True,  grid_fixed=2),
#     Layer(type='circle', align='left',   qty=[3, 3, 3], placement='x', pidx=1, on=True,  grid_fixed=2),
#     Layer(type='circle', align='left',   qty=[2, 2, 2], placement='x', pidx=2, on=True,  grid_fixed=2),
#     Layer(type='vline',  align='center', qty=[1, 1, 1], placement='y', pidx=1, on=True,  grid_fixed=2),
#     Layer(type='vline',  align='center',  qty=[1, 1, 1], placement='y', pidx=2, on=True,  grid_fixed=2),
#     Layer(type='hline', align='center',   qty=[1, 1, 1], placement='y', pidx=2, on=True, grid_fixed=2),
# ]
# 배경 음영(열 방향: 흰색 → 절반만 해칭 → 전체 해칭)과
# 도형 채움(점 듬성 → 점 빽빽 → 완전 채움)이 같은 단계로 진행되는 예시.
# 가운데 열은 grid_n=2로 셀을 4구역으로 나눈 뒤 오른쪽 절반 [(0,1),(1,1)]만 채색.
EXAMPLE_BG_LAYERS = [
    BgLayer(pattern=['white', 'white', 'white'], placement='y', pidx=0),
    BgLayer(pattern=['hatch-light', 'hatch-light', 'hatch-light'], placement='y', pidx=1,
            grid_n=2, region=[(0, 0), (0, 1)]),
    BgLayer(pattern=['hatch-light', 'hatch-light', 'hatch-light'], placement='y', pidx=2),
]

EXAMPLE_LAYERS_FILL = [
    Layer(type='circle', align='left', qty=[2, 2, 2], placement='x', pidx=1,
          fill=['dot-sparse','dot-sparse','dot-sparse']),
    Layer(type='circle', align='bottom', qty=[2, 2, 2], placement='x', pidx=2,
          fill=['dot-sparse','dot-sparse','dot-sparse']),
]

# ── 메인 ───────────────────────────────────────────────────

if __name__ == '__main__':
    import os

    out_dir = 'output'
    os.makedirs(out_dir, exist_ok=True)

    # 전체 퍼즐
    # puzzle_svg = generate_puzzle_svg(EXAMPLE_LAYERS)
    # puzzle_path = os.path.join(out_dir, 'puzzle.svg')
    # with open(puzzle_path, 'w', encoding='utf-8') as f:
    #     f.write(puzzle_svg)
    # print(f'✓ 퍼즐 SVG 저장: {puzzle_path}')

    # 배경 음영 + 도형 채움 진행 예시
    # pattern_svg = generate_puzzle_svg(EXAMPLE_LAYERS_FILL, bg_layers=EXAMPLE_BG_LAYERS)
    # pattern_path = os.path.join(out_dir, 'puzzle_pattern.svg')
    # with open(pattern_path, 'w', encoding='utf-8') as f:
    #     f.write(pattern_svg)
    # print(f'✓ 배경/채움 패턴 예시 SVG 저장: {pattern_path}')

    # 퍼즐 + 4지선다 보기 — 실행할 때마다 무작위로 (배치 방향 / 도형 종류 / 개수 진행을
    # 새로 뽑아) 다른 퍼즐을 만들되, 9칸을 겹침 없이 3등분하는 분할 규칙과 등차수열
    # 진행 규칙은 항상 보존되므로 매번 풀이 가능한 일관된 퍼즐이 나온다.
    quiz_svg, correct_index, explanation = generate_random_puzzle_with_choices_svg()
    quiz_path = os.path.join(out_dir, 'puzzle_with_choices.svg')
    with open(quiz_path, 'w', encoding='utf-8') as f:
        f.write(quiz_svg)
    print(f'✓ 퍼즐+보기 SVG 저장: {quiz_path}  (정답: {correct_index + 1}번째 보기)')
    print('\n[해설] 칸 번호는 1~9, 왼쪽 위부터 가로로 읽는 순서(오른쪽 아래 "?" 칸이 9):')
    print(explanation)