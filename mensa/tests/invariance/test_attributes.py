import random

import pytest

from puzzles.invariance.attributes import generate_grid, generate_puzzle, satisfies
from puzzles.common.lines import DIRECTIONS

SINGLE_RULES = [{"shape": d} for d in DIRECTIONS]
OVERLAY_RULES = [
    {"shape": "col", "size": "row"},
    {"shape": "col", "size": "row", "fill": "diag_down"},
    {"shape": "col", "size": "row", "fill": "diag_up"},
    {"shape": "col", "size": "row", "fill": "diag_up", "thickness": "diag_down"},
]
COUNT_RULES = [
    {"count": "row"}, {"count": "diag_down"},
    {"count": "diag_up_strict"}, {"count": "diag_down_strict"},
]
ZONE_RULES = {"above": "col", "below": "row"}
ALL_RULES = SINGLE_RULES + OVERLAY_RULES + COUNT_RULES + [ZONE_RULES]


@pytest.mark.parametrize("rule", ALL_RULES)
def test_generated_grid_satisfies_rule(rule):
    for seed in range(30):
        assert satisfies(generate_grid(rule, random.Random(seed)), rule)


@pytest.mark.parametrize("rule", ALL_RULES)
def test_only_correct_choice_satisfies_rule(rule):
    for seed in range(30):
        p = generate_puzzle(rule, seed=seed)
        for k, cell in enumerate(p["choices"]):
            test = [row[:] for row in p["grid"]]
            test[2] = test[2][:2] + [cell]
            assert satisfies(test, rule) == (k == p["answer_index"])


def test_row_rule_lines_are_distinct():
    grid = generate_grid({"shape": "row"}, random.Random(0))
    assert all(len({c["shape"] for c in row}) == 1 for row in grid)   # 행 내 동일
    assert len({row[0]["shape"] for row in grid}) == 3                # 행 간 상이


def test_fill_rule_uses_closed_shapes_only():
    for seed in range(30):
        grid = generate_grid({"shape": "col", "fill": "row"}, random.Random(seed))
        shapes = {c["shape"] for row in grid for c in row}
        assert not shapes & {"cross", "x"}


def test_choices_contain_answer_and_no_duplicates():
    p = generate_puzzle({"shape": "col", "size": "row"}, n_choices=4, seed=1)
    keys = [tuple(sorted(c.items())) for c in p["choices"]]
    assert len(set(keys)) == 4
    assert p["grid"][2][2] == p["choices"][p["answer_index"]]


def test_strict_diag_count_is_consecutive_progression():
    grid = generate_grid({"count": "diag_up_strict"}, random.Random(0))
    by_line = {i + j: grid[i][j]["count"] for i in range(3) for j in range(3)}
    values = [by_line[k] for k in range(5)]
    assert values == list(range(values[0], values[0] + 5))


def test_strict_diag_rejects_non_count_attribute():
    with pytest.raises(ValueError):
        generate_grid({"size": "diag_up_strict"}, random.Random(0))


def test_defaults_override_applies_to_ungoverned_attrs():
    grid = generate_grid({"count": "row"}, random.Random(0), defaults={"shape": "square"})
    assert all(c["shape"] == "square" for row in grid for c in row)


def test_zone_rules_invariance_directions():
    grid = generate_grid(ZONE_RULES, random.Random(0))
    for j in range(3):
        assert len({grid[i][j]["above"] for i in range(3)}) == 1  # 위 구역: 열 내 동일
    for i in range(3):
        assert len({grid[i][j]["below"] for j in range(3)}) == 1  # 아래 구역: 행 내 동일