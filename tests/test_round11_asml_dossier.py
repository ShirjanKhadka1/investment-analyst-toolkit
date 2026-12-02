"""Tests for Round 11, PR 11.2: real ASML dossier + SIC 3559 peers.

All tests run offline: the live ASML fetch is a committed
recording (``examples/real-asml-2026-11-27.json``) plus the SIC
browse-edgar page recordings
(``tests/fixtures/sic-3559-browse-edgar-page*.html``), and every
network call in the wrapper / peer-lookup tests is monkeypatched.
No test calls the network. Protocol: docs/round-11-protocol.md
section 11.2.

The 11.2 findings these tests pin:
- ASML's companyfacts record carries only the ``dei`` and
  ``us-gaap`` taxonomies — there is NO ``ifrs-full`` taxonomy in
  it, so the concept map needs no ``ifrs-full`` tag: the SEC maps
  the IFRS 20-F onto ``us-gaap`` tags (units EUR).
- All eleven concepts are filed from the 20-F (FY2025, filed
  2026-02-25), in EUR, while the Yahoo NASDAQ closes are in USD
  — the memo states the currency on every money figure and never
  compares the EUR DCF per-share value against the USD last
  close as if they were one currency.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import evaluate_dossier as eval_suite

from toolkit import connectors as connectors_mod
from toolkit import dossier, edgar
from toolkit.dossier import run_dossier
from toolkit.groundedness import check_memo

ROOT = REPO_ROOT
REAL_FIXTURE = ROOT / "examples" / "real-asml-2026-11-27.json"
SIC_PAGE1 = ROOT / "tests" / "fixtures" / "sic-3559-browse-edgar-page1.html"
SIC_PAGE2 = ROOT / "tests" / "fixtures" / "sic-3559-browse-edgar-page2.html"

AS_OF = "2026-11-27"
FIXED_TS = "2026-11-27T00:00:00Z"

# Filed FY2025 values (20-F filed 2026-02-25) pinned from the
# recording — every number below is read from the fixture by the
# test, never typed into the dossier itself.
EXPECTED_FILED = {
    "revenue": 32667300000,
    "net_income": 9609400000,
    "gross_profit": 17258000000,
    "operating_income": 11301400000,
    "total_assets": 50566600000,
    "total_liabilities": 30954400000,
    "equity": 19612200000,
    "cash": 12916000000,
    "operating_cash_flow": 12658500000,
    "capex": 1573600000,
    "shares_outstanding": 385417665,
}

# Filed FY2024 values (20-F filed 2025-03-05) — the look-ahead
# test's earlier filing.
EXPECTED_FILED_FY2024 = {
    "revenue": 28262900000,
    "net_income": 7571600000,
    "operating_cash_flow": 11166200000,
}


def _real_fixture():
    return json.loads(REAL_FIXTURE.read_text(encoding="utf-8"))


def _value(result, field):
    for record in result["dossier"]["values"]:
        if record["field"] == field:
            return record
    raise AssertionError(f"no value record for {field}")


def _sections(memo):
    return [line[3:].strip() for line in memo.splitlines()
            if line.startswith("## ")]


def _exchange_rows(fixture):
    """The SEC bulk ticker table, rebuilt from the recording.

    One row per (CIK, ticker) in the discovered peer set, plus
    ASML itself — the mocked peer lookup reads this table, never
    the network. NANO carries two tickers (NANO + NANOW), so the
    common-stock pick is exercised here too.
    """
    rows = [[937966, "ASML HOLDING NV", "ASML", "Nasdaq"]]
    for peer in fixture["sic_peers"]["peers"]:
        for ticker in peer["tickers"]:
            rows.append([int(peer["cik"]), peer["name"], ticker,
                         peer["exchange"]])
    return rows


def _fake_edgar_json(fixture):
    def fake(url, user_agent=None):
        if "company_tickers_exchange.json" in url:
            return {"fields": ["cik", "name", "ticker", "exchange"],
                    "data": _exchange_rows(fixture)}
        if "company_tickers.json" in url:
            # Both real filers: edgar.ticker_to_cik caches the
            # table once per process, so a table with only ASML
            # would break the AAPL wrapper tests that share the
            # process (and vice versa).
            return {"0": {"cik_str": 937966, "ticker": "ASML",
                          "title": "ASML HOLDING NV"},
                    "1": {"cik_str": 320193, "ticker": "AAPL",
                          "title": "Apple Inc."}}
        if "companyfacts" in url:
            return fixture["edgar_facts"]
        if "submissions" in url:
            return fixture["submissions"]
        raise AssertionError(f"unexpected EDGAR URL {url}")
    return fake


@pytest.fixture(autouse=True)
def _reset_ticker_cache(monkeypatch):
    """The ticker table is cached once per process; reset it so
    this module's fake table (both filers) is what gets cached,
    whichever test file runs first."""
    monkeypatch.setattr(edgar, "_ticker_cache", None)


def _fake_edgar_text():
    page1 = SIC_PAGE1.read_text(encoding="utf-8")
    page2 = SIC_PAGE2.read_text(encoding="utf-8")

    def fake(url, user_agent=None):
        if "start=100" in url:
            return page2
        if "SIC=3559" in url:
            return page1
        raise AssertionError(f"unexpected EDGAR URL {url}")
    return fake


# --- Protocol test 1: the live-fetch wrapper on a 20-F filer ---

def test_fetch_dossier_inputs_returns_raw_facts_and_eur(monkeypatch):
    """The wrapper does not crash on the 20-F structure, never
    returns edgar_facts=None, and reads the reporting currency
    (EUR) from the facts instead of assuming USD."""
    fixture = _real_fixture()
    monkeypatch.setattr(edgar, "_get_json", _fake_edgar_json(fixture))
    monkeypatch.setattr(edgar, "_get_text", _fake_edgar_text())
    monkeypatch.setattr(
        connectors_mod, "fetch_prices_with_volumes",
        lambda ticker, kind="stock", include_stooq=False: {
            "source": "yahoo",
            "pairs": [[date, close] for date, close
                      in fixture["prices"]["pairs"]]})
    inputs = dossier.fetch_dossier_inputs("ASML", AS_OF)
    assert inputs["ticker"] == "ASML"
    assert inputs["as_of"] == AS_OF
    assert inputs["edgar_facts"] is fixture["edgar_facts"]
    assert inputs["edgar_facts"] is not None
    assert inputs["edgar_facts"]["entityName"] == "ASML HOLDING NV"
    # The companyfacts record carries no ifrs-full taxonomy at
    # all — only dei and us-gaap.
    assert set(inputs["edgar_facts"]["facts"].keys()) == {"us-gaap"}
    assert inputs["submissions"]["sic"] == "3559"
    assert inputs["submissions"]["sicDescription"] == \
        "Special Industry Machinery, NEC"
    assert inputs["company_name"] == "ASML HOLDING NV"
    assert inputs["exchange"] == "Nasdaq"
    assert inputs["sic"] == "3559"
    assert inputs["currency"] == "EUR"
    assert inputs["prices"]["pairs"][-1][0] == AS_OF
    assert inputs["prices"]["pairs"][-1][1] == pytest.approx(1325.82)
    # SIC discovery rode along, excluding the filer itself.
    assert inputs["sic_peers"]["rows_parsed"] == 118
    assert {peer["ticker"] for peer in inputs["sic_peers"]["peers"]} == {
        "ACMR", "ASYS", "ACLS", "AZTA", "CRCT", "CVV", "ERII",
        "NANO", "GLGI", "LRCX", "SOTK", "TRT", "VECO", "VELO"}
    assert "ASML" not in {peer["ticker"]
                          for peer in inputs["sic_peers"]["peers"]}


def test_fetch_dossier_inputs_end_to_end_from_wrapper(monkeypatch):
    """The wrapper's inputs build a complete dossier: every one
    of the 11 concepts is filed from the raw facts, in EUR."""
    fixture = _real_fixture()
    monkeypatch.setattr(edgar, "_get_json", _fake_edgar_json(fixture))
    monkeypatch.setattr(edgar, "_get_text", _fake_edgar_text())
    monkeypatch.setattr(
        connectors_mod, "fetch_prices_with_volumes",
        lambda ticker, kind="stock", include_stooq=False: {
            "source": "yahoo",
            "pairs": [[date, close] for date, close
                      in fixture["prices"]["pairs"]]})
    inputs = dossier.fetch_dossier_inputs("ASML", AS_OF)
    inputs["ts"] = FIXED_TS
    inputs["price_currency"] = "USD"
    result = run_dossier(inputs)
    assert result["status"] == "complete"
    for field, value in EXPECTED_FILED.items():
        record = _value(result, field)
        assert record["status"] == "filed", field
        assert record["value"] == value, field
        assert record["period"] == "FY 2025", field
        assert record["filed"] == "2026-02-25", field
        if field != "shares_outstanding":
            assert record["currency"] == "EUR", field


# --- Protocol test 2: the ifrs-full path (Round 12, PR 12.2) ---

def test_concept_map_carries_ifrs_full_candidates_for_sap():
    """Round 12, PR 12.2 supersedes the 11.2 finding that the map
    needs no ifrs-full tag: SAP's companyfacts carry ifrs-full
    ONLY (zero us-gaap), so every concept now carries an
    ifrs-full candidate, each verified live in SAP's
    companyfacts before it was added. The 11.2 finding that
    stands is narrower: ASML still resolves every concept
    through a us-gaap tag (pinned by
    test_real_asml_filed_values_are_the_fy2025_20f below)."""
    ifrs = {tag for candidates in dossier.DOSSIER_EDGAR_CONCEPTS.values()
            for taxonomy, tag in candidates
            if taxonomy == "ifrs-full"}
    assert ifrs == {
        "Revenue", "ProfitLoss", "GrossProfit",
        "ProfitLossFromOperatingActivities", "Assets", "Liabilities",
        "Equity", "CashAndCashEquivalents",
        "CashFlowsFromUsedInOperatingActivities",
        ("PurchaseOfPropertyPlantAndEquipmentIntangibleAssets"
         "OtherThanGoodwillInvestmentPropertyAndOtherNoncurrentAssets"),
        "NumberOfSharesIssued"}
    # Shares outstanding resolves through dei first (the
    # cover-page outstanding count), ifrs-full as fallback.
    assert ("dei", "EntityCommonStockSharesOutstanding") in \
        dossier.DOSSIER_EDGAR_CONCEPTS["shares_outstanding"]


def test_freshest_value_falls_through_to_ifrs_full(monkeypatch):
    """On SAP's ifrs-only facts the us-gaap candidates are
    absent and the lookup falls through to ifrs-full instead
    of failing the dossier on a missing taxonomy."""
    # The ASML fixture is us-gaap only; strip it to an
    # ifrs-only shape to prove the fall-through directly.
    facts = {"facts": {"ifrs-full": {
        "Revenue": {"units": {"EUR": [
            {"end": "2025-12-31", "val": 36800000000,
             "accn": "x", "fy": 2025, "fp": "FY", "form": "20-F",
             "filed": "2026-02-26"}]}}}}}
    value, taxonomy, tag = edgar.freshest_annual_value_as_of(
        facts, dossier.DOSSIER_EDGAR_CONCEPTS["revenue"], AS_OF)
    assert taxonomy == "ifrs-full"
    assert tag == "Revenue"
    assert value["value"] == 36800000000
    assert value["unit"] == "EUR"


def test_edgar_value_returns_the_xbrl_unit():
    """annual_value_as_of carries the unit the value was read in,
    so the dossier can state EUR instead of assuming USD."""
    fixture = _real_fixture()
    value = edgar.annual_value_as_of(
        fixture["edgar_facts"], "us-gaap",
        "RevenueFromContractWithCustomerExcludingAssessedTax", AS_OF)
    assert value["unit"] == "EUR"
    assert value["value"] == 32667300000
    assert value["form"] == "20-F"
    shares = edgar.annual_value_as_of(
        fixture["edgar_facts"], "us-gaap",
        "CommonStockSharesOutstanding", AS_OF)
    assert shares["unit"] == "shares"


# --- Protocol test 3: SIC 3559 peer lookup ---

def test_parse_sic_browse_page_from_committed_recordings():
    page1 = edgar.parse_sic_browse_page(
        SIC_PAGE1.read_text(encoding="utf-8"))
    page2 = edgar.parse_sic_browse_page(
        SIC_PAGE2.read_text(encoding="utf-8"))
    assert len(page1) == 100
    assert len(page2) == 18
    assert {"cik": 937966, "name": "ASML HOLDING NV"} in page1
    assert all(isinstance(row["cik"], int) for row in page1 + page2)
    assert len({row["cik"] for row in page1 + page2}) == 118


def test_get_sic_peers_discovers_real_peers_mocked(monkeypatch):
    fixture = _real_fixture()
    monkeypatch.setattr(edgar, "_get_json", _fake_edgar_json(fixture))
    monkeypatch.setattr(edgar, "_get_text", _fake_edgar_text())
    out = edgar.get_sic_peers("3559", exclude_cik=937966)
    assert out["sic"] == "3559"
    assert out["rows_parsed"] == 118
    assert out["pages"] == 2
    assert out["without_ticker"] == 103
    tickers = {peer["ticker"] for peer in out["peers"]}
    assert tickers == {"ACMR", "ASYS", "ACLS", "AZTA", "CRCT", "CVV",
                      "ERII", "NANO", "GLGI", "LRCX", "SOTK", "TRT",
                      "VECO", "VELO"}
    nano = next(peer for peer in out["peers"]
                if peer["ticker"] == "NANO")
    assert nano["tickers"] == ["NANO", "NANOW"]


# --- Protocol test 4: the real ASML dossier ---

def test_real_asml_dossier_from_fixture_passes_checker():
    inputs = eval_suite.real_asml_inputs()
    result = run_dossier(inputs)
    assert result["status"] == "complete"
    assert result["reality_check"]["verdict"] == "Pass"
    assert result["reality_check"]["fixes"] == []
    check = check_memo(result["memo"], result["events"])
    assert check["verdict"] == "PASS"
    assert check["numbers_checked"] == 62
    assert check["numbers_grounded"] == 62
    assert check["checks"]["groundedness"]["unsourced"] == []
    assert check["checks"]["groundedness"]["unparseable"] == []
    sections = _sections(result["memo"])
    for name in eval_suite.COMPARABLE_SECTIONS:
        assert name in sections
    assert len([s for s in eval_suite.COMPARABLE_SECTIONS
                if s in sections]) == 10


def test_real_asml_filed_values_are_the_fy2025_20f():
    inputs = eval_suite.real_asml_inputs()
    result = run_dossier(inputs)
    for field, value in EXPECTED_FILED.items():
        record = _value(result, field)
        assert record["status"] == "filed", field
        assert record["value"] == value, field
        assert record["period"] == "FY 2025", field
        assert record["filed"] == "2026-02-25", field
        assert record["taxonomy"] == "us-gaap", field
    assert _value(result, "revenue")["tag"] == \
        "RevenueFromContractWithCustomerExcludingAssessedTax"
    assert _value(result, "operating_cash_flow")["tag"] == \
        "NetCashProvidedByUsedInOperatingActivities"
    price = result["dossier"]["price"]
    assert price["status"] == "filed"
    assert price["value"] == 1325.82
    assert price["period"] == AS_OF
    assert price["currency"] == "USD"
    assert result["dossier"]["currency"] == "EUR"
    assert result["dossier"]["price_currency"] == "USD"
    assert result["dossier"]["sic"] == "3559"
    assert result["dossier"]["sic_peers"]["rows_parsed"] == 118


def test_real_asml_memo_states_currency_on_every_money_figure():
    """Every money figure carries its currency; the EUR DCF
    per-share value is never compared against the USD close."""
    inputs = eval_suite.real_asml_inputs()
    result = run_dossier(inputs)
    memo = result["memo"]
    assert "Revenue 32,667,300,000 EUR with net income " \
        "9,609,400,000 EUR in FY 2025" in memo
    assert "All amounts in EUR unless stated otherwise " \
        "(filed currency)." in memo
    assert "revenue: 32,667,300,000 EUR " in memo
    assert "eps: 24.93 EUR " in memo
    assert "DCF per-share value 359.83 EUR against a last close " \
        "of 1,325.82 USD (different currencies — not directly " \
        "comparable)." in memo
    assert "A close below the DCF per-share value" not in memo
    assert "different currencies, so no close level is compared" \
        in memo


def test_real_asml_valuation_from_real_inputs():
    inputs = eval_suite.real_asml_inputs()
    result = run_dossier(inputs)
    valuation = result["dossier"]["valuation"]
    assert valuation["not_built"] == []
    fcf = _value(result, "free_cash_flow")
    assert fcf["status"] == "DERIVED"
    assert fcf["value"] == 11084900000
    assert fcf["currency"] == "EUR"
    assert _value(result, "eps")["value"] == 24.93
    assert _value(result, "net_margin_pct")["value"] == 29.42
    assert _value(result, "net_debt")["value"] == 18038400000
    dcf = valuation["dcf"]
    assert dcf["free_cash_flows"] == [11084900000] * 5
    assert dcf["discount_rate"] == 0.09
    assert dcf["terminal_growth"] == 0.025
    assert dcf["terminal_year_fcf"] == 11362022500.0
    assert dcf["enterprise_value"] == 156724626590.33
    assert dcf["per_share"] == 359.83
    assert dcf["downside_value"] == 123165555555.56
    assert result["dossier"]["peers"]["medians"]["pe_ratio"] == {
        "value": 29.75, "n": 6,
        "formula": "median of 6 peer pe_ratio values"}
    assert valuation["comps"] == [{
        "method": "P/E", "metric_value": 24.93, "metric": "eps",
        "multiple": 29.75,
        "multiple_source": "median of 6 peer pe_ratio values",
        "implied_price": 741.67}]


def test_real_asml_dossier_beats_rules_baseline():
    inputs = eval_suite.real_asml_inputs()
    result = run_dossier(inputs)
    rules = eval_suite.run_global_rules_team(
        "ASML", "us", eval_suite.rules_inputs_for(result))
    assert (eval_suite.dossier_sourced_count(result)
            > eval_suite.rules_sourced_count(rules))


# --- Protocol test 6: no look-ahead ---

def test_real_asml_look_ahead_moves_as_of_earlier():
    """As of 2025-10-01 (before the FY2025 20-F was filed
    2026-02-25) the dossier shows the FY2024 filing instead, and
    the price series ending 2026-11-27 is UNKNOWN — the later
    filing never leaks in."""
    inputs = eval_suite.real_asml_inputs()
    inputs["as_of"] = "2025-10-01"
    inputs["ts"] = "2025-10-01T00:00:00Z"
    del inputs["dcf"]    # built from the FY2025 filed FCF
    del inputs["peers"]  # built from filings by 2026-11-27
    result = run_dossier(inputs)
    for field, value in EXPECTED_FILED_FY2024.items():
        record = _value(result, field)
        assert record["status"] == "filed", field
        assert record["value"] == value, field
        assert record["period"] == "FY 2024", field
        assert record["filed"] == "2025-03-05", field
    revenue = _value(result, "revenue")
    assert revenue["value"] != EXPECTED_FILED["revenue"]
    price = result["dossier"]["price"]
    assert price["status"] == "UNKNOWN"
    assert "after as_of" in price["reason"]
    assert result["reality_check"]["verdict"] == "Pass"


# --- Currency guard: same-currency filers keep the comparison ---

def test_same_currency_dossier_keeps_close_comparison():
    """With currency == price_currency the memo still compares
    the close against the DCF per-share value (the AAPL shape);
    the guard fires only when both currencies are known and
    differ."""
    inputs = eval_suite.real_filer_inputs()
    result = run_dossier(inputs)
    assert "A close below the DCF per-share value of 114.74 USD " \
        "would change the valuation read." in result["memo"]
    assert "different currencies" not in result["memo"]
