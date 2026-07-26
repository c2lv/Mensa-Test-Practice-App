"""검증된 문제 유형 목록. 각 프리셋은 seed를 받아 퍼즐 데이터를 만든다."""

from .attributes import generate_puzzle as attr_puzzle
from .superposition import generate_puzzle as superposed_puzzle

PRESETS = {
    # 단일 규칙 (속성 모델)
    "single_row": lambda seed: attr_puzzle({"shape": "row"}, seed=seed),
    "single_col": lambda seed: attr_puzzle({"shape": "col"}, seed=seed),
    "single_diag_down": lambda seed: attr_puzzle({"shape": "diag_down"}, seed=seed),
    "single_diag_up": lambda seed: attr_puzzle({"shape": "diag_up"}, seed=seed),

    # 속성 오버레이 (속성마다 다른 방향)
    "attr_overlay": lambda seed: attr_puzzle({"shape": "col", "size": "row"}, seed=seed),
    "attr_overlay_full": lambda seed: attr_puzzle(
        {"shape": "col", "size": "row", "fill": "diag_up", "thickness": "diag_down"},
        seed=seed),

    # 요소 중첩
    "frame_center": lambda seed: superposed_puzzle(
        {"row": "frame", "col": "center"}, seed=seed),
    "frame_center_none": lambda seed: superposed_puzzle(
        {"row": "frame", "diag_down": "center"}, seed=seed, allow_none=True),
    "double_diag": lambda seed: superposed_puzzle(
        {"diag_up": "frame", "diag_down": "center"}, seed=seed),
    "stroke_merge": lambda seed: superposed_puzzle(
        {"row": "stroke", "col": "stroke"}, seed=seed, allow_shared=True),

    # 구역 / 개수
    "zones": lambda seed: attr_puzzle({"above": "col", "below": "row"}, seed=seed),
    "count": lambda seed: attr_puzzle({"count": "diag_down"}, seed=seed),
    "count_progression": lambda seed: attr_puzzle(
        {"count": "diag_up_strict"}, seed=seed, defaults={"shape": "square"}),
}