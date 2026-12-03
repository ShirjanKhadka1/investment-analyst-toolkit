"""Tests for Round 13, PR 13.2: personas team run on Toyota.

The five global personas run on the committed real Toyota
fixture (13.2) plus the market-context fixture re-fetched as of
2026-12-01 (the market-wide series SPY / EURUSD=X / BTC-USD end
on the same as_of, as the input builder's guard requires) plus
the Toyota headline recording (13.2). No network, no LLM.
Protocol: docs/round-13-protocol.md section 13.2.

The 13.2 findings these tests pin:
- 4/5 personas sourced; earnings stays UNKNOWN because Toyota
  files no 10-Q and no XBRL in its 6-K filings, so no quarterly
  earnings event is derivable from the companyfacts record.
- 3 in-window headlines — the first foreign filer in this
  programme with any: three 6-Ks (2026-11-04, 2026-11-05,
  2026-11-27), all carrying the generic 6-K headline text, so
  the sentiment is LOW-CONFIDENCE with zero matched words.
- Agreement 2/6 = 0.3333 (the chance baseline): constructive on
  fundamentals and the index, cautious on FX and crypto.
- Revenue growth is read against FY2024 (the FY2025 year-end
  read before the FY2025 20-F was filed), not against FY2025
  itself — and the growth is read from ifrs-full Revenue on
  both years.
- The free-cash-flow margin is NOT sourced on Toyota: the
  same-period guard refuses FY2025 operating cash flow minus
  FY2020 capex, so the fundamentals persona carries three
  metrics, not four.
"""

import json
from pathlib import Path

import pytest

from toolkit import personas_team

ROOT = Path(__file__).resolve().parent.parent
TOYOTA_FIXTURE = ROOT / "examples" / "real-toyota-2026-12-01.json"
MARKET_FIXTURE = ROOT / "examples" / "personas-team-inputs-2026-12-01.json"
HEADLINES_FIXTURE = ROOT / "examples" / "headlines-toyota-2026-12-01.json"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _toyota_inputs():
    toyota = _load(TOYOTA_FIXTURE)
    market = _load(MARKET_FIXTURE)
    headlines = _load(HEADLINES_FIXTURE)
    return personas_team.build_personas_team_inputs(
        toyota, market, headlines,
        prior_as_of=personas_team.PRIOR_AS_OF_TM,
        quarter_end=None)


def test_build_inputs_from_real_toyota_fixture():
    inputs = _toyota_inputs()
    assert len(inputs["closes"]) == 250
    assert inputs["closes"][-1] == pytest.approx(213.65)
    metrics = inputs["fundamentals_metrics"]
    # FY2025 revenue JPY 48,036,704,000,000 vs FY2024 JPY
    # 45,095,325,000,000 — the prior year is read at the FY2025
    # year-end (2025-03-31), before the FY2025 20-F was filed.
    assert metrics["revenue_growth_pct"] == pytest.approx(6.52, abs=0.01)
    assert metrics["net_margin_pct"] == pytest.approx(9.97, abs=0.01)
    assert metrics["debt_to_equity"] == pytest.approx(1.54, abs=0.01)
    # No free-cash-flow margin on Toyota: the same-period guard
    # refuses FY2025 operating cash flow minus FY2020 capex.
    assert "free_cash_flow_margin_pct" not in metrics
    assert "interest_coverage" not in metrics
    assert "return_on_invested_capital_pct" not in metrics
    # The market-wide series end on Toyota's as_of, 2026-12-01.
    assert inputs["etf_metrics"]["index_return_1y_pct"] == pytest.approx(
        8.07, abs=0.01)
    assert inputs["fx_inputs"]["pair_change_1y_pct"] == pytest.approx(
        -6.41, abs=0.01)
    assert inputs["crypto_metrics"]["price_usd"] == pytest.approx(
        59621.58, abs=0.01)
    # No quarterly XBRL: no earnings event is derivable.
    assert inputs["earnings_events"] == []
    # Three in-window 6-Ks — the first foreign filer with any.
    assert len(inputs["headlines"]) == 3
    assert [h["date"] for h in inputs["headlines"]] == [
        "2026-11-04", "2026-11-05", "2026-11-27"]
    assert inputs["_provenance"]["headline_count"] == 3
    assert inputs["_provenance"]["headline_sources"] == [
        "EDGAR submissions (data.sec.gov)"]


