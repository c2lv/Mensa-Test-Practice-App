"""시트 PNG 한 장을 12칸 이미지로 분리한다.

시트는 4행 x 3열이다. 1~3행이 문제 그리드이고 그중 (2,2)가 정답, 4행이 오답 3개다.
클라이언트는 (2,2)를 가려서 출제하고, 그 그림을 오답 3개와 섞어 보기 4개로 쓴다.
따라서 정답이 보기 몇 번인지는 섞는 클라이언트가 정한다.

분할에 필요한 것은 이미지와 좌표뿐이라, 파이썬이 아닌 클라이언트도 그대로 옮길 수 있다:

    한 칸 120x120, 칸 사이 간격 4, 시트 바깥 여백 9
    (row, col) 칸의 좌상단 = (9 + col * 124, 9 + row * 124)

사용 예:
    python -m tools.split_sheet samples/sheet/movement_grid9_walk.png out/
"""

import argparse
import os

from PIL import Image

from puzzles.common.canvas import CELL, SHEET_GAP, SHEET_MARGIN

ROWS, COLS = 4, 3


def tile_box(row: int, col: int) -> tuple[int, int, int, int]:
    """(row, col) 칸의 crop 박스. 이 계산이 분할 규격의 전부다."""
    x = SHEET_MARGIN + col * (CELL + SHEET_GAP)
    y = SHEET_MARGIN + row * (CELL + SHEET_GAP)
    return x, y, x + CELL, y + CELL


def split(sheet: Image.Image) -> list[list[Image.Image]]:
    """시트를 4x3 칸 이미지로 자른다."""
    return [[sheet.crop(tile_box(i, j)) for j in range(COLS)] for i in range(ROWS)]


def tile_name(row: int, col: int) -> str:
    """칸의 역할이 드러나는 파일 이름."""
    if row == ROWS - 1:
        return f"distractor_{col + 1}"
    return "answer" if (row, col) == (2, 2) else f"grid_{row}{col}"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sheet", help="시트 PNG 경로")
    parser.add_argument("out_dir", help="칸 이미지를 저장할 디렉터리")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    for i, row in enumerate(split(Image.open(args.sheet))):
        for j, tile in enumerate(row):
            tile.save(os.path.join(args.out_dir, f"{tile_name(i, j)}.png"))
    print(f"{ROWS * COLS}칸 -> {args.out_dir}")


if __name__ == "__main__":
    main()
