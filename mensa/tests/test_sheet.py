"""4x3 시트와 칸 분리의 계약 검증.

시트를 만들어 다시 12칸으로 자른 뒤, 각 칸이 원래 그리려던 셀과 같은지 본다.
좌표 상수는 canvas가 단독으로 갖고 split_sheet이 그것을 import하므로 어긋날 수
없다. 여기서 잡는 것은 배치 자체의 실수다 — 행/열이 뒤바뀌거나, 4행에 정답이
새어 들어가거나, 붙이는 위치가 밀리는 경우.
"""

from PIL import Image, ImageChops

from puzzles.common.canvas import CELL, _render_tile, render_sheet
from puzzles.movement.presets import PRESETS
from puzzles.movement.render import _draw_cell
from tools.split_sheet import COLS, ROWS, split, tile_name


def _sheet(tmp_path, seed=7):
    puzzle = PRESETS["grid9_walk"](seed)
    path = tmp_path / "sheet.png"
    render_sheet(puzzle, str(path), _draw_cell)
    return puzzle, Image.open(path)


def test_sheet_rows_are_grid_then_distractors(tmp_path):
    """1~3행 = 그리드, 4행 = 정답을 뺀 보기. 정답은 (2,2)에만 있다."""
    puzzle, sheet = _sheet(tmp_path)
    distractors = [c for k, c in enumerate(puzzle["choices"])
                   if k != puzzle["answer_index"]]
    expected = list(puzzle["grid"]) + [distractors]

    tiles = split(sheet)
    assert (len(tiles), len(tiles[0])) == (ROWS, COLS)
    for i, row in enumerate(expected):
        for j, cell in enumerate(row):
            diff = ImageChops.difference(_render_tile(cell, _draw_cell), tiles[i][j])
            assert diff.getbbox() is None, f"칸 ({i}, {j})이 원본과 다르다"


def test_split_tiles_are_cell_sized(tmp_path):
    """잘라낸 칸이 정확히 셀 크기다 (경계가 밀리면 여기서 깨진다)."""
    _, sheet = _sheet(tmp_path)
    for row in split(sheet):
        for tile in row:
            assert tile.size == (CELL, CELL)


def test_tile_names_mark_answer_and_distractors():
    """파일 이름이 칸의 역할을 드러낸다."""
    assert tile_name(2, 2) == "answer"
    assert tile_name(0, 1) == "grid_01"
    assert [tile_name(ROWS - 1, j) for j in range(COLS)] == [
        "distractor_1", "distractor_2", "distractor_3"]
