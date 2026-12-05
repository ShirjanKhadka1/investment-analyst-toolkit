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

Round 14, PR 14.3 adds Toyota (TM) the same way, as its own
fixture ``examples/earnings-guidance-toyota-2026-12-01.json``
(the 13.3 fixture stays frozen — run with ``--ticker TM``).
Live-verification gate (protocol §14.3, verified 2026-12-03
before any implementation commit): the most recent 6-K filed
on or before as_of 2026-12-01 is 2026-11-27 (accession
0001193125-26-479077), but its sole exhibit 99.1
(d85142dex991.htm) is the Japanese-language First Half
Securities Report — not a press release, and its "Material
Contained" list names only unaudited condensed consolidated
financial statements. The gate's qualifier governs the
selection, so the Toyota entry takes the most recent 6-K
*with a press-release exhibit*: filed 2026-11-05, accession
0001193125-26-448368, whose "Material Contained" item II is
the registrant's results of operations for the second quarter
of FY2027 — the earnings exhibit is 99.2
(d87505dex992.htm, FY2027 Semi-Annual Financial Summary).
The 6-K carries no links (as for ASML), so the exhibit is
found from the filing itself: the roman numeral of the
"results of operations" item gives the exhibit number, and
the accession index supplies the document named ex99<n>.htm.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_earnings_guidance.py [--output PATH]
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_earnings_guidance.py --ticker TM \\
          --output examples/earnings-guidance-toyota-2026-12-01.json
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 without writing anything if a fetch
fails.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import edgar
from toolkit import guidance as guidance_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-11-27"
DEFAULT_OUTPUT = ROOT / "examples" / "earnings-guidance-2026-11-27.json"

FILERS = (
    {"ticker": "AAPL", "cik": 320193, "as_of": "2026-11-27",
     "fixture": ROOT / "examples" / "real-aapl-2026-11-27.json",
     "form": "8-K", "items": ("2.02",)},
    {"ticker": "ASML", "cik": 937966, "as_of": "2026-11-27",
     "fixture": ROOT / "examples" / "real-asml-2026-11-27.json",
     "form": "6-K", "items": ()},
    {"ticker": "SAP", "cik": 1000184, "as_of": "2026-11-27",
     "fixture": ROOT / "examples" / "real-sap-2026-11-27.json",
     "form": "6-K", "items": ()},
    # Round 14.3: Toyota, the fourth filer (ticker TM, CIK
    # 1094517, form 6-K, as_of 2026-12-01 — the same as_of as
    # the Toyota dossier). Selection is the most recent 6-K
    # with a press-release exhibit (see the module docstring):
    # the 2026-11-27 6-K carries only the First Half Securities
    # Report, so the earnings 6-K is 2026-11-05, exhibit 99.2.
    {"ticker": "TM", "cik": 1094517, "as_of": "2026-12-01",
     "fixture": ROOT / "examples" / "real-toyota-2026-12-01.json",
     "form": "6-K", "items": ()},
)


def _archive_url(cik, accession, document):
    return ("https://www.sec.gov/Archives/edgar/data/"
            f"{int(cik)}/{accession.replace('-', '')}/{document}")


def _filing_candidates(fixture_path, form, items, as_of):
    """All filings of ``form`` (with all ``items``, when given)
    filed on or before ``as_of``, from the committed
    submissions recording — newest first. Each is (filed,
    accession, document)."""
    data = json.loads(Path(fixture_path).read_text(encoding="utf-8"))
    recent = (data.get("submissions") or {}).get("filings", {}).get(
        "recent") or {}
    n = len(recent.get("form") or [])
    found = []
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
        found.append((filed, accession, document))
    # Newest first; ties keep the recording's order (the 13.3
    # rule kept the first filing seen at the newest date).
    found.sort(key=lambda candidate: candidate[0], reverse=True)
    return found


def _most_recent_filing(fixture_path, form, items, as_of):
    """Most recent filing of ``form`` (with all ``items``, when
    given) filed on or before ``as_of``, from the committed
    submissions recording. Returns (filed, accession, document).
    """
    found = _filing_candidates(fixture_path, form, items, as_of)
    if not found:
        raise RuntimeError(
            f"no {form} filing found in {fixture_path} by {as_of}")
    return found[0]


_ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6,
          "VII": 7, "VIII": 8, "IX": 9, "X": 10}


def _toyota_earnings_exhibit_number(filing_html):
    """The exhibit number of Toyota's earnings item, from the
    6-K itself: the "Material Contained in this Report" list
    numbers its items in roman numerals, and the item naming
    the registrant's "results of operations" is the earnings
    release — its numeral is the exhibit number (item II ->
    exhibit 99.2). Returns None when the filing names no such
    item (the 2026-11-27 6-K names only unaudited condensed
    consolidated financial statements, so it is not an
    earnings filing at all)."""
    text = guidance_mod.normalize_text(
        guidance_mod.html_to_text(filing_html))
    match = re.search(
        r"\b([IVX]+)\.\s+[^.]*?results of operations", text,
        re.IGNORECASE)
    if not match:
        return None
    return _ROMAN.get(match.group(1).upper())


