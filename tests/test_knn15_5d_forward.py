"""Tests for the knn15_5d forward rule (Round 21, PR 21.3; protocol §21.3).

Model-call unit tests run on synthetic bars (a seeded random walk
— deterministic, no network, no live prices). Runner tests drive
``run_day`` with an injected fake fetch that returns canned pairs
plus a volumes mapping, exactly the shape
``fetch_prices_with_volumes`` returns. Scoreboard tests cover the
per-rule breakdown; verifier tests prove a knn15_5d row chains
cleanly and old rows stay byte-identical.
"""
import hashlib
import importlib.util
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from toolkit.decision_log import (
    load_calls,
    settle_call,
    verify_chain,
    write_call,
)
from toolkit.direction_rules import TICKER_RULES, rule_code_hash
from toolkit.knn15_5d_call import (
    CONFIDENCE_BASIS,
    FEATURE_NAMES,
    RULE_ID,
    RULE_VERSION,
    TRAINING_WINDOW_BARS,
    decide_from_probability,
    knn15_5d_call,
    knn15_5d_probability,
    model_code_hash,
)
from toolkit.track_record import (
    render_track_record_md,
    score_settled,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_daily_script():
    """Load scripts/track_record_daily.py by path (not on sys.path)."""
    spec = importlib.util.spec_from_file_location(
        "track_record_daily",
        REPO_ROOT / "scripts" / "track_record_daily.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_daily = _load_daily_script()
run_day = _daily.run_day


# --- synthetic bars ---------------------------------------------------------

def _synthetic_series(end=date(2026, 12, 9), seed=20261209):
    """Weekday (date, close) bars, 2022-01-03 through ``end``.

    A seeded random walk (deterministic): ~1285 bars to Dec 2026,
    comfortably above the 1008-bar training window. Returns
    ``(bars, volumes)`` with a positive volume per bar.
    """
    rng = random.Random(seed)
    dates = []
    day = date(2022, 1, 3)
    while day <= end:
        if day.weekday() < 5:
            dates.append(day)
        day += timedelta(days=1)
    bars = []
    price = 100.0
    for d in dates:
        price *= (1.0 + rng.gauss(0.0, 0.01))
        bars.append((d.isoformat(), price))
    volumes = {d.isoformat(): 1_000_000.0 + i
               for i, d in enumerate(dates)}
    return bars, volumes


def _bars(n, seed=20261209):
    """First ``n`` bars of the synthetic series (closes only)."""
    bars, _volumes = _synthetic_series(seed=seed)
    return bars[:n]


# --- decide_from_probability -------------------------------------------------

def test_decide_from_probability_thresholds():
    assert decide_from_probability(0.6) == "up"
    assert decide_from_probability(0.4) == "down"
    assert decide_from_probability(0.5) is None
    assert decide_from_probability(None) is None
    assert decide_from_probability(1.0) == "up"
    assert decide_from_probability(0.0) == "down"


# --- knn15_5d_probability -----------------------------------------------------

def test_probability_abstains_below_1008_bars():
    assert knn15_5d_probability([c for _d, c in _bars(1007)]) is None
    assert knn15_5d_probability([c for _d, c in _bars(500)]) is None
    assert knn15_5d_probability([]) is None


def test_probability_is_a_neighbour_fraction_at_1008_bars():
    p_up = knn15_5d_probability([c for _d, c in _bars(1008)])
    assert p_up is not None
    assert 0.0 <= p_up <= 1.0
    # k = 15 (odd): P(up) is a multiple of 1/15 — the fraction of
    # the 15 nearest neighbours that are up, nothing else.
    assert abs(p_up * 15 - round(p_up * 15)) < 1e-9


def test_probability_deterministic():
    closes = [c for _d, c in _bars(1100)]
    assert knn15_5d_probability(closes) == knn15_5d_probability(closes)


def test_probability_ignores_bars_outside_the_trailing_window():
    # Bars before the trailing 1008 cannot affect the call: the
    # training window is the trailing 1008 bars, entry bar last.
    bars, _volumes = _synthetic_series()
    closes = [c for _d, c in bars]
    assert len(closes) > TRAINING_WINDOW_BARS
    baseline = knn15_5d_probability(closes)
    perturbed = list(closes)
    perturbed[0] = perturbed[0] * 10.0  # far outside the window
    assert knn15_5d_probability(perturbed) == baseline


# --- knn15_5d_call ------------------------------------------------------------

def test_model_call_issues_with_volumes_and_1008_bars():
    bars, volumes = _synthetic_series()
    result = knn15_5d_call(bars, volumes)
    assert result is not None
    assert result["direction"] in ("up", "down")
    assert 0.0 < result["p_up"] < 1.0
    assert result["p_up"] != 0.5
    assert result["n_training_bars"] == TRAINING_WINDOW_BARS
    # 1008-bar window, 200-bar warm-up, 5-day label lag:
    # 1008 - 200 - 5 = 803 training rows.
    assert result["n_training_rows"] == 803
    assert result["entry_date"] == bars[-1][0]
    assert result["direction"] == ("up" if result["p_up"] > 0.5
                                   else "down")


def test_model_call_thesis_names_model_features_probability_window():
    bars, volumes = _synthetic_series()
    result = knn15_5d_call(bars, volumes)
    thesis = result["thesis"]
    assert "knn15_5d v1.1.0" in thesis
    assert "knn15 (k=15)" in thesis
    for name in FEATURE_NAMES:
        assert name in thesis
    assert f"P(up)={result['p_up']:.4f}" in thesis
    assert "trailing 1008 bars" in thesis
    assert bars[-1][0] in thesis
    assert result["direction"].upper() in thesis


def test_model_call_abstains_without_volumes():
    bars, _volumes = _synthetic_series()
    assert knn15_5d_call(bars, None) is None


def test_model_call_abstains_on_zero_entry_volume():
    # EURUSD=X in production: Yahoo returns a volumes mapping, but
    # every value is exactly 0.0 — no traded volume is supplied.
    bars, volumes = _synthetic_series()
    zero_volumes = {d: 0.0 for d in volumes}
    assert knn15_5d_call(bars, zero_volumes) is None
    only_entry_zero = dict(volumes)
    only_entry_zero[bars[-1][0]] = 0.0
    assert knn15_5d_call(bars, only_entry_zero) is None


def test_model_call_abstains_when_entry_volume_missing():
    bars, volumes = _synthetic_series()
    missing_entry = {d: v for d, v in volumes.items()
                     if d != bars[-1][0]}
    assert knn15_5d_call(bars, missing_entry) is None
    assert knn15_5d_call(bars, {}) is None


def test_model_call_abstains_below_1008_bars_even_with_volumes():
    bars, volumes = _synthetic_series()
    assert knn15_5d_call(bars[:1007], volumes) is None
    assert knn15_5d_call(bars[:500], volumes) is None


def test_model_call_probability_matches_probability_function():
    bars, volumes = _synthetic_series()
    result = knn15_5d_call(bars, volumes)
    closes = [c for _d, c in bars]
    assert result["p_up"] == knn15_5d_probability(closes)


def test_confidence_basis_states_a_measured_probability():
    assert "measured probability" in CONFIDENCE_BASIS
    assert "not a neutral prior" in CONFIDENCE_BASIS
    assert "1008" in CONFIDENCE_BASIS


def test_model_code_hash_is_the_blob_hash_of_the_module():
    path = REPO_ROOT / "toolkit" / "knn15_5d_call.py"
    data = path.read_bytes()
    header = f"blob {len(data)}\0".encode("ascii")
    want = hashlib.sha1(header + data).hexdigest()
    assert model_code_hash() == want
    # The model hash pins the model module — it is not the price
    # rules' hash, and this PR does not change the price rules'.
    assert model_code_hash() != rule_code_hash()


# --- runner: model first, price rule fallback --------------------------------

SYMBOLS = ["SPY", "AAPL", "VT", "NIFTYBEES.NS", "ISF.L",
           "EURUSD=X", "BTC-USD"]


def _fake_fetch_factory(volumes_by_symbol, zero_volume_for=()):
    """``fetch(symbol, kind)`` returning canned pairs + volumes.

    ``volumes_by_symbol`` maps symbol -> {date: volume}; a symbol
    absent from it gets no "volumes" key (a volume-less source).
    ``zero_volume_for`` symbols get an all-zero volumes mapping
    (the EURUSD=X shape: a mapping that carries no volume).
    """
    series = {}
    for i, symbol in enumerate(SYMBOLS):
        bars, volumes = _synthetic_series(seed=20261209 + i)
        series[symbol] = (bars, volumes)

    def fetch(symbol, kind="stock"):
        bars, volumes = series[symbol]
        result = {"pairs": bars, "source": "yahoo"}
        if symbol in zero_volume_for:
            result["volumes"] = {d: 0.0 for d in volumes}
        elif symbol in volumes_by_symbol:
            result["volumes"] = volumes_by_symbol[symbol]
        return result

    return fetch


def _run(tmp_path, as_of, fetch, now):
    calls = tmp_path / "calls.jsonl"
    if not calls.exists():
        calls.write_text("", encoding="utf-8")
    summary = run_day(calls, tmp_path / "out.md", tmp_path / "bars",
                      tmp_path / "missed.jsonl", as_of, fetch=fetch,
                      now=now)
    return summary, load_calls(calls)


def test_run_day_logs_knn15_calls_where_volumes_supplied(tmp_path):
    fetch = _fake_fetch_factory(
        {s: _synthetic_series(seed=20261209 + i)[1]
         for i, s in enumerate(SYMBOLS)},
        zero_volume_for={"EURUSD=X"})
    summary, calls = _run(tmp_path, date(2026, 12, 8), fetch,
                          datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc))
    assert summary["calls_logged"] == 7
    by_symbol = {c["symbol"]: c for c in calls}
    for symbol in ("SPY", "AAPL", "VT", "NIFTYBEES.NS", "ISF.L",
                   "BTC-USD"):
        call = by_symbol[symbol]
        assert call["rule_id"] == RULE_ID
        assert call["rule_version"] == RULE_VERSION
        assert call["rule_code_hash"] == model_code_hash()
        assert call["confidence"] != 0.5
        assert 0.0 < call["confidence"] < 1.0
        assert call["confidence_basis"] == CONFIDENCE_BASIS
        assert call["horizon_days"] == 5
        assert "knn15_5d v1.1.0" in call["thesis"]
    # EURUSD=X: volumes are all zero — no model call; the price
    # rule keeps the slot, with its 0.5 neutral prior.
    fx = by_symbol["EURUSD=X"]
    assert fx["rule_id"] == TICKER_RULES["EURUSD=X"] == "mom20_sign"
    assert fx["confidence"] == 0.5


def test_run_day_falls_back_to_price_rule_without_volumes(tmp_path):
    fetch = _fake_fetch_factory({})
    summary, calls = _run(tmp_path, date(2026, 12, 8), fetch,
                          datetime(2026, 12, 8, 22, 0,
                                   tzinfo=timezone.utc))
    assert summary["calls_logged"] == 7
    assert {c["symbol"]: c["rule_id"] for c in calls} == TICKER_RULES
    assert all(c["rule_id"] != RULE_ID for c in calls)
    assert all(c["confidence"] == 0.5 for c in calls)


def test_run_day_falls_back_to_price_rule_below_1008_bars(tmp_path):
    # 500 trailing bars + volumes: the training window is not met,
    # so the model abstains for every symbol and the price rule
    # decides. (Trailing bars: the series must still end at the
    # decision date, or the runner's staleness gate refuses.)
    short = {}
    for i, symbol in enumerate(SYMBOLS):
        bars, volumes = _synthetic_series(seed=20261209 + i)
        short[symbol] = (bars[-500:],
                         {d: v for d, v in volumes.items()
                          if d in {b[0] for b in bars[-500:]}})

    def fetch(symbol, kind="stock"):
        bars, volumes = short[symbol]
        return {"pairs": bars, "source": "yahoo", "volumes": volumes}

    summary, calls = _run(tmp_path, date(2026, 12, 8), fetch,
                          datetime(2026, 12, 8, 22, 0,
                                   tzinfo=timezone.utc))
    assert summary["calls_logged"] == 7
    assert all(c["rule_id"] != RULE_ID for c in calls)


def test_model_call_blocks_the_next_call_until_settled(tmp_path):
    fetch = _fake_fetch_factory(
        {s: _synthetic_series(seed=20261209 + i)[1]
         for i, s in enumerate(SYMBOLS)})
    now1 = datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc)
    summary1, calls1 = _run(tmp_path, date(2026, 12, 8), fetch, now1)
    assert summary1["calls_logged"] == 7
    # Next day: the horizon has not passed, so no call settles and
    # the open model calls block replacements (Incident 2).
    now2 = datetime(2026, 12, 9, 22, 0, tzinfo=timezone.utc)
    summary2, calls2 = _run(tmp_path, date(2026, 12, 9), fetch, now2)
    assert summary2["calls_logged"] == 0
    assert summary2["calls_settled"] == 0
    assert len(calls2) == len(calls1) == 7
    assert [c["call_id"] for c in calls2] == [c["call_id"]
                                              for c in calls1]


