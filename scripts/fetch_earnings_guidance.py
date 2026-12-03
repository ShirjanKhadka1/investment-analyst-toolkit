"""Fetch the most recent earnings press-release exhibit for each
of the three real filers and commit it as a fixture.

Round 13, PR 13.3. Fetches, once, the earnings press release
for AAPL (8-K exhibit 99.1), ASML and SAP (6-K exhibit 99.1)
filed on or before as_of 2026-11-27, and writes
``examples/earnings-guidance-2026-11-27.json``: the normalised
plain text of each exhibit, its filing provenance, and the
guidance figures ``toolkit.guidance`` parses from it (with
source spans). Tests read the fixture, never the network.

Selection (from the committed submissions recordings, never a
fresh list): the most recent 8-K carrying Item 2.02 (AAPL) or
the most recent 6-K (ASML, SAP) filed on or before as_of.
Exhibit discovery, per filer, from the filing itself:
- AAPL: the 8-K links its exhibit 99.1 ("Press release issued
  by Apple Inc. ...").
- ASML: the 6-K names its exhibits but carries no links, so
  the accession index (Archives index.json) is read and the
  press-release document (name containing "pressrelease") is
  the 99.1 exhibit.
- SAP: the 6-K links its exhibit 99.1 ("..._ex99-1.htm").

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_earnings_guidance.py [--output PATH]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 without writing anything if a fetch
fails.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import edgar
from toolkit import guidance as guidance_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-11-27"
DEFAULT_OUTPUT = ROOT / "examples" / "earnings-guidance-2026-11-27.json"

FILERS = (
    {"ticker": "AAPL", "cik": 320193,
     "fixture": ROOT / "examples" / "real-aapl-2026-11-27.json",
     "form": "8-K", "items": ("2.02",)},
    {"ticker": "ASML", "cik": 937966,
     "fixture": ROOT / "examples" / "real-asml-2026-11-27.json",
     "form": "6-K", "items": ()},
    {"ticker": "SAP", "cik": 1000184,
     "fixture": ROOT / "examples" / "real-sap-2026-11-27.json",
     "form": "6-K", "items": ()},
)


def _archive_url(cik, accession, document):
    return ("https://www.sec.gov/Archives/edgar/data/"
            f"{int(cik)}/{accession.replace('-', '')}/{document}")


def _most_recent_filing(fixture_path, form, items, as_of):
    """Most recent filing of ``form`` (with all ``items``, when
    given) filed on or before ``as_of``, from the committed
    submissions recording. Returns (filed, accession, document).
    """
    data = json.loads(Path(fixture_path).read_text(encoding="utf-8"))
    recent = (data.get("submissions") or {}).get("filings", {}).get(
        "recent") or {}
    n = len(recent.get("form") or [])
    best = None
    for i in range(n):
        if (recent.get("form") or [""])[i] != form:
            continue
        filed = ((recent.get("filingDate") or [""])[i]) or ""
        if not filed or filed > as_of:
            continue
        if items:
            have = [p.strip() for p in
                    str((recent.get("items") or [""])[i] or "")
                    .split(",") if p.strip()]
            if not all(item in have for item in items):
                continue
        accession = ((recent.get("accessionNumber") or [""])[i]) or ""
        document = ((recent.get("primaryDocument") or [""])[i]) or ""
        if not accession or not document:
            continue
        if best is None or filed > best[0]:
            best = (filed, accession, document)
    if best is None:
        raise RuntimeError(
            f"no {form} filing found in {fixture_path} by {as_of}")
    return best


def _find_aapl_exhibit(html_text):
    """Exhibit 99.1 document name from the AAPL 8-K text."""
    match = re.search(
        r'href="([^"]+)"[^>]*>\s*Press release issued by Apple Inc\.',
        html_text)
    if not match:
        raise RuntimeError("AAPL 8-K carries no press-release "
                           "exhibit link")
    return match.group(1)


def _find_sap_exhibit(html_text):
    """Exhibit 99.1 document name from the SAP 6-K text."""
    match = re.search(r'HREF="([^"]*ex99-1\.htm)"', html_text)
    if not match:
        raise RuntimeError("SAP 6-K carries no exhibit 99.1 link")
    return match.group(1)


def _find_asml_exhibit(user_agent, cik, accession):
    """Exhibit 99.1 document name for ASML, from the accession
    index: the 6-K names its exhibits but links none of them,
    so the press-release document (name containing
    "pressrelease") is the 99.1 exhibit.
    """
    index_url = _archive_url(cik, accession, "index.json")
    index = edgar._get_json(index_url, user_agent=user_agent)
    names = [item.get("name", "") for item in
             (index.get("directory") or {}).get("item", [])]
    press = [name for name in names
             if "pressrelease" in name.lower()
             and name.lower().endswith(".htm")]
    if len(press) != 1:
        raise RuntimeError(
            f"ASML accession index has {len(press)} press-release "
            f"documents, expected exactly 1: {press}")
    return press[0]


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
    output = Path(args.output) if args.output else DEFAULT_OUTPUT

    rows = []
    for filer in FILERS:
        ticker = filer["ticker"]
        filed, accession, document = _most_recent_filing(
            filer["fixture"], filer["form"], filer["items"], AS_OF)
        filing_url = _archive_url(filer["cik"], accession, document)
        filing_html = edgar._get_text(filing_url,
                                      user_agent=user_agent)
        if ticker == "AAPL":
            exhibit_doc = _find_aapl_exhibit(filing_html)
        elif ticker == "SAP":
            exhibit_doc = _find_sap_exhibit(filing_html)
        else:
            exhibit_doc = _find_asml_exhibit(
                user_agent, filer["cik"], accession)
        exhibit_url = _archive_url(filer["cik"], accession,
                                   exhibit_doc)
        exhibit_html = edgar._get_text(exhibit_url,
                                       user_agent=user_agent)
        # Redact press/investor contact addresses at record time:
        # the secrets gate forbids email addresses in the tree
        # (see toolkit.guidance.redact_contact_emails). The
        # contact block carries no guidance figure, so the parse
        # is unaffected — and spans are offsets into this stored
        # (redacted) text.
        exhibit_text = guidance_mod.normalize_text(
            guidance_mod.redact_contact_emails(
                guidance_mod.html_to_text(exhibit_html)))
        record = {
            "ticker": ticker,
            "as_of": AS_OF,
            "filing": {
                "form": filer["form"],
                "exhibit": "99.1",
                "filed": filed,
                "accession_number": accession,
                "document": exhibit_doc,
                "url": exhibit_url,
                "filing_document": document,
                "filing_url": filing_url,
            },
            "exhibit_text": exhibit_text,
        }
        parsed = guidance_mod.guidance_for_record(record)
        record["guidance"] = parsed
        rows.append(record)
        n = len(parsed.get("figures", []))
        print(f"{ticker}: {filer['form']} {filed} exhibit 99.1 "
              f"({exhibit_doc}, {len(exhibit_text)} chars) -> "
              f"{parsed['status']}"
              + (f", {n} figure(s)" if n else ""))

    payload = {
        "as_of": AS_OF,
        "source": "EDGAR Archives (www.sec.gov), fetched "
                  "2026-12-03; exhibit plain text via "
                  "toolkit.guidance.html_to_text + normalize_text; "
                  "contact email addresses redacted at record time "
                  "([email redacted] — the secrets gate forbids "
                  "email addresses in the tree); spans are offsets "
                  "into the stored exhibit_text",
        "filers": rows,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True)
                      + "\n", encoding="utf-8")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
