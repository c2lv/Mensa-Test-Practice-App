"""속성 모델: 셀 = 시각 속성 딕셔너리, 규칙 = {속성: 방향}.

예: {"shape": "col", "size": "row"} -> 모양은 열 안에서, 크기는 행 안에서 불변.

같은 속성에 두 방향을 동시에 걸 수는 없다(9칸이 전부 같아져 문제가 무의미해짐).
오버레이는 속성별로 방향을 나누는 방식으로 만든다.

strict 대각선은 모서리 셀이 라인에 혼자 있어 순수 불변으로는 답이 정해지지 않으므로
진행 규칙(count - 라인번호 = 상수)을 쓰는 count 속성에만 허용한다.
"""

import random

from ..common.lines import N_LINES, STRICT_DIRECTIONS, line_cells, line_index

SHAPES = ["circle", "square", "triangle", "cross", "diamond", "x"]
CLOSED_SHAPES = ["circle", "square", "triangle", "diamond"]  # 내부를 채울 수 있는 모양

ZONE_VALUES = [  # 가로선 위/아래 구역에 놓이는 모양 배열 (왼쪽부터 순서대로)
    ("square",), ("circle",),
    ("square", "circle"), ("circle", "square"),
    ("square", "square"), ("circle", "circle"),
]

ATTR_VALUES = {
    "size": ["small", "medium", "large"],
    "fill": ["outline", "gray", "hatch"],  # 검정 채움은 테두리 두께를 가려 빗금으로 대체
    "thickness": ["thin", "medium", "thick"],
    "count": list(range(2, 10)),
    "above": ZONE_VALUES,
    "below": ZONE_VALUES,
}

DEFAULTS = {
    "shape": "circle", "size": "medium", "fill": "outline",
    "thickness": "medium", "count": None, "above": None, "below": None,
}


def _value_pool(attr: str, rule: dict) -> list:
    """속성이 가질 수 있는 값 목록. fill 규칙이 있으면 채울 수 있는 모양만 쓴다."""
    if attr == "shape":
        return CLOSED_SHAPES if "fill" in rule else SHAPES
    return ATTR_VALUES[attr]


def _check_direction(attr: str, direction: str, pool: list) -> int:
    """(속성, 방향) 조합의 유효성을 확인하고 필요한 라인 수를 반환."""
    n = N_LINES[direction]
    if len(pool) < n:
        raise ValueError(
            f"attribute '{attr}' has {len(pool)} values but '{direction}' needs {n} lines"
        )
    if direction in STRICT_DIRECTIONS and attr != "count":
        raise ValueError(
            f"'{direction}' needs a progression attribute (count), not '{attr}': "
            "corner cells sit alone on their line, so pure invariance leaves the answer undetermined"
        )
    return n


def generate_grid(rule: dict[str, str], rng=random,
                  defaults: dict | None = None) -> list[list[dict]]:
    """각 속성이 자기 방향의 라인 안에서 불변인 3x3 그리드 생성.

    defaults: 규칙이 지배하지 않는 속성의 기본값 오버라이드
              (예: count 문제에서 그릴 단위를 사각형으로 지정).
    """
    line_values = {}
    for attr, direction in rule.items():
        pool = _value_pool(attr, rule)
        n = _check_direction(attr, direction, pool)
        if direction in STRICT_DIRECTIONS:
            start = rng.randrange(len(pool) - n + 1)  # 연속 증가 -> 진행으로 읽힘
            line_values[attr] = pool[start:start + n]
        else:
            line_values[attr] = rng.sample(pool, n)

    base = DEFAULTS | (defaults or {})
    return [
        [
            base | {attr: line_values[attr][line_index(direction, i, j)]
                    for attr, direction in rule.items()}
            for j in range(3)
        ]
        for i in range(3)
    ]


def satisfies(grid: list[list[dict]], rule: dict[str, str]) -> bool:
    """모든 (속성, 방향) 규칙이 성립하는가.

    strict 대각선은 불변이 아니라 진행 규칙: 값 - 라인번호가 모든 셀에서 같아야 한다.
    """
    for attr, direction in rule.items():
        if direction in STRICT_DIRECTIONS:
            deltas = {grid[i][j][attr] - line_index(direction, i, j)
                      for i in range(3) for j in range(3)}
            if len(deltas) > 1:
                return False
        else:
            for cells in line_cells(direction).values():
                if len({grid[i][j][attr] for i, j in cells}) > 1:
                    return False
    return True


def _would_be_valid(grid: list[list[dict]], rule: dict[str, str], candidate: dict) -> bool:
    """후보를 (2,2)에 넣어도 규칙이 성립하는가 (= 정답이 유일하지 않은가)."""
    test = [row[:] for row in grid]
    test[2] = test[2][:2] + [candidate]
    return satisfies(test, rule)


def make_choices(grid: list[list[dict]], rule: dict[str, str],
                 n_choices: int = 4, rng=random) -> tuple[list[dict], int]:
    """보기 목록과 정답 인덱스 반환.

    오답은 규칙이 지배하는 속성만 변형해 만든다. 지배받지 않는 속성만 바꾸면
    규칙을 그대로 만족해 정답이 둘이 되기 때문이다.
    변형 결과가 규칙을 만족하면 폐기하고 다시 뽑는다(답 유일성 보장).
    """
    correct = grid[2][2]
    governed = list(rule)
    seen = {tuple(sorted(correct.items()))}
    distractors: list[dict] = []
    for _ in range(200):
        if len(distractors) == n_choices - 1:
            break
        cand = dict(correct)
        for attr in rng.sample(governed, rng.randint(1, len(governed))):
            pool = [v for v in _value_pool(attr, rule) if v != correct[attr]]
            cand[attr] = rng.choice(pool)
        key = tuple(sorted(cand.items()))
        if key in seen:
            continue
        if _would_be_valid(grid, rule, cand):
            continue  # 정답이 둘이 되므로 폐기
        seen.add(key)
        distractors.append(cand)
    else:
        raise ValueError("failed to build enough distinct distractors")

    choices = distractors + [correct]
    rng.shuffle(choices)
    return choices, choices.index(correct)


def generate_puzzle(rule: dict[str, str], n_choices: int = 4, seed=None,
                    defaults: dict | None = None) -> dict:
    """문제 하나를 데이터로 생성. 렌더링은 render.py 담당."""
    rng = random.Random(seed)
    grid = generate_grid(rule, rng, defaults=defaults)
    choices, answer_index = make_choices(grid, rule, n_choices, rng)
    return {"rule": rule, "grid": grid, "choices": choices, "answer_index": answer_index}