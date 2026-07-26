"""
멘사 퍼즐 생성기 (집합 연산 결합형)
한 행(또는 열/대각선) 안에서 1번째 칸과 2번째 칸에 있는 "요소 집합"을 어떤 집합
연산(XOR 대칭차, AND 교집합)으로 합친 결과가 3번째 칸에 나타나는 3×3 퍼즐을
생성한다.
  예) 1칸={윗변,아랫변,오른쪽변}, 2칸={윗변,대각선} → 3칸=(1칸 XOR 2칸)={아랫변,오른쪽변,대각선}
스타일(선 그림 / 방사형 레이 / 사각형 분할 / 흑백 비트맵 / 점 패턴)마다 "요소
알파벳"과 렌더링 방법, 그리고 집합 연산만 다르고 나머지 조합 로직은 공통 엔진
하나로 처리한다.
"""

import math
import random
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Callable

from mensa_puzzle import (
    COLOR,
    SW,
    CELL_PX,
    GAP,
    BORDER,
    PUZZLE_PAD,
    PlacementType,
    svg_elem,
    get_placed_cells,
)

CPAD = 16  # 칸 안쪽 여백 (line/subdivision 스타일에서 사용)


@dataclass
class XorStyle:
    key: str
    alphabet: list[str]
    min_count: int
    max_count: int
    render: Callable[[ET.Element, float, float, frozenset], None]
    describe: Callable[[str], str]
    combine: Callable[[frozenset, frozenset], frozenset] = lambda a, b: a ^ b
    op_name: str = 'XOR'


# ── 스타일 1: 선 그림 (Ex.20 / Ex.28 계열) ────────────────────
# 정사각형의 4변 + 대각선 2개, 총 6개 선분이 알파벳.

_LINE_COORDS: dict[str, Callable[[float, float], tuple[float, float, float, float]]] = {
    'T':  lambda ox, oy: (ox + CPAD, oy + CPAD, ox + CELL_PX - CPAD, oy + CPAD),
    'B':  lambda ox, oy: (ox + CPAD, oy + CELL_PX - CPAD, ox + CELL_PX - CPAD, oy + CELL_PX - CPAD),
    'L':  lambda ox, oy: (ox + CPAD, oy + CPAD, ox + CPAD, oy + CELL_PX - CPAD),
    'R':  lambda ox, oy: (ox + CELL_PX - CPAD, oy + CPAD, ox + CELL_PX - CPAD, oy + CELL_PX - CPAD),
    'D1': lambda ox, oy: (ox + CPAD, oy + CPAD, ox + CELL_PX - CPAD, oy + CELL_PX - CPAD),
    'D2': lambda ox, oy: (ox + CELL_PX - CPAD, oy + CPAD, ox + CPAD, oy + CELL_PX - CPAD),
}
_LINE_NAMES = {'T': '윗변', 'B': '아랫변', 'L': '왼쪽변', 'R': '오른쪽변', 'D1': '\\ 대각선', 'D2': '/ 대각선'}


def _render_line_figure(parent: ET.Element, ox: float, oy: float, elements: frozenset) -> None:
    for key in elements:
        x1, y1, x2, y2 = _LINE_COORDS[key](ox, oy)
        parent.append(svg_elem('line', x1=x1, y1=y1, x2=x2, y2=y2,
                               stroke=COLOR, stroke_width=SW, stroke_linecap='round'))


# ── 스타일 2: 방사형 레이 + 중심점 (Ex.24 계열) ────────────────
# 중심에서 8방향으로 뻗는 레이 + 중심점(DOT), 총 9개가 알파벳.

_RAY_ANGLES = {'N': -90, 'NE': -45, 'E': 0, 'SE': 45, 'S': 90, 'SW': 135, 'W': 180, 'NW': -135}
_RAY_NAMES = {
    'N': '위쪽 레이', 'NE': '오른쪽 위 레이', 'E': '오른쪽 레이', 'SE': '오른쪽 아래 레이',
    'S': '아래쪽 레이', 'SW': '왼쪽 아래 레이', 'W': '왼쪽 레이', 'NW': '왼쪽 위 레이',
    'DOT': '중심점',
}


