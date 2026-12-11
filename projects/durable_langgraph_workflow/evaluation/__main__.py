"""Command-line report for the frozen P8 evaluation dataset."""

import argparse
import json
from pathlib import Path
import sys

from . import build_report, load_dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, help="Versioned local JSON dataset")
    args = parser.parse_args()
    try:
        dataset = load_dataset(args.dataset) if args.dataset else load_dataset()
        report = build_report(dataset)
    except (OSError, ValueError) as exc:
        print(f"invalid dataset: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    workflow = report["workflow"]
    return 0 if workflow["passed_cases"] == workflow["planned_cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
