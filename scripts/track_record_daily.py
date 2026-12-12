"""Daily track-record step: fetch, decide, settle, render, publish.

One run (one ``--as-of`` date) does, per watchlist ticker:

1. Fetch the series (Yahoo via ``toolkit.connectors``; CoinGecko first
   for BTC-USD). A failed fetch is recorded as a **missed day** in
   ``missed_days.jsonl`` and never filled in — the ticker is skipped
   for this run, and no call is backfilled later.
2. Settle open calls whose 5-trading-day horizon has passed, against
   the close of the settlement date (see ``toolkit.trading_calendar``
   — the special-session rule: a bar on a non-standard day counts).
   Roll-forward (Round 12.1): when the settlement-date bar is
   missing BECAUSE that date is a non-trading day per the calendar
   (a listed holiday — e.g. Thanksgiving 2026, which stalled three
   US calls from 26 Nov to 1 Dec before ``data/holidays/us.json``
   existed), the settlement rolls forward to the next trading day
   and settles against that bar, labelled on the settlement row
   (``settlement_roll``: computed vs realised date). A missing bar
   on a day the calendar says traded is still a missed day and the
   call waits — a fetch failure is never confused with a holiday.
   Provisional and excluded calls are never settled. Round 22,
   PR 22.2: settling a knn15_5d call also appends one row to the
   fold-history store (``fold-history.jsonl``) — raw P(up) plus
   realised direction — the history the calibration evaluation
   reads. Price-rule settlements append no fold row.
3. Log one new call when one is due (one call per ticker per 5
   trading days, non-overlapping), from a point-in-time slice only:
   the direction rule sees bars up to and including the decision
   date, never later ones. Round 21, PR 21.3: the knn15_5d model
   is tried first — when per-bar volumes are supplied and at
   least 1008 bars are visible it takes the slot when it issues
   a direction (confidence = its measured P(up)); otherwise the
   pre-registered price rule decides the slot exactly as before.
   Each call is logged BEFORE its outcome is known. The entry bar
   is the last COMPLETE bar: it records ``bar_date`` (the entry
   bar's date) and ``bar_complete``
   (whether that bar was complete at fetch time). A bar is complete
   when its exchange session had closed (equities/ETFs, per the
   market profile) or when it is dated before the current UTC day
   (crypto/FX, which have no close). An in-progress last bar is
   dropped for crypto/FX — the call uses the last complete bar —
   but for equities/ETFs a partial bar means the session is still
   open, so a run that would log from one REFUSES with a clear
   message unless ``--provisional`` is passed. A provisional call
   is labelled and never scored, and never blocks a replacement
   call. The horizon (settle date and next-call due date) runs
   from the entry bar, not the decision date.
4. Render the track-record page (per-ticker + pooled, Wilson 95%
   intervals, headline withheld below 100 settled calls).
5. With ``--publish``: commit the outputs to the data branch
   (``--publish-branch``, default ``data/track-record``) via a git
   worktree. Never main — ``--publish-branch main`` is refused.

Append-only (PR 7.0, after the November 2026 overwrite incident):
the log is a hash-chained JSONL file (see ``toolkit.decision_log``).
The workflow seeds the local calls file from the data branch
before running, so prior calls load; the script only ever appends.
``publish()`` verifies the remote rows are byte-identical and the
diff has only additions, and refuses to push otherwise.

Idempotent: a re-run on the same date logs no duplicate call (a
call for the same date/symbol/rule already in the log is skipped),
settles no call twice (``settle_call`` refuses settled calls), and
publishes no empty commit.

Incident 2 (November 2026 — the runner, not the ledger): the
settlement clock and the settle guard disagreed — settlement counts
5 *trading* days from the entry bar while ``settle_call`` refuses
before call date + 5 *calendar* days, so a crypto/FX call whose
entry bar predates its call date raised a horizon-end ValueError
and failed the whole run (runs #9, #13). A settlement attempt that
recorded a missed day then let the runner log a fresh call for a
ticker whose earlier call was still unsettled (run #10), and a
call was logged from bars two days stale. The runner now treats a
not-yet-due horizon as a normal no-op, never logs while a counting
call is open, refuses a call whose entry bar is older than the
latest completed trading bar for that exchange (recording a missed
day instead), and prints the run start time and each symbol's last
bar date in the summary. See ``tests/test_track_record_incident2.py``.

Forward-clock diagnostics (Round 27, PR 27.3; protocol §27.3):
the run summary gains an additive ``forward_clock_diagnostics``
mapping with one structured entry per watchlist symbol, recording
from the runner's own state why that symbol's slot did or did not
produce a ``knn15_5d`` model call (see ``FORWARD_CLOCK_REASONS``).
Diagnostics live in the summary only — the call log, slot
discipline, settlement, and fold-history behaviour are unchanged,
and ``toolkit/knn15_5d_call.py`` is not modified (its
``model_code_hash()`` therefore does not move). A refused run
(incomplete bar / unknown session state) still raises before any
summary exists, exactly as before.

Persisted run summaries (Round 28, PR 28.2; protocol §28.2):
every completed run appends its summary dict — diagnostics
included — as one JSON line to ``run-summaries.jsonl`` beside
the calls file (``--summaries``), and ``publish()`` carries it
to the data branch under the same append-only invariant as
every other ``*.jsonl`` output. The summary dict and the
stdout print are unchanged; a refused run appends nothing.
``scripts/forward_clock_rollup.py`` turns the persisted
summaries into a per-symbol blocker census, read-only.

Stdlib only. Run from the repo root:
``python3 scripts/track_record_daily.py [--as-of YYYY-MM-DD]
[--calls PATH] [--out PATH] [--bars-dir DIR] [--publish]``.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import knn15_5d_call as knn15_rule
from toolkit import track_record as track_record_mod
from toolkit.connectors import fetch_prices_with_volumes
from toolkit.decision_log import (
    load_calls,
    load_rows,
    row_hash,
    settle_call,
    verify_chain,
    write_call,
)
from toolkit.direction_rules import RULES, direction_for, rule_code_hash
from toolkit.fold_history import (
    FOLD_HISTORY_FILE,
    append_fold_row,
    fold_row_from_settled_call,
    verify_fold_chain,
)
from toolkit.market_profiles import WATCHLIST_PROFILES, get_profile
from toolkit.pit_store import PointInTimeStore
from toolkit.trading_calendar import (
    is_trading_day,
    next_trading_day,
    settlement_date,
)

HORIZON_TRADING_DAYS = 5

# File names in the data branch. The scored series lives in
# CALLS_FILE (v2 — the clean restart after the November 2026
# overwrite incident); CALLS_FILE_LEGACY is the frozen
# commissioning log, never appended to again.
CALLS_FILE = "calls-v2.jsonl"
CALLS_FILE_LEGACY = "calls.jsonl"
# The persisted run summaries (Round 28, PR 28.2): one JSON line
# per completed run — the same summary dict printed to stdout,
# including the 27.3 forward-clock diagnostics — appended beside
# the calls file and published to the data branch, so blocker
# analysis is reproducible from the repository instead of
# surviving only in Actions job logs. Append-only like every
# other ``*.jsonl`` output; a refused run appends nothing.
RUN_SUMMARIES_FILE = "run-summaries.jsonl"
# The fold-history store (Round 22, PR 22.2): one row per settled
# knn15_5d prediction, on the same data branch as the calls log.
# The runner appends a row when it settles a knn15_5d call (see
# _settle_due_calls); this PR appends no live rows itself.


# Forward-clock diagnostic taxonomy (Round 27, PR 27.3; protocol
# §27.3). Every watchlist symbol's run-summary diagnostic carries
# one of these as its ``reason`` — except ``price_rule_fallback``,
# which is the ``outcome`` when a model abstention reason (missing
# volumes, zero entry-bar volume, ...) is the ``reason`` and the
# price rule then takes the slot: the two layers are recorded
# separately (``reason`` + ``outcome`` + ``model_abstention_reason``
# + ``fallback_rule_id``) so neither is lost. When the price rule
# itself abstains, ``reason`` is ``price_rule_abstained`` and the
# model abstention reason is preserved in its own field.
FORWARD_CLOCK_REASONS = (
    "model_call_made",
    "open_counting_call_blocking",
    "cooldown_not_yet_due",
    "already_logged_that_day",
    "stale_bars",
    "fetch_failure",
    "missing_volumes",
    "missing_entry_bar_volume",
    "zero_entry_bar_volume",
    "fewer_than_1008_bars",
    "model_abstention_other",
    "price_rule_fallback",
    "price_rule_abstained",
)


def _diagnostic(reason, outcome, model_abstention_reason=None,
                fallback_rule_id=None, detail=None):
    """One symbol's forward-clock diagnostic (summary only)."""
    return {"reason": reason, "outcome": outcome,
            "model_abstention_reason": model_abstention_reason,
            "fallback_rule_id": fallback_rule_id,
            "detail": dict(detail or {})}


