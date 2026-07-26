# 샘플 이미지 안내

`samples/` 폴더의 이미지가 무엇인지, 어떻게 만들어졌는지, 그리고 그 외에
새 문제 이미지를 만들려면 어떻게 하는지 정리한다.

## 샘플이란

주제(topic)별 프리셋이 실제로 어떤 그림을 내는지 **눈으로 확인**하기 위한
참고용 이미지다. 세 주제 각각의 모든 프리셋을 **시드 7 고정**으로 한 장씩 뽑았다.

```
samples/
├─ invariance/   프리셋 13종 × (grid + choices)
├─ rotation/     프리셋 9종  × (grid + choices)
├─ movement/     프리셋 6종  × (grid + choices)
├─ move_rotate/  프리셋 4종  × (grid + choices) — 이동+회전 조합(심화)
├─ sheet/        4×3 시트 형식 (주제별 2종)
└─ split/        시트를 12칸으로 분리한 결과 (2종)
```

파일 이름은 `{preset}_grid.png`(정답 포함 3×3 그리드)와
`{preset}_choices.png`(번호 붙은 1×4 보기) 두 종류다. 샘플은 시각 검증용이라
채점 메타(JSON)는 만들지 않는다 — JSON이 필요하면 아래 CLI로 생성한다.

## 어떻게 만들었나

각 주제의 `presets.PRESETS`(이름 → 퍼즐 생성 함수)를 순회하며, 시드 7로 만든
퍼즐 데이터를 그 주제의 `render_grid` / `render_choices`에 넘겨 PNG로 저장했다.
아래 스크립트가 한 주제의 샘플 전체를 만든다(주제 이름만 바꾸면 된다).

```python
# make_samples.py  —  uv run python make_samples.py
import os
from puzzles.movement.presets import PRESETS          # ← 주제만 교체
from puzzles.movement.render import render_grid, render_choices

out = "samples/movement"                               # ← 주제만 교체
os.makedirs(out, exist_ok=True)
for name in sorted(PRESETS):
    puzzle = PRESETS[name](7)                          # 시드 7 고정
    render_grid(puzzle["grid"], f"{out}/{name}_grid.png")
    render_choices(puzzle["choices"], f"{out}/{name}_choices.png")
print(f"{len(PRESETS)} presets -> {out}")
```

세 주제(`invariance` / `rotation` / `movement`)에 대해 import 두 줄과 `out`만
바꿔 세 번 돌리면 `samples/` 전체가 재생성된다.

## 샘플 외에 새 이미지를 만들려면

용도에 따라 세 가지 방법이 있다.

### 방법 A — CLI (권장, 채점 메타까지 나옴)

한 문제를 PNG 두 장 + 메타 JSON으로 저장한다. 실제 출제/채점에 쓸 산출물은
이 방법으로 만든다.

```bash
uv run python -m puzzles.invariance.generate --list                 # 프리셋 목록
uv run python -m puzzles.invariance.generate frame_center --seed 7 --out ./problems
uv run python -m puzzles.rotation.generate  clock_row    --seed 7 --out ./problems
uv run python -m puzzles.movement.generate  grid9_walk   --seed 7 --out ./problems
uv run python -m puzzles.move_rotate.generate quad_arrow --seed 7 --out ./problems
```

옵션: `--seed`(미지정 시 랜덤), `--out`(출력 폴더), `--name`(파일 접두어,
기본 `{preset}_{seed}`). 시드를 적어두면 같은 문제를 언제든 똑같이 재생성할 수
있다. 산출물은 `{name}_grid.png` / `{name}_choices.png` / `{name}.json` 세 개다.

### 방법 B — 프리셋 + 파이썬 (여러 시드를 한 번에)

한 프리셋을 여러 시드로 대량 생성하거나, 저장 경로/후처리를 직접 다룰 때 쓴다.

