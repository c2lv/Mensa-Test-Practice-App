"""검증된 이동+회전 조합 문제 유형(심화). 각 프리셋은 seed를 받아 퍼즐을 만든다.

위치 스텝은 칸내이동처럼 한 칸씩(가로/세로/대각), 각도 스텝은 45°/90° 단위.
둘 다 (0, 0)은 없다 — 위치도 각도도 반드시 움직여야 조합 문제가 된다.
"""

from .model import generate_puzzle

_POS_STEPS = [(sx, sy) for sx in (-1, 0, 1) for sy in (-1, 0, 1) if (sx, sy) != (0, 0)]
_ANGLE_STEPS = [(45, 0), (90, 0), (0, 45), (0, 90), (45, 45), (-45, 0), (0, -45)]

PRESETS = {
    # 2x2 사분면을 도는 화살표가 자기도 회전
    "quad_arrow": lambda seed: generate_puzzle(
        "quad4", "arrow", _POS_STEPS, _ANGLE_STEPS, seed=seed),
    # 2x2 사분면을 도는 쐐기(검정 삼각형)
    "quad_wedge": lambda seed: generate_puzzle(
        "quad4", "wedge", _POS_STEPS, _ANGLE_STEPS, seed=seed),
    # 원 둘레 4지점을 도는 화살표
    "ring_arrow": lambda seed: generate_puzzle(
        "ring4", "arrow", _POS_STEPS, _ANGLE_STEPS, seed=seed),
    # 원 둘레 4지점을 도는 쐐기
    "ring_wedge": lambda seed: generate_puzzle(
        "ring4", "wedge", _POS_STEPS, _ANGLE_STEPS, seed=seed),
}