class RefusedRunError(ValueError):
    """The run would log a call from an incomplete bar."""

# Watchlist attribution, mirroring docs/watchlist-proposal.md (the
# doc table is authoritative — tests/test_track_record.py checks
# these dicts against it). Exchange is the venue label; persona is
# the rules-mode persona that owns the ticker. Direction comes from
# the registered price rule, not from the persona (see
# docs/direction-rules.md).
EXCHANGE_LABELS = {
    "SPY": "NYSE Arca",
    "AAPL": "Nasdaq",
    "VT": "NYSE Arca",
    "NIFTYBEES.NS": "NSE",
    "ISF.L": "LSE",
    "EURUSD=X": "FX (OTC)",
    "BTC-USD": "crypto (venue-agnostic)",
}
PERSONAS = {
    "SPY": "etf_index",
    "AAPL": "us_large_cap_fundamentals",
    "VT": "etf_index",
    "NIFTYBEES.NS": "etf_index",
    "ISF.L": "etf_index",
    "EURUSD=X": "fx_macro",
    "BTC-USD": "crypto",
}
KINDS = {
    "SPY": "stock",
    "AAPL": "stock",
    "VT": "stock",
    "NIFTYBEES.NS": "stock",
    "ISF.L": "stock",
    "EURUSD=X": "stock",
    "BTC-USD": "crypto",
}
# Benchmark index per ticker (Yahoo symbol), or None when the spec
# says there is no benchmark series: VT has no Yahoo series for the
# FTSE Global All Cap, and FX/crypto have no benchmark index by
# definition. A None entry settles with index_return 0.0 and a
# labelled "no-index" source — never an invented index return.
INDEX_SYMBOLS = {
    "SPY": "^GSPC",
    "AAPL": "^GSPC",
    "VT": None,
    "NIFTYBEES.NS": "^NSEI",
    "ISF.L": "^FTSE",
    "EURUSD=X": None,
    "BTC-USD": None,
}
NO_INDEX_SOURCE = {
    "VT": "no-index: no Yahoo series for FTSE Global All Cap",
    "EURUSD=X": "no-index: FX has no benchmark index in this spec",
    "BTC-USD": "no-index: crypto has no benchmark index in this spec",
}


def _parse_day(value):
    return date.fromisoformat(str(value))


