"""Blocker census + classification from persisted run summaries
(Round 29, PR 29.2; protocol ``docs/round-29-protocol.md`` §29.2;
reused unchanged in Round 30, PR 30.2, for the first trading-day
census under ``docs/round-30-protocol.md`` §30.2).

Read-only. It reads a ``run-summaries.jsonl`` file (the durable
records written by ``scripts/track_record_daily.py`` since PR
28.2) from a local path argument (no network), reproduces the
``scripts/forward_clock_rollup.py`` census over exactly those
rows, and classifies every observed diagnostic reason under the
§29.2 rules into exactly one class:

- ``code-side blocker``: runner logic (not model rules) prevents
  a slot outcome the design intends, observed in at least one
  persisted run whose session is a US trading day (the repo's
  own US calendar — weekday minus listed NYSE holidays —
  ``toolkit.trading_calendar.is_trading_day``);
- ``by-design abstention``: the diagnostics name an intended
  gate — explicitly including ``zero_entry_bar_volume`` for
  EURUSD=X and ``open_counting_call_blocking`` while model calls
  are open;
- ``market-calendar``: weekend/holiday/stale-bar shapes explained
  by the session calendar;
- ``insufficient evidence``: observed only in non-trading-day
  runs, or too few rows to classify.

``model_call_made`` is the achieved slot outcome, not a blocker;
it is recorded as ``slot outcome achieved`` so the census stays
complete without force-fitting a success into a blocker class.
The four §29.2 classes cover every non-call reason.

The classification is mechanical where the diagnostic fields
prove the runner at fault (the protocol-named by-design cases,
slot discipline, a staleness gate whose own fields are
inconsistent or whose expected date cannot be a completed
trading bar, the 1008-bar fetch-range shape) and conservative
everywhere else: a reason whose fields cannot separate runner
logic from data supply is ``insufficient evidence``, never a
guessed blocker. The fix candidate is the most frequent
code-side blocker reason by trading-day observations across
symbols (ties broken by earliest first trading-day run, then
reason name) — the §29.2 fix rule names at most one.

The script never writes to the log, the summaries, or the data
branch; it only reads the one file it is pointed at and prints
(or, with ``--out``, writes) the census JSON.

Stdlib plus the repo's own calendar/profile modules. Run from
the repo root:

``python3 scripts/blocker_census.py [PATH] [--out JSON]``

``PATH`` defaults to ``data/track-record/run-summaries.jsonl``.
"""
import argparse
import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from toolkit.market_profiles import WATCHLIST_PROFILES
from toolkit.trading_calendar import is_trading_day

CODE_SIDE = "code-side blocker"
BY_DESIGN = "by-design abstention"
MARKET_CALENDAR = "market-calendar"
INSUFFICIENT = "insufficient evidence"
ACHIEVED = "slot outcome achieved"

# The runner's 5y fetch serves roughly 1235-1827 bars per symbol
# (forward model card, volumes-gate probe). A visible-bar count
# at or below a 1y-fetch shape (~251-366 bars) under a
# fewer_than_1008_bars diagnostic is a runner fetch-range shape,
# not the model's training-window rule.
_ONE_YEAR_FETCH_MAX_BARS = 400