def _most_recent_earnings_6k(fixture_path, as_of, user_agent):
    """The most recent Toyota 6-K with a press-release exhibit,
    filed on or before ``as_of``: candidates newest-first from
    the committed submissions recording, keeping the first
    whose filing text names a "results of operations" item.
    Returns (filed, accession, document, exhibit_number)."""
    for filed, accession, document in _filing_candidates(
            fixture_path, "6-K", (), as_of):
        filing_url = _archive_url(1094517, accession, document)
        filing_html = edgar._get_text(filing_url,
                                      user_agent=user_agent)
        number = _toyota_earnings_exhibit_number(filing_html)
        if number is not None:
            return filed, accession, document, number
    raise RuntimeError(
        f"no 6-K with a results-of-operations item found in "
        f"{fixture_path} by {as_of}")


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


def _find_toyota_exhibit(user_agent, cik, accession, filing_html):
    """The earnings exhibit document for Toyota, from the
    filing itself: the 6-K carries no links (as for ASML), so
    the accession index (Archives index.json) is read and the
    document named ex99<n>.htm — where <n> is the exhibit
    number of the filing's "results of operations" item — is
    the earnings exhibit. Returns (document, exhibit_number).
    """
    number = _toyota_earnings_exhibit_number(filing_html)
    if number is None:
        raise RuntimeError(
            "Toyota 6-K names no results-of-operations item")
    index_url = _archive_url(cik, accession, "index.json")
    index = edgar._get_json(index_url, user_agent=user_agent)
    names = [item.get("name", "") for item in
             (index.get("directory") or {}).get("item", [])]
    pattern = re.compile(r"ex99" + str(number) + r"\.htm$",
                         re.IGNORECASE)
    exhibits = [name for name in names if pattern.search(name)]
    if len(exhibits) != 1:
        raise RuntimeError(
            f"Toyota accession index has {len(exhibits)} "
            f"exhibit 99.{number} documents, expected exactly 1: "
            f"{exhibits}")
    return exhibits[0], number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    parser.add_argument("--ticker", default=None,
                        help="fetch only this ticker (default: all "
                        "filers in FILERS)")
    args = parser.parse_args(argv)
    contact = os.environ.get("EDGAR_CONTACT_EMAIL", "").strip()
    if not contact or "@" not in contact:
        print("FAIL: set EDGAR_CONTACT_EMAIL to a contact email "
              "(goes into the SEC User-Agent only)")
        return 1
    user_agent = edgar.declared_user_agent(contact)
    output = Path(args.output) if args.output else DEFAULT_OUTPUT
    filers = [f for f in FILERS
              if args.ticker is None or f["ticker"] == args.ticker]
    if not filers:
        print(f"FAIL: unknown ticker {args.ticker}")
        return 1

    rows = []
    for filer in filers:
        ticker = filer["ticker"]
        as_of = filer["as_of"]
        exhibit_label = "99.1"
        if ticker == "TM":
            (filed, accession, document,
             exhibit_number) = _most_recent_earnings_6k(
                filer["fixture"], as_of, user_agent)
            exhibit_label = f"99.{exhibit_number}"
        else:
            filed, accession, document = _most_recent_filing(
                filer["fixture"], filer["form"], filer["items"],
                as_of)
        filing_url = _archive_url(filer["cik"], accession, document)
        filing_html = edgar._get_text(filing_url,
                                      user_agent=user_agent)
        if ticker == "AAPL":
            exhibit_doc = _find_aapl_exhibit(filing_html)
        elif ticker == "SAP":
            exhibit_doc = _find_sap_exhibit(filing_html)
        elif ticker == "TM":
            exhibit_doc, _number = _find_toyota_exhibit(
                user_agent, filer["cik"], accession, filing_html)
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
            "as_of": as_of,
            "filing": {
                "form": filer["form"],
                "exhibit": exhibit_label,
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
        print(f"{ticker}: {filer['form']} {filed} exhibit "
              f"{exhibit_label} "
              f"({exhibit_doc}, {len(exhibit_text)} chars) -> "
              f"{parsed['status']}"
              + (f", {n} figure(s)" if n else ""))

    # The payload as_of is the filers' shared as_of when the run
    # covers one (the Toyota-only run: 2026-12-01); the fetched
    # date is the real fetch date, not a hardcoded one.
    as_ofs = sorted({row["as_of"] for row in rows})
    fetched = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    payload = {
        "as_of": as_ofs[0] if len(as_ofs) == 1 else AS_OF,
        "source": "EDGAR Archives (www.sec.gov), fetched "
                  f"{fetched}; exhibit plain text via "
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