def _load_json(path):
    path = Path(path)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def _record_missed(missed_path, as_of, symbol, reason):
    """Append one missed-day record. Never fills in, never overwrites."""
    record = {"date": as_of.isoformat(), "symbol": symbol,
              "reason": reason}
    path = Path(missed_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n": text mode translates "\n" to CRLF on Windows,
    # but the publish invariant compares bytes and git stores LF —
    # the log must be LF on every OS (PR 7.0 Windows fix).
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")
    return record


def _record_missed_once(missed_path, as_of, symbol, reason):
    """Append a missed-day record unless one already exists.

    A re-run (or a refused run retried) must not double-record the
    same missed day. Returns True when a new record was written.
    """
    path = Path(missed_path)
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("date") == as_of.isoformat() \
                    and record.get("symbol") == symbol:
                return False
    _record_missed(missed_path, as_of, symbol, reason)
    return True


def _merge_bars(cached, pairs):
    """Merge fetched (date, close) pairs into a cached bar list.

    Returns ``(bars, new_count)``: bars sorted by date, one per date,
    newest close winning on a duplicate date. ``pairs`` are ISO date
    strings (or ``datetime.date``) with positive closes.
    """
    by_date = {b["date"]: b for b in (cached or [])}
    new_count = 0
    for raw_date, close in pairs:
        day = _parse_day(raw_date).isoformat()
        if day not in by_date:
            new_count += 1
        by_date[day] = {"date": day, "open": float(close),
                        "high": float(close), "low": float(close),
                        "close": float(close)}
    bars = [by_date[d] for d in sorted(by_date)]
    return bars, new_count


def _pit_store(bars):
    """Point-in-time store over cached bars.

    Yahoo daily series carry closes only, so each bar is stored with
    open = high = low = close — no intraday data is claimed. A bar
    is published on its own date: the daily run happens after the
    close, so the decision-day bar is visible to the decision.
    """
    store = PointInTimeStore()
    for bar in bars:
        store.add_bar(bar["date"], bar["date"], bar["open"], bar["high"],
                      bar["low"], bar["close"])
    return store


def _close_on(bars, day):
    """Close on ``day`` (ISO str or date) from a bar list, or None."""
    want = _parse_day(day).isoformat()
    for bar in bars:
        if bar["date"] == want:
            return float(bar["close"])
    return None


def resolve_settlement_bar(profile_key, bars, settle_day, observed_dates,
                           as_of):
    """Find the bar a call settles against. Returns ``(status,
    bar_date, close, roll, reason)``:

    - ``("ok", bar_date, close, roll, None)`` — settle against the
      bar dated ``bar_date``. ``roll`` is None when the
      settlement-date bar itself is used, else
      ``{"computed_settlement_date": ..., "realised_settlement_date":
      ...}`` labelling the holiday roll-forward.
    - ``("wait", None, None, None, reason)`` — no settleable bar:
      the caller records ``reason`` as a missed day and the call
      stays open.
    - ``("not-due", None, None, None, None)`` — the roll target has
      not traded yet (it is after ``as_of``): the call simply is
      not settleable on this run. Not an error, not a missed day.

    Rules (Round 12.1): a bar on the settlement date settles, no
    roll. No bar, and the settlement date is a NON-trading day per
    the calendar (a listed holiday, or a weekend — checked with the
    calendar alone, ignoring observed bars, so a stale observed
    set cannot hide a holiday) rolls forward to the next trading
    day: there is no bar to wait for, the market never traded. No
    bar on a day the calendar says traded — or whose holiday status
    is UNKNOWN — is a missing bar, never a roll: the call waits.
    """
    settle_day = _parse_day(settle_day)
    as_of = _parse_day(as_of)
    close = _close_on(bars, settle_day)
    if close is not None:
        return "ok", settle_day, close, None, None
    if is_trading_day(profile_key, settle_day, frozenset()):
        # Trading day per the calendar (unknown holiday status is
        # treated as open): the bar is missing, not non-existent.
        # A fetch failure, or a bar not yet published — wait.
        return ("wait", None, None, None,
                f"no bar on settlement date {settle_day}")
    rolled = next_trading_day(profile_key, settle_day, observed_dates)
    if rolled is None or rolled > as_of:
        # No trading day in range, or the roll target has not
        # traded yet: not settleable on this run.
        return "not-due", None, None, None, None
    rolled_close = _close_on(bars, rolled)
    if rolled_close is None:
        return ("wait", None, None, None,
                (f"no bar on rolled settlement date {rolled} "
                 f"(computed settlement date {settle_day})"))
    roll = {"computed_settlement_date": settle_day.isoformat(),
            "realised_settlement_date": rolled.isoformat()}
    return "ok", rolled, rolled_close, roll, None


def _prev_5d_return(closes):
    """Return over the 5 trading days before the last close.

    ``closes`` is the PIT close list [(date, close)] oldest first,
    one entry per trading day — so the 6th-from-last close is 5
    trading days before the last. Returns None when fewer than 6
    closes are visible (no previous window to score the naive
    baseline against).
    """
    if len(closes) < 6:
        return None
    return closes[-1][1] / closes[-6][1] - 1.0


def _counts_toward(call):
    """True when a call blocks a replacement call for its ticker.

    A call counts when it is open or settled and is neither
    provisional nor excluded. A provisional call (logged from an
    incomplete bar with --provisional) and an excluded call never
    block a replacement — the next run may log a fresh call for
    the same ticker while the provisional/excluded one stays open.
    """
    if call.get("provisional"):
        return False
    return call.get("status") in ("open", "settled")


def _call_due(calls, symbol, as_of, profile_key, observed_dates):
    """True when a new call for ``symbol`` is due on ``as_of``.

    One call per ticker per 5 trading days, non-overlapping: due when
    there is no prior counting call, or the latest counting call's
    entry-bar date + 5 trading days is on or before ``as_of`` — and
    never while a counting call for the ticker is still open
    (incident 2 (b): an unsettled call blocks a replacement even
    when its due date has passed). The horizon runs from the entry
    bar, not the decision date — the two differ when a call is dated
    a non-trading day or when a crypto/FX call uses the previous
    day's bar. Provisional and excluded calls never make a call due
    or not due — they are invisible to this check.
    """
    mine = [c for c in calls if c["symbol"] == symbol
            and _counts_toward(c)]
    if not mine:
        return True
    # Incident 2 (b): never log a new call while a counting call
    # for the ticker is still unsettled — not even after a
    # settlement attempt recorded a missed day. The next call is
    # due only once the previous one has settled.
    if any(c.get("status") == "open" for c in mine):
        return False
    latest = max(_parse_day(c.get("bar_date") or c["date"]) for c in mine)
    return as_of >= _next_due_date(latest, profile_key, observed_dates)


def _next_due_date(latest_bar_date, profile_key, observed_dates):
    """First date a replacement call is due after ``latest_bar_date``.

    Entry-bar date + ``HORIZON_TRADING_DAYS`` trading days — the
    same arithmetic ``_call_due`` has always used, factored out so
    the cooldown diagnostic reports the runner's own next-due date
    rather than a recomputed guess.
    """
    next_due = latest_bar_date
    remaining = HORIZON_TRADING_DAYS
    while remaining > 0:
        next_due += timedelta(days=1)
        if is_trading_day(profile_key, next_due, observed_dates):
            remaining -= 1
    return next_due


def _slot_block_diagnostic(calls, symbol, as_of, profile_key,
                           observed_dates):
    """Diagnostic when the slot itself blocks a call, else None.

    Precedence is diagnostic only (the no-log outcome is the same
    in every branch, exactly as before): an already-logged call
    for ``as_of`` is named first — that call is also the open
    counting call, and "already logged that day" is the reason a
    same-day re-run logs nothing — then an open counting call
    (incident 2 (b)), then the 5-trading-day cooldown after the
    latest settled counting call. Provisional and excluded calls
    block nothing, as before.
    """
    existing = [c for c in calls
                if c["symbol"] == symbol
                and c["date"] == as_of.isoformat()
                and not c.get("provisional")
                and c.get("status") != "excluded"]
    if existing:
        call = existing[0]
        return _diagnostic(
            "already_logged_that_day", "no_call",
            detail={"call_id": call.get("call_id"),
                    "rule_id": call.get("rule_id"),
                    "call_date": call.get("date"),
                    "bar_date": call.get("bar_date")})
    mine = [c for c in calls if c["symbol"] == symbol
            and _counts_toward(c)]
    open_calls = [c for c in mine if c.get("status") == "open"]
    if open_calls:
        call = max(open_calls,
                   key=lambda c: c.get("bar_date") or c["date"])
        return _diagnostic(
            "open_counting_call_blocking", "no_call",
            detail={"call_id": call.get("call_id"),
                    "rule_id": call.get("rule_id"),
                    "call_date": call.get("date"),
                    "bar_date": call.get("bar_date")})
    if mine:
        latest = max(_parse_day(c.get("bar_date") or c["date"])
                     for c in mine)
        next_due = _next_due_date(latest, profile_key, observed_dates)
        if as_of < next_due:
            return _diagnostic(
                "cooldown_not_yet_due", "no_call",
                detail={"latest_bar_date": latest.isoformat(),
                        "next_due_date": next_due.isoformat()})
    return None


def _model_abstention_reason(entry_bars, volumes):
    """Why ``knn15_5d_call`` will abstain, or None if it may call.

    Runner-side classifier mirroring the model's own gate order
    (``toolkit/knn15_5d_call.py`` — deliberately NOT modified by
    Round 27.3, so ``model_code_hash()`` does not move): volumes
    mapping first, then the entry-bar volume, then the 1008-bar
    training window. A symbol failing several gates records the
    first gate the model itself would hit. A non-numeric, boolean,
    or negative entry volume is ``model_abstention_other`` (a value
    was supplied, but it is not a usable positive volume and it is
    not the zero-volume FX shape). When this returns None the
    model is actually tried; if it still abstains (P(up) == 0.5 or
    no entry feature row), the caller records
    ``model_abstention_other``.
    """
    if not isinstance(volumes, dict):
        return "missing_volumes"
    entry_date = entry_bars[-1][0]
    if entry_date not in volumes:
        return "missing_entry_bar_volume"
    entry_volume = volumes[entry_date]
    if isinstance(entry_volume, bool) or not isinstance(
            entry_volume, (int, float)):
        return "model_abstention_other"
    if entry_volume == 0:
        return "zero_entry_bar_volume"
    if entry_volume < 0:
        return "model_abstention_other"
    if len(entry_bars) < knn15_rule.TRAINING_WINDOW_BARS:
        return "fewer_than_1008_bars"
    return None


def _session_close_utc(profile_key, bar_date):
    """UTC instant when the exchange session for ``bar_date`` closed,
    or None when that instant cannot be computed.

    The profile's ``session_close`` is a local time and its
    ``timezone`` an IANA name, so the conversion is DST-aware for
    the bar's own date (a November bar closes at 21:00 UTC in New
    York; a July bar at 20:00 UTC).

    None means the system has no IANA time-zone database (Windows
    ships none), so the session state is UNKNOWN: the caller must
    refuse, never guess. The tzdata package is an optional extra
    (requirements-tzdata.txt) that supplies the database.
    """
    profile = get_profile(profile_key)
    hour, minute = (int(part) for part in
                    profile.session_close.split(":"))
    try:
        tzinfo = ZoneInfo(profile.timezone)
    except ZoneInfoNotFoundError:
        # No time-zone database on this system: UNKNOWN, not an
        # error to paper over — the caller refuses the run.
        return None
    local_close = datetime.combine(
        _parse_day(bar_date), time(hour, minute),
        tzinfo=tzinfo)
    return local_close.astimezone(timezone.utc)


def _bar_complete(symbol, profile_key, bar_date, now):
    """True when the bar dated ``bar_date`` is complete at ``now``,
    False when it is still in progress, None when the session
    state is UNKNOWN (no time-zone database, so the session close
    cannot be computed).

    Equities/ETFs: the exchange session for the bar's date must
    have closed by ``now`` (UTC). Crypto and FX have no daily
    session, so their bar is complete only when it is dated before
    the current UTC day — a bar dated today is still in progress.
    """
    if profile_key in ("crypto", "fx"):
        return _parse_day(bar_date) < now.date()
    close = _session_close_utc(profile_key, bar_date)
    if close is None:
        return None
    return now >= close


def _latest_completed_bar_date(symbol, profile_key, bars, as_of, now):
    """Latest completed trading-bar date on or before ``as_of``.

    Walks back from ``as_of`` (at most 15 days) for the latest date
    that is a trading day for the exchange — observed bars count
    (special-session rule), otherwise the weekday/holiday calendar
    — and whose session had closed by ``now`` (crypto/FX: dated
    before the current UTC day). Returns None when no such date is
    found in the window: the caller treats that as stale, never as
    fresh — a call must not be logged when the latest completed bar
    cannot be established.
    """
    observed = frozenset(b["date"] for b in bars)
    day = as_of
    for _ in range(15):
        if is_trading_day(profile_key, day, observed) and \
                _bar_complete(symbol, profile_key, day, now) is True:
            return day
        day -= timedelta(days=1)
    return None


def _settle_due_calls(calls_path, calls, symbol, profile_key, bars,
                      observed_dates, as_of, fetch_index, missed_path,
                      excluded_call_ids=None, fold_history_path=None):
    """Settle this ticker's open calls whose horizon has passed.

    Returns the number settled. A call whose settlement-date bar is
    missing stays open and is recorded as a missed day — never
    settled against the next bar's close — UNLESS the settlement
    date is a non-trading day per the calendar (Round 12.1
    roll-forward): then the settlement rolls to the next trading
    day and settles against that bar, labelled on the settlement
    row (``settlement_roll``: computed vs realised date). A call
    whose horizon has not ended yet is a normal no-op, not an
    error (incident 2 (a)): ``settle_call`` refuses before call
    date + 5 calendar days, while the settlement date counts 5
    trading days from the entry bar, and for crypto/FX those
    disagree when the entry bar predates the call date — the run
    must complete SUCCESS and settle the call on a later run
    instead of failing. A call whose call_id is in
    ``docs/track-record-exclusions.json`` is skipped outright —
    never settled, never a missed day — because ``settle_call``
    refuses excluded calls and attempting one would fail the whole
    run (incident 2 integration fix: the 19 Nov calls become due
    on 24 Nov, and all three are excluded).
    ``excluded_call_ids`` defaults to the file's contents; pass an
    explicit set to override it (tests).

    Round 22, PR 22.2 — fold history: when a settled call is a
    knn15_5d call and ``fold_history_path`` is given, one fold row
    is appended to that store (``toolkit/fold_history.py``) with
    the raw P(up) the call logged and the realised direction —
    the realised outcome is known only at settlement, so this is
    the only place a forward fold row can be written. Price-rule
    calls append nothing (their 0.5 is a neutral prior, not a
    measured P(up)). The append happens only after ``settle_call``
    succeeds, and ``append_fold_row`` refuses a duplicate, so a
    re-run can never double-append a row for the same call.
    """
    if excluded_call_ids is None:
        excluded_call_ids = track_record_mod.load_excluded_call_ids()
    excluded = set(excluded_call_ids)
    settled = 0
    for call in [c for c in calls if c["symbol"] == symbol
                 and c.get("status") == "open"]:
        if call.get("provisional") or call.get("status") == "excluded":
            continue  # provisional/excluded calls are never settled
        if call["call_id"] in excluded:
            continue  # excluded by docs/track-record-exclusions.json:
            # never attempted, never a missed day, stays open.
        # The horizon runs from the ENTRY BAR, not the decision date
        # — the two differ when a call is dated a non-trading day or
        # when a crypto/FX call uses the previous day's bar. Legacy
        # calls have no bar_date, so fall back to the decision date.
        call_date = _parse_day(call.get("bar_date") or call["date"])
        settle_day = settlement_date(profile_key, call_date,
                                     HORIZON_TRADING_DAYS, observed_dates)
        if as_of < settle_day:
            continue
        status, bar_date, realised_close, roll, reason = \
            resolve_settlement_bar(profile_key, bars, settle_day,
                                   observed_dates, as_of)
        if status == "not-due":
            continue  # roll target has not traded yet; next run
        if status == "wait":
            _record_missed_once(missed_path, as_of, symbol, reason)
            continue
        index_symbol = INDEX_SYMBOLS[symbol]
        if index_symbol is None:
            index_return = 0.0
            index_source = NO_INDEX_SOURCE[symbol]
        else:
            try:
                index_bars = fetch_index(index_symbol)
            except Exception as exc:  # noqa: BLE001 — a failed index
                # fetch is a missed day, not a crash.
                _record_missed_once(missed_path, as_of, symbol,
                               f"index fetch failed for {index_symbol}: "
                               f"{exc}")
                continue
            index_entry = _close_on(index_bars, call_date)
            index_settle = _close_on(index_bars, bar_date)
            if index_entry is None or index_settle is None:
                _record_missed_once(
                    missed_path, as_of, symbol,
                    f"no index bar for {index_symbol} on {call_date} "
                    f"or {bar_date}")
                continue
            index_return = index_settle / index_entry - 1.0
            index_source = f"yahoo:{index_symbol}"
        entry_close = float(call["entry_close"])
        prev_ret = call.get("prev_5d_return")
        if prev_ret is None:
            naive_expected, naive_hit = None, None
        else:
            naive_expected = "up" if prev_ret >= 0 else "down"
            realised = float(realised_close) / entry_close - 1.0
            naive_hit = (realised > 0) if naive_expected == "up" \
                else (realised < 0)
        bnh_hit = (float(realised_close) / entry_close - 1.0) > 0
        # Baselines ride on the settlement row: one append, not a
        # settle-then-update rewrite (see toolkit/decision_log.py).
        try:
            settled_call = settle_call(
                calls_path, call["call_id"], realised_close, entry_close,
                index_return, index_source, as_of.isoformat(),
                naive_expected=naive_expected, naive_hit=naive_hit,
                bnh_hit=bnh_hit, settlement_roll=roll)
        except ValueError as exc:
            # Incident 2 (a): the horizon has not ended yet — the
            # trading-day settlement date arrived before the
            # calendar-day horizon end. Not due, not an error: the
            # call stays open and settles on a later run. Any other
            # ValueError (bad prices, unknown call, already
            # settled) is a real fault and still propagates.
            if str(exc).startswith(
                    "cannot settle before the horizon ends"):
                continue
            raise
        # Round 22, PR 22.2: a settled knn15_5d call writes one
        # fold-history row (raw P(up) + realised direction). The
        # realised direction is direction-agnostic — up iff the
        # realised close is above the entry close — and a zero
        # realised return counts as down, the settle_call
        # outcome_up rule, so the fold outcome and the
        # track-record Brier agree on every settled call.
        if (fold_history_path is not None
                and settled_call.get("rule_id") == knn15_rule.RULE_ID):
            realised_direction = (
                "up" if float(realised_close) > entry_close else "down")
            append_fold_row(
                fold_history_path,
                fold_row_from_settled_call(settled_call,
                                           realised_direction))
        settled += 1
    return settled


def _decide_call(calls_path, calls, symbol, profile_key, bars, as_of,
                 source="unknown", now=None, provisional=False,
                 missed_path=None, volumes=None):
    """Log one new call for ``symbol`` when due.

    Returns the symbol's forward-clock diagnostic dict (Round 27,
    PR 27.3): ``outcome`` is ``"model_call_made"``,
    ``"price_rule_fallback"`` (a call was logged), or ``"no_call"``.
    The diagnostic is summary-only; logging behaviour is unchanged.

    The direction comes from the registered rule evaluated on the
    point-in-time close slice only — with the model tried FIRST
    (Round 21, PR 21.3): when ``volumes`` supplies a positive traded
    volume for the entry bar and at least 1008 bars are visible,
    the knn15_5d model call takes the slot when it issues a
    direction (``confidence`` = its measured P(up)); when the model
    abstains — too few bars, no usable volumes, or P(up) == 0.5 —
    the pre-registered price rule decides the slot exactly as
    before, with its 0.5 neutral prior. Either way one call per
    ticker per 5 trading days, non-overlapping, and never while a
    counting call for the ticker is open. Idempotent: a call for
    the same date/symbol/rule already in the log is skipped —
    provisional and excluded calls do not count for this check, so
    they never block a replacement call. ``source`` is the fetch
    result's actual source (e.g. "yahoo", "coingecko") — never
    assumed. The call records ``bar_date`` (the entry bar's date)
    and ``bar_complete`` (whether that bar was complete at ``now``);
    a call logged from an incomplete bar is possible only with
    ``provisional=True``, and is labelled provisional.

    Staleness gate (incident 2 (c)): a call may be logged only when
    its entry bar is the latest completed trading bar for the
    exchange at log time. An entry bar older than that — the fetch
    is missing one or more recent bars — logs nothing and records a
    missed day instead (when ``missed_path`` is given). An entry bar
    NEWER than the latest completed bar is the in-progress bar of a
    provisional call, which the gate does not block: only a stale
    (older) entry bar is refused.

    Entry bar = the last COMPLETE bar. An in-progress last bar is
    dropped for crypto/FX (no close to wait for — the daily bar
    only completes at midnight UTC, so the last complete bar is
    yesterday's); for equities/ETFs a partial bar means the session
    is still open, and the run must refuse (or log it as
    provisional) rather than decide on a half-formed bar. The rule
    is evaluated on the entry bars only — never on a partial bar.
    """
    observed = frozenset(b["date"] for b in bars)
    # Slot discipline unchanged: _slot_block_diagnostic covers
    # exactly the branches that used to return False here (not due
    # — open counting call or cooldown — and the idempotent
    # already-logged-today re-run), naming which one applied.
    blocked = _slot_block_diagnostic(calls, symbol, as_of,
                                     profile_key, observed)
    if blocked is not None:
        return blocked
    closes = [(b["date"], float(b["close"])) for b in bars]
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    last_date, _last_close = closes[-1]
    complete = _bar_complete(symbol, profile_key, last_date, now)
    if complete is None:
        # Session state unknown (no time-zone database): refuse,
        # do not guess — not even as a provisional call.
        raise RefusedRunError(
            f"refusing to log {symbol} for {as_of}: session state "
            f"unknown for bar {last_date} — no time-zone database "
            "found for the session. Install the optional tzdata "
            "extra (`pip install -r requirements-tzdata.txt`) and "
            "re-run.")
    if complete:
        entry_bars = closes
        bar_complete = True
        is_provisional = False
    elif profile_key in ("crypto", "fx"):
        if len(closes) < 2:
            raise RefusedRunError(
                f"refusing to log {symbol} for {as_of}: no complete "
                "bar exists — the only bar is in progress.")
        entry_bars = closes[:-1]  # drop the in-progress bar
        bar_complete = True
        is_provisional = False
    elif provisional:
        entry_bars = closes  # decide on the in-progress bar, labelled
        bar_complete = False
        is_provisional = True
    else:
        # Unreachable from run_day (it refuses first), but a direct
        # caller must get the same refusal, not a silent bad call.
        raise RefusedRunError(
            f"refusing to log {symbol} for {as_of}: bar {last_date} "
            "is incomplete at fetch time — the session has not "
            "closed. Re-dispatch after the close, or pass "
            "provisional=True to log it as a provisional call "
            "(never scored).")
    entry_date, entry_close = entry_bars[-1]
    # Staleness gate (incident 2 (c)): the entry bar must be the
    # latest completed trading bar for this exchange at log time.
    # Only an OLDER entry bar is stale — a newer one is the
    # in-progress bar of a provisional call (see docstring).
    expected = _latest_completed_bar_date(
        symbol, profile_key, bars, as_of, now)
    if expected is None or _parse_day(entry_date) < expected:
        if missed_path is not None:
            _record_missed_once(
                missed_path, as_of, symbol,
                f"stale bars: latest bar {entry_date}, latest "
                f"completed trading bar "
                f"{expected.isoformat() if expected else 'unknown'}")
        return _diagnostic(
            "stale_bars", "no_call",
            detail={"entry_bar_date": entry_date,
                    "latest_completed_bar_date": (
                        expected.isoformat() if expected else None),
                    "bars_visible": len(entry_bars)})
    rule_id, direction = direction_for(
        symbol, [c for _, c in entry_bars])
    prev_ret = _prev_5d_return(entry_bars)
    # Round 21, PR 21.3 — model first. The model call takes the
    # slot when it issues a direction; otherwise the price rule
    # decides exactly as before. The model sees the same
    # point-in-time entry bars (never a partial bar — the entry
    # bars were cut above) and the PIT volumes for those bars.
    # Classify the model's gate state from the same entry bars and
    # volumes the model is about to see (runner-side; the model
    # module is untouched). None means the model may call.
    abstention = _model_abstention_reason(entry_bars, volumes)
    entry_volume = (volumes.get(entry_date)
                    if isinstance(volumes, dict) else None)
    if isinstance(entry_volume, bool) or not isinstance(
            entry_volume, (int, float)):
        entry_volume = None
    model = knn15_rule.knn15_5d_call(entry_bars, volumes)
    if model is None and abstention is None:
        # Every supply gate passed and the model still abstained
        # (P(up) == 0.5, or no entry feature row).
        abstention = "model_abstention_other"
    if model is not None:
        call = {
            "date": as_of.isoformat(),
            "symbol": symbol,
            "exchange": EXCHANGE_LABELS[symbol],
            "profile": profile_key,
            "persona": PERSONAS[symbol],
            "rule_id": knn15_rule.RULE_ID,
            "rule_version": knn15_rule.RULE_VERSION,
            "rule_code_hash": knn15_rule.model_code_hash(),
            "expected": model["direction"],
            "horizon_days": HORIZON_TRADING_DAYS,
            "entry_close": entry_close,
            "bar_date": entry_date,
            "bar_complete": bar_complete,
            "provisional": is_provisional,
            "confidence": model["p_up"],
            "confidence_basis": knn15_rule.CONFIDENCE_BASIS,
            # Round 22, PR 22.2: record the training window on the
            # call row, point-in-time, so the fold-history row
            # written at settlement carries the window the call
            # actually trained on — never derived from the current
            # code. (Calls logged under 21.3 have no such field;
            # the fold builder resolves those from the window
            # their rule version fixes.)
            "training_window_bars": model["n_training_bars"],
            "sources": [source],
            "thesis": model["thesis"],
            "prev_5d_return": prev_ret,
        }
        write_call(calls_path, call)
        return _diagnostic(
            "model_call_made", "model_call_made",
            detail={"entry_bar_date": entry_date,
                    "bars_visible": len(entry_bars),
                    "entry_volume": entry_volume,
                    "direction": model["direction"],
                    "p_up": model["p_up"],
                    "provisional": is_provisional})
    if direction is None:
        return _diagnostic(
            "price_rule_abstained", "no_call",
            model_abstention_reason=abstention,
            fallback_rule_id=rule_id,
            detail={"entry_bar_date": entry_date,
                    "bars_visible": len(entry_bars),
                    "entry_volume": entry_volume})
    rule = RULES[rule_id]
    window = rule["params"]["window"]
    if rule_id == "sma50_trend":
        average = sum(c for _, c in entry_bars[-window:]) / window
        thesis = (f"{rule_id} v{rule['version']}: bar {entry_date} "
                  f"close {entry_close:.2f} vs 50-day SMA "
                  f"{average:.2f} -> {direction.upper()}.")
    else:
        ret = (entry_bars[-1][1] / entry_bars[-window - 1][1] - 1.0)
        thesis = (f"{rule_id} v{rule['version']}: 20-trading-day "
                  f"return {ret:.2%} -> {direction.upper()}.")
    call = {
        "date": as_of.isoformat(),
        "symbol": symbol,
        "exchange": EXCHANGE_LABELS[symbol],
        "profile": profile_key,
        "persona": PERSONAS[symbol],
        "rule_id": rule_id,
        "rule_version": rule["version"],
        "rule_code_hash": rule_code_hash(),
        "expected": direction,
        "horizon_days": HORIZON_TRADING_DAYS,
        "entry_close": entry_close,
        "bar_date": entry_date,
        "bar_complete": bar_complete,
        "provisional": is_provisional,
        "confidence": 0.5,
        "confidence_basis": ("neutral prior — the rule states no "
                             "probability; 0.5 is not a measured "
                             "probability"),
        "sources": [source],
        "thesis": thesis,
        "prev_5d_return": prev_ret,
    }
    write_call(calls_path, call)
    return _diagnostic(
        abstention, "price_rule_fallback",
        model_abstention_reason=abstention,
        fallback_rule_id=rule_id,
        detail={"entry_bar_date": entry_date,
                "bars_visible": len(entry_bars),
                "entry_volume": entry_volume,
                "direction": direction,
                "provisional": is_provisional})


def _fetch_with_volumes_5y(symbol, kind="stock"):
    """The runner's default fetch: closes + per-bar volumes, 5y.

    Round 21, PR 21.3: the knn15_5d forward rule needs BOTH halves —
    per-bar volumes via the BarsConnector path (the protocol's
    supply gate: no volumes for a symbol means no model call for
    it) AND 1008 trailing bars for training. The historical 1y
    fetch returns only ~250 bars, so the model would abstain for
    every symbol, always; a 5y fetch returns ~1250 bars per symbol
    (live probe 2026-12-09). The model is the standard fetch model
    plus an additive ``volumes`` key — settlement and the price
    rule read the same ``pairs`` as before, point-in-time sliced
    identically, so a longer history changes no existing outcome.
    """
    return fetch_prices_with_volumes(symbol, kind=kind, range_="5y")


def run_day(calls_path, out_path, bars_dir, missed_path, as_of,
            fetch=_fetch_with_volumes_5y, now=None, provisional=False,
            excluded_call_ids=None, fold_history_path=None,
            summaries_path=None):
    """Run one daily step. Returns a summary dict.

    ``fetch`` is injectable ``(symbol, kind) -> result dict`` with a
    ``pairs`` list of (date, close) and, when the serving source
    carries bars, a ``volumes`` mapping {date: shares traded}; the
    default is the real Yahoo chain with volumes at 5y
    (``_fetch_with_volumes_5y``). ``now`` is the run instant (UTC,
    default: this moment) — it is what the bar-completeness check
    reads, not ``as_of``.
    ``provisional`` permits logging calls from incomplete bars as
    provisional calls (never scored); without it, such a run is
    refused before anything is logged. ``excluded_call_ids``
    defaults to ``docs/track-record-exclusions.json`` (loaded once
    here, passed to the settler); pass an explicit set to override
    it (tests). ``fold_history_path`` is the fold-history store
    (Round 22, PR 22.2): the settler appends one row per settled
    knn15_5d call; it defaults to ``fold-history.jsonl`` next to
    the calls file. ``summaries_path`` is the persisted run
    summaries store (Round 28, PR 28.2): the built summary dict
    is appended to it as one JSON line exactly once per completed
    run, after settlement and logging; it defaults to
    ``run-summaries.jsonl`` next to the calls file. A refused run
    raises before the append and records nothing. All file writes
    stay under the given paths — this function never touches git
    or main.

    The summary reports the run start time (UTC) and, per symbol,
    the last bar date the fetch returned (incident 2 (d)). Round
    27, PR 27.3 adds ``forward_clock_diagnostics``: one structured
    entry per watchlist symbol (``FORWARD_CLOCK_REASONS``) naming
    why the slot did or did not produce a knn15_5d model call —
    additive only; every pre-existing summary field is unchanged.
    ``missed_days`` counts fetch failures; settlement misses and
    stale-bars misses are recorded in the missed-days file but not
    in that counter (the pre-existing settlement-miss convention).

    Two phases, so a refusal is atomic: phase 1 fetches everything
    and writes nothing; phase 2 settles and logs. A refused run
    leaves the calls file untouched.
    """
    as_of = _parse_day(as_of)
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    calls_path = Path(calls_path)
    out_path = Path(out_path)
    bars_dir = Path(bars_dir)
    bars_dir.mkdir(parents=True, exist_ok=True)
    # Round 22, PR 22.2: the fold-history store lives next to the
    # calls file unless the caller names it explicitly.
    if fold_history_path is None:
        fold_history_path = calls_path.parent / FOLD_HISTORY_FILE
    fold_history_path = Path(fold_history_path)
    # Round 28, PR 28.2: the run-summaries store lives next to
    # the calls file unless the caller names it explicitly.
    if summaries_path is None:
        summaries_path = calls_path.parent / RUN_SUMMARIES_FILE
    summaries_path = Path(summaries_path)
    calls = load_calls(calls_path)
    logged = settled = missed = 0
    provisional_logged = 0

    def fetch_index(index_symbol):
        result = fetch(index_symbol, "stock")
        bars, _ = _merge_bars([], result["pairs"])
        return bars

    # Phase 1 — fetch everything, write nothing.
    fetched = {}
    missed_records = []
    diagnostics = {}
    for symbol in WATCHLIST_PROFILES:
        profile_key = WATCHLIST_PROFILES[symbol]
        cache_path = bars_dir / f"{symbol}.json"
        cached = _load_json(cache_path)
        try:
            result = fetch(symbol, KINDS[symbol])
        except Exception as exc:  # noqa: BLE001 — a failed fetch is a
            # missed day, not a crash.
            missed_records.append((as_of, symbol, f"fetch failed: {exc}"))
            diagnostics[symbol] = _diagnostic(
                "fetch_failure", "no_call",
                detail={"error": str(exc)})
            continue
        bars, _ = _merge_bars(
            cached["bars"] if cached else [], result["pairs"])
        store = _pit_store(bars)
        pit_bars = store.bars_as_of(as_of)
        # Round 21, PR 21.3: carry the fetched per-bar volumes
        # alongside the closes, cut to the same point-in-time
        # slice — a volume dated after the decision date must
        # never reach the model, exactly as a price bar after it
        # never does. A fetch result with no "volumes" key (a
        # volume-less source, or a failed bars fetch degrading to
        # pairs-only) carries None: the model abstains for that
        # symbol and the price rule takes the slot.
        volumes = result.get("volumes")
        pit_dates = {b["date"] for b in pit_bars}
        pit_volumes = ({d: float(v) for d, v in volumes.items()
                        if d in pit_dates}
                       if isinstance(volumes, dict) else None)
        fetched[symbol] = (bars, pit_bars,
                           str(result.get("source", "unknown")), profile_key,
                           pit_volumes)

    # Refusal check — a call due from an incomplete bar refuses the
    # whole run unless --provisional, and a call whose session
    # state is UNKNOWN (no time-zone database) refuses outright:
    # provisional cannot rescue a bar whose completeness cannot be
    # determined. Nothing has been logged yet. Crypto/FX never
    # refuse: their in-progress bar is dropped and the call uses
    # the last complete bar (no close to wait for).
    refused = []
    unknown = []
    provisional_for = {}
    for symbol, (_bars, pit_bars, _source, profile_key,
                 _volumes) in fetched.items():
        if not pit_bars:
            continue
        # Observed dates for the special-session rule come from the
        # PIT slice only: a bar dated after the decision date must
        # never count toward settlement.
        observed = frozenset(b["date"] for b in pit_bars)
        if not _call_due(calls, symbol, as_of, profile_key, observed):
            continue
        bar_date = pit_bars[-1]["date"]
        complete = _bar_complete(symbol, profile_key, bar_date, now)
        if complete is True:
            continue
        if complete is None:
            unknown.append(symbol)
            continue
        if profile_key in ("crypto", "fx"):
            continue  # in-progress bar is dropped; last complete bar
        if provisional:
            provisional_for[symbol] = True
        else:
            refused.append((symbol, bar_date))
    if unknown:
        raise RefusedRunError(
            f"refusing run for {as_of}: session state unknown for "
            f"{', '.join(unknown)} — no time-zone database found "
            "for the session's time zone. Install the optional "
            "tzdata extra (`pip install -r requirements-tzdata.txt`) "
            "and re-dispatch.")
    if refused:
        detail = "; ".join(
            f"{symbol} (bar {bar_date} not complete at "
            f"{now.strftime('%H:%M')} UTC)"
            for symbol, bar_date in refused)
        raise RefusedRunError(
            f"refusing run for {as_of}: in-progress bars — {detail}. "
            "The session has not closed. Re-dispatch after the close, "
            "or pass --provisional to log provisional calls "
            "(labelled, never scored).")

    # Phase 2 — settle, then log. Excluded call_ids are loaded
    # once here (incident 2 integration fix) and passed to the
    # settler, so an excluded call is never attempted at all.
    if excluded_call_ids is None:
        excluded_call_ids = track_record_mod.load_excluded_call_ids()
    for symbol, (bars, pit_bars, source, profile_key,
                 pit_volumes) in fetched.items():
        cache_path = bars_dir / f"{symbol}.json"
        _save_json(cache_path, {"symbol": symbol, "bars": bars})
        observed = frozenset(b["date"] for b in pit_bars)
        settled += _settle_due_calls(
            calls_path, load_calls(calls_path), symbol, profile_key,
            pit_bars, observed, as_of, fetch_index, missed_path,
            excluded_call_ids=excluded_call_ids,
            fold_history_path=fold_history_path)
        calls = load_calls(calls_path)
        is_provisional = provisional_for.get(symbol, False)
        diagnostic = _decide_call(
            calls_path, calls, symbol, profile_key, pit_bars, as_of,
            source=source, now=now, provisional=is_provisional,
            missed_path=missed_path, volumes=pit_volumes)
        diagnostics[symbol] = diagnostic
        if diagnostic["outcome"] != "no_call":
            logged += 1
            if is_provisional:
                provisional_logged += 1
            calls = load_calls(calls_path)
    for day, symbol, reason in missed_records:
        if _record_missed_once(missed_path, day, symbol, reason):
            missed += 1
    all_calls = load_calls(calls_path)
    # A run with zero missed days writes no missed-day record, so the
    # file would not exist — and publish() copies all three outputs.
    # Guarantee the file exists (empty when nothing was missed) so a
    # first run publishes cleanly instead of dying in `cp`.
    missed_path = Path(missed_path)
    if not missed_path.exists():
        missed_path.parent.mkdir(parents=True, exist_ok=True)
        missed_path.touch()
    # Round 22, PR 22.2: the same guarantee for the fold-history
    # store — a run that settles no knn15_5d call writes no fold
    # row, so the file would not exist, and publish() copies it
    # with the other outputs. An empty store is the normal
    # pre-first-settlement state.
    if not fold_history_path.exists():
        fold_history_path.parent.mkdir(parents=True, exist_ok=True)
        fold_history_path.touch()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n" (as for the JSONL logs): the published file must
    # read identically on every OS.
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(track_record_mod.render_track_record_md(all_calls))
    rows = load_rows(calls_path)
    head_hash = row_hash(rows[-1]) if rows else None
    # Incident 2 (d): per symbol, the last bar date the fetch
    # returned (None when the fetch failed), plus the run start
    # time in UTC — so a stale-bars missed day can be diagnosed
    # from the summary alone.
    last_bar_date = {
        symbol: (fetched[symbol][0][-1]["date"]
                 if symbol in fetched and fetched[symbol][0] else None)
        for symbol in WATCHLIST_PROFILES}
    summary = {"as_of": as_of.isoformat(), "calls_logged": logged,
               "calls_settled": settled, "missed_days": missed,
               "provisional_logged": provisional_logged,
               "head_hash": head_hash,
               "run_started_utc": now.isoformat(),
               "last_bar_date": last_bar_date,
               # Round 27, PR 27.3: per-symbol forward-clock
               # diagnostics, in watchlist order. Every symbol is
               # present: fetch failures are recorded in phase 1
               # and every fetched symbol passes through
               # _decide_call.
               "forward_clock_diagnostics": {
                   symbol: diagnostics[symbol]
                   for symbol in WATCHLIST_PROFILES},
               "n_settled": sum(1 for c in all_calls
                                if c.get("status") == "settled")}
    # Round 28, PR 28.2: persist the summary as one JSON line,
    # exactly once per completed run, after settlement and
    # logging. The dict itself and the stdout print in main()
    # are unchanged. A refused run raised above, before any of
    # this, so it appends nothing. newline="\n" (as for the
    # other JSONL logs): the published file must read
    # identically on every OS.
    summaries_path.parent.mkdir(parents=True, exist_ok=True)
    with summaries_path.open("a", encoding="utf-8",
                             newline="\n") as fh:
        fh.write(json.dumps(summary, sort_keys=True) + "\n")
    return summary


def _check_publish_invariant(outputs, worktree):
    """Fail loudly unless the push is append-only (PR 7.0).

    For every ``*.jsonl`` output that already exists on the remote
    branch (``worktree`` holds the remote tip): the local file must
    start with the remote file's bytes — additions only, no row
    removed or changed. The calls log's hash chain must also
    verify. Raises RuntimeError on the first violation, before
    anything is copied or committed.
    """
    for src in outputs:
        src = Path(src)
        if src.suffix != ".jsonl":
            continue
        if not src.exists():
            # Round 28, PR 28.2: a missing local summaries file
            # may publish as empty only when the remote branch
            # has no summaries rows either (genesis). If the
            # remote already holds summary rows, a missing local
            # file does not extend them — refuse loudly here,
            # before anything is copied, instead of silently
            # treating it like a never-written missed-days log.
            if src.name == RUN_SUMMARIES_FILE:
                remote = worktree / src.name
                if remote.exists() and remote.read_bytes().strip():
                    raise RuntimeError(
                        f"publish refused: {src.name} on the data "
                        "branch has rows but the local run has no "
                        "summaries file — the local summaries do "
                        "not extend the remote. Refusing to push "
                        "(seed run-summaries.jsonl from the data "
                        "branch before running).")
            continue
        remote = worktree / src.name
        if remote.exists():
            remote_bytes = remote.read_bytes()
            local_bytes = src.read_bytes()
            if not local_bytes.startswith(remote_bytes):
                raise RuntimeError(
                    f"publish refused: {src.name} on the data branch "
                    "has rows the local run does not have — the local "
                    "log is not an append-only extension of the "
                    "remote. Refusing to push (see "
                    "docs/track-record-incidents.md).")
        if src.name in (CALLS_FILE, CALLS_FILE_LEGACY):
            problems = verify_chain(src)
            if problems:
                raise RuntimeError(
                    f"publish refused: hash chain broken in "
                    f"{src.name}: {problems[0]}")
        if src.name == FOLD_HISTORY_FILE:
            # Round 22, PR 22.2: the fold-history store chains
            # like the calls log (same prev_hash discipline) and
            # is checked the same way before any push.
            problems = verify_fold_chain(src)
            if problems:
                raise RuntimeError(
                    f"publish refused: hash chain broken in "
                    f"{src.name}: {problems[0]}")


def publish(outputs, branch, repo_root=None):
    """Commit ``outputs`` (paths) to ``branch`` via a git worktree.

    Refuses ``main`` outright. Creates the branch on first use.
    Commits only when the worktree differs; pushes to origin.
    Returns the commit message, or None when nothing changed.

    Only ``missed_days.jsonl`` and ``fold-history.jsonl`` may
    legitimately be absent (a run produced before the file was
    guaranteed, or a first run with zero missed days / no settled
    knn15_5d call): they are published as empty logs.
    ``run-summaries.jsonl`` (Round 28, PR 28.2) may be absent only
    at genesis — when the remote branch holds no summary rows;
    remote rows with a missing or non-extending local file refuse
    the publish loudly. Any other missing output — above all the
    calls log — is an error, not something to paper over with an
    empty file.

    Append-only invariant (PR 7.0, after the November 2026
    overwrite incident): before copying, every ``*.jsonl`` output
    is checked against the remote branch's version — the local
    file must start with the remote's bytes, so the diff has only
    additions — and the calls log's hash chain must verify. A
    mismatch fails the run loudly instead of pushing. The remote
    ref is fetched first, so the check reads the true tip.
    """
    # main() passes argparse strings; callers may also pass Paths.
    # Normalize once so every later use (cp loop, git add) sees
    # Path objects — a string has no .name and died in `git add`.
    outputs = [Path(o) for o in outputs]
    if branch == "main":
        raise ValueError("refusing to publish track-record results to "
                         "main — results live on a data branch only")
    root = Path(repo_root) if repo_root else Path.cwd()
    worktree = Path(tempfile.mkdtemp(prefix="track-record-"))
    try:
        existing = subprocess.run(
            ["git", "ls-remote", "--exit-code", "--heads", "origin",
             branch], cwd=root, capture_output=True, check=False)
        if existing.returncode == 0:
            # Fetch first: the local ref may be stale, and the
            # invariant below must read the true remote tip.
            subprocess.run(["git", "fetch", "origin", branch], cwd=root,
                           check=True, capture_output=True)
            # -c core.autocrlf=false: the worktree checkout must not
            # convert LF to CRLF (Windows runners default
            # autocrlf=true). The publish invariant compares bytes,
            # so the remote tip must read exactly as stored.
            subprocess.run(["git", "-c", "core.autocrlf=false",
                            "worktree", "add", str(worktree),
                            branch], cwd=root, check=True,
                           capture_output=True)
        else:
            subprocess.run(["git", "-c", "core.autocrlf=false",
                            "worktree", "add", "-b", branch,
                            str(worktree)], cwd=root, check=True,
                           capture_output=True)
        _check_publish_invariant(outputs, worktree)
        for src in outputs:
            src = Path(src)
            dest = worktree / src.name
            if not src.exists():
                if src.name == RUN_SUMMARIES_FILE:
                    # Round 28, PR 28.2: publish as empty only
                    # when the worktree (remote tip) copy holds
                    # no summary rows. Remote rows + missing
                    # local file = refuse loudly, never an
                    # empty-file overwrite. (The invariant above
                    # raises first; this check keeps the copy
                    # loop safe on its own.)
                    if dest.exists() and dest.read_bytes().strip():
                        raise RuntimeError(
                            f"publish refused: {src.name} on the "
                            "data branch has rows but the local "
                            "run has no summaries file — refusing "
                            "to publish an empty summaries log "
                            "over them.")
                    dest.touch()
                    continue
                if src.name in ("missed_days.jsonl", FOLD_HISTORY_FILE):
                    # First run with zero missed days / no settled
                    # knn15_5d call: no record was ever written.
                    # Publish an empty log rather than failing the
                    # whole run in `cp`.
                    dest.touch()
                    continue
                raise FileNotFoundError(
                    f"track-record output missing: {src}")
            subprocess.run(["cp", str(src), str(dest)], check=True)
        subprocess.run(["git", "config", "user.name", "track-record"],
                       cwd=worktree, check=True)
        subprocess.run(["git", "config", "user.email",
                        "track-record@users.noreply.github.com"],
                       cwd=worktree, check=True)
        subprocess.run(["git", "add"] + [p.name for p in outputs],
                       cwd=worktree, check=True)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"],
                              cwd=worktree, check=False)
        if diff.returncode == 0:
            return None
        message = (f"Daily track record: "
                   f"{datetime.now(timezone.utc).date().isoformat()} "
                   "(data branch only, never main)")
        subprocess.run(["git", "commit", "-m", message], cwd=worktree,
                       check=True, capture_output=True)
        subprocess.run(["git", "push", "origin", branch], cwd=worktree,
                       check=True, capture_output=True)
        return message
    finally:
        subprocess.run(["git", "worktree", "remove", "--force",
                        str(worktree)], cwd=root, check=False,
                       capture_output=True)


