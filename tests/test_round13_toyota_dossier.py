"""Tests for Round 13, PR 13.2: real Toyota dossier + SIC 3711 peers.

All tests run offline: the live Toyota fetch is a committed
recording (``examples/real-toyota-2026-12-01.json``) plus the SIC
browse-edgar page recordings
(``tests/fixtures/sic-3711-browse-edgar-page*.html``), and every
network call in the wrapper / peer-lookup tests is monkeypatched.
No test calls the network. Protocol: docs/round-13-protocol.md
section 13.2.

The 13.2 findings these tests pin:
- Toyota's companyfacts record carries ``dei``, ``ifrs-full``
  AND stale ``us-gaap`` tags (its pre-IFRS filings) — unlike
  SAP, which carries no us-gaap at all. Eight concepts resolve
  through an ifrs-full JPY tag from the FY2025 20-F (filed
  2025-06-18); shares resolve through the dei cover-page count.
- Gross profit has NO tag: Toyota presents no gross-profit
  subtotal, so the concept stays UNKNOWN with the reason stated.
- Capex resolves to a STALE FY2020 us-gaap value
  (1,407,832,000,000 JPY, filed 2020-06-24) because no
  ifrs-full cash-outflow capex tag exists. The same-period
  guard refuses to subtract it from FY2025 operating cash
  flow: free cash flow stays UNKNOWN and no DCF is built.
  Comps is the only valuation: median P/E 29.02x (n=8),
  implied price 10,664.27 JPY on EPS 367.48 JPY.
- Shares resolve through the dei FY2026 count
  (13,033,931,974, filed 2026-06-10) — one year newer than the
  FY2025 financials, because the FY2026 20-F's ifrs-full facts
  are absent from companyfacts. The mixed-year read is stated
  in the model card, never hidden.
- The peer P/E for Honda (HMC) reads 0.20x: its EPS is in JPY
  against a USD ADR price, a currency artifact recorded in the
  model card, not a real multiple. The median (29.02x) is
  unaffected by it.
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
REAL_FIXTURE = ROOT / "examples" / "real-toyota-2026-12-01.json"
SIC_PAGES = sorted(
    (ROOT / "tests" / "fixtures").glob(
        "sic-3711-browse-edgar-page*.html"),
    key=lambda p: int(re.search(r"page(\d+)\.html$", p.name).group(1)))

AS_OF = "2026-12-01"
FIXED_TS = "2026-12-01T00:00:00Z"

# Filed FY2025 values (20-F filed 2025-06-18) pinned from the
# recording — every number below is read from the fixture by the
# test, never typed into the dossier itself. Gross profit is
# absent by design (no tag); capex is the stale FY2020 value.
EXPECTED_FILED = {
    "revenue": 48036704000000,
    "net_income": 4789755000000,
    "operating_income": 4795586000000,
    "total_assets": 93601350000000,
    "total_liabilities": 56722437000000,
    "equity": 36878913000000,
    "cash": 8982404000000,
    "operating_cash_flow": 3696934000000,
    "capex": 1407832000000,
    "shares_outstanding": 13033931974,
}

# The tag each concept resolves through on Toyota.
EXPECTED_TAGS = {
    "revenue": "Revenue",
    "net_income": "ProfitLoss",
    "operating_income": "ProfitLossFromOperatingActivities",
    "total_assets": "Assets",
    "total_liabilities": "Liabilities",
    "equity": "Equity",
    "cash": "CashAndCashEquivalents",
    "operating_cash_flow": "CashFlowsFromUsedInOperatingActivities",
    "capex": "PaymentsToAcquirePropertyPlantAndEquipment",
    "shares_outstanding": "EntityCommonStockSharesOutstanding",
}

# Filed FY2024 values (20-F filed 2024-06-25) — the look-ahead
# test's earlier filing.
EXPECTED_FILED_FY2024 = {
    "revenue": 45095325000000,
    "net_income": 5071421000000,
    "operating_cash_flow": 4206373000000,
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
    Toyota itself — the mocked peer lookup reads this table,
    never the network.
    """
    rows = [[1094517, "TOYOTA MOTOR CORP/", "TM", "NYSE"]]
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
            # All four real filers: edgar.ticker_to_cik caches
            # the table once per process, so a table with only
            # Toyota would break the AAPL/ASML/SAP wrapper tests
            # that share the process (and vice versa).
            return {"0": {"cik_str": 1094517, "ticker": "TM",
                          "title": "TOYOTA MOTOR CORP/"},
                    "1": {"cik_str": 320193, "ticker": "AAPL",
                          "title": "Apple Inc."},
                    "2": {"cik_str": 937966, "ticker": "ASML",
                          "title": "ASML HOLDING NV"},
                    "3": {"cik_str": 1000184, "ticker": "SAP",
                          "title": "SAP SE"}}
        if "companyfacts" in url:
            return fixture["edgar_facts"]
        if "submissions" in url:
            return fixture["submissions"]
        raise AssertionError(f"unexpected EDGAR URL {url}")
    return fake


