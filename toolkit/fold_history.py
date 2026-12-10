"""Fold-history store for calibrated forward probabilities (Round 22, PR 22.2; protocol §22.2).

The v2 backtest (Round 13, PR 13.1) showed knn15's calibration did
NOT clear its own bar (calibrated Brier 0.2336 vs raw 0.2364, diff
-0.0028 with 95% CI [-0.0071, +0.0014] — the interval straddles
zero), so P(up) stays the RAW neighbour fraction (rule v1.1.0). The
Platt layer that would calibrate it needs an expanding fold history
the daily runner did not maintain. This module is that history:
one row per settled knn15_5d prediction, appended by the daily
runner when it settles a knn15_5d call — never by hand, never by a
new workflow.

Store discipline (same as ``calls-v2.jsonl``, see
``toolkit/decision_log.py``): append-only JSONL, hash-chained —
every row stores ``prev_hash`` (the sha256 of the previous row's
canonical JSON bytes; the first row stores ``"genesis"``). A row is
never edited in place; ``verify_fold_chain`` fails loudly on any
broken link, which is how a tampered old row is caught. The file
lives on the data branch (``data/track-record``) as
``fold-history.jsonl``, next to ``calls-v2.jsonl``; it is NOT a
main-branch file.

Row fields (pre-registered in ``docs/round-22-protocol.md`` §22.2):

- ``prediction_date`` — the call's date (YYYY-MM-DD).
- ``symbol`` — the watchlist ticker.
- ``rule_id`` / ``rule_version`` — ``"knn15_5d"`` / ``"1.1.0"``
  (the switch to calibrated P(up) is rule v1.2.0, a later PR).
- ``p_up_raw`` — the raw P(up) the call logged as ``confidence``.
- ``realised_direction`` — ``"up"`` when the realised close is
  above the entry close, else ``"down"``. A zero realised return
  counts as ``"down"`` — the same rule ``settle_call`` uses for
  its ``outcome_up`` (realised > 0 -> 1, else 0) — so the fold
  outcome and the track-record Brier agree on every settled call.
- ``horizon_days`` — 5.
- ``source`` — ``"forward"`` (a live settled call) or
  ``"backtest"`` (a retained v2 walk-forward fold). Backfill: the
  v2 harness did NOT retain per-fold records (verified 2026-12-10
  — see the forward model card), so the store starts empty and
  holds forward rows only; no reconstruction, no re-tuning.
- ``training_window_bars`` — the trailing-bar window the rule
  trained on (1008 for knn15_5d v1.1.0).

One settled prediction per (prediction_date, symbol, rule_id):
``append_fold_row`` refuses a duplicate, so a re-run can never
double-append a row the runner already wrote.

Original code for this toolkit. Research only.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from toolkit.decision_log import (
    GENESIS_PREV_HASH,
    canonical_row_bytes,
    row_hash,
)

__all__ = [
    "FOLD_HISTORY_FILE",
    "GENESIS_PREV_HASH",
    "KNOWN_TRAINING_WINDOWS",
    "append_fold_row",
    "fold_row_from_settled_call",
    "load_fold_history",
    "verify_fold_chain",
]

# File name on the data branch (``data/track-record``), next to
# ``calls-v2.jsonl``. The store is data, never a main-branch file.
FOLD_HISTORY_FILE = "fold-history.jsonl"

# Training window (bars) fixed by (rule_id, rule_version). The
# window is part of the rule definition in the forward model card,
# so a settled call logged before this PR recorded the field (see
# ``fold_row_from_settled_call``) still resolves to the window its
# rule version used — never guessed from the current code.
KNOWN_TRAINING_WINDOWS = {
    ("knn15_5d", "1.1.0"): 1008,
}

_REQUIRED = ("prediction_date", "symbol", "rule_id", "rule_version",
             "p_up_raw", "realised_direction", "horizon_days",
             "source", "training_window_bars")
_SOURCES = ("forward", "backtest")
_DIRECTIONS = ("up", "down")


def _parse_date(value, field):
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise ValueError(f"{field} must be a YYYY-MM-DD date, got {value!r}") from None


def _validate_row(row):
    """Validate a fold row's fields. Raises ValueError on any fault."""
    if not isinstance(row, dict):
        raise ValueError("fold row must be a dict")  # noqa: TRY004
    for field in _REQUIRED:
        if field not in row or row[field] in (None, ""):
            raise ValueError(f"fold row is missing required field: {field}")
    _parse_date(row["prediction_date"], "prediction_date")
    for field in ("symbol", "rule_id", "rule_version"):
        if not isinstance(row[field], str) or not row[field].strip():
            raise ValueError(f"{field} must be a non-empty string, "
                             f"got {row[field]!r}")
    p_up = row["p_up_raw"]
    if isinstance(p_up, bool) or not isinstance(p_up, (int, float)):
        # Toolkit convention is ValueError for all input validation.
        raise ValueError(  # noqa: TRY004
            f"p_up_raw must be a number in [0, 1], got {p_up!r}")
    if not 0.0 <= float(p_up) <= 1.0:
        raise ValueError(f"p_up_raw must be in [0, 1], got {p_up!r}")
    if row["realised_direction"] not in _DIRECTIONS:
        raise ValueError("realised_direction must be 'up' or 'down', got "
                         f"{row['realised_direction']!r}")
    horizon = row["horizon_days"]
    if isinstance(horizon, bool) or not isinstance(horizon, int) \
            or horizon < 1:
        raise ValueError(f"horizon_days must be a positive integer, got {horizon!r}")
    if row["source"] not in _SOURCES:
        raise ValueError(f"source must be one of {_SOURCES}, got {row['source']!r}")
    window = row["training_window_bars"]
    if isinstance(window, bool) or not isinstance(window, int) \
            or window < 1:
        raise ValueError("training_window_bars must be a positive "
                         f"integer, got {window!r}")


