import pytest

from puzzles.rotation.model import satisfies
from puzzles.rotation.presets import PRESETS


@pytest.mark.parametrize("name", sorted(PRESETS))
def test_generated_grid_satisfies_rule(name):
    for seed in range(30):
        p = PRESETS[name](seed)
        assert satisfies(p["grid"], p["rule"])


@pytest.mark.parametrize("name", sorted(PRESETS))
def test_only_correct_choice_satisfies_rule(name):
    for seed in range(30):
        p = PRESETS[name](seed)
        for k, cell in enumerate(p["choices"]):
            test = [row[:] for row in p["grid"]]
            test[2] = test[2][:2] + [cell]
            assert satisfies(test, p["rule"]) == (k == p["answer_index"])


def test_clock_row_rotates_by_constant_step():
    for seed in range(30):
        p = PRESETS["clock_row"](seed)
        step = p["rule"]["angle"][2]
        for row in p["grid"]:
            for j in range(2):
                assert (row[j + 1]["angle"] - row[j]["angle"]) % 360 == step % 360


def test_hammer_angle_fixed_and_marker_slides_within_row():
    for seed in range(30):
        p = PRESETS["hammer_slide"](seed)
        for row in p["grid"]:
            assert len({c["angle"] for c in row}) == 1       # 방향은 행 불변
            assert {c["marker"] for c in row} == {0, 1, 2}   # 블록은 세 위치를 모두 지남


def test_hammer_angles_avoid_180_symmetry():
    """hammer는 180° 대칭이라 각도가 0~135°로 제한되어야 한다(시각 중복 방지)."""
    for seed in range(30):
        p = PRESETS["hammer_slide"](seed)
        cells = [c for row in p["grid"] for c in row] + p["choices"]
        assert all(c["angle"] < 180 for c in cells)


def test_arrow_tail_invariant_and_three_styles():
    for seed in range(30):
        p = PRESETS["arrow_tails"](seed)
        row_tails = [{c["tail"] for c in row} for row in p["grid"]]
        assert all(len(t) == 1 for t in row_tails)                    # 행 내 동일
        assert len(set().union(*row_tails)) == 3                      # 행 간 상이


def test_dart_fill_side_column_invariant_not_all_same():
    for seed in range(30):
        p = PRESETS["dart_half"](seed)
        for j in range(3):
            assert len({p["grid"][i][j]["fill_side"] for i in range(3)}) == 1
        assert len({p["grid"][0][j]["fill_side"] for j in range(3)}) > 1


def test_choices_contain_answer_and_no_duplicates():
    for name in sorted(PRESETS):
        p = PRESETS[name](seed=1)
        keys = [tuple(sorted(c.items())) for c in p["choices"]]
        assert len(set(keys)) == 4
        assert p["grid"][2][2] == p["choices"][p["answer_index"]]