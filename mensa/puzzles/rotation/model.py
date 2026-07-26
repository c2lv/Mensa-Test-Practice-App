"""회전 모델: 셀 = {glyph, angle, 부가 속성…}, 규칙 = {속성: 사양}.

사양은 두 가지:
- ("invariant", 방향): 값이 그 방향의 라인 안에서 불변 (행내불변과 같은 개념)
- ("progress", 방향, 스텝 후보): 방향을 따라 한 칸 갈 때마다 값이 스텝만큼 증가.
  angle은 mod 360, marker는 mod 3으로 순환한다. 스텝은 후보 중 시드로 하나 고른다.

glyph(그릴 도형)는 문제 전체에서 하나로 고정된다. 회전 문제의 관심사는
방향(angle)과 부가 속성(marker 위치, tail 장식, fill 채움 등)의 규칙이다.

angle은 45° 단위. hammer는 180° 회전 대칭이라(0°와 180°가 똑같이 보임)
각도 풀을 0~135°로 제한해 시각적으로 같은 보기가 생기는 것을 원천 차단한다.
"""

import random

from ..common.lines import line_cells, line_index

DEFAULT_ANGLES = list(range(0, 360, 45))
GLYPH_ANGLES = {"hammer": [0, 45, 90, 135]}  # 180° 대칭 글리프는 절반만 사용

ATTR_VALUES = {
    "marker": [0, 1, 2],                # hammer: 블록 위치 (한쪽 끝/중간/반대쪽 끝)
    "tail": ["plain", "barred", "forked"],  # arrow: 꼬리 장식
    "fill_side": ["left", "right"],     # dart: 칠하는 반쪽
    "count": [1, 2, 3, 4],              # chevron: 점 개수
    "fill": ["outline", "black", "hatch_v", "hatch_h"],  # umbrella: 갓 채움
}
PROGRESS_MOD = {"angle": 360, "marker": 3}


def _pool(attr: str, glyph: str) -> list:
    if attr == "angle":
        return GLYPH_ANGLES.get(glyph, DEFAULT_ANGLES)
    return ATTR_VALUES[attr]


def _progress_index(direction: str, i: int, j: int) -> int:
    """라인 위 진행 위치: row는 열 번호, 나머지 방향은 행 번호."""
    return j if direction == "row" else i


def _resolve_steps(rule: dict, rng) -> dict:
    """progress 사양의 스텝 후보 중 하나를 골라 확정된 규칙으로 만든다."""
    out = {}
    for attr, spec in rule.items():
        if spec[0] == "progress":
            _, direction, steps = spec
            out[attr] = ("progress", direction, rng.choice(steps))
        else:
            out[attr] = spec
    return out


def generate_grid(rule: dict, glyph: str, rng=random) -> tuple[list[list[dict]], dict]:
    """3x3 그리드와 확정 규칙을 만든다.

    라인별 기준값(base)을 뽑고, invariant는 그대로, progress는 base + 스텝×위치.
    """
    rule = _resolve_steps(rule, rng)
    line_values = {}
    for attr in rule:
        pool = _pool(attr, glyph)
        if len(pool) >= 3:
            line_values[attr] = rng.sample(pool, 3)
        else:  # 값이 2개뿐인 속성(fill_side): 라인마다 뽑되 전부 같지는 않게
            vals = [rng.choice(pool) for _ in range(3)]
            while len(set(vals)) == 1:
                vals = [rng.choice(pool) for _ in range(3)]
            line_values[attr] = vals

    grid = []
    for i in range(3):
        row = []
        for j in range(3):
            cell = {"glyph": glyph}
            for attr, spec in rule.items():
                direction = spec[1]
                base = line_values[attr][line_index(direction, i, j)]
                if spec[0] == "progress":
                    step = spec[2]
                    cell[attr] = (base + step * _progress_index(direction, i, j)) % PROGRESS_MOD[attr]
                else:
                    cell[attr] = base
            row.append(cell)
        grid.append(row)
    return grid, rule


def satisfies(grid: list[list[dict]], rule: dict) -> bool:
    """모든 (속성, 사양) 규칙이 성립하는가.

    progress는 값 - 스텝×위치 가 라인 안에서 같아야 한다(mod 순환).
    """
    for attr, spec in rule.items():
        direction = spec[1]
        if spec[0] == "progress":
            step, mod = spec[2], PROGRESS_MOD[attr]
            for coords in line_cells(direction).values():
                keys = {(grid[i][j][attr] - step * _progress_index(direction, i, j)) % mod
                        for i, j in coords}
                if len(keys) > 1:
                    return False
        else:
            for coords in line_cells(direction).values():
                if len({grid[i][j][attr] for i, j in coords}) > 1:
                    return False
    return True


def _would_be_valid(grid: list[list[dict]], rule: dict, candidate: dict) -> bool:
    """후보를 (2,2)에 넣어도 규칙이 성립하는가 (= 정답이 유일하지 않은가)."""
    test = [row[:] for row in grid]
    test[2] = test[2][:2] + [candidate]
    return satisfies(test, rule)


def make_choices(grid: list[list[dict]], rule: dict, glyph: str,
                 n_choices: int = 4, rng=random) -> tuple[list[dict], int]:
    """보기 목록과 정답 인덱스 반환.

    오답은 규칙이 지배하는 속성만 변형해 만들고, (2,2)에 넣었을 때
    규칙이 성립하면 폐기한다(답 유일성 보장).
    """
    correct = grid[2][2]
    governed = list(rule)
    seen = {tuple(sorted(correct.items()))}
    distractors: list[dict] = []
    for _ in range(300):
        if len(distractors) == n_choices - 1:
            break
        cand = dict(correct)
        for attr in rng.sample(governed, rng.randint(1, len(governed))):
            pool = [v for v in _pool(attr, glyph) if v != correct[attr]]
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


def generate_puzzle(glyph: str, rule: dict, n_choices: int = 4, seed=None) -> dict:
    """문제 하나를 데이터로 생성. 렌더링은 render.py 담당."""
    rng = random.Random(seed)
    grid, rule = generate_grid(rule, glyph, rng)
    choices, answer_index = make_choices(grid, rule, glyph, n_choices, rng)
    return {"glyph": glyph, "rule": rule, "grid": grid,
            "choices": choices, "answer_index": answer_index}