def load_fold_history(path):
    """Read all fold rows from a JSONL store, in file order.

    Missing file -> empty list. The store starts empty (no v2
    backfill was retained — see the module docstring), so a missing
    file is the normal pre-first-settlement state, not an error.
    """
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _chain_prev_hash(path):
    """prev_hash for a new row: the hash of the last row, or genesis."""
    rows = load_fold_history(path)
    if not rows:
        return GENESIS_PREV_HASH
    return row_hash(rows[-1])


def append_fold_row(path, row):
    """Append one fold row, chaining it to the previous row.

    Validates every field and refuses a duplicate (same
    prediction_date + symbol + rule_id — one settled prediction
    per ticker per date per rule). Returns the stored row (with
    ``prev_hash``). Never overwrites, never edits an existing row.
    """
    _validate_row(row)
    existing = load_fold_history(path)
    for old in existing:
        if (old.get("prediction_date") == row["prediction_date"]
                and old.get("symbol") == row["symbol"]
                and old.get("rule_id") == row["rule_id"]):
            raise ValueError(
                f"fold row already exists for {row['symbol']} on "
                f"{row['prediction_date']} ({row['rule_id']}) — "
                "one settled prediction per ticker per date per rule; "
                "refusing to double-append")
    stored = dict(row)
    stored["prev_hash"] = _chain_prev_hash(path)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n": text mode translates "\n" to CRLF on Windows,
    # but the publish invariant compares bytes and git stores LF —
    # the log must be LF on every OS (PR 7.0 Windows fix, same as
    # toolkit/decision_log.py).
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(stored, sort_keys=True, default=str) + "\n")
    return stored


def verify_fold_chain(path):
    """Check the hash chain of a fold-history store.

    Empty list means the chain holds. Checks, per row in order:
    a row's ``prev_hash`` must link to the hash of the row before
    it (the first row links to ``"genesis"``), and no
    (prediction_date, symbol, rule_id) may repeat — so editing
    even the last row, or inserting a duplicate, is caught. A
    missing file verifies clean (the store starts empty).
    """
    rows = load_fold_history(path)
    problems = []
    expected = GENESIS_PREV_HASH
    seen = set()
    for i, row in enumerate(rows):
        if "prev_hash" in row and row["prev_hash"] != expected:
            problems.append(
                f"row {i}: prev_hash mismatch — expected "
                f"{expected[:12]}…, found "
                f"{str(row['prev_hash'])[:12]}… "
                f"(row {i - 1} changed, or this row was inserted)")
        key = (row.get("prediction_date"), row.get("symbol"),
               row.get("rule_id"))
        if key in seen:
            problems.append(
                f"row {i}: duplicate fold row for {key[1]} on "
                f"{key[0]} ({key[2]})")
        seen.add(key)
        expected = row_hash(row)
    return problems


def fold_row_from_settled_call(call, realised_direction):
    """Build a fold row from a settled call record.

    ``call`` is the settled call as ``load_calls`` returns it
    (``date`` / ``symbol`` / ``rule_id`` / ``rule_version`` /
    ``confidence`` = raw P(up) / ``horizon_days``); the realised
    direction is ``"up"`` when the realised close is above the
    entry close, else ``"down"`` (zero return -> ``"down"``, the
    ``settle_call`` outcome rule). Only knn15_5d calls carry a
    measured P(up) — a price-rule call (0.5 neutral prior) is
    refused. ``training_window_bars`` comes from the call row
    when the runner recorded it (22.2 onwards); a call logged
    before that (21.3 code) resolves it from the window its rule
    version fixes (``KNOWN_TRAINING_WINDOWS``). An unknown rule
    version with no recorded window is refused, never guessed.
    """
    if not isinstance(call, dict):
        raise ValueError("call must be a dict")  # noqa: TRY004
    rule_id = call.get("rule_id")
    if rule_id != "knn15_5d":
        raise ValueError(
            f"fold history records knn15_5d predictions only, got "
            f"rule_id {rule_id!r} — a price-rule call carries the "
            "0.5 neutral prior, not a measured P(up)")
    rule_version = call.get("rule_version")
    window = call.get("training_window_bars")
    if window is None:
        window = KNOWN_TRAINING_WINDOWS.get((rule_id, rule_version))
    if window is None:
        raise ValueError(
            f"no training window recorded for {rule_id} "
            f"v{rule_version} and none is known for that version — "
            "refusing to guess one")
    if realised_direction not in _DIRECTIONS:
        raise ValueError("realised_direction must be 'up' or 'down', got "
                         f"{realised_direction!r}")
    row = {
        "prediction_date": call["date"],
        "symbol": call["symbol"],
        "rule_id": rule_id,
        "rule_version": rule_version,
        "p_up_raw": float(call["confidence"]),
        "realised_direction": realised_direction,
        "horizon_days": int(call["horizon_days"]),
        "source": "forward",
        "training_window_bars": int(window),
    }
    _validate_row(row)
    return row


def canonical_fold_bytes(row):
    """Canonical bytes of one fold row (the bytes the chain hashes)."""
    return canonical_row_bytes(row)
