"""Round 12.1 — track-record truth: US holidays, holiday roll-forward,
headline withholding, and the freshness guard.

Proving cases, all from the live log at data/track-record tip
2abf215 (2026-12-01): 15 calls, 8 settled, 7 open; the three 20 Nov
SPY/AAPL/VT calls stuck because their settlement date computed as
26 Nov 2026 — Thanksgiving, a day with no US bar — and the runner
refused to settle against the next bar's close.
"""
import datetime
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_track_record_fresh import BADGE_RE, check_fresh, render_from_calls
from track_record_daily import _settle_due_calls, resolve_settlement_bar

from toolkit import decision_log
from toolkit.holidays import load_holidays
from toolkit.track_record import HEADLINE_MIN_N, wilson_interval
from toolkit.trading_calendar import (
    is_trading_day,
    next_trading_day,
    settlement_date,
)

ROOT = Path(__file__).resolve().parent.parent
THANKSGIVING_2026 = datetime.date(2026, 11, 26)
FRIDAY_AFTER_2026 = datetime.date(2026, 11, 27)


# --- US holiday calendar (data/holidays/us.json) -----------------------


def test_us_calendar_loads_twenty_entries_from_nyse():
    calendar = load_holidays("us")
    assert calendar.market == "us"
    assert len(calendar.entries) == 20
    assert all(e.source_url == "https://www.nyse.com/markets/hours-calendars"
               for e in calendar.entries)
    assert all(e.as_of == "2026-12-02" for e in calendar.entries)
    assert all(e.name for e in calendar.entries)


def test_thanksgiving_2026_is_a_us_holiday_not_a_trading_day():
    assert load_holidays("us").is_holiday(THANKSGIVING_2026)
    assert load_holidays("us").is_holiday(datetime.date(2027, 11, 25))
    assert is_trading_day("us", THANKSGIVING_2026) is False


def test_early_closes_are_trading_days_not_holidays():
    """27 Nov 2026 (day after Thanksgiving) and 24 Dec 2026 close
    at 1 p.m. ET — a bar exists, so they are trading days."""
    calendar = load_holidays("us")
    assert not calendar.is_holiday(FRIDAY_AFTER_2026)
    assert not calendar.is_holiday(datetime.date(2026, 12, 24))
    assert not calendar.is_holiday(datetime.date(2027, 11, 26))
    assert is_trading_day("us", FRIDAY_AFTER_2026) is True


def test_us_calendar_covers_2026_and_2027_completely():
    calendar = load_holidays("us")
    assert calendar.status_on(datetime.date(2026, 11, 25)) == "not-listed"
    assert calendar.status_on(datetime.date(2026, 11, 26)) == "holiday"
    assert calendar.status_on(datetime.date(2027, 12, 24)) == "holiday"
    assert calendar.status_on(datetime.date(2028, 1, 4)) == "unknown"


def test_settlement_date_for_19_nov_entry_is_27_nov_not_26_nov():
    """The stuck calls: entry bar Thu 19 Nov, 5 trading days ->
    20, 23, 24, 25, 27 Nov. Thanksgiving 26 Nov is skipped."""
    assert settlement_date("us", datetime.date(2026, 11, 19), 5) == \
        FRIDAY_AFTER_2026


def test_next_trading_day_skips_christmas_2026():
    assert next_trading_day("us", datetime.date(2026, 12, 24)) == \
        datetime.date(2026, 12, 28)
    assert next_trading_day("us", THANKSGIVING_2026) == FRIDAY_AFTER_2026
    assert next_trading_day("us", datetime.date(2026, 11, 27)) == \
        datetime.date(2026, 11, 30)


# --- Holiday roll-forward (resolve_settlement_bar) ----------------------


def _bars(dates, close=100.0):
    return [{"date": d.isoformat() if isinstance(d, datetime.date) else d,
             "open": close, "high": close, "low": close, "close": close}
            for d in dates]


def test_resolve_bar_on_settlement_date_no_roll():
    status, bar_date, close, roll, reason = resolve_settlement_bar(
        "us", _bars(["2026-11-27"], 105.0), "2026-11-27", frozenset(),
        "2026-11-27")
    assert (status, bar_date, close, roll, reason) == \
        ("ok", datetime.date(2026, 11, 27), 105.0, None, None)


