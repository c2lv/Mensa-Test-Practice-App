import random

import pytest

from puzzles.movement.model import SPACES, generate_grid, satisfies
from puzzles.movement.presets import PRESETS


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


def test_drift_moves_by_steps_along_both_axes():
    """Ex1 계열: 오른쪽 +1, 아래 +3 이동이 그대로 나타나야 한다."""
    grid, rule = generate_grid("grid9", [(1, 3)], random.Random(0))
    assert rule == ("drift", 1, 3)
    for i in range(3):
        for j in range(2):
            assert (grid[i][j + 1]["pos"] - grid[i][j]["pos"]) % 9 == 1
    for i in range(2):
        for j in range(3):
            assert (grid[i + 1][j]["pos"] - grid[i][j]["pos"]) % 9 == 3


def test_ex1_pattern_is_generatable():
    """base 0 + (1,3)이면 Ex1과 동일한 pos 배열(읽기 순서)이 된다."""
    for seed in range(200):
        grid, rule = generate_grid("grid9", [(1, 3)], random.Random(seed))
        if grid[0][0]["pos"] == 0:
            assert [[c["pos"] for c in row] for row in grid] == \
                [[0, 1, 2], [3, 4, 5], [6, 7, 8]]
            return
    pytest.fail("base 0 never sampled in 200 seeds")


@pytest.mark.parametrize("name", sorted(PRESETS))
def test_pos_values_stay_in_space_range(name):
    for seed in range(30):
        p = PRESETS[name](seed)
        n = SPACES[p["space"]]
        cells = [c for row in p["grid"] for c in row] + p["choices"]
        assert all(0 <= c["pos"] < n for c in cells)


def test_choices_contain_answer_and_no_duplicates():
    for name in sorted(PRESETS):
        p = PRESETS[name](seed=1)
        keys = [(c["space"], c["pos"]) for c in p["choices"]]
        assert len(set(keys)) == 4
        assert p["grid"][2][2] == p["choices"][p["answer_index"]]