def _render_radial(parent: ET.Element, ox: float, oy: float, elements: frozenset) -> None:
    cx, cy = ox + CELL_PX / 2, oy + CELL_PX / 2
    r = CELL_PX * 0.36
    for key in elements:
        if key == 'DOT':
            continue
        ang = math.radians(_RAY_ANGLES[key])
        x2, y2 = cx + r * math.cos(ang), cy + r * math.sin(ang)
        parent.append(svg_elem('line', x1=cx, y1=cy, x2=x2, y2=y2,
                               stroke=COLOR, stroke_width=SW, stroke_linecap='round'))
    if 'DOT' in elements:
        parent.append(svg_elem('circle', cx=cx, cy=cy, r=3.2, fill=COLOR))


# ── 스타일 3: 사각형 분할 (Ex.21 계열) ─────────────────────────
# 테두리 / 세로중앙선 / 가로중앙선 / 네 모서리 꺾쇠, 총 7개가 알파벳.

_SUB_NAMES = {
    'BORDER': '테두리', 'VMID': '세로 중앙선', 'HMID': '가로 중앙선',
    'T': '윗변', 'B': '아랫변', 'L': '왼쪽변', 'R': '오른쪽변',
}

# 서로 다른 원소끼리 좌표가 절대 겹치지 않도록(=한 원소의 선분이 다른 원소의
# 선분 일부와 같은 경로를 지나지 않도록) 정사각형을 4변 + 세로중앙선 + 가로중앙선,
# 총 6개의 서로 배타적인 선분으로만 구성한다. 예전에는 "테두리(정사각형 전체)"와
# "모서리 꺾쇠"를 따로 두었는데, 꺾쇠의 팔이 테두리 변의 일부와 완전히 같은 경로를
# 지나면서 겹쳐 그려져 그 구간만 두 번 겹쳐진(=더 굵어 보이는) 선으로 렌더링되는
# 문제가 있었다.
_SUB_COORDS: dict[str, Callable[[float, float, float, float], tuple[float, float, float, float]]] = {
    'T': lambda x0, y0, x1, y1: (x0, y0, x1, y0),
    'B': lambda x0, y0, x1, y1: (x0, y1, x1, y1),
    'L': lambda x0, y0, x1, y1: (x0, y0, x0, y1),
    'R': lambda x0, y0, x1, y1: (x1, y0, x1, y1),
    'VMID': lambda x0, y0, x1, y1: ((x0 + x1) / 2, y0, (x0 + x1) / 2, y1),
    'HMID': lambda x0, y0, x1, y1: (x0, (y0 + y1) / 2, x1, (y0 + y1) / 2),
}


def _render_subdivision(parent: ET.Element, ox: float, oy: float, elements: frozenset) -> None:
    x0, y0 = ox + CPAD, oy + CPAD
    x1, y1 = ox + CELL_PX - CPAD, oy + CELL_PX - CPAD
    for key in elements:
        lx1, ly1, lx2, ly2 = _SUB_COORDS[key](x0, y0, x1, y1)
        parent.append(svg_elem('line', x1=lx1, y1=ly1, x2=lx2, y2=ly2, stroke=COLOR, stroke_width=SW))


# ── 스타일 4: 흑백 비트맵 (Ex.31 계열) ─────────────────────────
# 3×3 서브그리드의 각 칸(9개)이 알파벳. 검은 칸 = 해당 원소가 켜짐.

_BITMAP_N = 3


def _render_bitmap(parent: ET.Element, ox: float, oy: float, elements: frozenset) -> None:
    pad = 14
    size = CELL_PX - 2 * pad
    step = size / _BITMAP_N
    for i in range(_BITMAP_N):
        for j in range(_BITMAP_N):
            x, y = ox + pad + j * step, oy + pad + i * step
            fill = COLOR if f'r{i}c{j}' in elements else '#ffffff'
            parent.append(svg_elem('rect', x=x, y=y, width=step, height=step,
                                   fill=fill, stroke='#999999', stroke_width=1))


def _bitmap_name(key: str) -> str:
    i, j = int(key[1]), int(key[3])
    return f'({i + 1}행,{j + 1}열)'


