"""
멘사 퍼즐 생성기 (행·열 머리 도형 겹침형)

1행과 1열을 "머리(header)"로 쓰고 (1,1)은 비워 두는 3×3 표 퍼즐이다.
본문 칸 (2,2)(2,3)(3,2)(3,3)은 같은 행의 머리 도형과 같은 열의 머리 도형을
겹쳐 놓은 결과이고, 오른쪽 아래 (3,3)이 정답 칸이다.

  - 열 머리(1행)  : 정사각형. 네 사분면(NW/NE/SE/SW)마다 채움이 정해진다.
  - 행 머리(1열)  : 마름모(정사각형에 내접). 마찬가지로 네 사분면 채움을 갖는다.
  - 본문 칸       : 정사각형 위에 마름모를 겹친 모양.
                    마름모 바깥 네 모서리 삼각형 = 열 머리의 채움(마름모에 가려지지
                    않은 부분이 그대로 보인다),
                    마름모 안쪽 네 사분면     = 행 머리 채움 ⊕ 열 머리 채움.

겹침 규칙(⊕)은 "패턴의 중첩"이다. 채움을 두 비트(점=1, 실선=2)로 보고 OR 하면
  빈칸 ⊕ X = X,  점 ⊕ 점 = 점,  실선 ⊕ 실선 = 실선,  실선 ⊕ 점 = 검정
이 되어 원본 문제의 "점 위에 실선이 겹치면 새까맣게 칠해진다"는 특수 규칙이
따로 예외를 두지 않고도 자연스럽게 나온다.

저수준 유틸(svg_elem, 선 색/두께)은 mensa_puzzle.py의 것을 재사용한다.
"""

import random
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from mensa_puzzle import COLOR, CELL_PX, GAP, BORDER, PUZZLE_PAD, svg_elem

# ── 채움 단계 ──────────────────────────────────────────────
# 비트 0 = 점무늬, 비트 1 = 가로 실선. 둘 다 켜지면(3) 검정.

WHITE, DOTS, LINES, BLACK = 0, 1, 2, 3

HEADER_FILLS = (WHITE, DOTS, LINES)  # 머리 도형에는 검정을 쓰지 않는다 — 검정은 겹침의 결과로만 등장

FILL_NAMES = {WHITE: '빈칸', DOTS: '점무늬', LINES: '가로줄무늬', BLACK: '검정'}
FILL_PAINT = {WHITE: '#ffffff', DOTS: 'url(#mx-dots)', LINES: 'url(#mx-lines)', BLACK: COLOR}

# 사분면 순서: 왼쪽 위, 오른쪽 위, 오른쪽 아래, 왼쪽 아래
NW, NE, SE, SW = 0, 1, 2, 3
QUAD_NAMES = ('왼쪽 위', '오른쪽 위', '오른쪽 아래', '왼쪽 아래')

Quad = tuple[int, int, int, int]


def overlay(a: int, b: int) -> int:
    """채움 두 개를 겹친다. 점(1)과 실선(2)이 만나면 검정(3)."""
    return a | b


def overlay_quads(a: Quad, b: Quad) -> Quad:
    return tuple(overlay(x, y) for x, y in zip(a, b))  # type: ignore[return-value]


# ── 칸 도형 ────────────────────────────────────────────────

@dataclass(frozen=True)
class CellFigure:
    """
    square  : 정사각형 부분의 사분면 채움. None이면 정사각형을 그리지 않는다.
    diamond : 내접 마름모의 사분면 채움. None이면 마름모를 그리지 않는다.
    둘 다 있으면 정사각형 채움은 마름모에 가려지지 않는 네 모서리 삼각형에만 보인다.
    """
    square: Quad | None
    diamond: Quad | None


def make_body_cell(row_head: Quad, col_head: Quad) -> CellFigure:
    return CellFigure(square=col_head, diamond=overlay_quads(row_head, col_head))


# ── 기하 (칸 안쪽 좌표 → 영역 폴리곤) ────────────────────────

