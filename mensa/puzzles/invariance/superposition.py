"""중첩 모델: 각 라인이 시각 요소 하나를 갖고, 셀 = 자기를 지나는 라인들의 요소 합집합.

같은 요소가 겹치면 하나로 보이므로 셀은 요소 집합(frozenset)으로 표현한다.
규칙 = {방향: 요소 풀 이름}. 예: {"row": "frame", "col": "center"}

옵션:
- allow_shared: 방향이 달라도 같은 요소를 쓸 수 있음 (겹쳐서 하나로 보이는 연출)
- allow_none: 풀을 단독으로 쓰는 방향에 한해 요소 없는 라인 허용
"""

import random
from collections import Counter

from ..common.lines import line_cells, line_index

ELEMENT_POOLS = {
    "frame": ["outer_square", "outer_circle", "outer_diamond", "four_dots"],
    "center": ["small_circle", "small_cross", "small_diamond", "small_square", "dot"],
    "stroke": ["h_line", "double_h", "v_line", "slash", "backslash",
               "chevron_up", "chevron_down", "arc", "corner"],
}

# --- 가독성 제약 -------------------------------------------------------------
# 겹쳤을 때 서로 구분이 안 되는 요소들이 한 문제에 함께 나오면 품질이 떨어진다.
# 계열은 그룹 단위 배제, 쌍은 개별 조합 배제. 나쁜 조합을 발견하면
# ELEMENT_FAMILIES에 계열을 묶거나 INCOMPATIBLE_PAIRS에 쌍을 추가하면 된다.
ELEMENT_FAMILIES = {
    "h_line": "horizontal", "double_h": "horizontal",
    "slash": "diagonal", "backslash": "diagonal",
    "chevron_up": "chevron", "chevron_down": "chevron",
    "small_circle": "round_center", "dot": "round_center",
}
INCOMPATIBLE_PAIRS: set[frozenset] = set()

_MAX_ASSIGN_RETRIES = 60  # 제약 때문에 막다른 조합이 나오면 전체 배정을 다시 뽑는다


class _DeadEnd(Exception):
    """제약 때문에 더 뽑을 요소가 없는 상태. 배정을 다시 시도한다."""


def _family(element: str) -> str:
    return ELEMENT_FAMILIES.get(element, element)


def _incompatible(a: str, b: str) -> bool:
    """서로 다른 두 요소가 한 문제에 공존하면 안 되는가."""
    if a == b:
        return False  # 같은 요소의 반복은 병합 연출이므로 허용
    return _family(a) == _family(b) or frozenset((a, b)) in INCOMPATIBLE_PAIRS


def _unique_pool_dirs(rule: dict[str, str]) -> set[str]:
    """다른 방향과 요소 풀을 공유하지 않는 방향들."""
    counts = Counter(rule.values())
    return {d for d, pool in rule.items() if counts[pool] == 1}


def _pick_line_elements(pool_name: str, used: set[str], picked_so_far: list,
                        allow_shared: bool, allow_none: bool, rng) -> list:
    """한 방향의 라인 3개에 배정할 요소를 하나씩 뽑는다."""
    picked: list = []
    for _ in range(3):
        existing = used | {e for e in picked_so_far + picked if e is not None}
        candidates = [
            e for e in ELEMENT_POOLS[pool_name]
            if e not in picked  # 한 방향 안에서는 항상 서로 다른 요소
            and (allow_shared or e not in used)
            and not any(_incompatible(e, other) for other in existing)
        ]
        if allow_none and None not in picked:
            candidates.append(None)
        if not candidates:
            raise _DeadEnd(f"pool '{pool_name}' cannot supply 3 compatible elements")
        picked.append(rng.choice(candidates))
    return picked


def _assign_elements(rule: dict[str, str], rng, allow_shared: bool,
                     allow_none: bool) -> dict[str, list]:
    """방향 -> 라인별 요소 목록. 막다른 조합이면 처음부터 다시 뽑는다."""
    unique_dirs = _unique_pool_dirs(rule)
    for _ in range(_MAX_ASSIGN_RETRIES):
        used: set[str] = set()
        picked_so_far: list = []
        line_elements: dict[str, list] = {}
        try:
            for direction, pool_name in rule.items():
                picked = _pick_line_elements(
                    pool_name, used, picked_so_far,
                    allow_shared, allow_none and direction in unique_dirs, rng,
                )
                used.update(e for e in picked if e is not None)
                picked_so_far.extend(picked)
                line_elements[direction] = picked
            return line_elements
        except _DeadEnd:
            continue
    raise ValueError(f"cannot build a compatible assignment for rule {rule}")