# --- scoreboard: per-rule breakdown ------------------------------------------

def _settled(symbol, hit, rule_id="sma50_trend", naive_hit=True,
             bnh_hit=True):
    return {"symbol": symbol, "status": "settled", "hit": hit,
            "naive_hit": naive_hit, "bnh_hit": bnh_hit,
            "rule_id": rule_id}


def test_score_settled_per_rule_and_pooled_unchanged():
    calls = ([_settled("SPY", True, "knn15_5d")] * 6
             + [_settled("SPY", False, "knn15_5d")] * 4
             + [_settled("AAPL", True, "sma50_trend")] * 8
             + [_settled("AAPL", False, "sma50_trend")] * 2)
    scores = score_settled(calls)
    assert scores["pooled"]["model"]["n"] == 20
    assert scores["pooled"]["model"]["hits"] == 14
    assert scores["per_rule"]["knn15_5d"]["model"]["n"] == 10
    assert scores["per_rule"]["knn15_5d"]["model"]["hits"] == 6
    assert scores["per_rule"]["sma50_trend"]["model"]["n"] == 10
    assert scores["per_rule"]["sma50_trend"]["model"]["hits"] == 8
    per_rule_n = sum(e["model"]["n"]
                     for e in scores["per_rule"].values())
    assert per_rule_n == scores["pooled"]["model"]["n"]