def _pts(*xy: tuple[float, float]) -> str:
    return ' '.join(f'{x:.2f},{y:.2f}' for x, y in xy)


def _square_quads(x0: float, y0: float, x1: float, y1: float) -> tuple[str, str, str, str]:
    """마름모가 없을 때: 정사각형을 가로/세로 중앙선으로 4등분한 사각형 네 개."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    return (
        _pts((x0, y0), (mx, y0), (mx, my), (x0, my)),
        _pts((mx, y0), (x1, y0), (x1, my), (mx, my)),
        _pts((mx, my), (x1, my), (x1, y1), (mx, y1)),
        _pts((x0, my), (mx, my), (mx, y1), (x0, y1)),
    )


def _corner_triangles(x0: float, y0: float, x1: float, y1: float) -> tuple[str, str, str, str]:
    """마름모가 있을 때: 마름모 바깥에 남는 네 모서리 삼각형."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    return (
        _pts((x0, y0), (mx, y0), (x0, my)),
        _pts((mx, y0), (x1, y0), (x1, my)),
        _pts((x1, my), (x1, y1), (mx, y1)),
        _pts((x0, my), (mx, y1), (x0, y1)),
    )


def _diamond_triangles(x0: float, y0: float, x1: float, y1: float) -> tuple[str, str, str, str]:
    """마름모를 가로/세로 중앙선(=마름모의 두 대각선)으로 4등분한 직각삼각형 네 개."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    return (
        _pts((mx, y0), (mx, my), (x0, my)),
        _pts((mx, y0), (x1, my), (mx, my)),
        _pts((mx, my), (x1, my), (mx, y1)),
        _pts((x0, my), (mx, my), (mx, y1)),
    )


# ── 렌더링 ─────────────────────────────────────────────────

OUTLINE_SW = 2.6   # 도형 윤곽선 두께
DIVIDER_SW = 2.2   # 사분면 경계선 두께


def build_defs() -> ET.Element:
    """점무늬·가로줄무늬 채움 패턴 정의."""
    defs = ET.Element('defs')

    dots = svg_elem('pattern', id='mx-dots', patternUnits='userSpaceOnUse', width=7, height=7)
    dots.append(svg_elem('rect', x=0, y=0, width=7, height=7, fill='#ffffff'))  # 투명 방지용 바탕
    dots.append(svg_elem('circle', cx=3.5, cy=3.5, r=1.15, fill=COLOR))
    defs.append(dots)

    lines = svg_elem('pattern', id='mx-lines', patternUnits='userSpaceOnUse', width=6, height=6)
    lines.append(svg_elem('rect', x=0, y=0, width=6, height=6, fill='#ffffff'))
    lines.append(svg_elem('line', x1=0, y1=3, x2=6, y2=3, stroke=COLOR, stroke_width=1.5))
    defs.append(lines)

    return defs


def _needs_vertical_divider(q: Quad) -> bool:
    return q[NW] != q[NE] or q[SW] != q[SE]


def _needs_horizontal_divider(q: Quad) -> bool:
    return q[NW] != q[SW] or q[NE] != q[SE]


def _region_groups(x0: float, y0: float, x1: float, y1: float,
                   q: Quad, shape: str) -> list[tuple[str, int]]:
    """
    같은 채움이 맞닿는 사분면은 폴리곤 하나로 합쳐서 그린다. 경계선을 긋지 않는
    이음매에 안티앨리어싱 틈(가느다란 흰 줄)이 보이는 것을 막기 위해서다.
    반대로 채움이 다른 이음매에는 항상 경계선이 그어지므로 틈이 가려진다.
    shape는 'square' 또는 'diamond'.
    """
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if shape == 'square':
        whole = _pts((x0, y0), (x1, y0), (x1, y1), (x0, y1))
        top = _pts((x0, y0), (x1, y0), (x1, my), (x0, my))
        bottom = _pts((x0, my), (x1, my), (x1, y1), (x0, y1))
        left = _pts((x0, y0), (mx, y0), (mx, y1), (x0, y1))
        right = _pts((mx, y0), (x1, y0), (x1, y1), (mx, y1))
        quads = _square_quads(x0, y0, x1, y1)
    else:
        whole = _pts((mx, y0), (x1, my), (mx, y1), (x0, my))
        top = _pts((mx, y0), (x1, my), (x0, my))
        bottom = _pts((x0, my), (x1, my), (mx, y1))
        left = _pts((mx, y0), (mx, y1), (x0, my))
        right = _pts((mx, y0), (x1, my), (mx, y1))
        quads = _diamond_triangles(x0, y0, x1, y1)

    vertical, horizontal = _needs_vertical_divider(q), _needs_horizontal_divider(q)
    if not vertical and not horizontal:
        return [(whole, q[NW])]
    if not vertical:
        return [(top, q[NW]), (bottom, q[SW])]
    if not horizontal:
        return [(left, q[NW]), (right, q[NE])]
    return [(quads[i], q[i]) for i in range(4)]


def draw_figure(parent: ET.Element, ox: float, oy: float, size: float, fig: CellFigure) -> None:
    """
    사분면 경계선은 "양쪽 채움이 다를 때만" 긋는다. 그래서 위/아래만 다른 머리 도형은
    가로선 하나만 있는 깔끔한 반쪽 분할로, 사분면이 모두 다른 칸은 십자선으로 그려진다.
    """
    x0, y0, x1, y1 = ox, oy, ox + size, oy + size
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2

    # 1) 채움
    if fig.square is not None:
        if fig.diamond is not None:
            # 마름모에 가려지지 않는 네 모서리 삼각형 — 서로 맞닿지 않으므로 합칠 것이 없다
            regions = [(pts, fig.square[i]) for i, pts in enumerate(_corner_triangles(x0, y0, x1, y1))]
        else:
            regions = _region_groups(x0, y0, x1, y1, fig.square, 'square')
        for pts, fill in regions:
            parent.append(svg_elem('polygon', points=pts, fill=FILL_PAINT[fill], stroke='none'))
    if fig.diamond is not None:
        for pts, fill in _region_groups(x0, y0, x1, y1, fig.diamond, 'diamond'):
            parent.append(svg_elem('polygon', points=pts, fill=FILL_PAINT[fill], stroke='none'))

    # 2) 윤곽선
    if fig.square is not None:
        parent.append(svg_elem('rect', x=x0, y=y0, width=size, height=size,
                               fill='none', stroke=COLOR, stroke_width=OUTLINE_SW))
    if fig.diamond is not None:
        parent.append(svg_elem('polygon', points=_pts((mx, y0), (x1, my), (mx, y1), (x0, my)),
                               fill='none', stroke=COLOR, stroke_width=OUTLINE_SW))

    # 3) 사분면 경계선 — 마름모가 있으면 모서리 삼각형끼리는 맞닿지 않으므로 마름모 기준으로만 긋는다
    divider_src = fig.diamond if fig.diamond is not None else fig.square
    if divider_src is None:
        return
    # 마름모가 있으면 중앙선은 마름모 안쪽(N↔S, W↔E 꼭짓점)까지만 그어진다 — 좌표는 동일하다
    if _needs_vertical_divider(divider_src):
        parent.append(svg_elem('line', x1=mx, y1=y0, x2=mx, y2=y1,
                               stroke=COLOR, stroke_width=DIVIDER_SW))
    if _needs_horizontal_divider(divider_src):
        parent.append(svg_elem('line', x1=x0, y1=my, x2=x1, y2=my,
                               stroke=COLOR, stroke_width=DIVIDER_SW))


# ── 퍼즐 생성 ──────────────────────────────────────────────

@dataclass
class MatrixPuzzle:
    col_heads: list[Quad]  # 2열, 3열의 머리(정사각형)
    row_heads: list[Quad]  # 2행, 3행의 머리(마름모)

    def body(self, r: int, c: int) -> CellFigure:
        """r, c는 0 또는 1 (표의 2·3행 / 2·3열)."""
        return make_body_cell(self.row_heads[r], self.col_heads[c])

    @property
    def answer(self) -> CellFigure:
        return self.body(1, 1)


# 머리 도형의 사분면 채움 후보. 전부 같은 무늬(균일)부터 사분면이 다 다른 것까지 섞되,
# 십자로 쪼개진 패턴이 너무 자주 나오지 않도록 반쪽 분할에 무게를 둔다.
def _sample_header(rng: random.Random) -> Quad:
    style = rng.choices(('uniform', 'half_h', 'half_v', 'quarter'), weights=(2, 3, 3, 1))[0]
    if style == 'uniform':
        f = rng.choice([f for f in HEADER_FILLS if f != WHITE])
        return (f, f, f, f)
    if style == 'half_h':  # 위 / 아래
        a, b = rng.sample(HEADER_FILLS, 2)
        return (a, a, b, b)
    if style == 'half_v':  # 왼쪽 / 오른쪽
        a, b = rng.sample(HEADER_FILLS, 2)
        return (a, b, b, a)
    quads = [rng.choice(HEADER_FILLS) for _ in range(4)]
    return tuple(quads)  # type: ignore[return-value]


def _is_good(puz: MatrixPuzzle) -> bool:
    heads = puz.col_heads + puz.row_heads
    if any(all(f == WHITE for f in h) for h in heads):
        return False                                   # 완전히 빈 머리는 규칙을 못 보여준다
    if len(set(heads)) != 4:
        return False                                   # 머리 네 개는 서로 달라야 한다
    if sum(len(set(h)) > 1 for h in heads) < 2:
        return False                                   # 최소 두 개는 분할된 머리라야 밋밋하지 않다

    bodies = [puz.body(r, c) for r in range(2) for c in range(2)]
    if len(set(bodies)) != 4:
        return False                                   # 본문 네 칸이 서로 달라야 한다

    given = bodies[:3]                                 # (2,2)(2,3)(3,2) — 제시된 본문 칸
    if not any(BLACK in b.diamond for b in given):     # type: ignore[operator]
        return False                                   # 검정이 한 번도 안 보이면 겹침 규칙을 알 수 없다
    if all(BLACK in b.diamond for b in given):         # type: ignore[operator]
        return False                                   # 반대로 전부 검정이면 다른 조합을 못 배운다

    answer = puz.answer
    if len(set(answer.diamond + answer.square)) < 2:   # type: ignore[operator]
        return False                                   # 정답 칸이 한 가지 무늬로 꽉 차면 보기가 밋밋해진다
    return True


def generate_matrix_puzzle(rng: random.Random) -> MatrixPuzzle:
    for _ in range(500):
        puz = MatrixPuzzle(col_heads=[_sample_header(rng) for _ in range(2)],
                           row_heads=[_sample_header(rng) for _ in range(2)])
        if _is_good(puz):
            return puz
    return puz  # 제약을 못 맞춰도(사실상 발생하지 않음) 마지막 후보를 그대로 쓴다


# ── 보기(선택지) 생성 ──────────────────────────────────────
# 오답은 "규칙을 이렇게 착각했을 때 나오는 답"으로 만든다 — 겹침 대신 교집합,
# 검정 규칙을 빼먹음, 행/열 머리를 서로 바꿔 읽음, 엉뚱한 머리와 조합, 좌우/상하 반전 등.

def _flip_h(q: Quad) -> Quad:
    return (q[NE], q[NW], q[SW], q[SE])


def _flip_v(q: Quad) -> Quad:
    return (q[SW], q[SE], q[NE], q[NW])


def _flip_fig(fig: CellFigure, flip) -> CellFigure:
    return CellFigure(square=None if fig.square is None else flip(fig.square),
                      diamond=None if fig.diamond is None else flip(fig.diamond))


def _distractor_pool(puz: MatrixPuzzle, rng: random.Random) -> list[CellFigure]:
    row, col = puz.row_heads[1], puz.col_heads[1]
    other_row, other_col = puz.row_heads[0], puz.col_heads[0]
    correct = puz.answer

    def keep_one(a: int, b: int) -> int:
        merged = overlay(a, b)
        return (a if a else b) if merged == BLACK else merged

    return [
        # 겹침(OR) 대신 교집합(AND)으로 계산
        CellFigure(square=col, diamond=tuple(a & b for a, b in zip(row, col))),      # type: ignore[arg-type]
        # 실선+점을 검정으로 바꾸는 규칙을 놓침
        CellFigure(square=col, diamond=tuple(keep_one(a, b) for a, b in zip(row, col))),  # type: ignore[arg-type]
        # 마름모에 행 머리만 / 열 머리만 반영
        CellFigure(square=col, diamond=row),
        CellFigure(square=col, diamond=col),
        # 모서리를 행 머리에서 가져옴 (행/열 역할 혼동)
        CellFigure(square=row, diamond=correct.diamond),
        # 다른 행/열의 머리와 조합
        make_body_cell(other_row, col),
        CellFigure(square=other_col, diamond=overlay_quads(row, other_col)),
        # 좌우/상하 반전
        _flip_fig(correct, _flip_h),
        _flip_fig(correct, _flip_v),
        # 마름모 전체를 검정으로
        CellFigure(square=col, diamond=(BLACK, BLACK, BLACK, BLACK)),
    ]


def _tweak(fig: CellFigure, rng: random.Random) -> CellFigure:
    """마름모 사분면 하나의 채움만 다른 값으로 바꾼다."""
    if fig.diamond is None:
        return fig
    d = list(fig.diamond)
    q = rng.randrange(4)
    d[q] = rng.choice([f for f in (WHITE, DOTS, LINES, BLACK) if f != d[q]])
    return CellFigure(square=fig.square, diamond=tuple(d))  # type: ignore[arg-type]


def generate_choice_set(puz: MatrixPuzzle, rng: random.Random,
                        n_choices: int = 8) -> tuple[list[CellFigure], int]:
    correct = puz.answer
    seen = {correct}
    distractors: list[CellFigure] = []

    pool = _distractor_pool(puz, rng)
    rng.shuffle(pool)
    for cand in pool:
        if len(distractors) >= n_choices - 1:
            break
        if cand not in seen:
            seen.add(cand)
            distractors.append(cand)

    attempts = 0
    while len(distractors) < n_choices - 1 and attempts < 400:
        attempts += 1
        cand = _tweak(rng.choice([correct] + distractors), rng)
        if cand not in seen:
            seen.add(cand)
            distractors.append(cand)

    choices = [correct] + distractors
    order = list(range(len(choices)))
    rng.shuffle(order)
    return [choices[i] for i in order], order.index(0)


# ── 해설 ───────────────────────────────────────────────────

def describe_quad(q: Quad) -> str:
    if len(set(q)) == 1:
        return f'전체 {FILL_NAMES[q[0]]}'
    if q[NW] == q[NE] and q[SW] == q[SE]:
        return f'위 {FILL_NAMES[q[NW]]} / 아래 {FILL_NAMES[q[SW]]}'
    if q[NW] == q[SW] and q[NE] == q[SE]:
        return f'왼쪽 {FILL_NAMES[q[NW]]} / 오른쪽 {FILL_NAMES[q[NE]]}'
    return ' · '.join(f'{QUAD_NAMES[i]} {FILL_NAMES[q[i]]}' for i in range(4))


def explain_matrix_puzzle(puz: MatrixPuzzle) -> str:
    lines = [
        '규칙: 본문 칸 = (그 행의 마름모 머리) + (그 열의 정사각형 머리)를 겹친 모양.',
        '      마름모 바깥 네 모서리에는 열 머리의 무늬가 그대로 남고,',
        '      마름모 안쪽 사분면은 두 머리의 무늬가 겹친다.',
        '      빈칸+X=X, 점+점=점, 줄+줄=줄, 그리고 줄무늬와 점무늬가 겹치면 → 검정.',
        '',
    ]
    for i, h in enumerate(puz.col_heads):
        lines.append(f'  {i + 2}열 머리(정사각형): {describe_quad(h)}')
    for i, h in enumerate(puz.row_heads):
        lines.append(f'  {i + 2}행 머리(마름모)  : {describe_quad(h)}')
    lines.append('')
    lines.append(f'  정답 칸(3행 3열) 마름모 안쪽: {describe_quad(puz.answer.diamond)}')  # type: ignore[arg-type]
    lines.append(f'  정답 칸 네 모서리          : {describe_quad(puz.answer.square)}')   # type: ignore[arg-type]
    return '\n'.join(lines)


# ── 칸 그리기 공통 ─────────────────────────────────────────

FIG_PAD = 12  # 칸 안쪽 여백 — 도형은 칸보다 이만큼 작게 그린다


def _draw_cell(parent: ET.Element, ox: float, oy: float, fig: CellFigure | None) -> None:
    parent.append(svg_elem('rect', x=ox, y=oy, width=CELL_PX, height=CELL_PX,
                           rx=4, fill='#ffffff', stroke='#cccccc', stroke_width=0.5))
    if fig is not None:  # 왼쪽 위 머리 칸은 빈 칸으로 둔다
        draw_figure(parent, ox + FIG_PAD, oy + FIG_PAD, CELL_PX - FIG_PAD * 2, fig)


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

def generate_matrix_puzzle_svg(seed: int | None = None,
                               puzzle: MatrixPuzzle | None = None) -> tuple[str, int, str]:
    """
    1행·1열을 머리로 쓰고 본문 네 칸이 두 머리의 겹침으로 결정되는 3×3 퍼즐과
    4지선다 보기를 하나의 정사각형 SVG로 생성한다.
    puzzle을 주면 머리 도형을 새로 뽑지 않고 그대로 사용한다(특정 문제 재현용).

    Returns: (svg_string, correct_index, explanation)
    """
    rng = random.Random(seed)
    puz = puzzle if puzzle is not None else generate_matrix_puzzle(rng)
    choices, correct_index = generate_choice_set(puz, rng, 4)

    grid_n = 4  # 3×3 퍼즐 + 보기 4칸을 정사각형 캔버스 하나에 담기 위한 기준 격자
    total = PUZZLE_PAD * 2 + CELL_PX * grid_n + GAP * (grid_n - 1) + BORDER * 2
    root = ET.Element('svg', {
        'xmlns': 'http://www.w3.org/2000/svg',
        'width': str(total),
        'height': str(total),
        'viewBox': f'0 0 {total} {total}',
    })
    root.append(build_defs())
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
            elif r == 0 and c == 0:
                _draw_cell(root, ox, oy, None)
            elif r == 0:
                _draw_cell(root, ox, oy, CellFigure(square=puz.col_heads[c - 1], diamond=None))
            elif c == 0:
                _draw_cell(root, ox, oy, CellFigure(square=None, diamond=puz.row_heads[r - 1]))
            else:
                _draw_cell(root, ox, oy, puz.body(r - 1, c - 1))

    for idx, fig in enumerate(choices):
        ox, oy = cell_origin(idx, 3)
        _draw_cell(root, ox, oy, fig)

    ET.indent(root, space='  ')
    svg = ET.tostring(root, encoding='unicode', xml_declaration=False)
    return svg, correct_index, explain_matrix_puzzle(puz)


# ── 메인 ───────────────────────────────────────────────────

if __name__ == '__main__':
    import os

    out_dir = 'output'
    os.makedirs(out_dir, exist_ok=True)

    svg, correct_index, explanation = generate_matrix_puzzle_svg()
    path = os.path.join(out_dir, 'matrix_puzzle_with_choices.svg')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(svg)
    print(f'✓ 행·열 머리 겹침형 퍼즐+보기 SVG 저장: {path}  (정답: {correct_index + 1}번째 보기)')
    print()
    print(explanation)
