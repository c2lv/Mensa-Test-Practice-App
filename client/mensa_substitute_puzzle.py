"""
멘사 퍼즐 생성기 (선분 치환형)

각 행이 하나의 독립된 규칙을 이루는 3×3 퍼즐이다.
  1칸: 직선 선분들로만 이루어진 도형 — "뼈대(skeleton)"
  2칸: 선분 하나를 어떤 모양으로 바꿔 그릴지 보여 주는 "견본(stroke style)"
  3칸: 1칸 뼈대의 모든 직선 선분을 2칸의 견본 모양으로 치환한 결과
  예) 마름모(직선 4변) + 바깥으로 휜 호 → 네 변이 모두 바깥으로 휜 꽃 모양

행마다 뼈대와 견본을 따로 뽑기 때문에 조합만으로 랜덤 생성이 된다.
오른쪽 아래(3행 3칸)가 정답 칸이다.

렌더링 저수준 유틸(svg_elem, 색상/치수 상수)과 4×4 캔버스 배치는
mensa_puzzle.py / 다른 생성기들의 것을 그대로 따른다.
"""

import math
import random
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Callable

from mensa_puzzle import (
    COLOR,
    CELL_PX,
    GAP,
    BORDER,
    PUZZLE_PAD,
    PlacementType,
    svg_elem,
    get_placed_cells,
)

Point = tuple[float, float]
Segment = tuple[Point, Point]

STROKE_W = 2.6

# 좌표계: 칸 중심이 (0,0)인 [-1,1]² 정규 좌표. SVG와 같이 y가 아래로 증가한다.


# ── 뼈대(직선 도형) ────────────────────────────────────────

@dataclass(frozen=True)
class Skeleton:
    key: str
    name: str
    segments: tuple[Segment, ...]
    closed: bool  # 닫힌 다각형이면 "바깥쪽"이 정의되므로 휘는 방향을 무게중심 기준으로 잡는다


def _polygon(key: str, name: str, pts: list[Point]) -> Skeleton:
    segs = tuple((pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts)))
    return Skeleton(key, name, segs, True)


