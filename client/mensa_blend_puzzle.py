"""
멘사 퍼즐 생성기 (도형 결합형)
한 행/열/대각선 안에서 도형이 "양 끝은 서로 다른 단일 도형, 가운데 칸은 두 도형이
겹쳐진 모양"으로 나타나는 3×3 퍼즐을 생성한다.
  예) 1칸: 원 / 2칸: 원+마름모 겹침 / 3칸: 마름모
렌더링 관련 저수준 유틸(svg_elem, 색상/치수 상수, 칸 배치 규칙, 회전 정규화)은
mensa_puzzle.py의 것을 그대로 재사용한다.
"""

import copy
import random
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from mensa_puzzle import (
    COLOR,
    SW,
    CELL_PX,
    GAP,
    BORDER,
    PUZZLE_PAD,
    PlacementType,
    ShapeType,
    svg_elem,
    get_placed_cells,
    _visual_rotation,
)

# ── 도형 종류 팔레트 ───────────────────────────────────────
# rect(0°)=정사각형, rect(45°)=마름모 처럼 회전으로 변형을 늘려 다섯 가지
# 뚜렷이 구분되는 아이콘을 만든다.

@dataclass(frozen=True)
class ShapeKind:
    type: ShapeType
    rotation: int
    key: str


SHAPE_KINDS: list[ShapeKind] = [
    ShapeKind('circle', 0, 'circle'),
    ShapeKind('rect', 0, 'square'),
    ShapeKind('rect', 45, 'diamond'),
    ShapeKind('triangle', 0, 'triangle_up'),
    ShapeKind('triangle', 180, 'triangle_down'),
]

KIND_NAMES_KR = {
    'circle': '원',
    'square': '정사각형',
    'diamond': '마름모',
    'triangle_up': '위쪽 삼각형',
    'triangle_down': '아래쪽 삼각형',
}

KIND_BY_KEY = {k.key: k for k in SHAPE_KINDS}

# 겹쳤을 때 시각적으로 "하나로 합쳐진 도형"처럼 자연스러워 보이는 쌍만 허용한다.
# 삼각형과 정사각형/마름모처럼 꼭짓점과 변이 서로 어긋나는 조합은 두 도형이 그냥
# 따로 겹쳐 있는 것처럼 지저분해 보여서 제외했다.
ALLOWED_PAIRS: list[frozenset[str]] = [
    frozenset({'circle', 'square'}),
    frozenset({'circle', 'diamond'}),
    frozenset({'square', 'diamond'}),
    frozenset({'circle', 'triangle_up'}),
    frozenset({'circle', 'triangle_down'}),
    frozenset({'triangle_up', 'triangle_down'}),
]

ROTATION_CANDIDATES = [0, 45, 90, 135, 180, 225, 270, 315]


@dataclass
class BlendGroup:
    placement: PlacementType
    pidx: int
    a: ShapeKind
    b: ShapeKind


# ── 도형 아이콘 렌더링 ─────────────────────────────────────

def _draw_shape_icon(parent: ET.Element, cx: float, cy: float, r: float, kind: ShapeKind) -> None:
    if kind.type == 'circle':
        el = svg_elem('circle', cx=cx, cy=cy, r=r, fill='none', stroke=COLOR, stroke_width=SW)
    elif kind.type == 'rect':
        el = svg_elem('rect', x=cx - r, y=cy - r, width=r * 2, height=r * 2,
                      fill='none', stroke=COLOR, stroke_width=SW)
    elif kind.type == 'triangle':
        pts = f"{cx},{cy - r} {cx + r * 0.866:.2f},{cy + r * 0.5:.2f} {cx - r * 0.866:.2f},{cy + r * 0.5:.2f}"
        el = svg_elem('polygon', points=pts, fill='none', stroke=COLOR, stroke_width=SW)
    else:
        return
    if kind.rotation:
        el.set('transform', f'rotate({kind.rotation} {cx} {cy})')
    parent.append(el)