def test_score_settled_per_rule_skips_excluded_calls():
    calls = [_settled("SPY", True, "knn15_5d")]
    excluded = {"some-other-id"}
    scores = score_settled(calls, excluded_call_ids=excluded)
    assert scores["per_rule"]["knn15_5d"]["model"]["n"] == 1
    call_id = "excluded-call-id"
    excluded_call = dict(calls[0], call_id=call_id)
    scores = score_settled([excluded_call],
                           excluded_call_ids={call_id})
    assert scores["per_rule"] == {}
    assert scores["pooled"]["model"]["n"] == 0


def test_render_per_rule_headline_withheld_below_100():
    calls = [_settled("SPY", True, "knn15_5d")] * 99
    page = render_track_record_md(calls)
    assert "## Per rule" in page
    assert "| knn15_5d | n=99, 99 hits" in page
    assert ("knn15_5d hit rate: **withheld until 100 settled calls "
            "for this rule** (currently n=99)." in page)
    assert "knn15_5d hit rate (headline)" not in page
    assert "Pooled hit rate (headline)" not in page


def test_render_per_rule_headline_shown_at_100():
    calls = [_settled("SPY", True, "knn15_5d")] * 100
    page = render_track_record_md(calls)
    assert "knn15_5d hit rate (headline): **100.0%**" in page
    assert "Pooled hit rate (headline): **100.0%**" in page


