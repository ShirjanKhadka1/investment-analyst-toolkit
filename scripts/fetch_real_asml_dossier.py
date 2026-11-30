"""Fetch the live ASML dossier inputs and commit them as a fixture.

Round 11, PR 11.2. Fetches, once, the real ASML inputs as of
2026-11-27 and writes ``examples/real-asml-2026-11-27.json`` plus
the SIC browse-edgar page recordings under
``tests/fixtures/sic-3559-browse-edgar-page*.html``. Tests read
those recordings, never the network.

What is fetched (all public, no key):
- EDGAR submissions for ASML Holding N.V. (name, SIC 3559
  Special Industry Machinery, NEC);
- EDGAR companyfacts, subsetted to exactly the XBRL tags the
  dossier reads (``toolkit.dossier.DOSSIER_EDGAR_CONCEPTS``) —
  the subset keeps every entry for those tags, so point-in-time
  filtering still works on the recording;
- Yahoo daily closes for ASML (NASDAQ, USD — truncated to
  dates <= as_of);
- the SIC 3559 browse-edgar pages (all pages) + the SEC bulk
  company_tickers_exchange.json, via ``edgar.get_sic_peers``;
- for every ticker-mapped SIC peer except ASML itself: a Yahoo
  close and the peer's EDGAR net income + shares outstanding as
  of the same date, giving a P/E multiple (price / EPS). A peer
  with no Yahoo price, no filed net income / shares, or
  non-positive EPS is EXCLUDED with its reason recorded — never
  given a made-up multiple.

The DCF forecast is NOT fetched: the eval builds it from the
filed free cash flow plus the assumptions recorded in the
fixture's ``dcf_assumptions`` (flat forecast, stated discount
rate and terminal growth) — assumptions, never filings.

What the live fetch showed (the 11.2 finding, recorded here
before any dossier ran): ASML's companyfacts record carries
only the ``dei`` and ``us-gaap`` taxonomies — there is NO
``ifrs-full`` taxonomy in it. The SEC maps the IFRS 20-F's
figures onto ``us-gaap`` tags (units EUR), so the dossier's
existing us-gaap concept map reads all eleven concepts from
the 20-F filed 2026-02-25 (period end 2025-12-31) with no
``ifrs-full`` tag added. The reporting currency is EUR while
the Yahoo NASDAQ closes are in USD — the dossier states the
currency on every figure and never compares the EUR DCF
per-share value against the USD last close as if they were
one currency. ASML files no 10-Q and no XBRL in its 6-K
filings, so no quarterly earnings event is derivable from the
companyfacts record: the earnings persona stays UNKNOWN on
this filer, honestly.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \
      python3 scripts/fetch_real_asml_dossier.py [--output PATH]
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
TICKER = "ASML"
CIK = 937966
AS_OF = "2026-11-27"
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
    latest annual net income / shares outstanding filed by as_of.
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
        net_income = edgar.annual_value_as_of(
            facts, "us-gaap", "NetIncomeLoss", as_of)
    except ValueError:
        return None, "no NetIncomeLoss filed by as_of"
    try:
        shares = edgar.annual_value_as_of(
            facts, "us-gaap", "CommonStockSharesOutstanding", as_of)
    except ValueError:
        return None, "no CommonStockSharesOutstanding filed by as_of"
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    # Round 11, PR 11.3: --as-of re-runs the fetch for a different
    # date (the dossier-refresh runner calls this with the current
    # as_of). The default is the original 11.2 as_of, so a bare run
    # still reproduces the committed fixture path.
    parser.add_argument("--as-of", default=None,
                        help="as-of date YYYY-MM-DD "
                        f"(default: {AS_OF})")
    # Round 11, PR 11.3: where to record the SIC browse-edgar
    # pages. The default is the committed test fixtures; the
    # dossier-refresh runner passes its dated out dir so a refresh
    # never rewrites the committed recordings.
    parser.add_argument("--sic-pages-dir", default=None,
                        help="directory for the SIC browse-edgar "
                        "page recordings "
                        f"(default: {FIXTURE_DIR})")
    args = parser.parse_args(argv)
    as_of = args.as_of or AS_OF
    sic_pages_dir = (Path(args.sic_pages_dir) if args.sic_pages_dir
                     else FIXTURE_DIR)
    output = (Path(args.output) if args.output else
              ROOT / "examples" / f"real-asml-{as_of}.json")
    contact = os.environ.get("EDGAR_CONTACT_EMAIL", "").strip()
    if not contact or "@" not in contact:
        print("FAIL: set EDGAR_CONTACT_EMAIL to a contact email "
              "address (it goes into the SEC User-Agent only)")
        return 1
    user_agent = edgar.declared_user_agent(contact)

    cik = edgar.ticker_to_cik(TICKER, user_agent=user_agent)
    assert cik == CIK, f"unexpected CIK for ASML: {cik}"
    submissions = edgar.fetch_submissions(cik, user_agent=user_agent)
    facts = edgar.fetch_company_facts(cik, user_agent=user_agent)
    prices = _yahoo_pairs(TICKER, as_of)

    # SIC browse-edgar pages, recorded byte-identical as fixtures.
    sic = str(submissions["sic"])
    page1 = edgar.fetch_sic_browse_page(
        sic, count=100, start=0, user_agent=user_agent)
    page2 = edgar.fetch_sic_browse_page(
        sic, count=100, start=100, user_agent=user_agent)
    sic_peers = edgar.get_sic_peers(
        sic, exclude_cik=cik, user_agent=user_agent)
    for name, html in (("sic-3559-browse-edgar-page1.html", page1),
                       ("sic-3559-browse-edgar-page2.html", page2)):
        sic_pages_dir.mkdir(parents=True, exist_ok=True)
        (sic_pages_dir / name).write_text(html, encoding="utf-8")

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
        # Reporting currency (XBRL units in the 20-F) is EUR;
        # the Yahoo NASDAQ closes are in USD.
        "currency": "EUR",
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

    print(f"real ASML fixture — as_of {as_of}")
    print(f"  filer: {fixture['company_name']} CIK {cik} "
          f"SIC {sic} ({fixture['sic_description']})")
    print(f"  taxonomies in companyfacts: "
          f"{sorted(facts.get('facts', {}).keys())}")
    print(f"  prices: Yahoo {len(prices['pairs'])} bars, "
          f"last {prices['pairs'][-1]}")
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