def _polyline(key: str, name: str, pts: list[Point]) -> Skeleton:
    segs = tuple((pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    return Skeleton(key, name, segs, False)


def _strokes(key: str, name: str, segs: list[Segment]) -> Skeleton:
    return Skeleton(key, name, tuple(segs), False)


SKELETONS: list[Skeleton] = [
    _polygon('diamond', '마름모', [(0, -0.95), (0.95, 0), (0, 0.95), (-0.95, 0)]),
    _polygon('thin_rhombus', '가늘고 긴 마름모', [(0, -0.98), (0.42, 0), (0, 0.98), (-0.42, 0)]),
    _polygon('square', '정사각형', [(-0.78, -0.78), (0.78, -0.78), (0.78, 0.78), (-0.78, 0.78)]),
    _polygon('triangle', '삼각형', [(0, -0.95), (0.88, 0.62), (-0.88, 0.62)]),
    _polygon('house', '오각형(집 모양)', [(0, -0.95), (0.8, -0.3), (0.8, 0.85), (-0.8, 0.85), (-0.8, -0.3)]),
    _polygon('hexagon', '육각형', [(0, -0.9), (0.78, -0.45), (0.78, 0.45), (0, 0.9), (-0.78, 0.45), (-0.78, -0.45)]),
    _polyline('zigzag_z', 'Z자 꺾은선', [(-0.8, -0.8), (0.8, -0.8), (-0.8, 0.8), (0.8, 0.8)]),
    _polyline('chevron', '꺾쇠', [(-0.7, -0.85), (0.7, 0), (-0.7, 0.85)]),
    _polyline('l_shape', 'ㄴ자 꺾은선', [(-0.7, -0.85), (-0.7, 0.75), (0.8, 0.75)]),
    _polyline('staircase', '계단 꺾은선', [(-0.85, 0.8), (-0.85, -0.1), (0.05, -0.1), (0.05, -0.9)]),
    _strokes('cross', '십자', [((0, -0.9), (0, 0.9)), ((-0.9, 0), (0.9, 0))]),
    _strokes('dagger', '십자가', [((0, -0.95), (0, 0.95)), ((-0.52, -0.42), (0.52, -0.42))]),
    _strokes('vee_bars', '나란한 두 선분', [((-0.5, -0.85), (-0.5, 0.85)), ((0.5, -0.85), (0.5, 0.85))]),
]

def rotate_skeleton(sk: Skeleton, deg: float) -> Skeleton:
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)

    def rot(p: Point) -> Point:
        return (p[0] * ca - p[1] * sa, p[0] * sa + p[1] * ca)

    segs = tuple((rot(p0), rot(p1)) for p0, p1 in sk.segments)
    return Skeleton(f'{sk.key}@{deg:g}', f'{sk.name}를 {deg:g}° 돌린 도형', segs, sk.closed)


# ── 선분이 휘는 방향(법선) ──────────────────────────────────

def _perp(dx: float, dy: float) -> Point:
    n = math.hypot(dx, dy) or 1.0
    return (dy / n, -dx / n)


def segment_normals(sk: Skeleton) -> list[Point]:
    """
    선분마다 "부풀어 오르는 쪽" 단위벡터. 닫힌 도형은 무게중심 반대쪽(=바깥쪽)으로
    잡아 모든 변이 같은 방향으로 휘게 하고(꽃 모양 / 오목한 별 모양), 열린 도형은
    진행 방향의 왼쪽으로 일관되게 잡는다.
    """
    normals: list[Point] = []
    if sk.closed:
        pts = [p for seg in sk.segments for p in seg]
        gx = sum(p[0] for p in pts) / len(pts)
        gy = sum(p[1] for p in pts) / len(pts)
    for (x0, y0), (x1, y1) in sk.segments:
        nx, ny = _perp(x1 - x0, y1 - y0)
        if sk.closed:
            mx, my = (x0 + x1) / 2 - gx, (y0 + y1) / 2 - gy
            if nx * mx + ny * my < 0:
                nx, ny = -nx, -ny
        normals.append((nx, ny))
    return normals


# ── 선 스타일(견본) ────────────────────────────────────────

@dataclass(frozen=True)
class StrokeStyle:
    key: str
    name: str
    # p0, p1, 법선, 안쪽으로 부풀 수 있는 최대 거리 → SVG path의 d
    render: Callable[[Point, Point, Point, float], str]


def _fmt(p: Point) -> str:
    return f'{p[0]:.2f},{p[1]:.2f}'


def _lerp(p0: Point, p1: Point, t: float) -> Point:
    return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)


def _off(p: Point, n: Point, k: float) -> Point:
    return (p[0] + n[0] * k, p[1] + n[1] * k)


def _bulge(amp: float, seg_len: float, k: int, inward_limit: float) -> float:
    """
    부푸는 정도는 토막 길이에 비례한다. 다만 닫힌 도형에서 "안쪽(무게중심 쪽)"으로
    부풀 때는 도형을 뚫고 반대편으로 넘어가 버리므로 inward_limit으로 잘라 낸다.
    (가늘고 긴 마름모처럼 폭이 좁은 도형에서 특히 중요하다.)
    """
    b = amp * seg_len / k
    return max(b, -inward_limit) if b < 0 else b


def _bezier_chain(p0: Point, p1: Point, n: Point, inward_limit: float, amps: list[float]) -> str:
    """
    선분을 len(amps)등분하고 각 토막을 amps[i]만큼 법선 방향으로 부풀린 3차 베지에로
    잇는다. amps 부호가 번갈아 바뀌면 S자·물결, 같으면 한쪽으로만 부푼 호가 된다.
    """
    length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    k = len(amps)
    d = [f'M {_fmt(p0)}']
    for i, amp in enumerate(amps):
        q0, q1 = _lerp(p0, p1, i / k), _lerp(p0, p1, (i + 1) / k)
        bulge = _bulge(amp, length, k, inward_limit)
        c1 = _off(_lerp(q0, q1, 1 / 3), n, bulge)
        c2 = _off(_lerp(q0, q1, 2 / 3), n, bulge)
        d.append(f'C {_fmt(c1)} {_fmt(c2)} {_fmt(q1)}')
    return ' '.join(d)


