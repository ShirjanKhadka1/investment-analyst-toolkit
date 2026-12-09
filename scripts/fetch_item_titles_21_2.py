"""Freeze the EDGAR item titles for the Round 21.2 diagnostic —
Round 21, PR 21.2 (protocol §21.2).

The diagnostic runs the UNCHANGED figure rule over frozen
EDGAR item titles from the 11.1 headline feed (8-K/6-K,
30-day freshness window): the submissions index for every
filer the programme tracks is fetched live from EDGAR
(``edgar.fetch_submissions``), in-window headlines are derived
with ``toolkit.headlines.filings_to_headlines`` (imported, not
rewritten), and the result is frozen into
``examples/edgar-item-titles-2026-12-09.json``. The survey
never re-fetches; the tests read the frozen fixture only.

Filer set (fixed BEFORE the yield was measured): every filer
the programme tracks — the 8 wave-2 filers plus the 5 original
filers (AAPL, ASML, SAP, TM, MSFT). The CIKs are the verified
ones (21.1's TARGETS for the wave-2 eight; the 11.1/17.3
recordings for the original five). as_of is the build date
(2026-12-09); the window is the 11.1 30 days.

Yield (build-time finding, recorded in the fixture, never
silently fixed): the feed yields 16 in-window headlines across
all 13 filers — not the pre-registered 60. The filer set was
NOT widened to hit 60, and the window was NOT widened: the
shortfall is the diagnostic's finding about the feed's volume
(see ``toolkit/wave2_passage_sentiment.py`` defect 1). If a
live fetch fails at build time for a filer, that filer
contributes no headlines and the failure is printed — the
frozen set is whatever the feed yields, never a substitute.

The contact email goes into the SEC User-Agent only; it is
never stored in this repo (the secrets gate forbids email
addresses in the tree). Set EDGAR_CONTACT_EMAIL in the
environment before running.

Usage:
  EDGAR_CONTACT_EMAIL=<contact> python3 scripts/fetch_item_titles_21_2.py [--output PATH]
"""

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import edgar
from toolkit import headlines as headlines_mod
from toolkit import wave2_passage_sentiment as wave2_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = wave2_mod.DIAGNOSTIC_AS_OF

# Fixed filer set (see the module docstring): every filer the
# programme tracks, wave-2 order first, then the original five.
TARGETS = (
    {"ticker": "NVDA", "cik": 1045810},
    {"ticker": "AMZN", "cik": 1018724},
    {"ticker": "GOOGL", "cik": 1652044},
    {"ticker": "META", "cik": 1326801},
    {"ticker": "JPM", "cik": 19617},
    {"ticker": "JNJ", "cik": 200406},
    {"ticker": "XOM", "cik": 34088},
    {"ticker": "PG", "cik": 80424},
    {"ticker": "AAPL", "cik": 320193},
    {"ticker": "ASML", "cik": 937966},
    {"ticker": "SAP", "cik": 1000184},
    {"ticker": "TM", "cik": 1094517},
    {"ticker": "MSFT", "cik": 789019},
)


def fetch_titles(user_agent):
    """In-window 8-K/6-K headlines for all 13 tracked filers,
    oldest first, ticker order breaking date ties. Each
    headline carries its filer ticker (the feed itself does
    not record it). A failed fetch for one filer contributes
    nothing and is reported — no substitute, no retry loop."""
    found = []
    failures = []
    for target in TARGETS:
        ticker = target["ticker"]
        try:
            submissions = edgar.fetch_submissions(
                target["cik"], user_agent=user_agent)
        except Exception as exc:  # noqa: BLE001 — fetch failure
            # is the documented-failure path: the filer
            # contributes no headlines, the freeze continues.
            print(f"FAIL: live fetch for {ticker} failed: {exc}")
            failures.append(ticker)
            continue
        for head in headlines_mod.filings_to_headlines(
                submissions, AS_OF):
            head = dict(head)
            head["ticker"] = ticker
            found.append(head)
        print(f"  {ticker}: "
              f"{len([h for h in found if h['ticker'] == ticker])} "
              f"in-window headline(s)")
    found.sort(key=lambda h: (h["date"], h["ticker"],
                              h["accession_number"]))
    return found, failures


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    args = parser.parse_args(argv)
    contact = os.environ.get("EDGAR_CONTACT_EMAIL", "").strip()
    if not contact or "@" not in contact:
        print("FAIL: set EDGAR_CONTACT_EMAIL to a contact email "
              "(goes into the SEC User-Agent only)")
        return 1
    user_agent = edgar.declared_user_agent(contact)
    output = (Path(args.output) if args.output else
              ROOT / "examples" / f"edgar-item-titles-{AS_OF}.json")
    print(f"item titles — as_of {AS_OF}, in-window "
          f"{headlines_mod.FRESHNESS_DAYS} days, "
          f"{len(TARGETS)} tracked filers")
    found, failures = fetch_titles(user_agent)
    n_items = sum(len(head.get("items") or []) for head in found)
    fixture = {
        "as_of": AS_OF,
        "filers": list(wave2_mod.DIAGNOSTIC_FILERS),
        "freshness_days": headlines_mod.FRESHNESS_DAYS,
        "forms": list(headlines_mod.HEADLINE_FORMS),
        "source": headlines_mod.SOURCE_EDGAR,
        "derived_from": (
            "live EDGAR submissions (data.sec.gov) fetched "
            f"{AS_OF} by scripts/fetch_item_titles_21_2.py; "
            "in-window 8-K/6-K headlines via "
            "toolkit.headlines.filings_to_headlines (30-day "
            "window); the submissions index for dates <= as_of "
            "is append-only, so this recording holds the "
            "identical in-window set a live re-fetch would"),
        "expected_titles": wave2_mod.EXPECTED_DIAGNOSTIC_TITLES,
        "notes": (
            f"yield: {len(found)} in-window headlines "
            f"({n_items} item titles) across all 13 tracked "
            f"filers — not the pre-registered "
            f"{wave2_mod.EXPECTED_DIAGNOSTIC_TITLES}. The "
            f"filer set was not widened to hit 60 (see "
            "toolkit/wave2_passage_sentiment.py defect 1); "
            "the shortfall is the diagnostic's finding about "
            "the feed's volume"),
        "fetch_failures": failures,
        "headlines": found,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(fixture, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")
    print(f"froze {len(found)} headline(s) "
          f"({n_items} item title(s))")
    if failures:
        print(f"  fetch failures (no headlines): "
              f"{', '.join(failures)}")
    if len(found) < wave2_mod.EXPECTED_DIAGNOSTIC_TITLES:
        print(f"  NOTE: {len(found)} < "
              f"{wave2_mod.EXPECTED_DIAGNOSTIC_TITLES} "
              f"pre-registered titles — recorded in the "
              f"fixture notes, not repaired")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