def test_render_per_rule_with_no_settled_calls():
    page = render_track_record_md([])
    assert "## Per rule" in page
    assert "withheld until 100 settled calls" in page


# --- verifier: knn15_5d rows chain cleanly -----------------------------------

def test_verifier_accepts_knn15_row_and_old_rows_unchanged(tmp_path):
    path = tmp_path / "calls.jsonl"
    price = write_call(path, {
        "date": "2026-12-08", "symbol": "SPY", "exchange": "NYSE Arca",
        "thesis": "sma50_trend v1.0.0", "horizon_days": 5,
        "expected": "up", "sources": ["yahoo"], "confidence": 0.5,
        "rule_id": "sma50_trend", "rule_version": "1.0.0",
        "rule_code_hash": rule_code_hash()})
    before = path.read_bytes()
    write_call(path, {
        "date": "2026-12-08", "symbol": "AAPL", "exchange": "Nasdaq",
        "thesis": "knn15_5d v1.1.0: knn15 (k=15) on F8 features, "
                  "P(up)=0.6000", "horizon_days": 5,
        "expected": "up", "sources": ["yahoo"], "confidence": 0.6,
        "confidence_basis": CONFIDENCE_BASIS,
        "rule_id": RULE_ID, "rule_version": RULE_VERSION,
        "rule_code_hash": model_code_hash()})
    assert verify_chain(path) == []
    # Old rows stay byte-identical: the new row only appends.
    assert path.read_bytes().startswith(before)
    assert path.read_bytes()[len(before):].count(b"\n") == 1
    loaded = load_calls(path)
    assert loaded[0]["call_id"] == price["call_id"]
    assert loaded[1]["rule_id"] == RULE_ID
    assert loaded[1]["confidence"] == 0.6


