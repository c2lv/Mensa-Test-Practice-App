# 행내불변 매트릭스 퍼즐 생성기

멘사식 3×3 매트릭스 문제를 생성한다.
문제는 항상 **데이터로 먼저** 만들고, 렌더링은 완전히 분리되어 있다.

코드는 **주제(topic)별 패키지**로 나뉜다. 현재 구현된 주제는
`invariance`(행내불변), `rotation`(회전), `movement`(칸내이동)과 이 둘을 조합한
심화 주제 `move_rotate`(이동+회전) 넷이고, 새 주제는 `puzzles/` 아래 형제
패키지로 추가한다. 아래 설명은 `invariance` 주제 기준이고, 나머지는 각각의
절에 따로 정리했다.

출력은 클라이언트 합성용으로 고정:

| 파일 | 내용 |
|---|---|
| `{name}_grid.png` | 정답이 포함된 3×3 그리드. 클라이언트가 (2,2) 칸을 가려서 출제 |
| `{name}_choices.png` | 번호가 붙은 1×4 보기 |
| `{name}.json` | `answer_number`(보기 번호), 규칙, 시드 등 채점용 메타 |

여기에 더해, 클라이언트가 칸 단위로 쪼개 쓰기 좋은 **4×3 시트** 한 장을
`render_sheet`로 만들 수 있다. 아래 [4×3 시트](#4x3-시트) 절을 참고한다.

## 환경 구축 (uv)

이 프로젝트는 [uv](https://docs.astral.sh/uv/)로 가상환경을 만들어 실행·테스트한다.
로컬 파이썬을 직접 건드리지 않고 `.venv` 안에 의존성을 격리한다.

```bash
# 1. 가상환경 생성 (.venv 폴더가 만들어진다)
uv venv

# 2. 의존성 설치 (렌더링용 pillow, 테스트용 pytest)
uv pip install pillow pytest
```

이후 모든 명령은 `uv run`을 앞에 붙여 `.venv` 안에서 실행한다.
`uv run`은 매번 환경 상태를 확인하므로 `activate`를 따로 하지 않아도 된다.

```bash
uv run python -m pytest -q                          # 테스트
uv run python -m puzzles.invariance.generate --list # 프리셋 목록
```

CLI는 패키지 모듈이라 `python -m` 형태로 실행한다(패키지 상대임포트를 쓰므로
`python puzzles/invariance/generate.py`처럼 파일을 직접 실행하면 안 된다).

> 참고: `pyproject.toml`은 pytest 설정(저장소 루트를 import 경로에 추가)만 담은
> 최소 구성이고, 빌드/배포용 패키지 메타데이터는 없다. 의존성을 고정하고 싶으면
> `uv pip freeze > requirements.txt`로 잠가두면 된다.

## 사용법

### CLI

```bash
uv run python -m puzzles.invariance.generate --list                                 # 프리셋 목록
uv run python -m puzzles.invariance.generate frame_center --seed 7 --out ./problems  # 문제 하나 생성
uv run python -m puzzles.invariance.generate stroke_merge                            # 시드 랜덤
```

시드를 저장해두면 같은 문제를 언제든 똑같이 재생성할 수 있다.

### 파이썬에서 직접

```python
from puzzles.invariance.presets import PRESETS
from puzzles.invariance.render import render_grid, render_choices

puzzle = PRESETS["frame_center"](seed=7)
render_grid(puzzle["grid"], "grid.png")
render_choices(puzzle["choices"], "choices.png")
print(puzzle["answer_index"] + 1)   # 보기 이미지의 정답 번호
```

프리셋을 거치지 않고 규칙을 직접 지정할 수도 있다.

```python
from puzzles.invariance.attributes import generate_puzzle as attr_puzzle
from puzzles.invariance.superposition import generate_puzzle as superposed_puzzle

attr_puzzle({"shape": "col", "size": "row"}, seed=1)
superposed_puzzle({"row": "frame", "col": "center"}, seed=1)
```

## 코드 흐름

전체는 **데이터 생성**과 **렌더링**이라는 두 단계로 나뉜다. 규칙과 시드만 주면
퍼즐 데이터(dict)가 나오고, 렌더러는 그 데이터의 모양만 보고 PNG를 그린다.

```
규칙 + 시드
   │
   ▼
generate_puzzle()            ← attributes.py 또는 superposition.py
   │
   ├─ generate_grid()        정답이 든 3×3 그리드를 만든다
   │      │
   │      └─ lines.py        각 셀이 어느 라인(행/열/대각선)에 속하는지 계산
   │
   └─ make_choices()         정답 + 오답 3개로 보기를 만든다
          │
          └─ _would_be_valid()  오답 후보를 (2,2)에 넣어 규칙이 성립하면 폐기
                                 → 정답이 유일하도록 보장
   │
   ▼
puzzle = {"rule", "grid", "choices", "answer_index"}
   │
   ▼
render.py                    데이터 → PNG (셀이 dict면 속성 모델, 집합이면 중첩 모델)
   ├─ render_grid(grid)      → {name}_grid.png
   └─ render_choices(...)    → {name}_choices.png
```

### 파일별 역할과 호출 관계

- **`common/lines.py`** — 가장 아래 계층. "3×3에서 어떤 셀들이 같은 라인에
  묶이는가"만 정의한다. `line_index(방향, i, j)`는 셀이 속한 라인 번호를,
  `line_cells(방향)`는 라인별 셀 좌표 목록을 준다. 모든 주제가 공유한다.

- **`attributes.py`** / **`superposition.py`** — 서로 독립인 두 생성 모델.
  둘 다 `lines.py`에 의존하며, 똑같은 4개 함수 이름
  (`generate_grid` → `satisfies`/`_would_be_valid` → `make_choices` → `generate_puzzle`)을
  같은 방식으로 노출한다. 그래서 `presets.py`가 둘을 동일하게 다룰 수 있다.

- **`presets.py`** — 검증된 규칙 13종을 `이름 → (seed를 받아 퍼즐을 만드는 함수)`로
  묶은 표. 두 모델의 `generate_puzzle`을 규칙과 함께 감싸둔 것뿐이다.

- **`render.py`** — 생성 로직은 전혀 모르고 데이터 구조만 안다. `_draw_cell`이
  셀 타입으로 모델을 분기한다: **dict → 속성 모델**(`_draw_attr_cell`),
  **frozenset → 중첩 모델**(`_draw_element`를 요소마다 겹쳐 그림).

- **`generate.py`** — CLI. `presets.py`로 데이터를 만들고 `render.py`로 PNG 두 장과
  메타 JSON을 저장한다.

### 한 문제가 만들어지는 순서 (예: `frame_center`)

1. `PRESETS["frame_center"](seed=7)` 호출 → `superposition.generate_puzzle({"row": "frame", "col": "center"}, seed=7)`
2. `generate_grid`: 행 3개에 `frame` 풀 요소를, 열 3개에 `center` 풀 요소를 배정하고
   셀마다 합집합을 만들어 3×3 그리드 완성
3. `make_choices`: (2,2) 정답을 조금씩 변형해 오답 후보를 만들고, `_would_be_valid`로
   "이 후보를 넣어도 규칙이 성립하는지" 검사해 통과하면 폐기 → 정답 유일성 확보
4. 완성된 `puzzle` dict를 `render_grid` / `render_choices`가 PNG로 그림

## 프리셋

| 프리셋 | 규칙 |
|---|---|
| `single_row` / `single_col` / `single_diag_down` / `single_diag_up` | 모양이 한 방향 안에서 불변 |
| `attr_overlay` | 모양=열, 크기=행 |
| `attr_overlay_full` | 모양/크기/채움/테두리 두께 4중 오버레이 |
| `frame_center` | 행=테두리 장식, 열=중앙 도형 |
| `frame_center_none` | 행=테두리, 대각선=중앙 (빈 라인 허용) |
| `double_diag` | 두 대각선이 각각 요소를 가짐 |
| `stroke_merge` | 행/열 모두 선 요소, 같은 요소면 하나로 병합 |
| `zones` | 가로선 공통, 위 구역=열 불변, 아래 구역=행 불변 |
| `count` | 개수가 대각선 방향 불변 |
| `count_progression` | 안 끊긴 ↗ 대각선을 따라 개수 +1 진행 |

## 두 가지 생성 모델

**속성 모델** (`attributes.py`) — 셀 = 시각 속성 딕셔너리
`{shape, size, fill, thickness, count, above, below}`, 규칙 = `{속성: 방향}`.
속성마다 다른 방향을 걸어 오버레이를 만든다.
같은 속성에 두 방향을 동시에 걸 수는 없다(9칸이 전부 같아진다).

**중첩 모델** (`superposition.py`) — 각 라인이 시각 요소 하나를 갖고,
셀 = 자기를 지나는 라인들의 요소 합집합(`frozenset`).
같은 요소가 겹치면 하나로 보이는 성질이 집합 구조에서 그대로 나온다.
규칙 = `{방향: 요소 풀}`, 옵션으로 `allow_shared`(방향 간 요소 공유),
`allow_none`(요소 없는 라인)을 지원한다.

## 설계상 알아둘 점

**답 유일성** — 오답은 규칙이 지배하는 속성/요소만 변형해서 만들고,
후보를 (2,2)에 넣었을 때 규칙이 성립하면 폐기하고 다시 뽑는다(`_would_be_valid`).
이게 없으면 정답이 둘인 문제가 만들어진다.

**strict 대각선** — 안 끊긴 대각선은 라인이 5개인데 모서리 셀은 라인에 혼자 있다.
따라서 순수 불변으로는 그 칸에 무엇을 넣어도 규칙이 성립해 답이 정해지지 않는다.
그래서 strict 방향은 진행 규칙(값 − 라인번호 = 상수)을 쓰는 `count` 속성에만 허용한다.

**가독성 제약** (중첩 모델) — 겹쳤을 때 구분이 안 되는 요소가 한 문제에 함께 나오면
문제가 낙서처럼 보인다. `ELEMENT_FAMILIES`(그룹 단위 배제)와
`INCOMPATIBLE_PAIRS`(개별 조합 배제)로 이를 막는다.
나쁜 조합을 발견하면 계열을 묶거나 쌍을 추가하면 된다.

**채움과 테두리** — 검정 채움은 테두리 두께를 가려버려서 빗금(`hatch`)으로 대체했다.
빗금은 도형 내부에만 칠하고 테두리를 그 위에 덧그리므로 두께가 항상 보인다.

## 회전 주제 (puzzles/rotation)

글리프(도형) 하나가 라인을 따라 **회전**하거나, 회전과 부가 속성이 겹치는 문제.
셀 = `{glyph, angle, 부가 속성…}`, 규칙 = `{속성: 사양}`이고 사양은 두 가지다.

- `("invariant", 방향)` — 값이 그 방향의 라인 안에서 불변 (행내불변과 같은 개념)
- `("progress", 방향, 스텝 후보)` — 방향을 따라 한 칸 갈 때마다 값이 스텝만큼 증가.
  `angle`은 mod 360, `marker`는 mod 3으로 순환. 스텝은 후보 중 시드로 하나 고른다.

파일 구성은 `model.py`(데이터 생성) / `render.py`(글리프 7종 렌더링) /
`presets.py` / `generate.py`(CLI)로 invariance와 같은 패턴이다.
답 유일성 검증(`_would_be_valid`)과 산출물 규격도 동일하다.

```bash
uv run python -m puzzles.rotation.generate --list
uv run python -m puzzles.rotation.generate clock_row --seed 7 --out ./problems
```

| 프리셋 | 규칙 (참고 원본) |
|---|---|
| `clock_row` / `clock_diag_down` / `clock_diag_up` | 시계바늘이 행/대각선을 따라 일정 각도씩 회전 (Ex17) |
| `prongs` | 두 갈래 글리프가 열을 따라 회전 (Ex27) |
| `hammer_slide` | 방향은 행 불변, 블록 위치가 행을 따라 이동 (Ex4) |
| `arrow_tails` | 화살표가 행을 따라 회전, 꼬리 장식은 행 불변 (Ex5) |
| `dart_half` | 반쪽칠 화살촉이 행을 따라 회전, 칠한 쪽은 열 불변 (Ex10) |
| `chevron_count` | 꺾쇠가 행을 따라 회전, 점 개수는 대각선 불변 (Ex15) |
| `umbrella_fill` | 우산이 행을 따라 회전, 갓 채움은 대각선 불변 (Ex16) |

**회전 대칭 주의** — 180° 회전 대칭인 글리프(hammer)는 0°와 180°가 똑같이 보여
답이 모호해질 수 있다. 그래서 hammer의 각도 풀은 0~135°로 제한한다.
비슷한 이유로 arrow의 갈래 꼬리(`forked`)는 꼬리 끝에서 **바깥쪽**으로 그린다
(안쪽으로 그리면 반대 방향 plain 화살표와 똑같이 보인다). 새 글리프를 추가할 때는
"어떤 회전/속성 조합이 같은 그림이 되는가"를 반드시 확인할 것.

렌더링은 전방(f)/우측(r) 단위벡터 좌표계로 그리므로 어떤 각도든 자연스럽게
회전된다. 샘플 이미지는 `samples/rotation/`에서 눈으로 확인할 수 있다.

## 칸내이동 주제 (puzzles/movement)

셀 안의 **규칙적 공간**(미니격자, 띠, 고리, 모서리 등)에서 토큰이 순차적으로
이동하거나 칠이 번져 가는 문제. 셀 = `{space, pos}`, 규칙은 **표류(drift)** 하나다.

```
pos(i, j) = (base + sr×열 + sc×행) mod N
```

오른쪽 한 칸당 `sr`, 아래 한 칸당 `sc`만큼 위치가 이동한다. (sr, sc) 조합으로
가로/세로/대각 이동이 전부 표현된다(Ex1 = 오른쪽 +1, 아래 +3). 답 유일성은
구조적으로 보장된다 — 9칸이 같은 base 잔차를 공유해야 하므로 (2,2)에 다른
pos를 넣으면 항상 규칙이 깨진다.

```bash
uv run python -m puzzles.movement.generate --list
uv run python -m puzzles.movement.generate grid9_walk --seed 7 --out ./problems
```

| 프리셋 | 공간과 이동 |
|---|---|
| `grid9_walk` | 3×3 미니격자를 읽기 순서로 걷는 토큰 (Ex1) |
| `strip4_slide` | 가로 1×4 띠를 미끄러지는 토큰 (끝→처음 순환) |
| `ring8_orbit` | 원 둘레 8지점을 도는 구슬 (한 칸/두 칸씩) |
| `corners4_hop` | 사각형 네 모서리를 도는 토큰 |
| `bar4_fill` | 4칸 막대가 순차적으로 칠해짐 (가득→빈 막대 순환) |
| `pie4_fill` | 원 4분면이 시계방향으로 칠해짐 |

프리셋의 스텝 후보는 공간마다 "정갈하게 읽히는" 이동만 둔다 — grid9에 임의
스텝을 허용하면 토큰이 미니격자를 어지럽게 튀어 규칙이 안 보인다. 새 공간을
추가할 때는 `SPACES`(model.py)에 위치 개수를, `_SPACES`(render.py)에 렌더러를
등록하고 프리셋에 어울리는 스텝 후보를 정하면 된다.

## 이동+회전 조합 주제 (puzzles/move_rotate) — 심화

칸내이동과 회전을 **한 문제에 겹친** 심화 주제. 회전하는 글리프가 셀 안의
공간 위치를 옮겨 다닌다. 셀 = `{space, pos, glyph, angle}`, 규칙 = 표류(drift)
두 개를 위치와 각도에 각각 독립으로 건다.

```
pos(i, j)   = (pos_base   + px×열 + py×행) mod N
angle(i, j) = (angle_base + ax×열 + ay×행) mod 360
```

푸는 사람은 "어디로 이동하는가"와 "얼마나 회전하는가"를 **둘 다** 읽어야
답이 나온다. 보기는 4지선다를 유지한다 — 오답은 pos/angle 중 하나 이상을
변형하며, 어느 쪽이 달라도 해당 잔차가 깨져 답 유일성이 구조적으로 보장된다.

```bash
uv run python -m puzzles.move_rotate.generate --list
uv run python -m puzzles.move_rotate.generate quad_arrow --seed 7 --out ./problems
```

| 프리셋 | 공간 × 글리프 |
|---|---|
| `quad_arrow` / `quad_wedge` | 2×2 사분면을 도는 화살표 / 쐐기 |
| `ring_arrow` / `ring_wedge` | 원 둘레 4지점을 도는 화살표 / 쐐기 |

글리프는 45° 단위 8방향이 전부 다르게 보이는 것(`arrow`, `wedge`)만 쓴다 —
회전 대칭 글리프는 답이 모호해진다(회전 주제의 함정 참고). 공간은 글리프가
들어갈 크기를 고려해 이 주제 전용으로 설계했다(movement의 점 토큰 공간은
글리프를 넣기엔 좁다).

## 4x3 시트

한 문제를 **한 장**으로 내보내는 형식. 클라이언트가 보기를 칸 단위로 분리해
쓰기 위한 것이라, 12칸의 크기와 간격이 완전히 균일하다.

```
┌─────┬─────┬─────┐
│ 0,0 │ 0,1 │ 0,2 │   1~3행 = 문제 그리드
├─────┼─────┼─────┤
│ 1,0 │ 1,1 │ 1,2 │
├─────┼─────┼─────┤
│ 2,0 │ 2,1 │(2,2)│   (2,2) = 정답
├─────┼─────┼─────┤
│오답1│오답2│오답3│   4행 = 정답을 뺀 보기 3개
└─────┴─────┴─────┘
```

정답은 그리드 (2,2)에 이미 있으므로 4행에 중복해 넣지 않는다. 클라이언트는
(2,2)를 가려서 출제하고, 그 그림을 오답 3개와 **섞어** 보기 4개로 쓴다.
따라서 정답이 보기 몇 번인지는 섞는 클라이언트가 정한다.

```python
from puzzles.movement.presets import PRESETS
from puzzles.movement.render import render_sheet

render_sheet(PRESETS["grid9_walk"](7), "sheet.png")
```

### 분할 규격

이미지는 386×510 px이고, 자르는 데 필요한 것은 좌표 산술뿐이다.

```
한 칸 120×120,  칸 사이 간격 4,  바깥 여백 9
(row, col) 칸의 좌상단 = (9 + col × 124, 9 + row × 124)     row 0~3, col 0~2
```

`tools/split_sheet.py`가 이 규격의 참조 구현이다. 시트를 12장으로 잘라
역할이 드러나는 이름(`grid_00`…`grid_21`, `answer`, `distractor_1`~`3`)으로 저장한다.

```bash
uv run python -m tools.split_sheet samples/sheet/movement_grid9_walk.png out/
```

잘라낸 칸은 렌더러가 그린 원본 칸과 픽셀 단위로 같다(`tests/test_sheet.py`가 확인).

## 테스트

```bash
uv run python -m pytest -q
```

전체 117개 테스트가 통과하면 정상이다. 견고성까지 보려면 프리셋 전체를
여러 시드로 돌려 생성 중 예외가 없는지 스윕한다.

```bash
uv run python -c "from puzzles.invariance.presets import PRESETS; [PRESETS[n](s) for n in PRESETS for s in range(200)]; print('OK')"
```

리팩토링 전후 동작이 같은지 확인하려면 골든 해시를 대조한다.

```python
# golden.py
import hashlib, json, os
from puzzles.invariance.presets import PRESETS
from puzzles.invariance.render import render_grid, render_choices

os.makedirs("_golden", exist_ok=True)
out = {}
for name in sorted(PRESETS):
    for seed in (7, 21, 33):
        p = PRESETS[name](seed)
        g, c = f"_golden/{name}_{seed}_g.png", f"_golden/{name}_{seed}_c.png"
        render_grid(p["grid"], g)
        render_choices(p["choices"], c)
        h = lambda f: hashlib.md5(open(f, "rb").read()).hexdigest()
        out[f"{name}_{seed}"] = [h(g), h(c), p["answer_index"]]
json.dump(out, open("hashes.json", "w"), indent=0, sort_keys=True)
```

## 파일 구조

주제(topic)별로 패키지를 나눈다. 새 주제는 `puzzles/` 아래 형제 폴더로 추가하고,
그 주제의 테스트는 `tests/` 아래 같은 이름의 폴더에 둔다.

```
puzzles/
├─ __init__.py
├─ common/              주제들이 실제로 공유하는 코드
│  ├─ lines.py          라인(행/열/대각선) 정의 — 최하위 계층
│  ├─ canvas.py         그리드/보기/시트 PNG 출력 레이어 (주제는 셀 그리는 법만 정함)
│  └─ cli.py            생성 CLI 공용 레이어 (산출물 규격 처리)
├─ invariance/          주제 1: 행내불변
│  ├─ attributes.py     속성 모델
│  ├─ superposition.py  중첩 모델
│  ├─ render.py         데이터 → PNG (셀 타입으로 모델 분기)
│  ├─ presets.py        검증된 문제 유형 13종
│  └─ generate.py       CLI
├─ rotation/            주제 2: 회전
│  ├─ model.py          회전 모델 (invariant / progress 사양)
│  ├─ render.py         글리프 7종 렌더링 (회전 좌표계)
│  ├─ presets.py        검증된 문제 유형 9종
│  └─ generate.py       CLI
├─ movement/            주제 3: 칸내이동
│  ├─ model.py          표류(drift) 모델
│  ├─ render.py         공간 6종 렌더링
│  ├─ presets.py        검증된 문제 유형 6종
│  └─ generate.py       CLI
└─ move_rotate/         주제 4(심화): 이동+회전 조합
   ├─ model.py          이중 표류 모델 (pos + angle)
   ├─ render.py         공간 2종 × 글리프 2종
   ├─ presets.py        검증된 문제 유형 4종
   └─ generate.py       CLI
tools/
└─ split_sheet.py       4x3 시트를 12칸으로 분리 (클라이언트 참조 구현)
tests/
├─ invariance/
├─ rotation/
├─ movement/
├─ move_rotate/
└─ test_sheet.py        시트 배치와 칸 분리 계약 (주제를 가로지름)
samples/                프리셋별 샘플 이미지 (시각 확인용)
pyproject.toml          pytest 설정 (import 경로 = 저장소 루트)
```

> 공용 코드는 여러 주제가 **실제로 공유하는 것만** `puzzles/common/`에 둔다.
> (rotation 추가 시점에 `lines.py`가, 세 주제가 갖춰진 뒤 출력/CLI 중복이
> 3벌이 되어 `canvas.py`·`cli.py`가 추출됐다. 각 주제의 `render.py`는
> 셀 하나 그리는 법만, `generate.py`는 프리셋·추가 메타 키만 정의한다.)

## 미구현

- Ex22 원본처럼 구역 안 글리프의 좌우 위치가 흔들리는 연출 (현재는 중앙 정렬 고정)
