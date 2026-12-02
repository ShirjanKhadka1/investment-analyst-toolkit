"""Tests for Round 12, PR 12.2: real SAP dossier + SIC 7372 peers.

All tests run offline: the live SAP fetch is a committed
recording (``examples/real-sap-2026-11-27.json``) plus the SIC
browse-edgar page recordings
(``tests/fixtures/sic-7372-browse-edgar-page*.html``), and every
network call in the wrapper / peer-lookup tests is monkeypatched.
No test calls the network. Protocol: docs/round-12-protocol.md
section 12.2.

The 12.2 findings these tests pin:
- SAP's companyfacts record carries only the ``dei``, ``ffd``
  and ``ifrs-full`` taxonomies — there is NO ``us-gaap``
  taxonomy in it (368 ifrs-full tags), so every concept
  resolves through an ifrs-full candidate; the freshest lookup
  falls through from the absent us-gaap tags, never failing the
  dossier on a missing taxonomy.
- All eleven concepts are filed from the 20-F (FY2025, filed
  2026-02-26), in EUR, while the Yahoo NYSE closes are in USD
  — the memo states the currency on every money figure and never
  compares the EUR DCF per-share value against the USD last
  close as if they were one currency.
- SAP's capex line is the purchase of property, plant and
  equipment AND intangible assets (739,000,000 EUR), so the
  derived free cash flow subtracts PPE + intangible purchases.
- Shares outstanding resolves through the dei cover-page count
  (1,228,504,232), not the ifrs-full issued count (1,229,000,000).
"""

import json
import re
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
REAL_FIXTURE = ROOT / "examples" / "real-sap-2026-11-27.json"
SIC_PAGES = sorted(
    (ROOT / "tests" / "fixtures").glob(
        "sic-7372-browse-edgar-page*.html"),
    key=lambda p: int(re.search(r"page(\d+)\.html$", p.name).group(1)))

AS_OF = "2026-11-27"
FIXED_TS = "2026-11-27T00:00:00Z"

# Filed FY2025 values (20-F filed 2026-02-26) pinned from the
# recording — every number below is read from the fixture by the
# test, never typed into the dossier itself.
EXPECTED_FILED = {
    "revenue": 36800000000,
    "net_income": 7326000000,
    "gross_profit": 26814000000,
    "operating_income": 9617000000,
    "total_assets": 70362000000,
    "total_liabilities": 25288000000,
    "equity": 45073000000,
    "cash": 8220000000,
    "operating_cash_flow": 9156000000,
    "capex": 739000000,
    "shares_outstanding": 1228504232,
}

# The ifrs-full tag each concept resolves through on SAP.
EXPECTED_TAGS = {
    "revenue": "Revenue",
    "net_income": "ProfitLoss",
    "gross_profit": "GrossProfit",
    "operating_income": "ProfitLossFromOperatingActivities",
    "total_assets": "Assets",
    "total_liabilities": "Liabilities",
    "equity": "Equity",
    "cash": "CashAndCashEquivalents",
    "operating_cash_flow": "CashFlowsFromUsedInOperatingActivities",
    "capex": "PurchaseOfPropertyPlantAndEquipmentIntangibleAssets"
             "OtherThanGoodwillInvestmentPropertyAndOtherNoncurrentAssets",
    "shares_outstanding": "EntityCommonStockSharesOutstanding",
}