def test_resolve_rolls_forward_from_thanksgiving_and_labels_it():
    bars = _bars(["2026-11-25", "2026-11-27"], 105.0)
    status, bar_date, close, roll, reason = resolve_settlement_bar(
        "us", bars, "2026-11-26", frozenset(), "2026-11-27")
    assert status == "ok"
    assert bar_date == FRIDAY_AFTER_2026
    assert close == 105.0
    assert roll == {"computed_settlement_date": "2026-11-26",
                    "realised_settlement_date": "2026-11-27"}
    assert reason is None


def test_resolve_waits_when_bar_missing_on_a_trading_day():
    """The refusal stands: a missing bar on a trading day is a
    missed day, never a roll to the next bar's close."""
    bars = _bars(["2026-11-25", "2026-11-30"], 105.0)
    status, bar_date, close, roll, reason = resolve_settlement_bar(
        "us", bars, "2026-11-27", frozenset(), "2026-11-27")
    assert status == "wait"
    assert bar_date is None and close is None and roll is None
    assert reason == "no bar on settlement date 2026-11-27"


def test_resolve_waits_when_rolled_bar_is_missing():
    bars = _bars(["2026-11-25"], 105.0)
    status, _d, _c, roll, reason = resolve_settlement_bar(
        "us", bars, "2026-11-26", frozenset(), "2026-11-27")
    assert status == "wait" and roll is None
    assert "rolled settlement date 2026-11-27" in reason


def test_resolve_not_due_when_roll_target_has_not_traded_yet():
    bars = _bars(["2026-11-25"], 105.0)
    status, _d, _c, roll, reason = resolve_settlement_bar(
        "us", bars, "2026-11-26", frozenset(), "2026-11-26")
    assert (status, roll, reason) == ("not-due", None, None)


# --- _settle_due_calls: roll-forward end to end -------------------------


def _write_call(path, symbol="SPY", date="2026-11-20",
                bar_date="2026-11-19"):
    return decision_log.write_call(path, {
        "date": date, "symbol": symbol, "exchange": "NYSE Arca",
        "thesis": "fixture", "horizon_days": 5, "expected": "up",
        "sources": ["yahoo"], "confidence": 0.6,
        "entry_close": 100.0, "bar_date": bar_date,
        "prev_5d_return": 0.01})


def _index_bars():
    # ^GSPC closes: entry 19 Nov and realised 27 Nov.
    return [{"date": "2026-11-19", "open": 6000.0, "high": 6000.0,
             "low": 6000.0, "close": 6000.0},
            {"date": "2026-11-27", "open": 6060.0, "high": 6060.0,
             "low": 6060.0, "close": 6060.0}]


def test_settle_due_calls_rolls_forward_from_thanksgiving(tmp_path):
    """Entry bar 19 Nov; the observed set claims a bar on 26 Nov
    (stale observed set — the seam the roll-forward guards), but
    the bar list has none, so the computed settlement date is
    26 Nov and the call settles against the 27 Nov bar, labelled.
    In production the calendar fix makes settlement_date land on
    27 Nov directly; this is the defence when it lands on a
    holiday anyway."""
    path = tmp_path / "calls.jsonl"
    missed = tmp_path / "missed_days.jsonl"
    _write_call(path)
    bars = _bars(["2026-11-19", "2026-11-20", "2026-11-23",
                  "2026-11-24", "2026-11-25", "2026-11-27"], 105.0)
    # Observed claims 26 Nov traded (so it counts toward the 5);
    # the bar list itself has no 26 Nov close.
    observed = frozenset(b["date"] for b in bars) | {"2026-11-26"}
    settled = _settle_due_calls(
        path, decision_log.load_calls(path), "SPY", "us", bars, observed,
        datetime.date(2026, 11, 27),
        fetch_index=lambda _s: _index_bars(), missed_path=missed,
        excluded_call_ids=frozenset())
    assert settled == 1
    assert not missed.exists() or missed.read_text(
        encoding="utf-8") == ""
    settled_call = decision_log.load_calls(path)[0]
    assert settled_call["status"] == "settled"
    assert settled_call["settlement_roll"] == {
        "computed_settlement_date": "2026-11-26",
        "realised_settlement_date": "2026-11-27"}
    assert settled_call["realised_close"] == 105.0


