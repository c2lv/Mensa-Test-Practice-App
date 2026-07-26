"""검증된 회전 문제 유형. 각 프리셋은 seed를 받아 퍼즐 데이터를 만든다.

참고 원본: Ex17(clock), Ex27(prongs), Ex4(hammer), Ex5(arrow),
Ex10(dart), Ex15(chevron), Ex16(umbrella).
배치 방향은 행/열/두 대각선을 프리셋별로 나눠 커버한다.
"""

from .model import generate_puzzle

STEPS = (45, -45, 90, -90)  # 회전 스텝 후보 (시드로 하나 선택)

PRESETS = {
    # 시계바늘이 라인을 따라 일정 각도씩 회전 (Ex17) — 행/대각선 배치 변형
    "clock_row": lambda seed: generate_puzzle(
        "clock", {"angle": ("progress", "row", STEPS)}, seed=seed),
    "clock_diag_down": lambda seed: generate_puzzle(
        "clock", {"angle": ("progress", "diag_down", STEPS)}, seed=seed),
    "clock_diag_up": lambda seed: generate_puzzle(
        "clock", {"angle": ("progress", "diag_up", STEPS)}, seed=seed),

    # 두 갈래 글리프가 열을 따라 회전 (Ex27)
    "prongs": lambda seed: generate_puzzle(
        "prongs", {"angle": ("progress", "col", STEPS)}, seed=seed),

    # 방향은 행 불변, 블록 위치가 행을 따라 이동 (Ex4)
    "hammer_slide": lambda seed: generate_puzzle(
        "hammer", {"angle": ("invariant", "row"),
                   "marker": ("progress", "row", (1, -1))}, seed=seed),

    # 화살표가 행을 따라 회전 + 꼬리 장식은 행 불변 (Ex5)
    "arrow_tails": lambda seed: generate_puzzle(
        "arrow", {"angle": ("progress", "row", (45, -45)),
                  "tail": ("invariant", "row")}, seed=seed),

    # 반쪽칠 화살촉이 행을 따라 회전 + 칠한 쪽은 열 불변 (Ex10)
    "dart_half": lambda seed: generate_puzzle(
        "dart", {"angle": ("progress", "row", STEPS),
                 "fill_side": ("invariant", "col")}, seed=seed),

    # 꺾쇠가 행을 따라 회전 + 점 개수는 대각선 불변 (Ex15)
    "chevron_count": lambda seed: generate_puzzle(
        "chevron_dots", {"angle": ("progress", "row", (90, -90)),
                         "count": ("invariant", "diag_down")}, seed=seed),

    # 우산이 행을 따라 회전 + 갓 채움은 대각선 불변 (Ex16)
    "umbrella_fill": lambda seed: generate_puzzle(
        "umbrella", {"angle": ("progress", "row", STEPS),
                     "fill": ("invariant", "diag_up")}, seed=seed),
}