"""문제 생성 CLI 공용 레이어.

주제별 generate.py가 프리셋·렌더러·추가 메타 키를 넘겨 호출한다.
산출물 규격(PNG 두 장 + 메타 JSON)은 모든 주제에서 동일하다.
"""

import argparse
import json
import os
import random


def save(puzzle: dict, preset: str, seed: int, out_dir: str, name: str,
         render_grid, render_choices, extra_keys: tuple = ()) -> dict:
    """PNG 두 장과 메타 JSON을 저장하고 메타를 반환한다."""
    os.makedirs(out_dir, exist_ok=True)
    grid_path = os.path.join(out_dir, f"{name}_grid.png")
    choices_path = os.path.join(out_dir, f"{name}_choices.png")
    render_grid(puzzle["grid"], grid_path)
    render_choices(puzzle["choices"], choices_path)

    meta = {
        "preset": preset,
        "seed": seed,
        **{k: puzzle[k] for k in extra_keys},          # 주제별 추가 정보 (glyph, space 등)
        "rule": puzzle["rule"],
        "answer_index": puzzle["answer_index"],       # 0부터
        "answer_number": puzzle["answer_index"] + 1,  # 보기 이미지의 번호와 일치
        "grid_image": grid_path,
        "choices_image": choices_path,
    }
    with open(os.path.join(out_dir, f"{name}.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return meta


def run(doc: str, presets: dict, render_grid, render_choices, extra_keys: tuple = ()):
    """인자를 파싱해 프리셋 하나를 생성·저장한다. 주제별 generate.py의 진입점이 호출한다."""
    parser = argparse.ArgumentParser(
        description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("preset", nargs="?", choices=sorted(presets))
    parser.add_argument("--list", action="store_true", help="프리셋 목록 출력")
    parser.add_argument("--seed", type=int, default=None, help="미지정 시 랜덤")
    parser.add_argument("--out", default=".", help="출력 디렉터리")
    parser.add_argument("--name", default=None, help="파일 이름 접두어 (기본: {preset}_{seed})")
    args = parser.parse_args()

    if args.list:
        print("\n".join(sorted(presets)))
        return
    if not args.preset:
        parser.error("preset을 지정하거나 --list를 쓰세요")

    seed = args.seed if args.seed is not None else random.randrange(10 ** 6)
    puzzle = presets[args.preset](seed)
    name = args.name or f"{args.preset}_{seed}"
    print(json.dumps(
        save(puzzle, args.preset, seed, args.out, name,
             render_grid, render_choices, extra_keys),
        ensure_ascii=False))