```python
from puzzles.rotation.presets import PRESETS
from puzzles.rotation.render import render_grid, render_choices

for seed in range(10):
    p = PRESETS["clock_row"](seed)
    render_grid(p["grid"], f"clock_row_{seed}_grid.png")
    render_choices(p["choices"], f"clock_row_{seed}_choices.png")
    print(seed, "정답 번호:", p["answer_index"] + 1)   # 보기 이미지의 정답 번호
```

퍼즐 딕셔너리 공통 키: `grid`(3×3 데이터), `choices`(보기 목록),
`answer_index`(정답 0-베이스). 주제별 추가 키: invariance `rule`,
rotation `glyph`·`rule`, movement `space`·`rule`.

### 방법 C — 프리셋을 거치지 않고 규칙을 직접 지정

기존 프리셋에 없는 새 규칙/글리프/공간 조합을 시험할 때 쓴다. 각 주제의
`generate_puzzle`을 직접 부른다.

```python
# 행내불변: 규칙 = {속성: 방향}
from puzzles.invariance.attributes import generate_puzzle as attr_puzzle
from puzzles.invariance.superposition import generate_puzzle as superposed_puzzle
attr_puzzle({"shape": "col", "size": "row"}, seed=1)
superposed_puzzle({"row": "frame", "col": "center"}, seed=1, allow_shared=False)

# 회전: generate_puzzle(글리프, 규칙). 규칙 = {속성: 사양}
#   사양 = ("invariant", 방향) 또는 ("progress", 방향, 스텝후보)
from puzzles.rotation.model import generate_puzzle as rot_puzzle
rot_puzzle("clock", {"angle": ("progress", "row", (45, -45))}, seed=1)

# 칸내이동: generate_puzzle(공간, 스텝후보). 스텝 = (step_x, step_y) 목록
from puzzles.movement.model import generate_puzzle as mov_puzzle
mov_puzzle("grid9", [(1, 3), (3, 1)], seed=1)

# 이동+회전 조합(심화): generate_puzzle(공간, 글리프, 위치 스텝후보, 각도 스텝후보)
from puzzles.move_rotate.model import generate_puzzle as mr_puzzle
mr_puzzle("ring4", "wedge", [(1, 0), (0, 1)], [(45, 0), (90, 0)], seed=1)
```

렌더링은 방법 B와 같다 — 반환된 `puzzle["grid"]` / `puzzle["choices"]`를 그 주제의
`render_grid` / `render_choices`에 넘기면 된다. 규칙이 유효하지 않으면(예: 라인 수보다
값이 적음) `generate_puzzle`이 예외를 던지므로, 새 조합은 먼저 한 번 돌려서 확인한다.

### 방법 D — 4×3 시트와 칸 분리

한 문제를 한 장으로 내보내고, 클라이언트처럼 12칸으로 잘라 보는 방법이다.
형식 설명은 [README의 4x3 시트](README.md#4x3-시트) 절에 있다.

```python
from puzzles.movement.presets import PRESETS
from puzzles.movement.render import render_sheet

render_sheet(PRESETS["grid9_walk"](7), "samples/sheet/movement_grid9_walk.png")
```

```bash
uv run python -m tools.split_sheet samples/sheet/movement_grid9_walk.png out/
```

칸 이미지는 `grid_00`~`grid_21`(문제 그리드 8칸), `answer`(정답, 시트의 (2,2)),
`distractor_1`~`3`(오답)으로 저장된다. 보기 4개는 `answer` + `distractor` 3장을
클라이언트가 섞어 만든다.

## 산출물 규격 (참고)

| 파일 | 내용 |
|---|---|
| `{name}_grid.png` | 정답이 포함된 3×3 그리드. 클라이언트가 (2,2) 칸을 가려서 출제 |
| `{name}_choices.png` | 번호가 붙은 1×4 보기 |
| `{name}.json` | `answer_number`(보기 번호), 규칙, 시드 등 채점용 메타 (CLI만 생성) |

이 규격은 클라이언트 합성용으로 고정이다(변경 금지). 프리셋 목록과 각 주제의
규칙 설명은 [README.md](README.md)를 참고한다.