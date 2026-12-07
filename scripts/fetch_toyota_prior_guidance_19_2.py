"""Fetch the PRIOR Toyota earnings exhibit for the Round 19.2
forecast revision (protocol §19.2, pre-registered in
``docs/round-19-protocol.md`` before any implementation).

Selection (fixed, mechanical — not a named date): the most
recent Toyota 6-K filed BEFORE 2026-11-05 that passes the
§14.3 TM earnings test — the filing's "results of operations"
item numeral gives the exhibit number; the accession index
supplies the document. Walk back from 2026-11-05; the FIRST
passing 6-K is the prior exhibit. (The 2026-08-07 6-K is the
expected one — Q1 FY2027 results — but the selection is the
walk, not the date: if the walk lands elsewhere, that filing
IS the prior exhibit and the difference is recorded.) The
walk is recorded in the frozen fixture's ``discovery`` block:
every candidate tried, in order, with pass/fail and the
exhibit number or the reason it failed. If no 6-K before
2026-11-05 passes the earnings test, nothing is written and
the script exits 1 — do not substitute another filing.

The exhibit is fetched live from EDGAR and frozen as
``examples/earnings-guidance-toyota-prior-2026-12-07.json``
with filing provenance, the same flattening as 13.3
(``toolkit.guidance.html_to_text`` + ``redact_contact_emails``
+ ``normalize_text``). The contact email goes into the SEC
User-Agent only; it is never written to any file.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_toyota_prior_guidance_19_2.py
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import fetch_earnings_guidance as fetch_13_3
from toolkit import edgar
from toolkit import guidance as guidance_mod

ROOT = Path(__file__).resolve().parent.parent
TOYOTA_FIXTURE = ROOT / "examples" / "real-toyota-2026-12-01.json"
CUTOFF = "2026-11-04"  # strictly before 2026-11-05
OUTPUT = (ROOT / "examples"
          / "earnings-guidance-toyota-prior-2026-12-07.json")
CIK = 1094517


def _walk_prior_earnings_6k(fixture_path, as_of, user_agent):
    """Walk Toyota 6-K candidates newest-first from the
    committed submissions recording, keeping the first whose
    filing text names a "results of operations" item
    (the §14.3 TM earnings test). Returns (walk, result)
    where ``walk`` is the ordered list of attempts
    (``filed``, ``accession``, ``document``, ``passed``,
    ``exhibit_number`` or ``reason``) and ``result`` is
    (filed, accession, document, exhibit_number) for the
    first passing candidate, or None when none passes."""
    walk = []
    result = None
    for filed, accession, document in fetch_13_3._filing_candidates(
            fixture_path, "6-K", (), as_of):
        filing_url = fetch_13_3._archive_url(CIK, accession,
                                             document)
        filing_html = edgar._get_text(filing_url,
                                      user_agent=user_agent)
        number = fetch_13_3._toyota_earnings_exhibit_number(
            filing_html)
        if number is not None:
            walk.append({
                "filed": filed, "accession": accession,
                "document": document, "passed": True,
                "exhibit_number": number,
                "reason": None})
            result = (filed, accession, document, number)
            break
        walk.append({
            "filed": filed, "accession": accession,
            "document": document, "passed": False,
            "exhibit_number": None,
            "reason": "filing names no 'results of operations' "
                      "item"})
    return walk, result


def main(argv=None):
    contact = os.environ.get("EDGAR_CONTACT_EMAIL", "").strip()
    if not contact or "@" not in contact:
        print("FAIL: set EDGAR_CONTACT_EMAIL to a contact email "
              "(goes into the SEC User-Agent only)")
        return 1
    user_agent = edgar.declared_user_agent(contact)
    walk, result = _walk_prior_earnings_6k(
        TOYOTA_FIXTURE, CUTOFF, user_agent)
    for attempt in walk:
        status = (f"PASS exhibit 99.{attempt['exhibit_number']}"
                  if attempt["passed"] else "FAIL")
        print(f"{attempt['filed']} {attempt['accession']} "
              f"{attempt['document']}: {status}"
              + ("" if attempt["passed"]
                 else f" — {attempt['reason']}"))
    if result is None:
        print("FAIL: no 6-K before 2026-11-05 passes the TM "
              "earnings test — revision UNKNOWN, nothing written")
        return 1
    filed, accession, document, exhibit_number = result
    exhibit_label = f"99.{exhibit_number}"
    filing_url = fetch_13_3._archive_url(CIK, accession, document)
    filing_html = edgar._get_text(filing_url,
                                  user_agent=user_agent)
    exhibit_doc, _number = fetch_13_3._find_toyota_exhibit(
        user_agent, CIK, accession, filing_html)
    exhibit_url = fetch_13_3._archive_url(CIK, accession,
                                          exhibit_doc)
    exhibit_html = edgar._get_text(exhibit_url,
                                   user_agent=user_agent)
    exhibit_text = guidance_mod.normalize_text(
        guidance_mod.redact_contact_emails(
            guidance_mod.html_to_text(exhibit_html)))
    record = {
        "ticker": "TM",
        "as_of": CUTOFF,
        "filing": {
            "form": "6-K",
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
    fetched = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    payload = {
        "as_of": "2026-12-07",
        "source": "EDGAR Archives (www.sec.gov), fetched "
                  f"{fetched}; exhibit plain text via "
                  "toolkit.guidance.html_to_text + normalize_text; "
                  "contact email addresses redacted at record time "
                  "([email redacted] — the secrets gate forbids "
                  "email addresses in the tree); spans are offsets "
                  "into the stored exhibit_text",
        "discovery": {
            "rule": "most recent Toyota 6-K filed before "
                    "2026-11-05 passing the §14.3 TM earnings "
                    "test (the filing's 'results of operations' "
                    "item numeral gives the exhibit number; "
                    "the accession index supplies the document); "
                    "walk newest-first from the committed "
                    "submissions recording "
                    "examples/real-toyota-2026-12-01.json; "
                    "first passing filing is the prior exhibit",
            "cutoff": CUTOFF,
            "walk": walk,
        },
        "filers": [record],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, indent=2, sort_keys=True)
                      + "\n", encoding="utf-8")
    n = len(parsed.get("figures", []))
    print(f"TM: 6-K {filed} exhibit {exhibit_label} "
          f"({exhibit_doc}, {len(exhibit_text)} chars) -> "
          f"{parsed['status']}"
          + (f", {n} figure(s)" if n else ""))
    print(f"wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
