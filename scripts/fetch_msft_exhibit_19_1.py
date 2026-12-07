"""Fetch MSFT's Q3 2026 earnings exhibit 99.1 live from EDGAR
and freeze it as a fixture — Round 19, PR 19.1 (protocol §19.1).

Target (fixed in the protocol, no substitution): MSFT's Q3 2026
earnings exhibit 99.1 — the exhibit behind its Q3 2026 title in
the frozen 30-title fixture
(``examples/exhibit-titles-2026-12-07.json``): filing accession
0001193125-26-436122, document msft-ex99_1.htm, filed
2026-10-28, 8-K, URL
https://www.sec.gov/Archives/edgar/data/789019/000119312526436122/msft-ex99_1.htm.
EDGAR reachability was verified from this VM on 7 Dec 2026
(HTTP 200 on the target URL). If the live fetch fails at build
time, the exhibit is UNKNOWN per the 17.3 precedent and the PR
is a documented failure — do not substitute another exhibit or
a cached copy from elsewhere. This script exits 1 without
writing anything if the fetch fails.

Flattening is the same as 13.3: ``toolkit.guidance.html_to_text``
+ ``redact_contact_emails`` + ``normalize_text``. The frozen
fixture carries filing provenance (accession, document,
exhibit, filed, url) and the 13.3 prose guidance parse
(``guidance_for_record`` — carried as context for the survey,
never a detector input). The survey never re-fetches: it reads
this frozen text.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_msft_exhibit_19_1.py [--output PATH]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 without writing anything if a fetch
fails.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import edgar
from toolkit import guidance as guidance_mod

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "examples" / "msft-exhibit-2026-12-07.json"

# Target exhibit — fixed by protocol §19.1, no substitution.
TICKER = "MSFT"
CIK = 789019
FORM = "8-K"
EXHIBIT = "99.1"
FILED = "2026-10-28"
ACCESSION = "0001193125-26-436122"
DOCUMENT = "msft-ex99_1.htm"
FILING_DOCUMENT = "msft-20261028.htm"
URL = ("https://www.sec.gov/Archives/edgar/data/789019/"
       "000119312526436122/msft-ex99_1.htm")
FILING_URL = ("https://www.sec.gov/Archives/edgar/data/789019/"
              "000119312526436122/msft-20261028.htm")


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
    try:
        exhibit_html = edgar._get_text(URL, user_agent=user_agent)
    except Exception as exc:  # noqa: BLE001 — fetch failure is
        # the documented-failure path: UNKNOWN, no substitute.
        print(f"FAIL: live fetch of {URL} failed: {exc}")
        return 1
    # Redact press/investor contact addresses at record time:
    # the secrets gate forbids email addresses in the tree (see
    # toolkit.guidance.redact_contact_emails). The contact block
    # carries no guidance figure, so the parse is unaffected —
    # and spans are offsets into this stored (redacted) text.
    exhibit_text = guidance_mod.normalize_text(
        guidance_mod.redact_contact_emails(
            guidance_mod.html_to_text(exhibit_html)))
    record = {
        "ticker": TICKER,
        "as_of": "2026-12-07",
        "filing": {
            "form": FORM,
            "exhibit": EXHIBIT,
            "filed": FILED,
            "accession_number": ACCESSION,
            "document": DOCUMENT,
            "url": URL,
            "filing_document": FILING_DOCUMENT,
            "filing_url": FILING_URL,
        },
        "exhibit_text": exhibit_text,
    }
    parsed = guidance_mod.guidance_for_record(record)
    record["guidance"] = parsed
    fetched = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    payload = {
        "as_of": "2026-12-07",
        "source": ("EDGAR Archives (www.sec.gov), fetched "
                   f"{fetched}; exhibit plain text via "
                   "toolkit.guidance.html_to_text + "
                   "redact_contact_emails + normalize_text; "
                   "contact email addresses redacted at record "
                   "time ([email redacted] — the secrets gate "
                   "forbids email addresses in the tree); spans "
                   "are offsets into the stored exhibit_text"),
        "filers": [record],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True)
                      + "\n", encoding="utf-8")
    n = len(parsed.get("figures", []))
    print(f"{TICKER}: {FORM} {FILED} exhibit {EXHIBIT} "
          f"({DOCUMENT}, {len(exhibit_text)} chars) -> "
          f"{parsed['status']}"
          + (f", {n} figure(s)" if n else ""))
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