def _draw_cell(parent: ET.Element, ox: float, oy: float, shapes: list[ShapeKind]) -> None:
    parent.append(svg_elem('rect', x=ox, y=oy, width=CELL_PX, height=CELL_PX,
                           rx=4, fill='#ffffff', stroke='#cccccc', stroke_width=0.5))
    cx, cy = ox + CELL_PX / 2, oy + CELL_PX / 2
    r = CELL_PX * 0.32
    for kind in shapes:
        _draw_shape_icon(parent, cx, cy, r, kind)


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

RANDOM_PLACEMENTS: list[PlacementType] = ['x', 'y', 'ld', 'rd']


def generate_blend_layout(rng: random.Random) -> tuple[list[list[list[ShapeKind]]], list[BlendGroup]]:
    """
    3×3 칸을 겹침 없이 3등분하는 배치(행/열/대각선) 하나를 고르고, 그룹(pidx=0,1,2)마다
    서로 다른 도형 쌍(a, b)을 배정한다. 그룹 안에서는 시작 칸=a만, 가운데 칸=a+b 겹침,
    끝 칸=b만 나타난다. 같은 쌍이 두 그룹에서 반복되지 않도록 한다.
    """
    placement = rng.choice(RANDOM_PLACEMENTS)
    cell_shapes: list[list[list[ShapeKind]]] = [[[] for _ in range(3)] for _ in range(3)]
    groups: list[BlendGroup] = []
    used_pairs: set[frozenset] = set()

    for pidx in range(3):
        pair_key = rng.choice([p for p in ALLOWED_PAIRS if p not in used_pairs])
        used_pairs.add(pair_key)
        a, b = (KIND_BY_KEY[k] for k in rng.sample(sorted(pair_key), 2))

        cells = get_placed_cells(placement, pidx)
        (r0, c0), (r1, c1), (r2, c2) = cells
        cell_shapes[r0][c0] = [a]
        cell_shapes[r1][c1] = [a, b]
        cell_shapes[r2][c2] = [b]
        groups.append(BlendGroup(placement=placement, pidx=pidx, a=a, b=b))

    return cell_shapes, groups


# ── 보기(선택지) 생성 ──────────────────────────────────────

def _sig(shapes: list[ShapeKind]) -> tuple:
    return tuple(sorted((s.type, _visual_rotation(s.type, s.rotation)) for s in shapes))


def _mutate_single_swap(correct: list[ShapeKind], rng: random.Random) -> list[ShapeKind] | None:
    if len(correct) != 1:
        return None
    other = [k for k in SHAPE_KINDS if k.key != correct[0].key]
    return [rng.choice(other)]


def _mutate_add_wrong_partner(correct: list[ShapeKind], rng: random.Random) -> list[ShapeKind] | None:
    if len(correct) != 1:
        return None
    base = correct[0].key
    partners = [k for k in KIND_BY_KEY if k != base and frozenset({base, k}) in ALLOWED_PAIRS]
    if not partners:
        return None
    return [correct[0], KIND_BY_KEY[rng.choice(partners)]]


def _mutate_drop_partner(correct: list[ShapeKind], rng: random.Random) -> list[ShapeKind] | None:
    if len(correct) != 2:
        return None
    return [rng.choice(correct)]


def _mutate_rotation(correct: list[ShapeKind], rng: random.Random) -> list[ShapeKind] | None:
    new = copy.deepcopy(correct)
    idx = rng.randrange(len(new))
    kind = new[idx]
    candidates = [r for r in ROTATION_CANDIDATES if r != kind.rotation]
    new[idx] = ShapeKind(kind.type, rng.choice(candidates), kind.key)
    return new


