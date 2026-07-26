"""검증된 칸내이동 문제 유형. 각 프리셋은 seed를 받아 퍼즐 데이터를 만든다.

step_pairs = (step_x, step_y) 후보: 오른쪽 한 칸당 step_x, 아래 한 칸당 step_y만큼 위치가 이동.
공간마다 "정갈하게 읽히는" 이동만 후보로 둔다. 예: grid9는 읽기 순서 계열만 —
임의 스텝은 토큰이 미니격자를 어지럽게 튀어 규칙이 안 보인다.
"""

from .model import generate_puzzle

# 한 칸씩 움직이는 기본 이동 (가로/세로/대각, 정지는 제외)
_UNIT_STEPS = [(sx, sy) for sx in (-1, 0, 1) for sy in (-1, 0, 1) if (sx, sy) != (0, 0)]

PRESETS = {
    # 3x3 미니격자를 읽기 순서로 걷는 토큰 (Ex1 = (1, 3))
    "grid9_walk": lambda seed: generate_puzzle(
        "grid9", [(1, 3), (3, 1), (-1, -3), (-3, -1)], seed=seed),

    # 1x4 띠를 미끄러지는 토큰 (끝에서 처음으로 순환)
    "strip4_slide": lambda seed: generate_puzzle("strip4", _UNIT_STEPS, seed=seed),

    # 원 둘레 8지점을 도는 구슬 (한 칸 또는 두 칸씩)
    "ring8_orbit": lambda seed: generate_puzzle(
        "ring8", _UNIT_STEPS + [(2, 0), (0, 2), (2, 2), (-2, 0), (0, -2)], seed=seed),

    # 사각형 네 모서리를 도는 토큰
    "corners4_hop": lambda seed: generate_puzzle("corners4", _UNIT_STEPS, seed=seed),

    # 4칸 막대가 순차적으로 칠해짐 (가득 차면 빈 막대로 순환)
    "bar4_fill": lambda seed: generate_puzzle("bar4_paint", _UNIT_STEPS, seed=seed),

    # 원 4분면이 시계방향으로 칠해짐
    "pie4_fill": lambda seed: generate_puzzle("pie4_paint", _UNIT_STEPS, seed=seed),
}