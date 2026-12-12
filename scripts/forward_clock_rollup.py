"""Forward-clock rollup: a blocker census from persisted run
summaries (Round 28, PR 28.2; protocol ``docs/round-28-protocol.md``
§28.2).

Read-only. It reads a ``run-summaries.jsonl`` file — one JSON
line per completed daily run, written by
``scripts/track_record_daily.py`` — from a local path argument
(no network) and reports, per symbol:

- runs observed (summaries carrying a diagnostic for the symbol);
- counts by diagnostic ``reason`` and by diagnostic ``outcome``;
- first/last run dates (the summaries' ``as_of`` values);
- the count of ``knn15_5d`` model calls logged (diagnostics with
  outcome ``model_call_made``).

Output is deterministic JSON (sorted keys) followed by a short
human table. A missing or empty file reports zero runs plainly —
that is the state before the first persisted run, not an error.
The script never writes to the log, the summaries, or the data
branch; it only reads the one file it is pointed at.

Stdlib only. Run from the repo root:

``python3 scripts/forward_clock_rollup.py [PATH]``

``PATH`` defaults to ``data/track-record/run-summaries.jsonl``.
"""
import argparse
import json
import sys
from pathlib import Path


def load_summaries(path):
    """Read run summaries from ``path``; missing/empty -> [].

    Blank lines are skipped. A malformed line raises ValueError
    naming the line — a corrupt summaries file must fail loudly,
    never silently under-count.
    """
    path = Path(path)
    if not path.exists():
        return []
    summaries = []
    for lineno, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"{path}:{lineno}: not valid JSON ({exc})") from exc
        if not isinstance(row, dict):
            raise TypeError(
                f"{path}:{lineno}: summary is not a JSON object")
        summaries.append(row)
    return summaries


def rollup(summaries):
    """Aggregate summaries into the per-symbol census dict.

    Deterministic: symbols sorted, count mappings sorted by key
    at render time, dates compared as ISO strings. A summary
    without ``forward_clock_diagnostics`` (a pre-27.3 shape, if
    one is ever fed in) contributes its run date to the total
    but no per-symbol diagnostic.
    """
    symbols = {}
    dates = []
    for summary in summaries:
        as_of = summary.get("as_of")
        if isinstance(as_of, str):
            dates.append(as_of)
        diagnostics = summary.get("forward_clock_diagnostics")
        if not isinstance(diagnostics, dict):
            continue
        for symbol, diagnostic in diagnostics.items():
            entry = symbols.setdefault(symbol, {
                "runs_observed": 0,
                "reasons": {},
                "outcomes": {},
                "first_run_date": None,
                "last_run_date": None,
                "knn15_5d_model_calls": 0,
            })
            entry["runs_observed"] += 1
            if isinstance(as_of, str):
                if (entry["first_run_date"] is None
                        or as_of < entry["first_run_date"]):
                    entry["first_run_date"] = as_of
                if (entry["last_run_date"] is None
                        or as_of > entry["last_run_date"]):
                    entry["last_run_date"] = as_of
            if not isinstance(diagnostic, dict):
                continue
            reason = diagnostic.get("reason")
            if isinstance(reason, str):
                entry["reasons"][reason] = (
                    entry["reasons"].get(reason, 0) + 1)
            outcome = diagnostic.get("outcome")
            if isinstance(outcome, str):
                entry["outcomes"][outcome] = (
                    entry["outcomes"].get(outcome, 0) + 1)
                if outcome == "model_call_made":
                    entry["knn15_5d_model_calls"] += 1
    return {
        "runs_observed": len(summaries),
        "first_run_date": min(dates) if dates else None,
        "last_run_date": max(dates) if dates else None,
        "symbols": {symbol: symbols[symbol]
                    for symbol in sorted(symbols)},
    }


def render_table(census):
    """Short human table for ``census`` (the JSON is authoritative)."""
    lines = [
        f"runs observed: {census['runs_observed']}",
    ]
    if census["runs_observed"] == 0:
        lines.append(
            "no persisted run summaries — zero runs observed")
        return "\n".join(lines)
    lines.append(
        f"run dates: {census['first_run_date']} .. "
        f"{census['last_run_date']}")
    header = (f"{'symbol':<14} {'runs':>5} {'knn15_5d':>9}  "
              "reasons (count)")
    lines.append(header)
    lines.append("-" * len(header))
    for symbol, entry in census["symbols"].items():
        reasons = ", ".join(
            f"{reason}={count}"
            for reason, count in sorted(entry["reasons"].items()))
        lines.append(
            f"{symbol:<14} {entry['runs_observed']:>5} "
            f"{entry['knn15_5d_model_calls']:>9}  {reasons}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path", nargs="?",
        default="data/track-record/run-summaries.jsonl",
        help="run-summaries.jsonl to read (local path; default "
             "data/track-record/run-summaries.jsonl)")
    args = parser.parse_args(argv)
    try:
        summaries = load_summaries(args.path)
    except (ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    census = rollup(summaries)
    print(json.dumps(census, indent=2, sort_keys=True))
    print()
    print(render_table(census))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