# ── 스타일 5: 점 패턴 AND (Ex.25 계열) ─────────────────────────
# 정사각형의 네 모서리(작은 검정 점) + 네 변 중점(큰 흰 원), 총 8개 위치가 알파벳.
# 크기/채움은 위치 "종류"(모서리 vs 변)로 고정되고, 칸마다 이 8개 중 일부만
# 표시된다(나머지는 아예 그리지 않음). 다른 스타일과 달리 결합 규칙이 XOR이
# 아니라 AND(교집합)다: 두 칸 모두에 있는 위치만 세 번째 칸에 남는다.

_DOT_CORNERS = {'TL', 'TR', 'BL', 'BR'}
_DOT_EDGES = {'T', 'B', 'L', 'R'}
_DOT_NAMES = {
    'TL': '좌상단 점', 'TR': '우상단 점', 'BL': '좌하단 점', 'BR': '우하단 점',
    'T': '윗변 점', 'B': '아랫변 점', 'L': '왼쪽변 점', 'R': '오른쪽변 점',
}


def _render_dots(parent: ET.Element, ox: float, oy: float, elements: frozenset) -> None:
    x0, y0 = ox + CPAD, oy + CPAD
    x1, y1 = ox + CELL_PX - CPAD, oy + CELL_PX - CPAD
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    coords = {'TL': (x0, y0), 'TR': (x1, y0), 'BL': (x0, y1), 'BR': (x1, y1),
             'T': (cx, y0), 'B': (cx, y1), 'L': (x0, cy), 'R': (x1, cy)}
    r_corner = (x1 - x0) * 0.06
    r_edge = (x1 - x0) * 0.11
    for key in elements:
        px, py = coords[key]
        if key in _DOT_CORNERS:
            parent.append(svg_elem('circle', cx=px, cy=py, r=r_corner, fill=COLOR))
        else:
            parent.append(svg_elem('circle', cx=px, cy=py, r=r_edge,
                                   fill='#ffffff', stroke=COLOR, stroke_width=SW * 0.8))


# ── 스타일 등록 ────────────────────────────────────────────

STYLES: dict[str, XorStyle] = {
    'line': XorStyle('line', ['T', 'B', 'L', 'R', 'D1', 'D2'], 2, 3,
                     _render_line_figure, lambda k: _LINE_NAMES[k]),
    'ray': XorStyle('ray', list(_RAY_ANGLES) + ['DOT'], 2, 4,
                    _render_radial, lambda k: _RAY_NAMES[k]),
    'subdivision': XorStyle('subdivision', ['T', 'B', 'L', 'R', 'VMID', 'HMID'], 1, 3,
                            _render_subdivision, lambda k: _SUB_NAMES[k]),
    'bitmap': XorStyle('bitmap', [f'r{i}c{j}' for i in range(_BITMAP_N) for j in range(_BITMAP_N)], 2, 4,
                       _render_bitmap, _bitmap_name),
    'dots': XorStyle('dots', list(_DOT_CORNERS) + list(_DOT_EDGES), 3, 6,
                     _render_dots, lambda k: _DOT_NAMES[k],
                     combine=lambda a, b: a & b, op_name='AND'),
}


# ── 칸 그리기 공통 ─────────────────────────────────────────

def _draw_cell(parent: ET.Element, ox: float, oy: float, elements: frozenset, style: XorStyle) -> None:
    parent.append(svg_elem('rect', x=ox, y=oy, width=CELL_PX, height=CELL_PX,
                           rx=4, fill='#ffffff', stroke='#cccccc', stroke_width=0.5))
    style.render(parent, ox, oy, elements)


def _draw_answer_placeholder(parent: ET.Element, ox: float, oy: float) -> None:
    parent.append(svg_elem('rect', x=ox, y=oy, width=CELL_PX, height=CELL_PX,
                           rx=4, fill='#f4f4f4', stroke='#cccccc', stroke_width=0.5))
    txt = ET.Element('text')
    txt.set('x', str(ox + CELL_PX / 2))
    txt.set('y', str(oy + CELL_PX / 2 + 9))
    txt.set('text-anchor', 'middle')
    txt.set('font-size', '28')
    txt.set('font-family', 'Arial, sans-serif')
    txt.set('fill', '#999999')
    txt.text = '?'
    parent.append(txt)


# ── 퍼즐 배치 생성 ─────────────────────────────────────────

