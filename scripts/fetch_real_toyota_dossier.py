"""Fetch the live Toyota dossier inputs and commit them as a fixture.

Round 13, PR 13.2. Fetches, once, the real Toyota inputs as of
2026-12-01 and writes ``examples/real-toyota-2026-12-01.json`` plus
the SIC browse-edgar page recordings under
``tests/fixtures/sic-3711-browse-edgar-page*.html``. Tests read
those recordings, never the network.

What is fetched (all public, no key):
- EDGAR submissions for Toyota Motor Corporation (name, SIC 3711
  Motor Vehicles & Passenger Car Bodies);
- EDGAR companyfacts, subsetted to exactly the XBRL tags the
  dossier reads (``toolkit.dossier.DOSSIER_EDGAR_CONCEPTS``) —
  the subset keeps every entry for those tags, so point-in-time
  filtering still works on the recording;
- Yahoo daily closes for Toyota (NYSE ADR TM, USD — truncated to
  dates <= as_of);
- the SIC 3711 browse-edgar pages + the SEC bulk
  company_tickers_exchange.json, via ``edgar.get_sic_peers``;
- for every ticker-mapped SIC peer except Toyota itself: a Yahoo
  close and the peer's EDGAR net income + shares outstanding as
  of the same date, giving a P/E multiple (price / EPS). A peer
  with no Yahoo price, no filed net income / shares, or
  non-positive EPS is EXCLUDED with its reason recorded — never
  given a made-up multiple. Net income and shares are read
  through the dossier's own concept candidates
  (``DOSSIER_EDGAR_CONCEPTS``), so an IFRS peer resolves through
  its ifrs-full tags exactly as Toyota itself does.

The DCF forecast is NOT fetched: the eval builds it from the
filed free cash flow plus the assumptions recorded in the
fixture's ``dcf_assumptions`` (flat forecast, stated discount
rate and terminal growth) — assumptions, never filings.

What the live fetch showed (the 13.2 finding, recorded here
before any dossier ran — the live-verification gate, checked
per-concept on data.sec.gov 2026-12-03 before this script ran):
Toyota's companyfacts carry ``ifrs-full`` tags in JPY for
Revenue, ProfitLoss, ProfitLossFromOperatingActivities, Assets,
Liabilities, Equity, CashAndCashEquivalents and
CashFlowsFromUsedInOperatingActivities (FY2025 20-F, filed
2025-06-18, accession 0001193125-25-142326), and a ``dei``
cover-page share count.
Three dossier concepts do NOT resolve on Toyota, and that is a
filer fact, not a fetch failure:
- gross profit: Toyota files NO ifrs-full GrossProfit tag (404
  on companyconcept) and no CostOfSales tag either — its
  consolidated income statement presents no gross-profit
  subtotal (net revenues, then costs and expenses, then
  operating income), so the dossier's gross_profit concept
  stays UNKNOWN with the reason stated.
- capex: neither the SAP capex tag (PPE + intangible purchases)
  nor PurchaseOfPropertyPlantAndEquipment nor
  PaymentsToAcquirePropertyPlantAndEquipment exists in Toyota's
  companyfacts (all 404 on companyconcept). The discovery print
  below lists every ifrs-full tag whose name matches a
  capex/gross keyword, so the tag Toyota actually uses — if any
  — is found from the live record, not guessed; a tag found
  that way is verified on companyconcept before it is added to
  the concept map. If no cash-outflow capex tag exists, the
  dossier's capex concept stays UNKNOWN and no DCF is built
  from an invented capex — the eval records that honestly.
- shares: no ifrs-full NumberOfSharesIssued tag (404), but the
  dei EntityCommonStockSharesOutstanding cover-page count
  exists (FY2025 13,048,929,774 shares; FY2026 13,033,931,974,
  filed 2026-06-10), so shares resolve through dei as on SAP.
Note the FY2026 split: a FY2026 20-F was filed 2026-06-10
(accession 0001193125-26-264811), and its dei share count is
in companyfacts — but NONE of its ifrs-full financial-statement
facts are (Revenue, ProfitLoss, Assets and every other
ifrs-full tag stop at the FY2025 20-F filed 2025-06-18). The
freshest lookup as of 2026-12-01 therefore reads FY2025
financials with the FY2026 share count; the model card states
that mixed-year read plainly. Toyota files no 10-Q and no XBRL
in its 6-K filings, so no quarterly earnings event is
derivable from the companyfacts record: the earnings persona
stays UNKNOWN on this filer, honestly. The reporting currency
is JPY while the Yahoo NYSE closes are in USD — the dossier
states the currency on every figure and never compares the JPY
DCF per-share value against the USD last close as if they were
one currency.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_real_toyota_dossier.py [--output PATH]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 without refetching anything if a
fetch fails.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import dossier as dossier_mod
from toolkit import edgar
from toolkit.connectors import fetch_prices_with_volumes

ROOT = Path(__file__).resolve().parent.parent
TICKER = "TM"
CIK = 1094517
AS_OF = "2026-12-01"
FIXTURE_DIR = ROOT / "tests" / "fixtures"

# DCF assumptions (caller-supplied, stated in the model card):
# the forecast is the filed FY2025 free cash flow, flat for 5
# years — no growth is assumed in the forecast period.
DCF_ASSUMPTIONS = {
    "forecast": "flat at the filed free cash flow for 5 years",
    "forecast_years": 5,
    "discount_rate": 0.09,
    "terminal_growth": 0.025,
    "terminal_year_fcf_rule": "filed free cash flow x (1 + terminal_growth)",
}

# Keywords for the capex / gross-profit tag discovery: every tag
# in the live companyfacts record whose name contains one of
# these is printed, so the tag Toyota actually uses for its
# PPE purchases — if any — is found from the record, not
# guessed. A tag found this way is verified on companyconcept
# before it is added to the concept map.
_DISCOVERY_KEYWORDS = (
    "property", "plant", "purchase", "gross", "cost",
    "capital", "intangible", "acquisition",
)


def _discover_tags(facts):
    """Tags in the live record matching the discovery keywords.

    Returns {taxonomy: [tag, ...]}. Metadata only (tag names),
    printed for the build report — the fixture still subsets to
    exactly the tags the dossier reads.
    """
    found = {}
    for taxonomy, tags in facts.get("facts", {}).items():
        for tag in sorted(tags):
            lowered = tag.lower()
            if any(word in lowered for word in _DISCOVERY_KEYWORDS):
                found.setdefault(taxonomy, []).append(tag)
    return found


def _subset_facts(facts):
    """Keep only the XBRL tags the dossier reads, all entries."""
    wanted = {tag for pairs in dossier_mod.DOSSIER_EDGAR_CONCEPTS.values()
              for _taxonomy, tag in pairs}
    kept = {}
    for taxonomy, tags in facts.get("facts", {}).items():
        for tag, body in tags.items():
            if tag in wanted:
                kept.setdefault(taxonomy, {})[tag] = body
    return {"cik": facts.get("cik"),
            "entityName": facts.get("entityName"),
            "facts": kept}


def _yahoo_pairs(ticker, as_of):
    """Yahoo closes truncated to dates <= as_of (last must be as_of)."""
    model = fetch_prices_with_volumes(ticker, kind="stock")
    pairs = [[str(date), float(close)]
             for date, close in (model.get("pairs") or [])]
    pairs = [pair for pair in pairs if pair[0] <= as_of]
    if not pairs:
        raise RuntimeError(f"no Yahoo closes for {ticker} by {as_of}")
    if pairs[-1][0] != as_of:
        raise RuntimeError(
            f"last Yahoo close for {ticker} is {pairs[-1][0]}, "
            f"not as_of {as_of}")
    return {"source": model.get("source") or "yahoo", "pairs": pairs}


def _peer_multiple(peer, user_agent, as_of):
    """P/E for one discovered peer, or (None, reason) to exclude it.

    Price is the Yahoo last close as of as_of; EPS is the peer's
    latest annual net income / shares outstanding filed by as_of,
    read through the dossier's concept candidates so an IFRS peer
    resolves through ifrs-full exactly as Toyota does.
    """
    ticker = peer["ticker"]
    try:
        price_model = fetch_prices_with_volumes(ticker, kind="stock")
    except Exception as exc:  # noqa: BLE001 - reason is recorded
        return None, f"no Yahoo price: {exc}"
    price_pairs = [(str(d), float(c)) for d, c in
                   (price_model.get("pairs") or []) if str(d) <= as_of]
    if not price_pairs:
        return None, "no Yahoo close by as_of"
    price_date, price = price_pairs[-1]
    try:
        facts = edgar.fetch_company_facts(
            int(peer["cik"]), user_agent=user_agent)
    except Exception as exc:  # noqa: BLE001 - reason is recorded
        return None, f"no EDGAR facts: {exc}"
    try:
        net_income, _taxonomy, _tag = edgar.freshest_annual_value_as_of(
            facts, dossier_mod.DOSSIER_EDGAR_CONCEPTS["net_income"],
            as_of)
    except ValueError:
        return None, "no NetIncomeLoss/ProfitLoss filed by as_of"
    try:
        shares, _taxonomy, _tag = edgar.freshest_annual_value_as_of(
            facts,
            dossier_mod.DOSSIER_EDGAR_CONCEPTS["shares_outstanding"],
            as_of)
    except ValueError:
        return None, "no shares outstanding filed by as_of"
    if not shares["value"]:
        return None, "shares outstanding is 0 in the latest filing"
    eps = net_income["value"] / shares["value"]
    if eps <= 0:
        return None, (f"non-positive EPS {eps:.4f} "
                      "(no meaningful P/E)")
    return {
        "cik": peer["cik"], "name": peer["name"], "ticker": ticker,
        "exchange": peer["exchange"],
        "price": round(price, 2), "price_date": price_date,
        "price_source": price_model.get("source") or "yahoo",
        "net_income": net_income["value"],
        "net_income_end": net_income.get("end"),
        "net_income_filed": net_income.get("filed"),
        "net_income_form": net_income.get("form"),
        "shares_outstanding": shares["value"],
        "shares_filed": shares.get("filed"),
        "shares_form": shares.get("form"),
        "eps": round(eps, 4),
        "pe_ratio": round(price / eps, 2),
    }, ""


def _fetch_sic_pages(sic, user_agent, sic_pages_dir):
    """All SIC browse-edgar pages, recorded byte-identical.

    Pages until a page returns fewer than 100 rows or carries
    no Next100 marker — the same stop rule as
    ``edgar.get_sic_peers``. Returns the page count.
    """
    start = 0
    page_no = 0
    while True:
        page_no += 1
        html = edgar.fetch_sic_browse_page(
            sic, count=100, start=start, user_agent=user_agent)
        rows = edgar.parse_sic_browse_page(html)
        name = (f"sic-{sic}-browse-edgar-page{page_no}.html")
        sic_pages_dir.mkdir(parents=True, exist_ok=True)
        (sic_pages_dir / name).write_text(html, encoding="utf-8")
        if len(rows) < 100 or "Next100" not in html:
            break
        start += 100
    return page_no


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    args = parser.parse_args(argv)
    as_of = AS_OF
    sic_pages_dir = FIXTURE_DIR
    output = (Path(args.output) if args.output else
              ROOT / "examples" / f"real-toyota-{as_of}.json")
    contact = os.environ.get("EDGAR_CONTACT_EMAIL", "").strip()
    if not contact or "@" not in contact:
        print("FAIL: set EDGAR_CONTACT_EMAIL to a contact email "
              "address (it goes into the SEC User-Agent only)")
        return 1
    user_agent = edgar.declared_user_agent(contact)

    cik = edgar.ticker_to_cik(TICKER, user_agent=user_agent)
    assert cik == CIK, f"unexpected CIK for {TICKER}: {cik}"
    submissions = edgar.fetch_submissions(cik, user_agent=user_agent)
    facts = edgar.fetch_company_facts(cik, user_agent=user_agent)
    prices = _yahoo_pairs(TICKER, as_of)

    # SIC browse-edgar pages, recorded byte-identical as fixtures.
    sic = str(submissions["sic"])
    n_pages = _fetch_sic_pages(sic, user_agent, sic_pages_dir)
    sic_peers = edgar.get_sic_peers(
        sic, exclude_cik=cik, user_agent=user_agent)

    multiples = []
    exclusions = []
    for peer in sic_peers["peers"]:
        multiple, reason = _peer_multiple(peer, user_agent, as_of)
        if multiple is None:
            exclusions.append({"cik": peer["cik"], "name": peer["name"],
                               "ticker": peer["ticker"], "reason": reason})
        else:
            multiples.append(multiple)

    fixture = {
        "ticker": TICKER,
        "as_of": as_of,
        "fetched_at": datetime.now(timezone.utc).isoformat(
            timespec="seconds"),
        "cik": cik,
        "company_name": submissions.get("name"),
        "sic": sic,
        "sic_description": submissions.get("sicDescription"),
        "exchange": (submissions.get("exchanges") or [None])[0],
        # Reporting currency (XBRL units in the 20-F) is JPY;
        # the Yahoo NYSE closes are in USD.
        "currency": "JPY",
        "price_currency": "USD",
        "edgar_facts": _subset_facts(facts),
        "submissions": submissions,
        "prices": prices,
        "sic_peers": sic_peers,
        "peer_multiples": multiples,
        "peer_exclusions": exclusions,
        "dcf_assumptions": DCF_ASSUMPTIONS,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(fixture, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")

    print(f"real Toyota fixture — as_of {as_of}")
    print(f"  filer: {fixture['company_name']} CIK {cik} "
          f"SIC {sic} ({fixture['sic_description']})")
    print(f"  taxonomies in companyfacts: "
          f"{sorted(facts.get('facts', {}).keys())}")
    print("  capex / gross-profit tag discovery (live record):")
    for taxonomy, tags in sorted(_discover_tags(facts).items()):
        for tag in tags:
            print(f"    {taxonomy}:{tag}")
    print(f"  prices: Yahoo {len(prices['pairs'])} bars, "
          f"last {prices['pairs'][-1]}")
    print(f"  SIC pages recorded: {n_pages}")
    print(f"  SIC peers: {sic_peers['rows_parsed']} rows in "
          f"{sic_peers['pages']} pages, "
          f"{len(sic_peers['peers'])} ticker-mapped (excl. filer), "
          f"{sic_peers['without_ticker']} without a ticker")
    for multiple in multiples:
        print(f"  peer {multiple['ticker']}: price "
              f"{multiple['price']} EPS {multiple['eps']} "
              f"P/E {multiple['pe_ratio']}x")
    for item in exclusions:
        print(f"  peer {item['ticker']}: EXCLUDED — {item['reason']}")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
