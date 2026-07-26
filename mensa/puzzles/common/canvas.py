"""PNG 출력 공용 레이어. 출력 형태는 세 가지다.

- render_grid   : 정답 포함 3x3 그리드
- render_choices: 번호 붙은 1xN 보기
- render_sheet  : 4x3 시트 (그리드 + 오답을 한 장에, 클라이언트가 칸별로 분리)

셀 하나를 그리는 법(draw_cell)만 주제가 정하고, 캔버스 배치·셀 테두리·
보기 번호는 여기서 동일하게 처리한다.

draw_cell(img, draw, cell, x, y): (x, y)는 셀 좌상단 좌표.
"""

from PIL import Image, ImageDraw, ImageFont

CELL = 120     # 셀 한 변(px)
GAP = 16       # 셀 사이 간격
BOX_LINE = 2   # 셀 테두리 두께


def _cell_box(draw, x: int, y: int):
    draw.rectangle([x, y, x + CELL, y + CELL], outline="black", width=BOX_LINE)


def render_grid(grid: list[list], path: str, draw_cell):
    """정답 포함 3x3 그리드 PNG 저장."""
    side = 3 * CELL + 4 * GAP
    img = Image.new("RGB", (side, side), "white")
    draw = ImageDraw.Draw(img)
    for i in range(3):
        for j in range(3):
            x = GAP + j * (CELL + GAP)
            y = GAP + i * (CELL + GAP)
            _cell_box(draw, x, y)
            draw_cell(img, draw, grid[i][j], x, y)
    img.save(path)


def render_choices(choices: list, path: str, draw_cell):
    """번호 붙은 1xN 보기 PNG 저장."""
    n = len(choices)
    label_h = 44
    width = n * CELL + (n - 1) * GAP + 2 * GAP
    height = label_h + CELL + GAP
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=32)
    for k, cell in enumerate(choices):
        x = GAP + k * (CELL + GAP)
        draw.text((x + 8, 6), str(k + 1), fill="black", font=font)
        _cell_box(draw, x, label_h)
        draw_cell(img, draw, cell, x, label_h)
    img.save(path)


# --- 4x3 시트 ----------------------------------------------------------------
# 그리드와 오답을 한 장에 담되, 칸 크기와 간격을 균일하게 유지해
# 클라이언트가 좌표 산술만으로 12칸을 잘라 쓸 수 있게 한다 (tools/split_sheet.py).

SHEET_MARGIN = 9    # 시트 바깥 여백
SHEET_GAP = 4       # 카드 사이 간격
SHEET_LINE = 3      # 시트 외곽선 두께
CARD_RADIUS = 4     # 셀 카드 모서리
SHEET_RADIUS = 8    # 시트 외곽 모서리
CARD_COLOR = "#cccccc"
SHEET_COLOR = "#1a1a1a"


def _render_tile(cell, draw_cell) -> Image.Image:
    """셀 하나를 독립된 카드 이미지로 그린다.

    셀 렌더러는 x, y를 오프셋으로만 쓰므로 원점(0, 0)에 그리면 된다.
    타일 크기로 잘리므로 셀 밖으로 삐져나온 그림이 이웃 칸을 침범하지 않는다.
    """
    tile = Image.new("RGB", (CELL, CELL), "white")
    draw = ImageDraw.Draw(tile)
    draw_cell(tile, draw, cell, 0, 0)
    draw.rounded_rectangle([0, 0, CELL - 1, CELL - 1],
                           radius=CARD_RADIUS, outline=CARD_COLOR)
    return tile


def render_sheet(puzzle: dict, path: str, draw_cell):
    """4x3 시트 PNG 저장: 1~3행 = 그리드, 4행 = 정답을 뺀 보기 3개.

    셀을 하나씩 따로 그려 시트에 붙인다. 정답은 그리드 (2,2)에 이미 있으므로
    4행에 중복해 넣지 않는다 — 클라이언트가 (2,2)를 가려서 출제하고
    그 그림을 오답 3개와 섞어 보기 4개로 쓴다.
    """
    distractors = [c for k, c in enumerate(puzzle["choices"])
                   if k != puzzle["answer_index"]]
    rows = list(puzzle["grid"]) + [distractors]
    n_rows, n_cols = len(rows), len(rows[0])
    stride = CELL + SHEET_GAP
    width = 2 * SHEET_MARGIN + n_cols * CELL + (n_cols - 1) * SHEET_GAP
    height = 2 * SHEET_MARGIN + n_rows * CELL + (n_rows - 1) * SHEET_GAP

    sheet = Image.new("RGB", (width, height), "white")
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            sheet.paste(_render_tile(cell, draw_cell),
                        (SHEET_MARGIN + j * stride, SHEET_MARGIN + i * stride))
    ImageDraw.Draw(sheet).rounded_rectangle(
        [1, 1, width - 2, height - 2], radius=SHEET_RADIUS,
        outline=SHEET_COLOR, width=SHEET_LINE)
    sheet.save(path)