RANDOM_PLACEMENTS: list[PlacementType] = ['x', 'y', 'ld', 'rd']  # 행/열/대각선 중 하나로 XOR 관계를 둔다


def _sample_cell(rng: random.Random, alphabet: list[str], min_n: int, max_n: int) -> frozenset:
    n = rng.randint(min_n, min(max_n, len(alphabet)))
    return frozenset(rng.sample(alphabet, n))


def generate_xor_layout(rng: random.Random, style: XorStyle
                        ) -> tuple[list[list[frozenset]], list[tuple[PlacementType, int, frozenset, frozenset, frozenset]]]:
    """
    3×3 칸을 겹침 없이 3등분하는 배치(행/열/대각선) 하나를 고르고, 그룹(pidx=0,1,2)마다
    임의의 원소 집합 a, b를 뽑아 시작 두 칸에 넣고 끝 칸에는 style.combine(a, b)를 넣는다.
    """
    placement = rng.choice(RANDOM_PLACEMENTS)
    cell_sets: list[list[frozenset]] = [[frozenset() for _ in range(3)] for _ in range(3)]
    groups: list[tuple[PlacementType, int, frozenset, frozenset, frozenset]] = []

    for pidx in range(3):
        a = b = c = None
        for _ in range(50):
            a = _sample_cell(rng, style.alphabet, style.min_count, style.max_count)
            b = _sample_cell(rng, style.alphabet, style.min_count, style.max_count)
            c = style.combine(a, b)
            if a != b and c:  # a==b거나 결과가 빈 집합이면 밋밋하니 가능하면 다시 뽑는다
                break

        cells = get_placed_cells(placement, pidx)
        (r0, c0), (r1, c1), (r2, c2) = cells
        cell_sets[r0][c0] = a
        cell_sets[r1][c1] = b
        cell_sets[r2][c2] = c
        groups.append((placement, pidx, a, b, c))

    return cell_sets, groups


# ── 보기(선택지) 생성 ──────────────────────────────────────
# 결합 규칙(XOR/AND)을 착각하기 쉬운 지점(합집합/교집합/대칭차/피연산자 하나만)을
# 그대로 오답 후보로 활용한다 — 실제 정답과 우연히 같아지는 후보는 seen 집합으로
# 자동으로 걸러지므로, 어떤 연산이 정답이든 나머지가 자연스러운 오답이 된다.

def _toggle_one(s: frozenset, alphabet: list[str], rng: random.Random) -> frozenset:
    new = set(s)
    if new and (rng.random() < 0.5 or len(new) >= len(alphabet)):
        new.discard(rng.choice(sorted(new)))
    else:
        candidates = [e for e in alphabet if e not in new]
        if candidates:
            new.add(rng.choice(candidates))
        elif new:
            new.discard(rng.choice(sorted(new)))
    return frozenset(new)


def generate_xor_choice_set(a: frozenset, b: frozenset, style: XorStyle, rng: random.Random
                            ) -> tuple[list[frozenset], int]:
    correct = style.combine(a, b)
    seen = {correct}
    distractors: list[frozenset] = []

    conceptual = [a | b, a & b, a ^ b, a, b]
    rng.shuffle(conceptual)
    for cand in conceptual:
        if len(distractors) >= 3:
            break
        if cand and cand not in seen:
            seen.add(cand)
            distractors.append(cand)

    attempts = 0
    while len(distractors) < 3 and attempts < 200:
        attempts += 1
        base = rng.choice([correct] + distractors)
        cand = _toggle_one(base, style.alphabet, rng)
        if cand and cand not in seen:
            seen.add(cand)
            distractors.append(cand)

    choices = [correct] + distractors
    order = list(range(4))
    rng.shuffle(order)
    return [choices[i] for i in order], order.index(0)


# ── 해설 생성 ──────────────────────────────────────────────

def explain_xor_puzzle(groups: list[tuple[PlacementType, int, frozenset, frozenset, frozenset]],
                       style: XorStyle) -> str:
    """칸 번호는 1~9, 왼쪽 위부터 가로로 읽는 순서(오른쪽 아래 '?' 칸이 9)."""
    def fmt(s: frozenset) -> str:
        return '+'.join(style.describe(e) for e in sorted(s)) if s else '(빈 칸)'

    lines = []
    for placement, pidx, a, b, c in groups:
        cells = get_placed_cells(placement, pidx)
        path = '→'.join(str(r * 3 + c + 1) for (r, c) in cells)
        lines.append(f"({path}: {fmt(a)}  {style.op_name}  {fmt(b)}  =  {fmt(c)})")
    return '\n'.join(lines)