# Filed FY2024 values (20-F filed 2025-02-27) — the look-ahead
# test's earlier filing.
EXPECTED_FILED_FY2024 = {
    "revenue": 34176000000,
    "net_income": 3150000000,
    "operating_cash_flow": 5220000000,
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
    SAP itself — the mocked peer lookup reads this table, never
    the network.
    """
    rows = [[1000184, "SAP SE", "SAP", "NYSE"]]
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
            # All three real filers: edgar.ticker_to_cik caches
            # the table once per process, so a table with only
            # SAP would break the AAPL/ASML wrapper tests that
            # share the process (and vice versa).
            return {"0": {"cik_str": 1000184, "ticker": "SAP",
                          "title": "SAP SE"},
                    "1": {"cik_str": 320193, "ticker": "AAPL",
                          "title": "Apple Inc."},
                    "2": {"cik_str": 937966, "ticker": "ASML",
                          "title": "ASML HOLDING NV"}}
        if "companyfacts" in url:
            return fixture["edgar_facts"]
        if "submissions" in url:
            return fixture["submissions"]
        raise AssertionError(f"unexpected EDGAR URL {url}")
    return fake


@pytest.fixture(autouse=True)
def _reset_ticker_cache(monkeypatch):
    """The ticker table is cached once per process; reset it so
    this module's fake table (all three filers) is what gets
    cached, whichever test file runs first."""
    monkeypatch.setattr(edgar, "_ticker_cache", None)


def _sic_page_by_start():
    pages = {}
    for path in SIC_PAGES:
        match = re.search(r"page(\d+)\.html$", path.name)
        pages[(int(match.group(1)) - 1) * 100] = path.read_text(
            encoding="utf-8")
    return pages


def _fake_edgar_text():
    pages = _sic_page_by_start()

    def fake(url, user_agent=None):
        if "SIC=7372" in url:
            match = re.search(r"start=(\d+)", url)
            start = int(match.group(1)) if match else 0
            return pages[start]
        raise AssertionError(f"unexpected EDGAR URL {url}")
    return fake


# --- Protocol test 1: the live-fetch wrapper on an IFRS-only 20-F filer ---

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
    inputs = dossier.fetch_dossier_inputs("SAP", AS_OF)
    assert inputs["ticker"] == "SAP"
    assert inputs["as_of"] == AS_OF
    assert inputs["edgar_facts"] is fixture["edgar_facts"]
    assert inputs["edgar_facts"] is not None
    assert inputs["edgar_facts"]["entityName"] == "SAP SE"
    # The companyfacts record carries no us-gaap taxonomy at
    # all — only dei, ffd and ifrs-full; the committed subset
    # keeps exactly the tags the dossier reads, so ffd (no
    # wanted tag) is not in the recording.
    assert set(inputs["edgar_facts"]["facts"].keys()) == {
        "dei", "ifrs-full"}
    assert inputs["submissions"]["sic"] == "7372"
    assert inputs["submissions"]["sicDescription"] == \
        "Services-Prepackaged Software"
    assert inputs["company_name"] == "SAP SE"
    assert inputs["exchange"] == "NYSE"
    assert inputs["sic"] == "7372"
    assert inputs["currency"] == "EUR"
    assert inputs["prices"]["pairs"][-1][0] == AS_OF
    assert inputs["prices"]["pairs"][-1][1] == pytest.approx(213.65)
    # SIC discovery rode along, excluding the filer itself.
    assert inputs["sic_peers"]["rows_parsed"] == 1792
    assert inputs["sic_peers"]["pages"] == 18
    assert len(inputs["sic_peers"]["peers"]) == 285
    assert inputs["sic_peers"]["without_ticker"] == 1506
    tickers = {peer["ticker"]
               for peer in inputs["sic_peers"]["peers"]}
    assert "SAP" not in tickers
    for expected in ("MSFT", "ORCL", "CRM", "ADBE", "INTU", "NOW"):
        assert expected in tickers


def test_fetch_dossier_inputs_end_to_end_from_wrapper(monkeypatch):
    """The wrapper's inputs build a complete dossier: every one
    of the 11 concepts is filed from the raw facts, in EUR,
    through an ifrs-full tag (dei for shares)."""
    fixture = _real_fixture()
    monkeypatch.setattr(edgar, "_get_json", _fake_edgar_json(fixture))
    monkeypatch.setattr(edgar, "_get_text", _fake_edgar_text())
    monkeypatch.setattr(
        connectors_mod, "fetch_prices_with_volumes",
        lambda ticker, kind="stock", include_stooq=False: {
            "source": "yahoo",
            "pairs": [[date, close] for date, close
                      in fixture["prices"]["pairs"]]})
    inputs = dossier.fetch_dossier_inputs("SAP", AS_OF)
    inputs["ts"] = FIXED_TS
    inputs["price_currency"] = "USD"
    result = run_dossier(inputs)
    assert result["status"] == "complete"
    for field, value in EXPECTED_FILED.items():
        record = _value(result, field)
        assert record["status"] == "filed", field
        assert record["value"] == value, field
        assert record["period"] == "FY 2025", field
        assert record["filed"] == "2026-02-26", field
        assert record["tag"] == EXPECTED_TAGS[field], field
        if field != "shares_outstanding":
            assert record["currency"] == "EUR", field
            assert record["taxonomy"] == "ifrs-full", field
        else:
            assert record["taxonomy"] == "dei", field


# --- Protocol test 2: the ifrs-full fall-through ---

def test_freshest_value_skips_absent_us_gaap_tags():
    """On SAP's facts the us-gaap candidates are absent and the
    lookup falls through to ifrs-full — the dossier never fails
    on a missing taxonomy."""
    fixture = _real_fixture()
    value, taxonomy, tag = edgar.freshest_annual_value_as_of(
        fixture["edgar_facts"],
        dossier.DOSSIER_EDGAR_CONCEPTS["revenue"], AS_OF)
    assert taxonomy == "ifrs-full"
    assert tag == "Revenue"
    assert value["value"] == 36800000000
    assert value["unit"] == "EUR"
    assert value["form"] == "20-F"
    # The stale USD units (FY2017) never win over the fresh EUR
    # units (FY2025): the freshest value is the EUR one.
    value, _taxonomy, _tag = edgar.freshest_annual_value_as_of(
        fixture["edgar_facts"],
        dossier.DOSSIER_EDGAR_CONCEPTS["net_income"], AS_OF)
    assert value["value"] == 7326000000


def test_shares_resolve_through_dei_not_issued():
    """Shares outstanding is the dei cover-page count
    (1,228,504,232), not the ifrs-full issued count
    (1,229,000,000): dei wins the freshest tie by being listed
    first."""
    fixture = _real_fixture()
    value, taxonomy, tag = edgar.freshest_annual_value_as_of(
        fixture["edgar_facts"],
        dossier.DOSSIER_EDGAR_CONCEPTS["shares_outstanding"], AS_OF)
    assert taxonomy == "dei"
    assert tag == "EntityCommonStockSharesOutstanding"
    assert value["value"] == 1228504232


# --- Protocol test 3: SIC 7372 peer lookup ---

def test_parse_sic_browse_pages_from_committed_recordings():
    assert len(SIC_PAGES) == 18
    rows = []
    for path in SIC_PAGES:
        rows.extend(edgar.parse_sic_browse_page(
            path.read_text(encoding="utf-8")))
    assert len(rows) == 1792
    assert all(isinstance(row["cik"], int) for row in rows)
    assert {"cik": 1000184, "name": "SAP SE"} in rows
    first = edgar.parse_sic_browse_page(
        SIC_PAGES[0].read_text(encoding="utf-8"))
    last = edgar.parse_sic_browse_page(
        SIC_PAGES[-1].read_text(encoding="utf-8"))
    assert len(first) == 100
    assert len(last) == 92


def test_get_sic_peers_discovers_real_peers_mocked(monkeypatch):
    fixture = _real_fixture()
    monkeypatch.setattr(edgar, "_get_json", _fake_edgar_json(fixture))
    monkeypatch.setattr(edgar, "_get_text", _fake_edgar_text())
    out = edgar.get_sic_peers("7372", exclude_cik=1000184)
    assert out["sic"] == "7372"
    assert out["rows_parsed"] == 1792
    assert out["pages"] == 18
    assert out["without_ticker"] == 1506
    assert len(out["peers"]) == 285
    tickers = {peer["ticker"] for peer in out["peers"]}
    assert "SAP" not in tickers
    assert {"MSFT", "ORCL", "CRM", "ADBE"} <= tickers


# --- Protocol test 4: the real SAP dossier ---

def test_real_sap_dossier_from_fixture_passes_checker():
    inputs = eval_suite.real_sap_inputs()
    result = run_dossier(inputs)
    assert result["status"] == "complete"
    assert result["reality_check"]["verdict"] == "Pass"
    assert result["reality_check"]["fixes"] == []
    check = check_memo(result["memo"], result["events"])
    assert check["verdict"] == "PASS"
    # 149, not 62 as on ASML: the memo's Peers line lists every
    # peer's P/E, and SAP has 93 comps peers against ASML's 6
    # (62 + 93 - 6 = 149) — every one grounded against the event
    # log.
    assert check["numbers_checked"] == 149
    assert check["numbers_grounded"] == 149
    assert check["checks"]["groundedness"]["unsourced"] == []
    assert check["checks"]["groundedness"]["unparseable"] == []
    sections = _sections(result["memo"])
    for name in eval_suite.COMPARABLE_SECTIONS:
        assert name in sections
    assert len([s for s in eval_suite.COMPARABLE_SECTIONS
                if s in sections]) == 10


def test_real_sap_filed_values_are_the_fy2025_20f():
    inputs = eval_suite.real_sap_inputs()
    result = run_dossier(inputs)
    for field, value in EXPECTED_FILED.items():
        record = _value(result, field)
        assert record["status"] == "filed", field
        assert record["value"] == value, field
        assert record["period"] == "FY 2025", field
        assert record["filed"] == "2026-02-26", field
        assert record["tag"] == EXPECTED_TAGS[field], field
        if field == "shares_outstanding":
            assert record["taxonomy"] == "dei", field
        else:
            assert record["taxonomy"] == "ifrs-full", field
    price = result["dossier"]["price"]
    assert price["status"] == "filed"
    assert price["value"] == 213.65
    assert price["period"] == AS_OF
    assert price["currency"] == "USD"
    assert result["dossier"]["currency"] == "EUR"
    assert result["dossier"]["price_currency"] == "USD"
    assert result["dossier"]["sic"] == "7372"
    assert result["dossier"]["sic_peers"]["rows_parsed"] == 1792


def test_real_sap_memo_states_currency_on_every_money_figure():
    """Every money figure carries its currency; the EUR DCF
    per-share value is never compared against the USD close."""
    inputs = eval_suite.real_sap_inputs()
    result = run_dossier(inputs)
    memo = result["memo"]
    assert "Revenue 36,800,000,000 EUR with net income " \
        "7,326,000,000 EUR in FY 2025" in memo
    assert "All amounts in EUR unless stated otherwise " \
        "(filed currency)." in memo
    assert "revenue: 36,800,000,000 EUR " in memo
    assert "eps: 5.96 EUR " in memo
    assert "DCF per-share value 82.98 EUR against a last close " \
        "of 213.65 USD (different currencies — not directly " \
        "comparable)." in memo
    assert "A close below the DCF per-share value" not in memo
    assert "different currencies, so no close level is compared" \
        in memo


def test_real_sap_valuation_from_real_inputs():
    inputs = eval_suite.real_sap_inputs()
    result = run_dossier(inputs)
    valuation = result["dossier"]["valuation"]
    assert valuation["not_built"] == []
    fcf = _value(result, "free_cash_flow")
    assert fcf["status"] == "DERIVED"
    assert fcf["value"] == 8417000000
    assert fcf["currency"] == "EUR"
    assert _value(result, "eps")["value"] == 5.96
    assert _value(result, "net_margin_pct")["value"] == 19.91
    assert _value(result, "net_debt")["value"] == 17068000000
    dcf = valuation["dcf"]
    assert dcf["free_cash_flows"] == [8417000000] * 5
    assert dcf["discount_rate"] == 0.09
    assert dcf["terminal_growth"] == 0.025
    assert dcf["terminal_year_fcf"] == 8627425000.0
    assert dcf["enterprise_value"] == 119004337613.4
    assert dcf["per_share"] == 82.98
    assert dcf["downside_value"] == 93522222222.22
    # Comps median + implied price are pinned after the live
    # peer fetch lands (tests/fixtures + examples fixture).
    assert result["dossier"]["peers"]["medians"]["pe_ratio"] == {
        "value": 29.39, "n": 93,
        "formula": "median of 93 peer pe_ratio values"}
    assert valuation["comps"] == [{
        "method": "P/E", "metric_value": 5.96, "metric": "eps",
        "multiple": 29.39,
        "multiple_source": "median of 93 peer pe_ratio values",
        "implied_price": 175.16}]


def test_real_sap_dossier_beats_rules_baseline():
    inputs = eval_suite.real_sap_inputs()
    result = run_dossier(inputs)
    rules = eval_suite.run_global_rules_team(
        "SAP", "us", eval_suite.rules_inputs_for(result))
    assert (eval_suite.dossier_sourced_count(result)
            > eval_suite.rules_sourced_count(rules))


# --- Protocol test 6: no look-ahead ---

def test_real_sap_look_ahead_moves_as_of_earlier():
    """As of 2025-10-01 (before the FY2025 20-F was filed
    2026-02-26) the dossier shows the FY2024 filing instead, and
    the price series ending 2026-11-27 is UNKNOWN — the later
    filing never leaks in."""
    inputs = eval_suite.real_sap_inputs()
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
        assert record["filed"] == "2025-02-27", field
    revenue = _value(result, "revenue")
    assert revenue["value"] != EXPECTED_FILED["revenue"]
    price = result["dossier"]["price"]
    assert price["status"] == "UNKNOWN"
    assert "after as_of" in price["reason"]
    assert result["reality_check"]["verdict"] == "Pass"