def test_settle_due_calls_still_waits_on_trading_day_missing_bar(tmp_path):
    """Control: settlement date 27 Nov, no 27 Nov bar — missed day,
    call stays open, no roll, no settle."""
    path = tmp_path / "calls.jsonl"
    missed = tmp_path / "missed_days.jsonl"
    _write_call(path)
    bars = _bars(["2026-11-19", "2026-11-20", "2026-11-23",
                  "2026-11-24", "2026-11-25"], 105.0)
    observed = frozenset(b["date"] for b in bars)
    settled = _settle_due_calls(
        path, decision_log.load_calls(path), "SPY", "us", bars, observed,
        datetime.date(2026, 11, 27),
        fetch_index=lambda _s: _index_bars(), missed_path=missed,
        excluded_call_ids=frozenset())
    assert settled == 0
    assert decision_log.load_calls(path)[0]["status"] == "open"
    assert "no bar on settlement date 2026-11-27" in missed.read_text(
        encoding="utf-8")


# --- settle_call settlement_roll validation -----------------------------


def test_settle_call_roll_label_stored_and_refusals(tmp_path):
    path = tmp_path / "calls.jsonl"
    call = _write_call(path)
    with pytest.raises(ValueError):
        decision_log.settle_call(
            path, call["call_id"], 105.0, 100.0, 0.01, "yahoo:^GSPC",
            "2026-11-27", settlement_roll={
                "computed_settlement_date": "2026-11-27",
                "realised_settlement_date": "2026-11-27"})
    with pytest.raises(ValueError):
        decision_log.settle_call(
            path, call["call_id"], 105.0, 100.0, 0.01, "yahoo:^GSPC",
            "2026-11-27", settlement_roll={
                "computed_settlement_date": "2026-11-26"})
    settled = decision_log.settle_call(
        path, call["call_id"], 105.0, 100.0, 0.01, "yahoo:^GSPC",
        "2026-11-27", settlement_roll={
            "computed_settlement_date": "2026-11-26",
            "realised_settlement_date": "2026-11-27"})
    assert settled["settlement_roll"] == {
        "computed_settlement_date": "2026-11-26",
        "realised_settlement_date": "2026-11-27"}


# --- Scoreboard: Wilson interval + headline withholding ------------------


def _two_settled(tmp_path):
    path = tmp_path / "calls.jsonl"
    c1 = _write_call(path, symbol="SPY", date="2026-11-01",
                     bar_date="2026-10-30")
    c2 = _write_call(path, symbol="AAPL", date="2026-11-01",
                     bar_date="2026-10-30")
    decision_log.settle_call(path, c1["call_id"], 110.0, 100.0, 0.05,
                             "yahoo:^GSPC", "2026-11-07")
    decision_log.settle_call(path, c2["call_id"], 90.0, 100.0, 0.05,
                             "yahoo:^GSPC", "2026-11-07")
    return decision_log.load_calls(path)


def test_scoreboard_carries_wilson_interval(tmp_path):
    board = decision_log.scoreboard(_two_settled(tmp_path))
    assert board["n_settled"] == 2 and board["hit_rate"] == 0.5
    low, high = wilson_interval(1, 2)
    assert board["wilson_low"] == pytest.approx(low)
    assert board["wilson_high"] == pytest.approx(high)
    empty = decision_log.scoreboard([])
    assert empty["wilson_low"] is None and empty["wilson_high"] is None


def test_headline_min_n_is_100():
    assert HEADLINE_MIN_N == 100


def test_render_withholds_point_estimate_hit_rate_below_100(tmp_path):
    md = decision_log.render_scoreboard_md(_two_settled(tmp_path))
    assert "withheld until 100 settled calls" in md
    assert "currently n=2" in md
    assert "95% Wilson interval: [9.5%, 90.5%]" in md
    assert "Hit rate: **withheld" in md
    # No point-estimate hit rate anywhere on the hit-rate line.
    hit_line = next(l for l in md.splitlines()
                    if l.startswith("- Hit rate:"))
    assert "%**" not in hit_line


