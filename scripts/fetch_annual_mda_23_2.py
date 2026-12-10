"""Re-freeze the JPM and PG MD&A sections with the fixed
heading-occurrence classifier — Round 23, PR 23.2 (protocol
§23.2).

The 21.1 survey left JPM and PG UNKNOWN for the same
mechanical defect: the real section heading is punctuated
with a period, which the 20.1 classifier reads as a
cross-reference mention. Round 23.2 fixes the classifier in
``scripts/fetch_annual_mda_20_1.py`` (finding 7: a
heading-terminating "." or closing quote U+201D is looked
past, and the occurrence is a heading iff what follows the
punctuation is body prose) and re-freezes these two filers
only, from the SAME filings the 21.1 fixtures froze — the
accession numbers are verified here against the 21.1
fixtures before any file is written, and a different
document STOPS the run (exit 1, no fixture written for
that filer): JPM 0001628280-26-008131, PG
0000080424-26-000103. No other filer is re-frozen; the
existing 2026-12-09 fixtures are untouched — the new
fixtures are dated 2026-12-10 and ADD to the tree.

The extraction is imported, not rewritten: ``extract_mda``
from ``scripts/fetch_annual_mda_20_1.py`` (the fixed
classifier) and ``verify_frozen_span`` from
``scripts/fetch_annual_mda_21_1.py`` (the mechanical
rejection of a span that swallowed later structure). The
flattening is the same 13.3 pipeline, and the 13.3 prose
guidance parse is carried as context, never a detector
input.

Diagnosis outcome (recorded live 2026-12-10, before the
fix was written — see finding 7 in
``fetch_annual_mda_20_1.py``): PG converts — its Item 7
heading (span 112688-112773, followed by
". Forward-Looking Statements Certain statements in this
report, ...") and its Item 7A entry (span 204568-204626,
followed by ". The information required by this item is
incorporated by reference to the section entitled Other
Information in the MD&A ...") are genuine punctuated
headings, so PG freezes 112688-204568 (91,880 chars). JPM
does NOT convert: its supposed start heading (span
243110-243195) is an Item 1 cross-reference sentence and
the real MD&A heading is absent from the flattened text
(the MD&A body opens on page 46 with "EXECUTIVE OVERVIEW",
no Item 7 title line), so the fixed rule's freeze attempt
(243110-397253) is rejected by ``verify_frozen_span`` (a
second heading occurrence of the start marker, at 396856,
strictly inside the span) and JPM stays UNKNOWN with that
corrected reason. MSFT stays UNKNOWN (its end-marker
occurrence followed by "\\u201d" is followed by "(Part II,
Item 7A of this Form 10-K)" — a citation, not a heading).

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_annual_mda_23_2.py [--output-dir DIR]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 if a live fetch fails or an
accession does not match the 21.1 fixture (fixtures for the
filers that did freeze are still written); exit 0 otherwise.
A filer UNKNOWN by markers still gets its fixture written.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import fetch_annual_mda_20_1 as fetch_20_1
from scripts import fetch_annual_mda_21_1 as fetch_21_1
from toolkit import edgar
from toolkit import guidance as guidance_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-10"

# Fixed targets (protocol §23.2): the same two wave-2 filers
# the 21.1 survey left UNKNOWN on the punctuated-heading
# defect, and the SAME filings — the accession numbers below
# are the 21.1 fixtures' accessions, verified live before
# any fixture is written.
TARGETS = (
    {"ticker": "JPM", "cik": 19617, "form": "10-K",
     "accession_number": "0001628280-26-008131"},
    {"ticker": "PG", "cik": 80424, "form": "10-K",
     "accession_number": "0000080424-26-000103"},
)


def fetch_filer(target, user_agent):
    """Fetch one filer's most recent 10-K and extract its
    MD&A with the fixed classifier. Returns (record,
    error_or_None). An accession mismatch is an error: a
    different document stops the run for that filer."""
    ticker, cik, form = (target["ticker"], target["cik"],
                         target["form"])
    submissions = edgar.fetch_submissions(cik, user_agent=user_agent)
    filing = fetch_20_1._most_recent(submissions, form)
    if filing is None:
        return None, (f"{ticker}: no {form} in the submissions "
                      "index")
    if filing["accession_number"] != target["accession_number"]:
        return None, (
            f"{ticker}: most recent {form} is "
            f"{filing['accession_number']}, not the 21.1 "
            f"fixture's {target['accession_number']} — a "
            "different document appeared; STOP, no fixture "
            "written")
    accession_nodash = filing["accession_number"].replace("-", "")
    url = (f"https://www.sec.gov/Archives/edgar/data/{cik}/"
           f"{accession_nodash}/{filing['document']}")
    html = edgar._get_text(url, user_agent=user_agent)
    text = guidance_mod.normalize_text(
        guidance_mod.redact_contact_emails(
            guidance_mod.html_to_text(html)))
    mda_text, mda_record = fetch_20_1.extract_mda(text, form)
    mda_text, mda_record = fetch_21_1.verify_frozen_span(
        mda_text, mda_record)
    filing_record = {
        "form": form,
        "accession_number": filing["accession_number"],
        "document": filing["document"],
        "filed": filing["filed"],
        "url": url,
    }
    record = {
        "ticker": ticker,
        "as_of": AS_OF,
        "filing": filing_record,
        "mda": mda_record,
        "mda_text": mda_text,
        "guidance": (guidance_mod.guidance_for_record(
            {"exhibit_text": mda_text, "filing": filing_record})
            if mda_text is not None else None),
    }
    return record, None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=None,
                        help="directory for the frozen fixtures "
                        "(default: examples/)")
    args = parser.parse_args(argv)
    contact = os.environ.get("EDGAR_CONTACT_EMAIL", "").strip()
    if not contact or "@" not in contact:
        print("FAIL: set EDGAR_CONTACT_EMAIL to a contact email "
              "(goes into the SEC User-Agent only)")
        return 1
    user_agent = edgar.declared_user_agent(contact)
    out_dir = (Path(args.output_dir) if args.output_dir
               else ROOT / "examples")
    out_dir.mkdir(parents=True, exist_ok=True)
    fetched = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    failures = []
    for target in TARGETS:
        ticker = target["ticker"]
        try:
            record, error = fetch_filer(target, user_agent)
        except Exception as exc:  # noqa: BLE001 — fetch failure
            # is the documented-failure path: UNKNOWN, no
            # substitute, survey continues over the rest.
            print(f"FAIL: live fetch for {ticker} failed: {exc}")
            failures.append(ticker)
            continue
        if error is not None:
            print(f"FAIL: {error}")
            failures.append(ticker)
            continue
        output = (out_dir / f"annual-mda-{ticker.lower()}-"
                  f"{AS_OF}.json")
        payload = {
            "as_of": AS_OF,
            "source": ("EDGAR Archives (www.sec.gov), fetched "
                       f"{fetched}; most recent "
                       f"{target['form']} per the submissions "
                       "index; MD&A section only, plain text via "
                       "toolkit.guidance.html_to_text + "
                       "redact_contact_emails + normalize_text; "
                       "contact email addresses redacted at record "
                       "time ([email redacted] — the secrets gate "
                       "forbids email addresses in the tree); spans "
                       "are offsets into the stored mda_text"),
            "filers": [record],
        }
        output.write_text(json.dumps(payload, indent=2, sort_keys=True)
                          + "\n", encoding="utf-8")
        mda = record["mda"]
        if mda["status"] == "frozen":
            print(f"{ticker}: {target['form']} "
                  f"{record['filing']['filed']} "
                  f"({record['filing']['accession_number']}, "
                  f"{record['filing']['document']}) -> MD&A frozen, "
                  f"{mda['mda_chars']} chars, "
                  f"{len(record['guidance'].get('figures', []))} "
                  f"prose guidance figure(s)")
        else:
            print(f"{ticker}: {target['form']} "
                  f"{record['filing']['filed']} "
                  f"({record['filing']['accession_number']}, "
                  f"{record['filing']['document']}) -> UNKNOWN: "
                  f"{mda['reason']}")
        print(f"  wrote {output}")
    if failures:
        print(f"FAIL: live fetch failed for: "
              f"{', '.join(failures)} (no fixture written for "
              "those filers; the survey records them UNKNOWN)")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
