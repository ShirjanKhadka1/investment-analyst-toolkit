"""Tests for Round 12, PR 12.2: personas team run on SAP.

The five global personas run on the committed real SAP fixture
(12.2) plus the market-context fixture (10.3, shared — the
market-wide series SPY / EURUSD=X / BTC-USD end on the same
as_of) plus the SAP headline recording (12.2). No network, no
LLM. Protocol: docs/round-12-protocol.md section 12.2.

The 12.2 findings these tests pin:
- 4/5 personas sourced; earnings stays UNKNOWN because SAP
  files no 10-Q and no XBRL in its 6-K filings, so no quarterly
  earnings event is derivable from the companyfacts record.
- 0 in-window headlines: the most recent 6-K (2026-10-26) is 32
  days before as_of, outside the 30-day window — sentiment stays
  NO HEADLINES.
- Agreement 2/6 = 0.3333 (the chance baseline): constructive on
  fundamentals and the index, cautious on FX and crypto.
- Revenue growth is read against FY2024 (the FY2025 year-end
  read before the FY2025 20-F was filed), not against FY2025
  itself — and the growth is read from ifrs-full Revenue on
  both years.
"""

import json
from pathlib import Path

import pytest

from toolkit import personas_team

ROOT = Path(__file__).resolve().parent.parent
SAP_FIXTURE = ROOT / "examples" / "real-sap-2026-11-27.json"
MARKET_FIXTURE = ROOT / "examples" / "personas-team-inputs-2026-11-27.json"
HEADLINES_FIXTURE = ROOT / "examples" / "headlines-sap-2026-11-27.json"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _sap_inputs():
    sap = _load(SAP_FIXTURE)
    market = _load(MARKET_FIXTURE)
    headlines = _load(HEADLINES_FIXTURE)
    return personas_team.build_personas_team_inputs(
        sap, market, headlines,
        prior_as_of=personas_team.PRIOR_AS_OF_SAP,
        quarter_end=None)


def test_build_inputs_from_real_sap_fixture():
    inputs = _sap_inputs()
    assert len(inputs["closes"]) == 249
    assert inputs["closes"][-1] == pytest.approx(213.65)
    metrics = inputs["fundamentals_metrics"]
    # FY2025 revenue EUR 36,800,000,000 vs FY2024 EUR
    # 34,176,000,000 — the prior year is read at the FY2025
    # year-end, before the FY2025 20-F was filed.
    assert metrics["revenue_growth_pct"] == pytest.approx(7.68, abs=0.01)
    assert metrics["net_margin_pct"] == pytest.approx(19.91, abs=0.01)
    assert metrics["free_cash_flow_margin_pct"] == pytest.approx(
        22.87, abs=0.01)
    assert metrics["debt_to_equity"] == pytest.approx(0.56, abs=0.01)
    assert "interest_coverage" not in metrics
    assert "return_on_invested_capital_pct" not in metrics
    # The market-wide series are shared with the AAPL/ASML runs.
    assert inputs["etf_metrics"]["index_return_1y_pct"] == pytest.approx(
        6.57, abs=0.01)
    assert inputs["fx_inputs"]["pair_change_1y_pct"] == pytest.approx(
        -5.43, abs=0.01)
    assert inputs["crypto_metrics"]["price_usd"] == pytest.approx(
        59866.37, abs=0.01)
    # No quarterly XBRL: no earnings event is derivable.
    assert inputs["earnings_events"] == []
    # No in-window headline: the most recent 6-K is 32 days
    # before as_of.
    assert inputs["headlines"] == []
    assert inputs["_provenance"]["headline_count"] == 0
    assert inputs["_provenance"]["headline_sources"] == []


def test_build_inputs_rejects_mismatched_as_of():
    sap = _load(SAP_FIXTURE)
    market = _load(MARKET_FIXTURE)
    market = dict(market, as_of="2026-11-26")
    with pytest.raises(ValueError, match="as_of"):
        personas_team.build_personas_team_inputs(
            sap, market,
            prior_as_of=personas_team.PRIOR_AS_OF_SAP,
            quarter_end=None)


def test_run_personas_team_real_sap():
    sap = _load(SAP_FIXTURE)
    market = _load(MARKET_FIXTURE)
    headlines = _load(HEADLINES_FIXTURE)
    result = personas_team.run_personas_team(
        sap, market, headlines,
        run_id=personas_team.RUN_ID_SAP, symbol="SAP",
        prior_as_of=personas_team.PRIOR_AS_OF_SAP,
        quarter_end=None)
    assert result["run_id"] == "personas-team-sap-2026-11-27"
    assert result["symbol"] == "SAP"
    assert result["as_of"] == "2026-11-27"
    assert result["filer"] == "SAP SE"
    assert result["sic"] == "7372"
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
    assert result["technical"]["n_bars"] == 249
    assert result["technical"]["rsi_14"] is not None
    # No in-window headline: sentiment stays NO HEADLINES.
    assert result["sentiment"]["label"] == "NO HEADLINES"
    assert result["sentiment"]["headline_count"] == 0
    assert result["sentiment"]["sources"] == []


def test_run_personas_team_real_sap_reproducible():
    """Same fixtures re-run byte-identically (fixed run id, clock)."""
    sap = _load(SAP_FIXTURE)
    market = _load(MARKET_FIXTURE)
    headlines = _load(HEADLINES_FIXTURE)
    kwargs = {"run_id": personas_team.RUN_ID_SAP, "symbol": "SAP",
              "prior_as_of": personas_team.PRIOR_AS_OF_SAP,
              "quarter_end": None}
    first = personas_team.run_personas_team(
        sap, market, headlines, **kwargs)
    second = personas_team.run_personas_team(
        sap, market, headlines, **kwargs)
    assert (json.dumps(first, sort_keys=True)
            == json.dumps(second, sort_keys=True))
