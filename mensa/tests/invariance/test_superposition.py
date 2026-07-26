import random
from itertools import combinations

import pytest

from puzzles.invariance.superposition import (ELEMENT_POOLS, _incompatible, generate_grid,
                                              generate_puzzle, satisfies)

RULES = [
    {"row": "frame", "col": "center"},
    {"row": "frame", "diag_down": "center"},
    {"diag_up": "frame", "diag_down": "center"},
    {"row": "stroke", "col": "stroke"},
    {"row": "frame", "col": "center", "diag_down": "stroke"},
]
MERGED_RULE = {"row": "stroke", "col": "stroke"}
NONE_RULE = {"row": "frame", "diag_down": "center"}
OPTION_CASES = [
    ({}, MERGED_RULE), ({"allow_shared": True}, MERGED_RULE),
    ({}, {"row": "stroke"}), ({}, {"row": "frame", "col": "center"}),
    ({"allow_none": True}, NONE_RULE),
]


@pytest.mark.parametrize("rule", RULES)
def test_generated_grid_satisfies_rule(rule):
    for seed in range(30):
        assert satisfies(generate_grid(rule, random.Random(seed)), rule)


@pytest.mark.parametrize("rule", RULES)
def test_only_correct_choice_satisfies_rule(rule):
    for seed in range(30):
        p = generate_puzzle(rule, seed=seed)
        for k, cell in enumerate(p["choices"]):
            test = [row[:] for row in p["grid"]]
            test[2] = test[2][:2] + [cell]
            assert satisfies(test, rule) == (k == p["answer_index"])


def test_cell_is_union_of_its_line_elements():
    grid = generate_grid({"row": "frame", "col": "center"}, random.Random(0))
    assert all(len(cell) == 2 for row in grid for cell in row)  # 방향 2개 -> 요소 2개


def test_choices_contain_answer_and_no_duplicates():
    p = generate_puzzle({"row": "frame", "col": "center"}, n_choices=4, seed=1)
    assert len(set(p["choices"])) == 4
    assert p["grid"][2][2] == p["choices"][p["answer_index"]]


def test_same_pool_two_directions_gets_distinct_elements():
    grid = generate_grid(MERGED_RULE, random.Random(2))
    elements = set().union(*(cell for row in grid for cell in row))
    assert len(elements) == 6  # 행 3개 + 열 3개 요소가 모두 상이


def test_allow_shared_can_merge_elements():
    merged_seen = False
    for seed in range(60):
        grid = generate_grid(MERGED_RULE, random.Random(seed), allow_shared=True)
        assert satisfies(grid, MERGED_RULE)
        if any(len(cell) < 2 for row in grid for cell in row):
            merged_seen = True  # 행/열 요소가 같아 하나로 병합된 셀
    assert merged_seen


def test_allow_none_can_leave_a_line_empty():
    empty_seen = False
    for seed in range(60):
        grid = generate_grid(NONE_RULE, random.Random(seed), allow_none=True)
        assert satisfies(grid, NONE_RULE)
        if any(len(cell) < 2 for row in grid for cell in row):
            empty_seen = True
    assert empty_seen


def test_only_correct_choice_satisfies_with_shared_and_none():
    for seed in range(60):
        for kwargs, rule in [({"allow_shared": True}, MERGED_RULE),
                             ({"allow_none": True}, NONE_RULE)]:
            p = generate_puzzle(rule, seed=seed, **kwargs)
            for k, cell in enumerate(p["choices"]):
                test = [row[:] for row in p["grid"]]
                test[2] = test[2][:2] + [cell]
                assert satisfies(test, rule) == (k == p["answer_index"])


def test_none_slot_add_and_remove_distractors_are_invalid():
    """빈 슬롯에 요소를 넣거나 있는 요소를 지운 오답은 규칙 위반이어야 한다."""
    center = set(ELEMENT_POOLS["center"])
    for seed in range(60):
        grid = generate_grid(NONE_RULE, random.Random(seed), allow_none=True)
        correct = grid[2][2]
        cand = frozenset(correct - center) if correct & center else frozenset(correct | {"dot"})
        test = [row[:] for row in grid]
        test[2] = test[2][:2] + [cand]
        assert not satisfies(test, NONE_RULE)


@pytest.mark.parametrize("kwargs,rule", OPTION_CASES)
def test_no_incompatible_elements_in_one_puzzle(kwargs, rule):
    """한 문제의 서로 다른 요소들은 전부 상호 호환이어야 한다."""
    for seed in range(60):
        grid = generate_grid(rule, random.Random(seed), **kwargs)
        elements = set().union(*(cell for row in grid for cell in row))
        for a, b in combinations(sorted(elements), 2):
            assert not _incompatible(a, b), (a, b)