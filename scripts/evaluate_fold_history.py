"""Evaluate calibration over the fold-history store (Round 22, PR 22.2; protocol §22.2).

Reads the fold-history store (default ``data/track-record/fold-history.jsonl``
on the data branch — a missing file is an empty store, 0 rows) and
reports the expanding-Platt evaluation with the §22.2 verdict:
"insufficient history" below 100 settled forward rows, "bar met"
when >= 100 forward rows exist and the calibrated-vs-raw Brier
difference 95% CI lies entirely below zero, else "bar not met".
The switch to calibrated P(up) (rule v1.2.0) is a later PR, not
this one — this script only evaluates and reports.

Usage:
  python3 scripts/evaluate_fold_history.py
      [--store PATH] [--output PATH]

Stdlib only. Run from the repo root.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit.calibration_eval import (
    evaluate_store,
    render_evaluation_text,
)

DEFAULT_STORE = "data/track-record/fold-history.jsonl"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", default=DEFAULT_STORE,
                        help="fold-history JSONL path "
                             "(default: %(default)s)")
    parser.add_argument("--output", default=None,
                        help="write the JSON result to PATH")
    args = parser.parse_args(argv)
    result = evaluate_store(args.store)
    print(render_evaluation_text(result))
    if args.output is not None:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2, sort_keys=True)
                          + "\n", encoding="utf-8")
        print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