def test_settled_knn15_call_scores_under_its_own_rule(tmp_path):
    path = tmp_path / "calls.jsonl"
    call = write_call(path, {
        "date": "2026-12-08", "symbol": "SPY", "exchange": "NYSE Arca",
        "thesis": "knn15_5d v1.1.0", "horizon_days": 5,
        "expected": "up", "sources": ["yahoo"], "confidence": 0.6,
        "rule_id": RULE_ID, "rule_version": RULE_VERSION,
        "rule_code_hash": model_code_hash()})
    settle_call(path, call["call_id"], 110.0, 100.0, 0.05,
                "yahoo:^GSPC", "2026-12-15",
                naive_expected="up", naive_hit=True, bnh_hit=True)
    calls = load_calls(path)
    assert calls[0]["status"] == "settled"
    assert calls[0]["hit"] is True
    scores = score_settled(calls)
    assert scores["per_rule"][RULE_ID]["model"]["n"] == 1
    assert scores["per_rule"][RULE_ID]["model"]["hits"] == 1
    assert scores["pooled"]["model"]["n"] == 1


# --- connectors: range_ threading (no network) -------------------------------

def test_fetch_prices_with_volumes_threads_range_5y(monkeypatch):
    from toolkit import connectors

    seen = {}

    def fake_prices(symbol, range_="1y"):
        seen["prices_range"] = range_
        return [(f"2026-12-0{i}", 100.0 + i) for i in range(1, 9)]

    def fake_bars(symbol, range_="1y"):
        seen["bars_range"] = range_
        pairs = [(f"2026-12-0{i}", 100.0 + i) for i in range(1, 9)]
        volumes = {f"2026-12-0{i}": 1000.0 * i for i in range(1, 9)}
        return pairs, volumes

    monkeypatch.setattr(connectors, "fetch_yahoo_prices", fake_prices)
    monkeypatch.setattr(connectors, "fetch_yahoo_bars", fake_bars)
    model = connectors.fetch_prices_with_volumes(
        "SPY", kind="stock", today=date(2026, 12, 9), range_="5y")
    assert seen["prices_range"] == "5y"
    assert seen["bars_range"] == "5y"
    assert model["source"] == "yahoo"
    assert model["volumes"]["2026-12-08"] == 8000.0
    assert len(model["pairs"]) == 8


def test_fetch_prices_with_volumes_default_range_still_1y(monkeypatch):
    from toolkit import connectors

    seen = {}

    def fake_prices(symbol, range_="1y"):
        seen["prices_range"] = range_
        return [(f"2026-12-0{i}", 100.0 + i) for i in range(1, 9)]

    def fake_bars(symbol, range_="1y"):
        seen["bars_range"] = range_
        pairs = [(f"2026-12-0{i}", 100.0 + i) for i in range(1, 9)]
        volumes = {f"2026-12-0{i}": 1000.0 * i for i in range(1, 9)}
        return pairs, volumes

    monkeypatch.setattr(connectors, "fetch_yahoo_prices", fake_prices)
    monkeypatch.setattr(connectors, "fetch_yahoo_bars", fake_bars)
    connectors.fetch_prices_with_volumes(
        "SPY", kind="stock", today=date(2026, 12, 9))
    assert seen["prices_range"] == "1y"
    assert seen["bars_range"] == "1y"