def _zigzag(p0: Point, p1: Point, n: Point, inward_limit: float,
            kinks: int = 3, amp: float = 0.16) -> str:
    length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    pts = [p0]
    for i in range(1, kinks + 1):
        sign = 1 if i % 2 else -1
        pts.append(_off(_lerp(p0, p1, i / (kinks + 1)), n, _bulge(sign * amp, length, 1, inward_limit)))
    pts.append(p1)
    return 'M ' + ' L '.join(_fmt(p) for p in pts)


def _chain_style(key: str, name: str, amps: list[float]) -> StrokeStyle:
    return StrokeStyle(key, name,
                       lambda a, b, n, lim, _amps=amps: _bezier_chain(a, b, n, lim, _amps))


STRAIGHT = StrokeStyle('straight', '직선', lambda a, b, n, lim: f'M {_fmt(a)} L {_fmt(b)}')

# 견본으로 쓸 수 있는 스타일 — 직선은 치환해도 그대로라 문제가 되지 않으므로 제외한다.
STYLES: list[StrokeStyle] = [
    _chain_style('bow_out', '바깥으로 휜 호', [0.50]),
    _chain_style('bow_in', '안으로 휜 호', [-0.50]),
    _chain_style('s_curve', 'S자 곡선', [0.62, -0.62]),
    _chain_style('s_curve_rev', '뒤집힌 S자 곡선', [-0.62, 0.62]),
    _chain_style('double_bow', '한쪽으로 부푼 두 개의 혹', [0.66, 0.66]),
    _chain_style('wave3', '물결(혹 세 개)', [0.72, -0.72, 0.72]),
    StrokeStyle('zigzag', '지그재그', _zigzag),
]

# 서로 좌우 대칭이라 같은 뼈대에 걸면 헷갈릴 수 있는 짝 — 한 문제에 함께 쓰지 않는다.
MIRROR_PAIRS = [{'bow_out', 'bow_in'}, {'s_curve', 's_curve_rev'}]


# ── 도형 그리기 ────────────────────────────────────────────

@dataclass(frozen=True)
class Figure:
    """정답/보기 하나 = (뼈대, 선 스타일) 한 쌍."""
    skeleton: Skeleton
    style: StrokeStyle


def _inward_limits(sk: Skeleton, scale: float) -> list[float]:
    """선분마다 안쪽으로 부풀 수 있는 한계 — 무게중심까지 거리의 절반 남짓."""
    if not sk.closed:
        return [math.inf] * len(sk.segments)
    pts = [p for seg in sk.segments for p in seg]
    gx = sum(p[0] for p in pts) / len(pts)
    gy = sum(p[1] for p in pts) / len(pts)
    limits = []
    for (x0, y0), (x1, y1) in sk.segments:
        d = math.hypot((x0 + x1) / 2 - gx, (y0 + y1) / 2 - gy)
        limits.append(0.55 * d * scale)
    return limits


def figure_path_data(fig: Figure, cx: float, cy: float, scale: float) -> list[str]:
    normals = segment_normals(fig.skeleton)
    limits = _inward_limits(fig.skeleton, scale)
    out = []
    for (a, b), n, lim in zip(fig.skeleton.segments, normals, limits):
        p0 = (cx + a[0] * scale, cy + a[1] * scale)
        p1 = (cx + b[0] * scale, cy + b[1] * scale)
        out.append(fig.style.render(p0, p1, n, lim))
    return out


# ── 칸에 꽉 차게 맞추기 ────────────────────────────────────
# 치환된 도형은 원래 뼈대보다 부풀거나 오므라들어서 크기가 제각각이 된다. 그리기 전에
# 실제 경로의 바운딩 박스를 재서 칸 안에 꽉 차되 넘치지는 않도록 다시 맞춘다.

def _cubic_at(p0: Point, c1: Point, c2: Point, p1: Point, t: float) -> Point:
    u = 1 - t
    a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
    return (a * p0[0] + b * c1[0] + c * c2[0] + d * p1[0],
            a * p0[1] + b * c1[1] + c * c2[1] + d * p1[1])


