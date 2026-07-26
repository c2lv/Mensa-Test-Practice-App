"""칸내이동 모델: 셀 = {space, pos}, 규칙 = 표류(drift).

space는 셀 안의 규칙적 공간(3x3 미니격자, 띠, 고리, 모서리, 칠 단계)이고,
pos는 그 공간 안의 위치(또는 칠 단계) 인덱스다.

규칙은 drift 하나로 통일한다:
    pos(i, j) = (base + step_x*j + step_y*i) mod N
즉 오른쪽으로 한 칸 갈 때 step_x만큼, 아래로 한 칸 갈 때 step_y만큼 위치가 이동한다.
(step_x, step_y) 조합으로 가로/세로/대각 이동이 전부 표현된다. 예: Ex1 = (1, 3).

답 유일성은 구조적으로 보장된다: 9칸 모두 같은 base 잔차를 공유해야 하므로
(2,2)에 다른 pos를 넣으면 항상 규칙이 깨진다. 그래도 오답 검증은
_would_be_valid로 한 번 더 확인한다(다른 주제와 같은 원칙).
"""

import random

SPACES = {  # 공간 이름 -> 위치(또는 칠 단계) 개수
    "grid9": 9,       # 3x3 미니격자, 토큰 1개 (Ex1)
    "strip4": 4,      # 가로 1x4 띠, 토큰 1개
    "ring8": 8,       # 원 둘레 8지점, 토큰 1개
    "corners4": 4,    # 사각형 네 모서리, 토큰 1개
    "bar4_paint": 5,  # 4칸 막대, 왼쪽부터 pos칸 색칠 (0=빈 막대)
    "pie4_paint": 5,  # 원 4분면, 12시부터 시계방향 pos칸 색칠
}


def generate_grid(space: str, step_pairs: list, rng=random) -> tuple[list[list[dict]], tuple]:
    """3x3 그리드와 확정 규칙을 만든다. step_pairs에서 (step_x, step_y)를 하나 고른다."""
    n = SPACES[space]
    step_x, step_y = rng.choice(step_pairs)
    base = rng.randrange(n)
    grid = [
        [{"space": space, "pos": (base + step_x * j + step_y * i) % n} for j in range(3)]
        for i in range(3)
    ]
    return grid, ("drift", step_x, step_y)


def satisfies(grid: list[list[dict]], rule: tuple) -> bool:
    """모든 셀이 같은 base 잔차를 공유하는가: (pos - step_x*j - step_y*i) mod N 동일."""
    _, step_x, step_y = rule
    n = SPACES[grid[0][0]["space"]]
    residues = {(grid[i][j]["pos"] - step_x * j - step_y * i) % n
                for i in range(3) for j in range(3)}
    return len(residues) == 1


def _would_be_valid(grid: list[list[dict]], rule: tuple, candidate: dict) -> bool:
    """후보를 (2,2)에 넣어도 규칙이 성립하는가 (= 정답이 유일하지 않은가)."""
    test = [row[:] for row in grid]
    test[2] = test[2][:2] + [candidate]
    return satisfies(test, rule)


def make_choices(grid: list[list[dict]], rule: tuple,
                 n_choices: int = 4, rng=random) -> tuple[list[dict], int]:
    """보기 목록과 정답 인덱스 반환. 오답 = 다른 pos."""
    correct = grid[2][2]
    n = SPACES[correct["space"]]
    others = [p for p in range(n) if p != correct["pos"]]
    picked = rng.sample(others, n_choices - 1)
    distractors = []
    for p in picked:
        cand = {"space": correct["space"], "pos": p}
        if _would_be_valid(grid, rule, cand):
            raise ValueError(f"distractor pos {p} unexpectedly satisfies the rule")
        distractors.append(cand)

    choices = distractors + [correct]
    rng.shuffle(choices)
    return choices, choices.index(correct)


def generate_puzzle(space: str, step_pairs: list, n_choices: int = 4, seed=None) -> dict:
    """문제 하나를 데이터로 생성. 렌더링은 render.py 담당."""
    rng = random.Random(seed)
    grid, rule = generate_grid(space, step_pairs, rng)
    choices, answer_index = make_choices(grid, rule, n_choices, rng)
    return {"space": space, "rule": rule, "grid": grid,
            "choices": choices, "answer_index": answer_index}