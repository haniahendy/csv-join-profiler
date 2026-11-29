"""Command line entry point."""

from __future__ import annotations

import argparse
import csv
import json
import sys

from .joincheck import check_join


def _load(path: str):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="joinprof",
        description="Profile join keys between two CSVs before joining.")
    parser.add_argument("left")
    parser.add_argument("right")
    parser.add_argument("--on", action="append", required=True,
                        help="key column; repeat for composite keys")
    args = parser.parse_args(argv)

    report = check_join(_load(args.left), _load(args.right), args.on,
                        left_name=args.left, right_name=args.right)
    print(json.dumps({
        "keys": report.key_columns,
        "left": {"rows": report.left_rows, "null_keys": report.left_key_nulls,
                 "match_rate": round(report.left_match_rate, 4),
                 "key_type": report.left_type},
        "right": {"rows": report.right_rows, "null_keys": report.right_key_nulls,
                  "match_rate": round(report.right_match_rate, 4),
                  "key_type": report.right_type},
        "estimated_join_rows": report.estimated_join_rows,
        "fanout": {"max": report.max_fanout, "avg": report.avg_fanout},
        "type_mismatch": report.type_mismatch,
        "sample_unmatched_left_keys": report.sample_unmatched_left,
        "warnings": report.warnings,
    }, indent=2))
    return 1 if report.warnings else 0


if __name__ == "__main__":
    sys.exit(main())