# ── SVG 조립 (3×3 퍼즐 + 4지선다 보기) ───────────────────────

def generate_xor_puzzle_with_choices_svg(style_key: str, seed: int | None = None) -> tuple[str, int, str]:
    """
    지정한 스타일('line'/'ray'/'subdivision'/'bitmap')로, 행/열/대각선 중 하나를 골라
    그 줄의 첫 두 칸을 XOR한 결과가 세 번째 칸에 나타나는 3×3 퍼즐과 4지선다 보기를
    하나의 정사각형 SVG로 생성한다.

    Returns: (svg_string, correct_index, explanation)
    """
    style = STYLES[style_key]
    rng = random.Random(seed)
    cell_sets, groups = generate_xor_layout(rng, style)

    # (2,2)를 끝 칸으로 갖는 그룹을 찾는다 — 배치가 'x'/'y'면 항상 pidx=2 그룹이지만,
    # 대각선('ld'/'rd')에서는 pidx=0 또는 1 그룹이 (2,2)를 포함할 수 있다.
    placement = groups[0][0]
    owning_pidx = next(pidx for pidx in range(3) if get_placed_cells(placement, pidx)[2] == (2, 2))
    _, _, a, b, _ = groups[owning_pidx]
    choices, correct_index = generate_xor_choice_set(a, b, style, rng)

    grid_n = 4
    total = PUZZLE_PAD * 2 + CELL_PX * grid_n + GAP * (grid_n - 1) + BORDER * 2
    root = ET.Element('svg', {
        'xmlns': 'http://www.w3.org/2000/svg',
        'width': str(total),
        'height': str(total),
        'viewBox': f'0 0 {total} {total}',
    })
    root.append(svg_elem('rect',
        x=BORDER / 2, y=BORDER / 2,
        width=total - BORDER, height=total - BORDER,
        rx=8, fill='none', stroke=COLOR, stroke_width=BORDER))

    def cell_origin(col: int, row: int) -> tuple[float, float]:
        return (PUZZLE_PAD + BORDER + col * (CELL_PX + GAP),
                PUZZLE_PAD + BORDER + row * (CELL_PX + GAP))

    for r in range(3):
        for c in range(3):
            ox, oy = cell_origin(c, r)
            if r == 2 and c == 2:
                _draw_answer_placeholder(root, ox, oy)
            else:
                _draw_cell(root, ox, oy, cell_sets[r][c], style)

    for idx, elements in enumerate(choices):
        ox, oy = cell_origin(idx, 3)
        _draw_cell(root, ox, oy, elements, style)

    ET.indent(root, space='  ')
    svg = ET.tostring(root, encoding='unicode', xml_declaration=False)
    return svg, correct_index, explain_xor_puzzle(groups, style)


def generate_random_xor_puzzle_with_choices_svg(seed: int | None = None) -> tuple[str, int, str, str]:
    """스타일 4종 중 하나를 무작위로 골라 퍼즐을 생성한다. Returns: (svg, correct_index, explanation, style_key)"""
    rng = random.Random(seed)
    style_key = rng.choice(list(STYLES))
    sub_seed = rng.randint(0, 2 ** 31 - 1)
    svg, correct_index, explanation = generate_xor_puzzle_with_choices_svg(style_key, seed=sub_seed)
    return svg, correct_index, explanation, style_key


# ── 메인 ───────────────────────────────────────────────────

if __name__ == '__main__':
    import os

    out_dir = 'output'
    os.makedirs(out_dir, exist_ok=True)

    for key in STYLES:
        svg, correct_index, explanation = generate_xor_puzzle_with_choices_svg(key, seed=None)
        path = os.path.join(out_dir, f'xor_puzzle_{key}.svg')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(svg)
        print(f'✓ [{key}] 저장: {path}  (정답: {correct_index + 1}번째 보기)')
        print(explanation)
        print()