@pytest.fixture(autouse=True)
def _reset_ticker_cache(monkeypatch):
    """The ticker table is cached once per process; reset it so
    this module's fake table (all four filers) is what gets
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
        if "SIC=3711" in url:
            match = re.search(r"start=(\d+)", url)
            start = int(match.group(1)) if match else 0
            return pages[start]
        raise AssertionError(f"unexpected EDGAR URL {url}")
    return fake


# --- Protocol test 1: the live-fetch wrapper on a JPY 20-F filer ---

def test_fetch_dossier_inputs_returns_raw_facts_and_jpy(monkeypatch):
    """The wrapper does not crash on the 20-F structure, never
    returns edgar_facts=None, and reads the reporting currency
    (JPY) from the facts instead of assuming USD."""
    fixture = _real_fixture()
    monkeypatch.setattr(edgar, "_get_json", _fake_edgar_json(fixture))
    monkeypatch.setattr(edgar, "_get_text", _fake_edgar_text())
    monkeypatch.setattr(
        connectors_mod, "fetch_prices_with_volumes",
        lambda ticker, kind="stock", include_stooq=False: {
            "source": "yahoo",
            "pairs": [[date, close] for date, close
                      in fixture["prices"]["pairs"]]})
    inputs = dossier.fetch_dossier_inputs("TM", AS_OF)
    assert inputs["ticker"] == "TM"
    assert inputs["as_of"] == AS_OF
    assert inputs["edgar_facts"] is fixture["edgar_facts"]
    assert inputs["edgar_facts"] is not None
    assert inputs["edgar_facts"]["entityName"] == "TOYOTA MOTOR CORP/"
    # Unlike SAP, Toyota's companyfacts DO carry a us-gaap
    # taxonomy — stale tags from its pre-IFRS filings. The
    # committed subset keeps exactly the tags the dossier reads,
    # so all three taxonomies appear in the recording.
    assert set(inputs["edgar_facts"]["facts"].keys()) == {
        "dei", "ifrs-full", "us-gaap"}
    assert inputs["submissions"]["sic"] == "3711"
    assert inputs["submissions"]["sicDescription"] == \
        "Motor Vehicles & Passenger Car Bodies"
    assert inputs["company_name"] == "TOYOTA MOTOR CORP/"
    assert inputs["exchange"] == "NYSE"
    assert inputs["sic"] == "3711"
    assert inputs["currency"] == "JPY"
    assert inputs["prices"]["pairs"][-1][0] == AS_OF
    assert inputs["prices"]["pairs"][-1][1] == pytest.approx(213.65)
    # SIC discovery rode along, excluding the filer itself.
    assert inputs["sic_peers"]["rows_parsed"] == 155
    assert inputs["sic_peers"]["pages"] == 2
    assert len(inputs["sic_peers"]["peers"]) == 35
    assert inputs["sic_peers"]["without_ticker"] == 119
    tickers = {peer["ticker"]
               for peer in inputs["sic_peers"]["peers"]}
    assert "TM" not in tickers
    for expected in ("F", "GM", "TSLA", "HMC", "RACE", "PCAR"):
        assert expected in tickers


def test_fetch_dossier_inputs_end_to_end_from_wrapper(monkeypatch):
    """The wrapper's inputs build a dossier: ten of the eleven
    concepts are filed (gross profit has no tag on Toyota), in
    JPY, through an ifrs-full tag — except capex, which resolves
    to the stale FY2020 us-gaap tag, and shares, which resolve
    through dei."""
    fixture = _real_fixture()
    monkeypatch.setattr(edgar, "_get_json", _fake_edgar_json(fixture))
    monkeypatch.setattr(edgar, "_get_text", _fake_edgar_text())
    monkeypatch.setattr(
        connectors_mod, "fetch_prices_with_volumes",
        lambda ticker, kind="stock", include_stooq=False: {
            "source": "yahoo",
            "pairs": [[date, close] for date, close
                      in fixture["prices"]["pairs"]]})
    inputs = dossier.fetch_dossier_inputs("TM", AS_OF)
    inputs["ts"] = FIXED_TS
    inputs["price_currency"] = "USD"
    result = run_dossier(inputs)
    assert result["status"] == "complete"
    for field, value in EXPECTED_FILED.items():
        record = _value(result, field)
        assert record["status"] == "filed", field
        assert record["value"] == value, field
        assert record["tag"] == EXPECTED_TAGS[field], field
        if field == "capex":
            # The stale FY2020 us-gaap value, not FY2025.
            assert record["period"] == "FY 2020", field
            assert record["filed"] == "2020-06-24", field
            assert record["taxonomy"] == "us-gaap", field
        elif field == "shares_outstanding":
            # The FY2026 dei count — one year newer than the
            # FY2025 financials.
            assert record["period"] == "FY 2026", field
            assert record["filed"] == "2026-06-10", field
            assert record["taxonomy"] == "dei", field
        else:
            assert record["period"] == "FY 2025", field
            assert record["filed"] == "2025-06-18", field
            assert record["currency"] == "JPY", field
            assert record["taxonomy"] == "ifrs-full", field
    gross = _value(result, "gross_profit")
    assert gross["status"] == "UNKNOWN"
    assert "no filing by" in gross["reason"]


# --- Protocol test 2: the ifrs-full fall-through + the stale-capex trap ---

def test_freshest_value_skips_absent_us_gaap_tags():
    """On Toyota's facts the us-gaap revenue candidates are stale
    (pre-IFRS filings) and the lookup falls through to the fresh
    ifrs-full FY2025 value — the dossier never fails on a missing
    or stale taxonomy."""
    fixture = _real_fixture()
    value, taxonomy, tag = edgar.freshest_annual_value_as_of(
        fixture["edgar_facts"],
        dossier.DOSSIER_EDGAR_CONCEPTS["revenue"], AS_OF)
    assert taxonomy == "ifrs-full"
    assert tag == "Revenue"
    assert value["value"] == 48036704000000
    assert value["unit"] == "JPY"
    assert value["form"] == "20-F"
    value, _taxonomy, _tag = edgar.freshest_annual_value_as_of(
        fixture["edgar_facts"],
        dossier.DOSSIER_EDGAR_CONCEPTS["net_income"], AS_OF)
    assert value["value"] == 4789755000000


def test_capex_resolves_to_stale_fy2020_us_gaap():
    """The capex candidate has no ifrs-full tag on Toyota, so the
    lookup returns the stale FY2020 us-gaap value — the trap the
    same-period guard exists for. Nothing here hides it: the
    period and filed date are FY 2020 / 2020-06-24."""
    fixture = _real_fixture()
    value, taxonomy, tag = edgar.freshest_annual_value_as_of(
        fixture["edgar_facts"],
        dossier.DOSSIER_EDGAR_CONCEPTS["capex"], AS_OF)
    assert taxonomy == "us-gaap"
    assert tag == "PaymentsToAcquirePropertyPlantAndEquipment"
    assert value["value"] == 1407832000000
    assert value["fy"] == 2020
    assert value["filed"] == "2020-06-24"


def test_shares_resolve_through_dei_fy2026():
    """Shares outstanding is the dei cover-page count — and on
    Toyota it is the FY2026 count (13,033,931,974), one year
    newer than the FY2025 financials, because the FY2026 20-F's
    ifrs-full facts are absent from companyfacts."""
    fixture = _real_fixture()
    value, taxonomy, tag = edgar.freshest_annual_value_as_of(
        fixture["edgar_facts"],
        dossier.DOSSIER_EDGAR_CONCEPTS["shares_outstanding"], AS_OF)
    assert taxonomy == "dei"
    assert tag == "EntityCommonStockSharesOutstanding"
    assert value["value"] == 13033931974
    assert value["fy"] == 2026
    assert value["filed"] == "2026-06-10"


def test_gross_profit_has_no_tag_on_toyota():
    """Toyota files neither us-gaap nor ifrs-full GrossProfit:
    its income statement presents no gross-profit subtotal."""
    fixture = _real_fixture()
    with pytest.raises(ValueError, match="GrossProfit"):
        edgar.freshest_annual_value_as_of(
            fixture["edgar_facts"],
            dossier.DOSSIER_EDGAR_CONCEPTS["gross_profit"], AS_OF)


# --- Protocol test 3: SIC 3711 peer lookup ---

def test_parse_sic_browse_pages_from_committed_recordings():
    assert len(SIC_PAGES) == 2
    rows = []
    for path in SIC_PAGES:
        rows.extend(edgar.parse_sic_browse_page(
            path.read_text(encoding="utf-8")))
    assert len(rows) == 155
    assert all(isinstance(row["cik"], int) for row in rows)
    assert {"cik": 1094517, "name": "TOYOTA MOTOR CORP/"} in rows
    first = edgar.parse_sic_browse_page(
        SIC_PAGES[0].read_text(encoding="utf-8"))
    last = edgar.parse_sic_browse_page(
        SIC_PAGES[-1].read_text(encoding="utf-8"))
    assert len(first) == 100
    assert len(last) == 55


def test_get_sic_peers_discovers_real_peers_mocked(monkeypatch):
    fixture = _real_fixture()
    monkeypatch.setattr(edgar, "_get_json", _fake_edgar_json(fixture))
    monkeypatch.setattr(edgar, "_get_text", _fake_edgar_text())
    out = edgar.get_sic_peers("3711", exclude_cik=1094517)
    assert out["sic"] == "3711"
    assert out["rows_parsed"] == 155
    assert out["pages"] == 2
    assert out["without_ticker"] == 119
    assert len(out["peers"]) == 35
    tickers = {peer["ticker"] for peer in out["peers"]}
    assert "TM" not in tickers
    assert {"F", "GM", "TSLA", "HMC", "RACE"} <= tickers


# --- Protocol test 4: the real Toyota dossier ---

def test_real_toyota_dossier_from_fixture_passes_checker():
    inputs = eval_suite.real_toyota_inputs()
    result = run_dossier(inputs)
    assert result["status"] == "complete"
    assert result["reality_check"]["verdict"] == "Pass"
    assert result["reality_check"]["fixes"] == []
    check = check_memo(result["memo"], result["events"])
    assert check["verdict"] == "PASS"
    # 41 numbers: fewer than SAP's 149 because Toyota has 8
    # comps peers (not 93) and no DCF — every one grounded
    # against the event log.
    assert check["numbers_checked"] == 41
    assert check["numbers_grounded"] == 41
    assert check["checks"]["groundedness"]["unsourced"] == []
    assert check["checks"]["groundedness"]["unparseable"] == []
    sections = _sections(result["memo"])
    for name in eval_suite.COMPARABLE_SECTIONS:
        assert name in sections
    assert len([s for s in eval_suite.COMPARABLE_SECTIONS
                if s in sections]) == 10


def test_real_toyota_filed_values_are_the_fy2025_20f():
    inputs = eval_suite.real_toyota_inputs()
    result = run_dossier(inputs)
    for field, value in EXPECTED_FILED.items():
        record = _value(result, field)
        assert record["status"] == "filed", field
        assert record["value"] == value, field
        assert record["tag"] == EXPECTED_TAGS[field], field
        if field == "capex":
            assert record["period"] == "FY 2020", field
            assert record["filed"] == "2020-06-24", field
            assert record["taxonomy"] == "us-gaap", field
        elif field == "shares_outstanding":
            assert record["period"] == "FY 2026", field
            assert record["filed"] == "2026-06-10", field
            assert record["taxonomy"] == "dei", field
        else:
            assert record["period"] == "FY 2025", field
            assert record["filed"] == "2025-06-18", field
            assert record["taxonomy"] == "ifrs-full", field
    gross = _value(result, "gross_profit")
    assert gross["status"] == "UNKNOWN"
    price = result["dossier"]["price"]
    assert price["status"] == "filed"
    assert price["value"] == pytest.approx(213.65)
    assert price["period"] == AS_OF
    assert price["currency"] == "USD"
    assert result["dossier"]["currency"] == "JPY"
    assert result["dossier"]["price_currency"] == "USD"
    assert result["dossier"]["sic"] == "3711"
    assert result["dossier"]["sic_peers"]["rows_parsed"] == 155


def test_real_toyota_memo_states_currency_on_every_money_figure():
    """Every money figure carries its currency; with no DCF
    per-share value there is nothing to compare against the USD
    close — and the memo says so instead of comparing."""
    inputs = eval_suite.real_toyota_inputs()
    result = run_dossier(inputs)
    memo = result["memo"]
    assert "Revenue 48,036,704,000,000 JPY with net income " \
        "4,789,755,000,000 JPY in FY 2025" in memo
    assert "All amounts in JPY unless stated otherwise " \
        "(filed currency)." in memo
    assert "capex: 1,407,832,000,000 JPY " in memo
    assert "eps: 367.48 JPY " in memo
    assert "Last close 213.65 USD; no DCF per-share value." in memo
    assert "P/E implied price 10,664.27 JPY " in memo
    assert "A close below the DCF per-share value" not in memo
    # With no DCF per-share value there is no close-vs-DCF
    # comparison at all — the memo states the absence instead of
    # comparing a USD close against a JPY value.
    assert "no DCF per-share value" in memo


def test_real_toyota_no_dcf_and_comps_only_valuation():
    """No DCF is built on Toyota: the same-period guard refuses
    FY2025 operating cash flow minus FY2020 capex, so free cash
    flow is UNKNOWN with both periods named — and the valuation
    section records exactly that instead of a fabricated FCF."""
    inputs = eval_suite.real_toyota_inputs()
    assert "dcf" not in inputs
    result = run_dossier(inputs)
    valuation = result["dossier"]["valuation"]
    assert valuation["dcf"] is None
    assert valuation["not_built"] == [
        "DCF not built: no free-cash-flow inputs supplied"]
    fcf = _value(result, "free_cash_flow")
    assert fcf["status"] == "UNKNOWN"
    assert "FY 2025" in fcf["reason"]
    assert "FY 2020" in fcf["reason"]
    assert _value(result, "eps")["value"] == 367.48
    assert _value(result, "net_margin_pct")["value"] == 9.97
    assert _value(result, "net_debt")["value"] == 47740033000000.0
    # Comps median + implied price are pinned after the live
    # peer fetch lands (tests/fixtures + examples fixture).
    assert result["dossier"]["peers"]["medians"]["pe_ratio"] == {
        "value": 29.02, "n": 8,
        "formula": "median of 8 peer pe_ratio values"}
    assert valuation["comps"] == [{
        "method": "P/E", "metric_value": 367.48, "metric": "eps",
        "multiple": 29.02,
        "multiple_source": "median of 8 peer pe_ratio values",
        "implied_price": 10664.27}]


def test_real_toyota_dossier_beats_rules_baseline():
    inputs = eval_suite.real_toyota_inputs()
    result = run_dossier(inputs)
    rules = eval_suite.run_global_rules_team(
        "TM", "us", eval_suite.rules_inputs_for(result))
    assert (eval_suite.dossier_sourced_count(result)
            > eval_suite.rules_sourced_count(rules))


# --- Protocol test 6: no look-ahead ---

def test_real_toyota_look_ahead_moves_as_of_earlier():
    """As of 2025-03-01 (before the FY2025 20-F was filed
    2025-06-18) the dossier shows the FY2024 filing instead, and
    the price series ending 2026-12-01 is UNKNOWN — the later
    filing never leaks in."""
    inputs = eval_suite.real_toyota_inputs()
    inputs["as_of"] = "2025-03-01"
    inputs["ts"] = "2025-03-01T00:00:00Z"
    del inputs["peers"]  # built from filings by 2026-12-01
    result = run_dossier(inputs)
    for field, value in EXPECTED_FILED_FY2024.items():
        record = _value(result, field)
        assert record["status"] == "filed", field
        assert record["value"] == value, field
        assert record["period"] == "FY 2024", field
        assert record["filed"] == "2024-06-25", field
    revenue = _value(result, "revenue")
    assert revenue["value"] != EXPECTED_FILED["revenue"]
    shares = _value(result, "shares_outstanding")
    assert shares["status"] == "filed"
    assert shares["value"] == 13474172027
    assert shares["period"] == "FY 2024"
    assert shares["filed"] == "2024-06-25"
    price = result["dossier"]["price"]
    assert price["status"] == "UNKNOWN"
    assert "after as_of" in price["reason"]
    assert result["reality_check"]["verdict"] == "Pass"