def test_render_shows_point_estimate_at_headline_threshold(tmp_path):
    md = decision_log.render_scoreboard_md(
        _two_settled(tmp_path), headline_min_n=2)
    assert "Hit rate: **50.0%**" in md


def test_render_alpha_label_names_the_benchmark_mix(tmp_path):
    md = decision_log.render_scoreboard_md(_two_settled(tmp_path))
    assert "Average alpha vs per-symbol benchmarks" in md
    assert "vs NEPSE index" not in md
    assert "AAPL, SPY: yahoo:^GSPC" in md


def test_render_eight_settled_matches_data_branch_interval(tmp_path):
    """Eight settled calls, 6 hits — the live log's shape at tip
    2abf215 (2026-12-01) — renders the same Wilson interval the
    data-branch scoreboard publishes: [40.9%, 92.9%]."""
    path = tmp_path / "calls.jsonl"
    for i in range(8):
        call = _write_call(path, symbol="SPY", date="2026-11-01",
                           bar_date="2026-10-30")
        realised = 110.0 if i < 6 else 90.0  # 6 hits, 2 misses
        decision_log.settle_call(path, call["call_id"], realised, 100.0,
                                 0.05, "yahoo:^GSPC", "2026-11-07")
    calls = decision_log.load_calls(path)
    board = decision_log.scoreboard(calls)
    assert board["n_settled"] == 8 and board["wins"] == 6
    md = decision_log.render_scoreboard_md(calls)
    assert "Calls settled: **8** (open: 0)" in md
    assert "95% Wilson interval: [40.9%, 92.9%]" in md
    assert "Hit rate: **withheld until 100 settled calls**" in md


# --- README badge matches the committed page ----------------------------


def test_readme_badge_matches_committed_scoreboard():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    match = BADGE_RE.search(readme)
    assert match is not None, "README track-record badge missing"
    page = (ROOT / "docs/track-record.md").read_text(encoding="utf-8")
    page_match = re.search(r"Calls settled: \*\*(\d+)\*\*", page)
    assert page_match is not None
    assert int(match.group(1)) == int(page_match.group(1))


# --- Freshness guard (check_track_record_fresh.check_fresh) -------------


def test_freshness_guard_passes_on_matching_page_and_badge(tmp_path):
    calls_path = tmp_path / "calls.jsonl"
    _write_call(calls_path, date="2026-11-01", bar_date="2026-10-30")
    calls = decision_log.load_calls(calls_path)
    # Settle one call so the page has n=1.
    call = calls[0]
    decision_log.settle_call(calls_path, call["call_id"], 110.0, 100.0,
                             0.05, "yahoo:^GSPC", "2026-11-07")
    rendered, n = render_from_calls(calls_path)
    assert n == 1
    page = tmp_path / "track-record.md"
    page.write_text(rendered, encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.write_text("[![Track record: n=1 settled]"
                      "(https://img.shields.io/badge/track--record-n%3D1%20"
                      "settled-lightgrey)](docs/track-record.md)\n",
                      encoding="utf-8")
    assert check_fresh(calls_path, page, readme) == []


def test_freshness_guard_fails_on_stale_page_and_badge(tmp_path):
    calls_path = tmp_path / "calls.jsonl"
    _write_call(calls_path, date="2026-11-01", bar_date="2026-10-30")
    decision_log.settle_call(
        calls_path, decision_log.load_calls(calls_path)[0]["call_id"],
        110.0, 100.0, 0.05, "yahoo:^GSPC", "2026-11-07")
    rendered, _n = render_from_calls(calls_path)
    page = tmp_path / "track-record.md"
    page.write_text(rendered.replace("**1**", "**0**"), encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.write_text("[![Track record: n=0 settled]"
                      "(https://img.shields.io/badge/track--record-n%3D0%20"
                      "settled-lightgrey)](docs/track-record.md)\n",
                      encoding="utf-8")
    problems = check_fresh(calls_path, page, readme)
    assert len(problems) == 2
    assert any("stale" in p for p in problems)
    assert any("badge says n=0" in p for p in problems)