def test_build_inputs_rejects_mismatched_as_of():
    toyota = _load(TOYOTA_FIXTURE)
    market = _load(MARKET_FIXTURE)
    market = dict(market, as_of="2026-11-30")
    with pytest.raises(ValueError, match="as_of"):
        personas_team.build_personas_team_inputs(
            toyota, market,
            prior_as_of=personas_team.PRIOR_AS_OF_TM,
            quarter_end=None)


def test_run_personas_team_real_toyota():
    toyota = _load(TOYOTA_FIXTURE)
    market = _load(MARKET_FIXTURE)
    headlines = _load(HEADLINES_FIXTURE)
    result = personas_team.run_personas_team(
        toyota, market, headlines,
        run_id=personas_team.RUN_ID_TM, symbol="TM",
        prior_as_of=personas_team.PRIOR_AS_OF_TM,
        quarter_end=None)
    assert result["run_id"] == "personas-team-toyota-2026-12-01"
    assert result["symbol"] == "TM"
    assert result["as_of"] == "2026-12-01"
    assert result["filer"] == "TOYOTA MOTOR CORP/"
    assert result["sic"] == "3711"
    assert result["last_close"] == pytest.approx(213.65)
    scores = result["scores"]
    assert [scores[k]["score"] for k in personas_team.PERSONA_KEYS] == [
        "sourced", "sourced", "sourced", "sourced", "UNKNOWN"]
    stances = result["stances"]
    assert stances["us_large_cap_fundamentals"]["stance"] == "constructive"
    assert stances["etf_index"]["stance"] == "constructive"
    assert stances["fx_macro"]["stance"] == "cautious"
    assert stances["crypto"]["stance"] == "cautious"
    assert stances["earnings"]["stance"] == "UNKNOWN"
    assert stances["earnings"]["reason"] == "no earnings event"
    # The FX reason names the calibration limit instead of
    # AAPL's overseas earnings.
    assert "constructive for AAPL's overseas earnings" not in \
        stances["fx_macro"]["reason"]
    assert "calibrated for a USD-reporting filer" in \
        stances["fx_macro"]["reason"]
    agreement = result["agreement"]
    assert agreement["n_personas"] == 4
    assert agreement["n_pairs"] == 6
    assert agreement["matching_pairs"] == 2
    assert agreement["rate"] == pytest.approx(1.0 / 3.0)
    assert agreement["chance_baseline"] == pytest.approx(1.0 / 3.0)
    # Technical is reported alongside, not a persona stance.
    assert result["technical"]["n_bars"] == 250
    assert result["technical"]["rsi_14"] is not None
    # Three in-window 6-K headlines, generic text, zero lexicon
    # matches: LOW-CONFIDENCE with a None score.
    assert result["sentiment"]["label"] == "LOW-CONFIDENCE"
    assert result["sentiment"]["headline_count"] == 3
    assert result["sentiment"]["score"] is None
    assert result["sentiment"]["total_counted"] == 0
    assert result["sentiment"]["sources"] == [
        "EDGAR submissions (data.sec.gov)"]


def test_run_personas_team_real_toyota_reproducible():
    """Same fixtures re-run byte-identically (fixed run id, clock)."""
    toyota = _load(TOYOTA_FIXTURE)
    market = _load(MARKET_FIXTURE)
    headlines = _load(HEADLINES_FIXTURE)
    kwargs = {"run_id": personas_team.RUN_ID_TM, "symbol": "TM",
              "prior_as_of": personas_team.PRIOR_AS_OF_TM,
              "quarter_end": None}
    first = personas_team.run_personas_team(
        toyota, market, headlines, **kwargs)
    second = personas_team.run_personas_team(
        toyota, market, headlines, **kwargs)
    assert (json.dumps(first, sort_keys=True)
            == json.dumps(second, sort_keys=True))
