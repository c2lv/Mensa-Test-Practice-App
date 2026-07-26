"""이동+회전 조합 모델: 셀 = {space, pos, glyph, angle}.

칸내이동의 표류(drift)를 위치와 각도에 각각 독립으로 건다:
    pos(i, j)   = (pos_base   + px×j + py×i) mod N(space)
    angle(i, j) = (angle_base + ax×j + ay×i) mod 360
즉 글리프가 공간 위치를 옮겨 다니면서 자기 자신도 회전한다. 규칙이 두 겹이라
둘 다 읽어야 답이 나오는 심화 문제가 된다. 보기는 4지선다를 유지한다.

답 유일성은 구조적으로 보장된다: pos든 angle이든 정답과 다르면 해당 속성의
base 잔차가 깨진다. 그래도 오답마다 _would_be_valid로 재확인한다(공통 원칙).

글리프는 45° 단위 8방향이 전부 다르게 보이는 것만 쓴다(회전 대칭 금지 —
rotation 주제에서 발견한 함정).
"""

import random

SPACES = {  # 공간 이름 -> 위치 개수
    "quad4": 4,  # 2x2 사분면, 좌상부터 시계방향
    "ring4": 4,  # 원 둘레 4지점(12시/3시/6시/9시), 시계방향
}
ANGLES = list(range(0, 360, 45))


def generate_grid(space: str, glyph: str, pos_steps: list, angle_steps: list,
                  rng=random) -> tuple[list[list[dict]], dict]:
    """3x3 그리드와 확정 규칙을 만든다. 두 스텝 후보에서 각각 하나씩 고른다."""
    n = SPACES[space]
    px, py = rng.choice(pos_steps)
    ax, ay = rng.choice(angle_steps)
    pos_base = rng.randrange(n)
    angle_base = rng.choice(ANGLES)
    grid = [
        [{"space": space, "glyph": glyph,
          "pos": (pos_base + px * j + py * i) % n,
          "angle": (angle_base + ax * j + ay * i) % 360}
         for j in range(3)]
        for i in range(3)
    ]
    rule = {"pos": ("drift", px, py), "angle": ("drift", ax, ay)}
    return grid, rule


def satisfies(grid: list[list[dict]], rule: dict) -> bool:
    """두 속성 모두 같은 base 잔차를 공유하는가."""
    mods = {"pos": SPACES[grid[0][0]["space"]], "angle": 360}
    for attr, (_, step_x, step_y) in rule.items():
        residues = {(grid[i][j][attr] - step_x * j - step_y * i) % mods[attr]
                    for i in range(3) for j in range(3)}
        if len(residues) > 1:
            return False
    return True


def _would_be_valid(grid: list[list[dict]], rule: dict, candidate: dict) -> bool:
    """후보를 (2,2)에 넣어도 규칙이 성립하는가 (= 정답이 유일하지 않은가)."""
    test = [row[:] for row in grid]
    test[2] = test[2][:2] + [candidate]
    return satisfies(test, rule)


def make_choices(grid: list[list[dict]], rule: dict,
                 n_choices: int = 4, rng=random) -> tuple[list[dict], int]:
    """보기 목록과 정답 인덱스 반환. 오답 = pos/angle 중 하나 이상을 변형."""
    correct = grid[2][2]
    n = SPACES[correct["space"]]
    pools = {"pos": [p for p in range(n) if p != correct["pos"]],
             "angle": [a for a in ANGLES if a != correct["angle"]]}
    seen = {(correct["pos"], correct["angle"])}
    distractors: list[dict] = []
    for _ in range(200):
        if len(distractors) == n_choices - 1:
            break
        cand = dict(correct)
        for attr in rng.sample(("pos", "angle"), rng.randint(1, 2)):
            cand[attr] = rng.choice(pools[attr])
        key = (cand["pos"], cand["angle"])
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


def generate_puzzle(space: str, glyph: str, pos_steps: list, angle_steps: list,
                    n_choices: int = 4, seed=None) -> dict:
    """문제 하나를 데이터로 생성. 렌더링은 render.py 담당."""
    rng = random.Random(seed)
    grid, rule = generate_grid(space, glyph, pos_steps, angle_steps, rng)
    choices, answer_index = make_choices(grid, rule, n_choices, rng)
    return {"space": space, "glyph": glyph, "rule": rule, "grid": grid,
            "choices": choices, "answer_index": answer_index}
