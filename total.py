from __future__ import annotations

import argparse
from pathlib import Path

from src.mcp.marp.dt.radiosw.ct.prompts.gen_test_case_prompt.test_case_prompt import (
    build_prompt_from_file,
    get_gen_test_case_prompt,
    load_prompt_assets,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a unit-test generation prompt for a C/C++ service function."
    )
    parser.add_argument("source_file", help="Path to the target C/C++ source file")
    parser.add_argument(
        "--base-dir",
        default=str(Path(__file__).resolve().parent),
        help="Directory containing prompt.md and optional macros.json",
    )
    parser.add_argument("--output", help="Optional file path for writing the generated prompt")
    args = parser.parse_args()

    assets = load_prompt_assets(base_dir=args.base_dir)
    prompt = build_prompt_from_file(args.source_file, assets=assets)
    if args.output:
        Path(args.output).write_text(prompt, encoding="utf-8")
    else:
        print(prompt)
    return 0




if __name__ == "__main__":
    raise SystemExit(main())