def generate_grid(rule: dict[str, str], rng=random, allow_shared: bool = False,
                  allow_none: bool = False) -> list[list[frozenset]]:
    """방향마다 라인 3개에 요소를 배정하고, 셀 = 지나는 라인들의 요소 합집합."""
    line_elements = _assign_elements(rule, rng, allow_shared, allow_none)
    grid = []
    for i in range(3):
        row = []
        for j in range(3):
            elements = set()
            for d in rule:
                e = line_elements[d][line_index(d, i, j)]
                if e is not None:
                    elements.add(e)
            row.append(frozenset(elements))
        grid.append(row)
    return grid


def satisfies(grid: list[list[frozenset]], rule: dict[str, str]) -> bool:
    """푸는 사람이 보는 기준으로 규칙이 성립하는가.

    - 풀 단독 방향: 셀을 그 풀로 사영한 값(요소 0~1개)이 라인 안에서 같아야 한다.
      '없음'도 하나의 값으로 취급하므로 빈 라인을 지원한다.
    - 풀 공유 방향: 라인의 모든 셀에 공통 요소가 있어야 한다(빈 라인 불가).
    """
    unique_dirs = _unique_pool_dirs(rule)
    for direction, pool_name in rule.items():
        pool = set(ELEMENT_POOLS[pool_name])
        for coords in line_cells(direction).values():
            cells = [grid[i][j] for i, j in coords]
            if direction in unique_dirs:
                projections = [cell & pool for cell in cells]
                if any(len(p) > 1 for p in projections) or len(set(projections)) != 1:
                    return False
            elif not (cells[0] & cells[1] & cells[2] & pool):
                return False
    return True


def _mutate(correct: frozenset, rule: dict[str, str], rng) -> frozenset | None:
    """정답에서 슬롯 하나를 변형: 교체 / (단독 풀 한정) 추가·제거."""
    unique_pools = {rule[d] for d in _unique_pool_dirs(rule)}
    pool_name = rng.choice(sorted(set(rule.values())))
    pool = ELEMENT_POOLS[pool_name]
    present = sorted(set(pool) & correct)
    absent = [e for e in pool if e not in correct]

    ops = []
    if present and absent:
        ops.append("swap")
    if pool_name in unique_pools:
        if not present and absent:
            ops.append("add")     # 빈 슬롯에 요소를 넣은 오답
        if present:
            ops.append("remove")  # 요소를 없앤 오답
    if not ops:
        return None

    op = rng.choice(ops)
    if op == "swap":
        return frozenset(correct - {rng.choice(present)} | {rng.choice(absent)})
    if op == "add":
        return frozenset(correct | {rng.choice(absent)})
    return frozenset(correct - {rng.choice(present)})


def _would_be_valid(grid: list[list[frozenset]], rule: dict[str, str],
                    candidate: frozenset) -> bool:
    """후보를 (2,2)에 넣어도 규칙이 성립하는가 (= 정답이 유일하지 않은가)."""
    test = [row[:] for row in grid]
    test[2] = test[2][:2] + [candidate]
    return satisfies(test, rule)


def make_choices(grid: list[list[frozenset]], rule: dict[str, str],
                 n_choices: int = 4, rng=random) -> tuple[list[frozenset], int]:
    """보기 목록과 정답 인덱스 반환.

    변형 결과가 우연히 규칙을 만족할 수 있으므로(특히 병합/빈 라인 허용 시)
    후보마다 검증해 통과한 것만 오답으로 채택한다.
    """
    correct = grid[2][2]
    seen = {correct}
    distractors: list[frozenset] = []
    for _ in range(300):
        if len(distractors) == n_choices - 1:
            break
        cand = _mutate(correct, rule, rng)
        if cand is None or cand in seen:
            continue
        if _would_be_valid(grid, rule, cand):
            continue  # 정답이 둘이 되므로 폐기
        seen.add(cand)
        distractors.append(cand)
    else:
        raise ValueError("failed to build enough distinct distractors")

    choices = distractors + [correct]
    rng.shuffle(choices)
    return choices, choices.index(correct)


def generate_puzzle(rule: dict[str, str], n_choices: int = 4, seed=None,
                    allow_shared: bool = False, allow_none: bool = False) -> dict:
    """문제 하나를 데이터로 생성. 렌더링은 render.py 담당."""
    rng = random.Random(seed)
    grid = generate_grid(rule, rng, allow_shared=allow_shared, allow_none=allow_none)
    choices, answer_index = make_choices(grid, rule, n_choices, rng)
    return {"rule": rule, "grid": grid, "choices": choices, "answer_index": answer_index}