def generate_blend_choice_set(correct: list[ShapeKind], rng: random.Random
                              ) -> tuple[list[list[ShapeKind]], int]:
    """
    정답 칸(끝 칸이므로 항상 도형 1개) 기준으로 그럴듯한 오답 3개를 만든다.
    오답은 도형 하나만 바꾸거나(다른 단일 도형 / 엉뚱한 도형과 결합 / 회전만 다름)
    정답과 시각적으로 겹치지 않도록 _sig로 중복을 거른다.
    """
    mutators = [_mutate_single_swap, _mutate_rotation, _mutate_add_wrong_partner] if len(correct) == 1 \
        else [_mutate_drop_partner, _mutate_rotation]

    seen = {_sig(correct)}
    distractors: list[list[ShapeKind]] = []
    attempts = 0
    while len(distractors) < 3 and attempts < 200:
        attempts += 1
        cand = rng.choice(mutators)(correct, rng)
        if cand is None:
            continue
        sig = _sig(cand)
        if sig in seen:
            continue
        seen.add(sig)
        distractors.append(cand)

    while len(distractors) < 3:
        cand = [rng.choice(SHAPE_KINDS)]
        sig = _sig(cand)
        if sig in seen:
            continue
        seen.add(sig)
        distractors.append(cand)

    choices = [correct] + distractors
    order = list(range(4))
    rng.shuffle(order)
    return [choices[i] for i in order], order.index(0)


# ── 해설 생성 ──────────────────────────────────────────────

def explain_blend_puzzle(groups: list[BlendGroup]) -> str:
    """칸 번호는 1~9, 왼쪽 위부터 가로로 읽는 순서(오른쪽 아래 '?' 칸이 9)."""
    lines = []
    for g in groups:
        cells = get_placed_cells(g.placement, g.pidx)
        path = '→'.join(str(r * 3 + c + 1) for (r, c) in cells)
        an, bn = KIND_NAMES_KR[g.a.key], KIND_NAMES_KR[g.b.key]
        lines.append(f"({path}: {an} → {an}+{bn} 겹침 → {bn})")
    return '\n'.join(lines)


# ── SVG 조립 (3×3 퍼즐 + 4지선다 보기) ───────────────────────

def generate_blend_puzzle_with_choices_svg(seed: int | None = None) -> tuple[str, int, str]:
    """
    호출할 때마다 배치(행/열/대각선)와 도형 쌍은 무작위이지만 "양 끝 단일 도형 +
    가운데 겹침"이라는 규칙은 항상 보존되는 3×3 퍼즐과 4지선다 보기를 하나의
    정사각형 SVG로 생성한다.

    Returns: (svg_string, correct_index, explanation)
    """
    rng = random.Random(seed)
    cell_shapes, groups = generate_blend_layout(rng)
    correct = cell_shapes[2][2]
    choices, correct_index = generate_blend_choice_set(correct, rng)

    grid_n = 4  # 3×3 퍼즐 + 보기 4칸을 정사각형 캔버스 하나에 담기 위한 기준 격자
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
                _draw_cell(root, ox, oy, cell_shapes[r][c])

    for idx, shapes in enumerate(choices):
        ox, oy = cell_origin(idx, 3)
        _draw_cell(root, ox, oy, shapes)

    ET.indent(root, space='  ')
    svg = ET.tostring(root, encoding='unicode', xml_declaration=False)
    return svg, correct_index, explain_blend_puzzle(groups)


# ── 메인 ───────────────────────────────────────────────────

if __name__ == '__main__':
    import os

    out_dir = 'output'
    os.makedirs(out_dir, exist_ok=True)

    quiz_svg, correct_index, explanation = generate_blend_puzzle_with_choices_svg()
    quiz_path = os.path.join(out_dir, 'blend_puzzle_with_choices.svg')
    with open(quiz_path, 'w', encoding='utf-8') as f:
        f.write(quiz_svg)
    print(f'✓ 결합형 퍼즐+보기 SVG 저장: {quiz_path}  (정답: {correct_index + 1}번째 보기)')
    print('\n[해설] 칸 번호는 1~9, 왼쪽 위부터 가로로 읽는 순서(오른쪽 아래 "?" 칸이 9):')
    print(explanation)
