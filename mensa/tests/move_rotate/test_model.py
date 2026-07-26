import random

import pytest

from puzzles.move_rotate.model import ANGLES, SPACES, generate_grid, satisfies
from puzzles.move_rotate.presets import PRESETS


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


def test_both_attributes_drift_by_their_steps():
    grid, rule = generate_grid("quad4", "arrow", [(1, 1)], [(45, 90)], random.Random(0))
    assert rule == {"pos": ("drift", 1, 1), "angle": ("drift", 45, 90)}
    for i in range(3):
        for j in range(2):
            assert (grid[i][j + 1]["pos"] - grid[i][j]["pos"]) % 4 == 1
            assert (grid[i][j + 1]["angle"] - grid[i][j]["angle"]) % 360 == 45
    for i in range(2):
        for j in range(3):
            assert (grid[i + 1][j]["pos"] - grid[i][j]["pos"]) % 4 == 1
            assert (grid[i + 1][j]["angle"] - grid[i][j]["angle"]) % 360 == 90


@pytest.mark.parametrize("name", sorted(PRESETS))
def test_values_stay_in_range(name):
    for seed in range(30):
        p = PRESETS[name](seed)
        n = SPACES[p["space"]]
        cells = [c for row in p["grid"] for c in row] + p["choices"]
        assert all(0 <= c["pos"] < n and c["angle"] in ANGLES for c in cells)


def test_choices_contain_answer_and_no_duplicates():
    for name in sorted(PRESETS):
        p = PRESETS[name](seed=1)
        keys = [(c["pos"], c["angle"]) for c in p["choices"]]
        assert len(set(keys)) == 4
        assert p["grid"][2][2] == p["choices"][p["answer_index"]]