def _flatten(d: str, steps: int = 12) -> list[Point]:
    """직접 만든 path(d)만 다루므로 M/L/C 세 명령만 해석하면 된다."""
    tok = d.replace(',', ' ').split()
    pts: list[Point] = []
    cur: Point = (0.0, 0.0)
    i = 0
    while i < len(tok):
        cmd, i = tok[i], i + 1
        if cmd in ('M', 'L'):
            cur = (float(tok[i]), float(tok[i + 1]))
            i += 2
            pts.append(cur)
        elif cmd == 'C':
            c1 = (float(tok[i]), float(tok[i + 1]))
            c2 = (float(tok[i + 2]), float(tok[i + 3]))
            end = (float(tok[i + 4]), float(tok[i + 5]))
            i += 6
            pts.extend(_cubic_at(cur, c1, c2, end, s / steps) for s in range(1, steps + 1))
            cur = end
    return pts


def fit_params(fig: Figure, cx: float, cy: float, box: float) -> tuple[float, float, float]:
    """도형을 한 변 box인 정사각형 안에 가운데 맞춰 넣는 (중심x, 중심y, 배율)."""
    pts = [p for d in figure_path_data(fig, 0.0, 0.0, 1.0) for p in _flatten(d)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    scale = box / max(w, h, 1e-6)
    bcx, bcy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    return (cx - bcx * scale, cy - bcy * scale, scale)


def draw_figure(parent: ET.Element, fig: Figure, cx: float, cy: float, box: float) -> None:
    fcx, fcy, scale = fit_params(fig, cx, cy, box)
    for d in figure_path_data(fig, fcx, fcy, scale):
        parent.append(svg_elem('path', d=d, fill='none', stroke=COLOR, stroke_width=STROKE_W,
                               stroke_linecap='round', stroke_linejoin='round'))


def signature(fig: Figure) -> str:
    """보기 중복 제거용 — 실제로 그려지는 경로가 같으면 같은 보기로 본다."""
    return '|'.join(figure_path_data(fig, *fit_params(fig, 0.0, 0.0, 100.0)))


# 2칸에 놓이는 견본: 세로 선분 하나를 해당 스타일로 그린 것
SPECIMEN_SKELETON = _strokes('specimen', '견본 선분', [((0, -0.82), (0, 0.82))])


def specimen(style: StrokeStyle) -> Figure:
    return Figure(SPECIMEN_SKELETON, style)


# ── 퍼즐 생성 ──────────────────────────────────────────────

RANDOM_PLACEMENTS: list[PlacementType] = ['x', 'y']  # 'x'=행 방향(→), 'y'=열 방향(↓)

PLACEMENT_NAMES = {'x': '행', 'y': '열'}
PLACEMENT_ORDER = {'x': '왼쪽 → 가운데 → 오른쪽', 'y': '위 → 가운데 → 아래'}


@dataclass
class SubstitutionPuzzle:
    placement: PlacementType                    # 치환 관계를 행으로 둘지 열로 둘지
    groups: list[tuple[Skeleton, StrokeStyle]]  # pidx 0,1,2 각각의 (뼈대, 견본 스타일)

    def grid(self) -> list[list[Figure]]:
        """placement에 따라 3칸 묶음을 가로/세로로 눕혀 3×3 판을 채운다."""
        cells: list[list[Figure | None]] = [[None] * 3 for _ in range(3)]
        for pidx, (sk, st) in enumerate(self.groups):
            (r0, c0), (r1, c1), (r2, c2) = get_placed_cells(self.placement, pidx)
            cells[r0][c0] = Figure(sk, STRAIGHT)  # 1칸: 직선 뼈대
            cells[r1][c1] = specimen(st)          # 2칸: 견본 선분
            cells[r2][c2] = Figure(sk, st)        # 3칸: 치환 결과
        return cells  # type: ignore[return-value]

    def cell(self, r: int, c: int) -> Figure:
        return self.grid()[r][c]

    def group_cells(self, pidx: int) -> list[Figure]:
        grid = self.grid()
        return [grid[r][c] for r, c in get_placed_cells(self.placement, pidx)]

    @property
    def answer(self) -> Figure:
        # 'x'/'y' 어느 쪽이든 pidx=2 묶음의 마지막 칸이 오른쪽 아래 (2,2)다
        return self.group_cells(2)[2]


def _is_good(puz: SubstitutionPuzzle) -> bool:
    skeletons = [sk.key for sk, _ in puz.groups]
    styles = [st.key for _, st in puz.groups]
    if len(set(skeletons)) != 3 or len(set(styles)) != 3:
        return False
    if any(len(pair & set(styles)) == 2 for pair in MIRROR_PAIRS):
        return False                                   # 좌우 대칭인 두 스타일이 한 문제에 같이 나오면 헷갈린다
    if not puz.groups[2][0].closed:
        # 정답 묶음의 뼈대는 닫힌 다각형으로 제한한다. 열린 꺾은선을 곡선으로 치환하면
        # 결과가 그냥 구불구불한 선이 되어 보기 네 개가 서로 구분되지 않는다.
        return False

    triples = [puz.group_cells(p) for p in range(3)]
    # 세 묶음의 결과 도형과 견본이 서로 확실히 달라야 규칙이 묶음마다 따로 읽힌다
    if len({signature(t[2]) for t in triples}) != 3:
        return False
    if len({signature(t[1]) for t in triples}) != 3:
        return False
    # 치환 결과가 원래 뼈대와 구분되지 않으면(사실상 없지만) 문제가 성립하지 않는다
    return all(signature(t[0]) != signature(t[2]) for t in triples)


def generate_substitution_puzzle(rng: random.Random) -> SubstitutionPuzzle:
    for _ in range(500):
        puz = SubstitutionPuzzle(placement=rng.choice(RANDOM_PLACEMENTS),
                                 groups=list(zip(rng.sample(SKELETONS, 3), rng.sample(STYLES, 3))))
        if _is_good(puz):
            return puz
    return puz


# ── 보기(선택지) 생성 ──────────────────────────────────────
# 오답은 "치환을 잘못 읽었을 때 나오는 답"으로 만든다 — 다른 줄의 견본을 갖다 쓰거나,
# 치환을 안 했거나, 뼈대 자체를 다른 것으로 착각했거나, 도형을 돌려 놓은 경우.

def _distractor_pool(puz: SubstitutionPuzzle, rng: random.Random) -> list[Figure]:
    sk, st = puz.groups[2]
    other_styles = [s for _, s in puz.groups[:2]]
    # 정답 스타일과 좌우 대칭인 짝은 오답에서 뺀다 — 정답과 "뒤집힌 방향" 하나로만
    # 갈리는 보기는 규칙을 알아도 찍기가 되어 버린다.
    twins = {k for pair in MIRROR_PAIRS if st.key in pair for k in pair}
    used = {x.key for _, x in puz.groups} | twins
    unused = [s for s in STYLES if s.key not in used]
    other_sks = [s for s, _ in puz.groups[:2]]
    turned = rotate_skeleton(sk, rng.choice([40, 45, 50, -40, -45]))

    pool = [
        Figure(sk, other_styles[0]),          # 첫째 줄 견본으로 치환
        Figure(sk, other_styles[1]),          # 둘째 줄 견본으로 치환
        Figure(sk, STRAIGHT),                 # 치환하지 않은 원래 뼈대
        Figure(turned, STRAIGHT),             # 뼈대를 돌려만 놓음
        Figure(turned, st),                   # 맞는 견본이지만 뼈대가 돌아가 있음
        Figure(other_sks[0], st),             # 다른 줄의 뼈대 + 맞는 견본
        Figure(other_sks[1], st),
    ]
    if unused:
        pool.append(Figure(sk, rng.choice(unused)))  # 어디에도 안 나온 견본으로 치환
    return pool


def generate_choice_set(puz: SubstitutionPuzzle, rng: random.Random,
                        n_choices: int = 4) -> tuple[list[Figure], int]:
    correct = puz.answer
    seen = {signature(correct)}
    distractors: list[Figure] = []

    pool = _distractor_pool(puz, rng)
    rng.shuffle(pool)
    for cand in pool:
        if len(distractors) >= n_choices - 1:
            break
        sig = signature(cand)
        if sig not in seen:
            seen.add(sig)
            distractors.append(cand)

    twins = {k for pair in MIRROR_PAIRS if correct.style.key in pair for k in pair} - {correct.style.key}
    safe_styles = [s for s in STYLES if s.key not in twins]
    attempts = 0
    while len(distractors) < n_choices - 1 and attempts < 200:
        attempts += 1
        cand = Figure(rng.choice(SKELETONS), rng.choice(safe_styles))
        sig = signature(cand)
        if sig not in seen:
            seen.add(sig)
            distractors.append(cand)

    choices = [correct] + distractors
    order = list(range(len(choices)))
    rng.shuffle(order)
    return [choices[i] for i in order], order.index(0)


# ── 해설 ───────────────────────────────────────────────────

def explain_substitution_puzzle(puz: SubstitutionPuzzle) -> str:
    unit = PLACEMENT_NAMES[puz.placement]
    lines = [
        f'규칙: 각 {unit}({PLACEMENT_ORDER[puz.placement]})에서 1칸 도형의 직선 선분이 '
        f'2칸의 견본 모양으로 하나씩 치환되어 3칸이 된다.',
        '',
    ]
    for pidx, (sk, st) in enumerate(puz.groups):
        lines.append(f'  {pidx + 1}{unit}: {sk.name}(선분 {len(sk.segments)}개)의 각 선분 → {st.name}')
    lines.append('')
    sk, st = puz.groups[2]
    lines.append(f'  정답 칸: {sk.name}의 선분 {len(sk.segments)}개를 모두 "{st.name}"으로 바꾼 도형')
    return '\n'.join(lines)


# ── 칸 그리기 공통 ─────────────────────────────────────────

FIG_PAD = 12          # 칸 안쪽 여백 — 도형은 칸보다 이만큼 작게 그린다
SPECIMEN_FIT = 0.58   # 2칸 견본은 "선분 하나"로 읽히도록 도형보다 작게 그린다


def _draw_cell(parent: ET.Element, ox: float, oy: float, fig: Figure | None,
               fit: float = 1.0) -> None:
    parent.append(svg_elem('rect', x=ox, y=oy, width=CELL_PX, height=CELL_PX,
                           rx=4, fill='#ffffff', stroke='#cccccc', stroke_width=0.5))
    if fig is not None:
        cx, cy = ox + CELL_PX / 2, oy + CELL_PX / 2
        draw_figure(parent, fig, cx, cy, (CELL_PX - FIG_PAD * 2 - STROKE_W) * fit)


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


# ── SVG 조립 (3×3 퍼즐 + 4지선다 보기) ───────────────────────

def generate_substitution_puzzle_svg(seed: int | None = None,
                                     puzzle: SubstitutionPuzzle | None = None
                                     ) -> tuple[str, int, str]:
    """
    행마다 (직선 도형 → 견본 곡선으로 치환 → 결과)가 성립하는 3×3 퍼즐과 4지선다
    보기를 하나의 정사각형 SVG로 생성한다.
    puzzle을 주면 뼈대·견본을 새로 뽑지 않고 그대로 사용한다(특정 문제 재현용).

    Returns: (svg_string, correct_index, explanation)
    """
    rng = random.Random(seed)
    puz = puzzle if puzzle is not None else generate_substitution_puzzle(rng)
    choices, correct_index = generate_choice_set(puz, rng)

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

    grid = puz.grid()
    for r in range(3):
        for c in range(3):
            ox, oy = cell_origin(c, r)
            if r == 2 and c == 2:
                _draw_answer_placeholder(root, ox, oy)
            else:
                fig = grid[r][c]
                # 견본 칸은 행/열 어느 방향이든 위치가 달라지므로 도형 자체로 판별한다
                is_specimen = fig.skeleton is SPECIMEN_SKELETON
                _draw_cell(root, ox, oy, fig, fit=SPECIMEN_FIT if is_specimen else 1.0)

    for idx, fig in enumerate(choices):
        ox, oy = cell_origin(idx, 3)
        _draw_cell(root, ox, oy, fig)

    ET.indent(root, space='  ')
    svg = ET.tostring(root, encoding='unicode', xml_declaration=False)
    return svg, correct_index, explain_substitution_puzzle(puz)


# ── 메인 ───────────────────────────────────────────────────

if __name__ == '__main__':
    import os

    out_dir = 'output'
    os.makedirs(out_dir, exist_ok=True)

    svg, correct_index, explanation = generate_substitution_puzzle_svg()
    path = os.path.join(out_dir, 'substitute_puzzle_with_choices.svg')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(svg)
    print(f'✓ 선분 치환형 퍼즐+보기 SVG 저장: {path}  (정답: {correct_index + 1}번째 보기)')
    print()
    print(explanation)