def _load_rollup_module():
    spec = importlib.util.spec_from_file_location(
        "forward_clock_rollup",
        REPO_ROOT / "scripts" / "forward_clock_rollup.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_rollup = _load_rollup_module()
load_summaries = _rollup.load_summaries


def _us_trading_day(as_of):
    return is_trading_day("us", date.fromisoformat(as_of),
                          frozenset())


def _observations(summaries):
    """(symbol, reason) -> observation record over ``summaries``."""
    observed = {}
    for summary in summaries:
        as_of = summary.get("as_of")
        diagnostics = summary.get("forward_clock_diagnostics")
        if not isinstance(as_of, str) or not isinstance(
                diagnostics, dict):
            continue
        trading = _us_trading_day(as_of)
        for symbol, diagnostic in diagnostics.items():
            if not isinstance(diagnostic, dict):
                continue
            reason = diagnostic.get("reason")
            if not isinstance(reason, str):
                continue
            entry = observed.setdefault((symbol, reason), {
                "symbol": symbol,
                "reason": reason,
                "runs": [],
                "trading_day_runs": [],
                "outcomes": {},
                "details": [],
            })
            entry["runs"].append(as_of)
            if trading:
                entry["trading_day_runs"].append(as_of)
            outcome = diagnostic.get("outcome")
            if isinstance(outcome, str):
                entry["outcomes"][outcome] = (
                    entry["outcomes"].get(outcome, 0) + 1)
            detail = diagnostic.get("detail")
            if isinstance(detail, dict):
                entry["details"].append(
                    {"as_of": as_of, **detail})
    return observed


def _visible_counts(details):
    return [d.get("bars_visible") for d in details
            if isinstance(d.get("bars_visible"), int)
            and not isinstance(d.get("bars_visible"), bool)]


def _classify(symbol, reason, entry):
    """(class, justification) for one observed (symbol, reason)."""
    trading = entry["trading_day_runs"]
    details = entry["details"]
    if reason == "model_call_made":
        return (ACHIEVED,
                ("the slot produced a knn15_5d model call; "
                "recorded for census completeness, not a "
                "blocker"))
    if reason == "open_counting_call_blocking":
        blocking_rules = sorted({
            d.get("rule_id") for d in details
            if isinstance(d.get("rule_id"), str)})
        if "knn15_5d" in blocking_rules:
            return (BY_DESIGN,
                    ("protocol-named: slot discipline while "
                    "model calls are open (blocking rule "
                    "knn15_5d in the diagnostic detail)"))
        return (BY_DESIGN,
                ("slot discipline (incident 2): a counting "
                "call is open, so no replacement call logs; "
                f"blocking rule(s) "
                f"{blocking_rules or 'unrecorded'}"))
    if reason == "cooldown_not_yet_due":
        return (BY_DESIGN,
                ("5-trading-day slot discipline: the next due "
                "date in the diagnostic detail has not been "
                "reached"))
    if reason == "already_logged_that_day":
        return (BY_DESIGN,
                ("a call already logged for the run date; a "
                "same-day re-run logs nothing by design"))
    if reason == "zero_entry_bar_volume" and symbol == "EURUSD=X":
        return (BY_DESIGN,
                ("protocol-named: FX has no traded volume to "
                "report; the price rule keeps the slot by "
                "design"))
    if not trading:
        if reason == "stale_bars":
            return (MARKET_CALENDAR,
                    ("observed only in non-US-trading-day runs; "
                    "the stale-bar shape is explained by the "
                    "session calendar and no trading-day run "
                    "evidences a runner fault"))
        return (INSUFFICIENT,
                ("observed only in non-US-trading-day runs; "
                "§29.2 requires a persisted trading-day run "
                "before any blocker class can be named"))
    # Trading-day evidence exists from here on.
    if reason == "stale_bars":
        profile = WATCHLIST_PROFILES.get(symbol)
        for detail in details:
            expected = detail.get("latest_completed_bar_date")
            entry_date = detail.get("entry_bar_date")
            as_of = detail.get("as_of")
            if not isinstance(expected, str):
                continue
            if isinstance(as_of, str) and expected > as_of:
                return (CODE_SIDE,
                        ("the runner's expected latest "
                        f"completed bar date {expected} is "
                        f"after the run date {as_of}; the "
                        "staleness gate's own fields are "
                        "inconsistent"))
            if (isinstance(entry_date, str)
                    and entry_date >= expected):
                return (CODE_SIDE,
                        (f"entry bar {entry_date} is not older "
                        f"than the expected latest completed "
                        f"bar {expected}, yet the diagnostic "
                        "records stale_bars; runner classifier "
                        "inconsistent with its own fields"))
            if (profile is not None
                    and not is_trading_day(
                        profile, date.fromisoformat(expected),
                        frozenset())):
                return (CODE_SIDE,
                        ("the runner's expected latest "
                        f"completed bar date {expected} is not "
                        f"a trading day for profile {profile} "
                        "under the repo calendar and no "
                        "observed bar that day can explain it "
                        "(the entry bar is older), so the "
                        "staleness gate rejected a fresh entry "
                        "bar"))
        return (INSUFFICIENT,
                ("stale on a trading-day run, but the "
                "diagnostic fields cannot separate provider "
                "bar lag from runner logic; the staleness "
                "gate itself is intended (incident 2)"))
    if reason == "fewer_than_1008_bars":
        visible = _visible_counts(details)
        if not visible:
            return (INSUFFICIENT,
                    ("no bars_visible field in the diagnostic "
                    "detail, so a runner fetch-range shape "
                    "cannot be separated from the model's "
                    "training-window rule"))
        if max(visible) <= _ONE_YEAR_FETCH_MAX_BARS:
            return (CODE_SIDE,
                    (f"bars_visible {max(visible)} is a "
                    "1y-fetch shape, far below the runner's "
                    "5y fetch (1235-1827 bars at the "
                    "volumes-gate probe); runner fetch range, "
                    "not the model's 1008-bar training-window "
                    "rule"))
        if min(visible) >= 1008:
            return (CODE_SIDE,
                    (f"bars_visible {min(visible)} meets the "
                    "1008-bar window yet the diagnostic "
                    "records fewer_than_1008_bars; runner "
                    "classifier inconsistent with its own "
                    "fields"))
        return (BY_DESIGN,
                ("the model's 1008-bar training-window rule: "
                "fewer bars are visible than the window "
                "needs, so the model abstains and the price "
                "rule takes the slot"))
    if reason == "missing_entry_bar_volume":
        return (INSUFFICIENT,
                ("a volumes mapping was supplied but carries "
                "no volume for the entry-bar date on a "
                "trading-day run; the diagnostic fields "
                "cannot separate provider volume lag from "
                "runner volumes alignment (the runner "
                "filters volumes to the point-in-time bar "
                "dates, so a supplied entry-date volume "
                "cannot be dropped there)"))
    if reason == "missing_volumes":
        if symbol == "BTC-USD":
            return (BY_DESIGN,
                    ("the volume-less fallback source abstains "
                    "fail-closed by design (forward model "
                    "card: BTC-USD is eligible only while "
                    "Yahoo serves)"))
        return (INSUFFICIENT,
                ("no volumes mapping reached the model gate "
                "on a trading-day run, but the diagnostic "
                "fields cannot separate a volume-less "
                "fallback source serving fail-closed by "
                "design from runner fetch-chain logic "
                "dropping volumes"))
    if reason == "zero_entry_bar_volume":
        return (BY_DESIGN,
                ("the model's positive-volume gate: the "
                "serving source reports no traded volume "
                "for the entry bar, so the model abstains "
                "by design"))
    if reason == "model_abstention_other":
        return (BY_DESIGN,
                ("the model abstained after the supply gates "
                "passed (or on an unusable volume value); "
                "the abstention is model-side, and any "
                "blocker inside toolkit/knn15_5d_call.py is "
                "recorded for a future pre-registered item, "
                "never fixed mid-clock"))
    if reason == "price_rule_abstained":
        visible = _visible_counts(details)
        if not visible:
            return (INSUFFICIENT,
                    ("no bars_visible field in the diagnostic "
                    "detail, so a runner fetch-range shape "
                    "cannot be separated from the price "
                    "rule's own window rule"))
        if max(visible) <= _ONE_YEAR_FETCH_MAX_BARS:
            return (CODE_SIDE,
                    (f"bars_visible {max(visible)} is a "
                    "1y-fetch shape; the price rule starved "
                    "on runner fetch range, not on its own "
                    "window rule"))
        return (BY_DESIGN,
                ("the price rule abstained on its own terms "
                "(insufficient closes for its window or an "
                "exact tie) with a full fetch visible"))
    if reason == "fetch_failure":
        return (INSUFFICIENT,
                ("a fetch failure on a trading-day run is "
                "infrastructure evidence, not runner logic; "
                "too few rows to name a code-side cause"))
    return (INSUFFICIENT,
            ("no §29.2 rule separates this reason into "
            "runner logic versus intended gates on the "
            "census fields"))


DEFAULT_PROTOCOL = "docs/round-29-protocol.md §29.2"


def census(summaries, protocol=DEFAULT_PROTOCOL, since_date=None):
    """Full census dict: rollup + per-run rows + classification.

    ``protocol`` names the governing protocol section recorded
    in the artifact (the classification rules are the §29.2
    rules in every case; §30.2 reuses them unchanged).
    ``since_date`` (an ISO date string), when given, adds a
    ``since`` block counting the rows with run dates on or
    after it and how many of those fall on US trading days —
    the §30.2 step-1 counts, computed from the rows, never
    typed. Every census also records the trading-day run
    dates derived from the per-run calendar flags.
    """
    rollup = _rollup.rollup(summaries)
    observed = _observations(summaries)
    classification = []
    for (symbol, reason) in sorted(observed):
        entry = observed[(symbol, reason)]
        cls, justification = _classify(symbol, reason, entry)
        classification.append({
            "symbol": symbol,
            "reason": reason,
            "class": cls,
            "justification": justification,
            "runs": entry["runs"],
            "trading_day_runs": entry["trading_day_runs"],
            "outcomes": entry["outcomes"],
            "details": entry["details"],
        })
    code_side = [c for c in classification
                 if c["class"] == CODE_SIDE]
    code_side.sort(key=lambda c: (-len(c["trading_day_runs"]),
                                  c["runs"][0], c["symbol"],
                                  c["reason"]))
    # §29.2 fix rule: the most frequent code-side blocker
    # reason by trading-day observations across symbols.
    reason_totals = {}
    for c in code_side:
        total = reason_totals.setdefault(c["reason"], {
            "reason": c["reason"],
            "symbols": [],
            "trading_day_observations": 0,
            "first_trading_day_run": c["trading_day_runs"][0],
        })
        total["symbols"].append(c["symbol"])
        total["trading_day_observations"] += len(
            c["trading_day_runs"])
        total["first_trading_day_run"] = min(
            total["first_trading_day_run"],
            c["trading_day_runs"][0])
    ranked_reasons = sorted(
        reason_totals.values(),
        key=lambda t: (-t["trading_day_observations"],
                       t["first_trading_day_run"], t["reason"]))
    for total in ranked_reasons:
        total["symbols"].sort()
    runs = [{
        "as_of": s.get("as_of"),
        "us_trading_day": (
            _us_trading_day(s["as_of"])
            if isinstance(s.get("as_of"), str) else None),
        "run_started_utc": s.get("run_started_utc"),
        "calls_logged": s.get("calls_logged"),
        "calls_settled": s.get("calls_settled"),
        "missed_days": s.get("missed_days"),
        "head_hash": s.get("head_hash"),
        "last_bar_date": s.get("last_bar_date"),
        "forward_clock_diagnostics": (
            s.get("forward_clock_diagnostics")),
    } for s in summaries]
    trading_day_dates = [r["as_of"] for r in runs
                         if r["us_trading_day"]]
    result = {
        "protocol": protocol,
        "runs_observed": rollup["runs_observed"],
        "first_run_date": rollup["first_run_date"],
        "last_run_date": rollup["last_run_date"],
        "trading_day_runs_observed": len(trading_day_dates),
        "trading_day_run_dates": trading_day_dates,
        "rollup": rollup,
        "runs": runs,
        "classification": classification,
        "code_side_blockers": [{
            "symbol": c["symbol"],
            "reason": c["reason"],
            "trading_day_observations": len(
                c["trading_day_runs"]),
            "first_trading_day_run": c["trading_day_runs"][0],
        } for c in code_side],
        "code_side_reasons": ranked_reasons,
        "fix_candidate": (
            {"reason": ranked_reasons[0]["reason"],
             "symbols": ranked_reasons[0]["symbols"],
             "trading_day_observations": (
                 ranked_reasons[0]["trading_day_observations"])}
            if ranked_reasons else None),
    }
    if since_date is not None:
        on_or_after = [r for r in runs
                       if isinstance(r["as_of"], str)
                       and r["as_of"] >= since_date]
        result["since"] = {
            "since_date": since_date,
            "rows_on_or_after": len(on_or_after),
            "run_dates_on_or_after": [
                r["as_of"] for r in on_or_after],
            "trading_day_rows_on_or_after": sum(
                1 for r in on_or_after if r["us_trading_day"]),
            "trading_day_run_dates_on_or_after": [
                r["as_of"] for r in on_or_after
                if r["us_trading_day"]],
        }
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path", nargs="?",
        default="data/track-record/run-summaries.jsonl",
        help="run-summaries.jsonl to read (local path; default "
             "data/track-record/run-summaries.jsonl)")
    parser.add_argument(
        "--out", default=None,
        help="write the census JSON here instead of stdout")
    parser.add_argument(
        "--branch-tip", default=None,
        help="data/track-record branch tip SHA the input was "
             "fetched from (recorded in the census fetch block)")
    parser.add_argument(
        "--fetched-utc", default=None,
        help="UTC instant the input was fetched via the API "
             "(recorded in the census fetch block)")
    parser.add_argument(
        "--source-sha", default=None,
        help="blob SHA of the fetched run-summaries.jsonl, "
             "or 'absent-404' when the file did not exist "
             "(recorded in the census fetch block)")
    parser.add_argument(
        "--protocol", default=DEFAULT_PROTOCOL,
        help="governing protocol section recorded in the "
             "census artifact (classification rules are the "
             "§29.2 rules in every case)")
    parser.add_argument(
        "--since-date", default=None,
        help="ISO date; when given, the census records how "
             "many rows fall on or after it and how many of "
             "those are US trading days (§30.2 step 1)")
    args = parser.parse_args(argv)
    try:
        summaries = load_summaries(args.path)
    except (ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    result = census(summaries, protocol=args.protocol,
                    since_date=args.since_date)
    if (args.branch_tip or args.fetched_utc
            or args.source_sha):
        result["fetch"] = {
            "branch": "data/track-record",
            "branch_tip": args.branch_tip,
            "fetched_utc": args.fetched_utc,
            "run_summaries_blob_sha": args.source_sha,
        }
    text = json.dumps(result, indent=2, sort_keys=True)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.out}: runs={result['runs_observed']} "
              f"trading_day_runs="
              f"{result['trading_day_runs_observed']} "
              f"code_side_blockers="
              f"{len(result['code_side_blockers'])} "
              f"fix_candidate={result['fix_candidate']}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
