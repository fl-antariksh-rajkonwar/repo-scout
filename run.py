"""CLI entry point for repo-scout."""

from __future__ import annotations

import sys


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python run.py <stage>")
        print("Available stages right now: stage1, stage2, stage3, stage4, stage5")
        return 1

    command = argv[1].lower()
    if command == "stage1":
        from stage1_search import run_stage1

        run_stage1()
        return 0
    if command == "stage2":
        from stage2_filter import run_stage2

        run_stage2()
        return 0
    if command == "stage3":
        from stage3_score import run_stage3

        run_stage3()
        return 0
    if command == "stage4":
        from stage4_research import run_stage4

        run_stage4()
        return 0
    if command == "stage5":
        from stage5_teardown import run_stage5

        run_stage5()
        return 0

    print(f"Unknown command: {command}")
    print("Available stages right now: stage1, stage2, stage3, stage4, stage5")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