def main(argv=None):
    """CLI: ``python3 scripts/track_record_daily.py [options]``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calls",
                        default="data/track-record/calls.jsonl")
    parser.add_argument("--out",
                        default="data/track-record/track-record.md")
    parser.add_argument("--bars-dir", default="data/track-record/bars")
    parser.add_argument("--missed",
                        default="data/track-record/missed_days.jsonl")
    parser.add_argument("--fold-history",
                        default="data/track-record/fold-history.jsonl",
                        help="fold-history store path (Round 22, PR "
                             "22.2: one row per settled knn15_5d call)")
    parser.add_argument("--summaries",
                        default="data/track-record/run-summaries.jsonl",
                        help="persisted run summaries path (Round 28, "
                             "PR 28.2: one JSON line per completed "
                             "run, the same summary printed to "
                             "stdout)")
    parser.add_argument("--as-of", default=None,
                        help="YYYY-MM-DD (default: today, UTC)")
    parser.add_argument("--publish-branch", default="data/track-record")
    parser.add_argument("--publish", action="store_true",
                        help="commit outputs to --publish-branch "
                             "(never main)")
    parser.add_argument("--provisional", action="store_true",
                        help="allow calls from in-progress bars, "
                             "labelled provisional and never scored; "
                             "without it, such a run is refused")
    args = parser.parse_args(argv)
    as_of = (date.fromisoformat(args.as_of) if args.as_of
             else datetime.now(timezone.utc).date())
    try:
        summary = run_day(args.calls, args.out, args.bars_dir,
                          args.missed, as_of,
                          provisional=args.provisional,
                          fold_history_path=args.fold_history,
                          summaries_path=args.summaries)
    except RefusedRunError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, sort_keys=True))
    if args.publish:
        message = publish([args.calls, args.out, args.missed,
                           args.fold_history, args.summaries],
                          args.publish_branch)
        print(f"publish: {message or 'no changes'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
