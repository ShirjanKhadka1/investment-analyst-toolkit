"""Fetch the most recent 10-K per wave-2 filer live from EDGAR
and freeze each MD&A section — Round 21, PR 21.1 (protocol
§21.1).

Targets (fixed selection rule — the walk, not the date): the MOST
RECENT 10-K as of the build date for each of NVDA, AMZN, GOOGL,
META, JPM, JNJ, XOM, PG. Discovery is mechanical: the filer's
submissions index (``https://data.sec.gov/submissions/CIK{cik}.json``)
gives the most recent 10-K accession; the primary document is
fetched from the EDGAR Archives. No older annual filing is read
if the most recent fails, and no other filing type is substituted.
If a live fetch fails at build time for a filer, that filer is
UNKNOWN per the 17.3 precedent and the survey continues over the
rest — no substitute filing, no cached copy from elsewhere. The
frozen fixture is the surveyed text — the survey never re-fetches.

The MD&A extraction is imported, not rewritten, from
``scripts/fetch_annual_mda_20_1.py`` (``extract_mda``,
``_most_recent``) — the same fixed 10-K markers, the same
section-heading occurrence rule with its occurrence audit, the
same 13.3 flattening (``html_to_text`` + ``redact_contact_emails``
+ ``normalize_text``), and the same 13.3 prose guidance parse
carried as context. The two 20.1 build-time findings therefore
carry over unchanged: (1) ``normalize_text`` does NOT map curly
apostrophes to straight, so the matcher maps U+2019/U+2018 at
search time only and the frozen text keeps the curly apostrophe;
(2) "first occurrence" is not the section — each marker occurs
several times (table of contents, cross-references) — so the
frozen section runs from the first SECTION-HEADING occurrence of
the start marker to the first section-heading occurrence of the
end marker after it. Any new build-time finding for a wave-2
filer is documented here and in that filer's fixture, never
silently fixed.

Build-time finding 3 (XOM CIK): the SEC tickers table
(``https://www.sec.gov/files/company_tickers.json``, read
2026-12-09) maps ticker XOM to CIK 2115436 ("ExxonMobil Holdings
Corp"), but that CIK files NO 10-K at all — its submissions index
holds only Form 4s, a 10-Q, 8-Ks and offering documents. The
10-K filer for XOM is CIK 34088 (EXXON MOBIL CORP; most recent
10-K filed 2026-02-18, accession 0000034088-26-000045,
xom-20251231.htm), verified live before the fetch. The fixed
target is the most recent 10-K for ticker XOM, so the target
below carries CIK 34088 with this reason recorded — a mechanical
``ticker_to_cik`` lookup would have made XOM UNKNOWN on a
filing that exists. (JNJ's tickers-table CIK is 200406, not the
200090 a stale memory would give — CIK 200090 has no
submissions index at all; verified live.)

Build-time finding 4 (JNJ's Item 7 title): JNJ does not use
the standard Item 7 title at all. Its heading reads
"Management's discussion and analysis of results of operations
and financial condition" (different word order, sentence case)
— so the fixed start marker is absent from the whole flattened
filing (0 occurrences) and JNJ is UNKNOWN with that exact
reason. The MD&A section exists under a title the fixed
markers do not name; the protocol names the standard title,
so the filer is not hand-filled under a rewritten marker.

Build-time finding 5 (the "." classifier vs punctuated
headings): the 20.1 classifier reads a marker occurrence
followed by "." as a cross-reference mention. PG and JPM both
punctuate the real section heading with a period — PG's Item 7
heading is followed by ". Forward-Looking Statements" (the
first subsection title) and JPM's Item 7A heading by ". Refer
to the Market Risk Management section ..." — so the fixed rule
reads both real headings as mentions and both filers land
UNKNOWN (PG: no heading occurrence of the start; JPM: a
heading start exists but no heading occurrence of the end
after it). The rule is NOT widened here: a "."-followed
occurrence is genuinely a cross-reference in the TOC and in
in-text mentions, and distinguishing a punctuated heading from
a punctuated mention needs a rule the protocol does not fix.
Documented here, in the fixtures, the eval and the model card
— the same discipline as 20.1's findings 1 and 2.

Build-time finding 6 (XOM: the frozen span is not the MD&A):
the fixed rule's first "heading" occurrence for XOM is an Item
1 cross-reference at offset 64769 — "Operating data ... are
contained in the Financial Section ... under the following:
'Management's Discussion and Analysis of Financial Condition
and Results of Operations: Business Results'" — classified as
a heading because ":" is not in the fixed non-heading set, so
the frozen span runs 64769-150740 and ends at the Part II
Item 7A heading. But XOM's real MD&A lives in the Financial
Section, which starts at offset 159394 — AFTER the frozen
end — and the whole filing carries only two occurrences of
the end marker (the TOC line and the Part II Item 7A
heading), so no end marker exists after the true MD&A start
at all. The frozen span therefore contains no MD&A
whatsoever: it is Item 1 (Business) through Item 7's
incorporation-by-reference line, and surveying it would
survey the wrong text. The freeze is REJECTED by the
mechanical verification in ``verify_frozen_span`` below: a
frozen span that contains a second heading occurrence of the
start marker strictly inside it has swallowed later document
structure (the first such occurrence here is at 67943, another
Item 1 cross-reference — "see '...: Environmental Matters'
in the Financial Section"; the span also swallows the Part II
Item 7 incorporation line at 150472), which proves the start
was not the section heading — the MD&A title occurs as a
section heading once per filing. XOM is therefore UNKNOWN
with that exact reason, not surveyed; widening the classifier
(e.g. adding ":") would not rescue it either, since no end
marker exists after the true start. Documented here, in the
fixture, the eval and the model card.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_annual_mda_21_1.py [--output-dir DIR]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 if any live fetch fails (fixtures for
the filers that did fetch are still written); exit 0 otherwise.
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
from toolkit import edgar
from toolkit import guidance as guidance_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-09"

# Fixed targets (protocol §21.1): most recent 10-K as of the
# build date, per filer. The form is fixed; the accession /
# filed date / document come from the submissions index at run
# time (mechanical discovery, no substitution). XOM carries CIK
# 34088, not the tickers-table 2115436 — see the module
# docstring, finding 3.
TARGETS = (
    {"ticker": "NVDA", "cik": 1045810, "form": "10-K"},
    {"ticker": "AMZN", "cik": 1018724, "form": "10-K"},
    {"ticker": "GOOGL", "cik": 1652044, "form": "10-K"},
    {"ticker": "META", "cik": 1326801, "form": "10-K"},
    {"ticker": "JPM", "cik": 19617, "form": "10-K"},
    {"ticker": "JNJ", "cik": 200406, "form": "10-K"},
    {"ticker": "XOM", "cik": 34088, "form": "10-K"},
    {"ticker": "PG", "cik": 80424, "form": "10-K"},
)


def verify_frozen_span(mda_text, mda_record):
    """Reject a frozen span that swallowed later structure.

    The MD&A title occurs as a section heading once per filing.
    If the frozen span contains a SECOND heading occurrence of
    the start marker strictly inside it (after the chosen start,
    before the chosen end), the span started too early — at a
    cross-reference, not the section heading — and ran through
    later document structure. The freeze is rejected: the filer
    is UNKNOWN with the exact reason (finding 6: XOM's span
    64769-150740 contains a second heading occurrence at 67943
    and ends before the Financial Section, so it holds no MD&A
    at all). Returns (mda_text_or_None, mda_record).
    """
    if mda_record["status"] != "frozen":
        return mda_text, mda_record
    start_span = mda_record["start_span"]
    end_span = mda_record["end_span"]
    inner = [o for o in mda_record["start_occurrences"]
             if o["classification"] == "heading"
             and o["span_start"] > start_span[0]
             and o["span_start"] < end_span[0]]
    if not inner:
        return mda_text, mda_record
    second = inner[0]
    reason = (
        "frozen span rejected: it contains a second heading "
        "occurrence of the start marker strictly inside it "
        f"(at offset {second['span_start']}), so the frozen span "
        f"({start_span[0]}-{end_span[0]}) started at a "
        "cross-reference, not the MD&A section heading, and "
        "swallowed later document structure — the frozen text is "
        "not the MD&A section, so no MD&A is frozen for this "
        "filer")
    mda_record.update({"status": "unknown", "reason": reason,
                       "mda_chars": 0})
    return None, mda_record


def fetch_filer(target, user_agent):
    """Fetch one filer's most recent 10-K and extract its MD&A.
    Returns (record, error_or_None)."""
    ticker, cik, form = (target["ticker"], target["cik"],
                         target["form"])
    submissions = edgar.fetch_submissions(cik, user_agent=user_agent)
    filing = fetch_20_1._most_recent(submissions, form)
    if filing is None:
        return None, (f"{ticker}: no {form} in the submissions "
                      "index")
    accession_nodash = filing["accession_number"].replace("-", "")
    url = (f"https://www.sec.gov/Archives/edgar/data/{cik}/"
           f"{accession_nodash}/{filing['document']}")
    html = edgar._get_text(url, user_agent=user_agent)
    text = guidance_mod.normalize_text(
        guidance_mod.redact_contact_emails(
            guidance_mod.html_to_text(html)))
    mda_text, mda_record = fetch_20_1.extract_mda(text, form)
    mda_text, mda_record = verify_frozen_span(mda_text, mda_record)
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
