"""Freeze the Netflix (NFLX) MD&A section — Round 26, PR 26.2
(protocol §26.2).

The figure channel's honest headroom on the 40-chunk baseline
is exhausted (25.1). The next gain is a NEW exhibit, not a new
chunk count and not a wider rule. The filer is named in the
protocol BEFORE any inspection of its MD&A content: Netflix,
Inc. (NFLX) — a large-cap filer with a single-segment
narrative MD&A, not yet surveyed, whose 10-K is freely
available on EDGAR. The single-segment point is the
methodological reason: one continuous MD&A narrative, not
split by segment. Pre-registration is provable: the protocol
commit predates this script.

Filing: the most recent 10-K per the EDGAR submissions index,
fetched at build time (same pattern as the NVDA fixture: the
source note records EDGAR Archives, the fetch date, and "most
recent 10-K per the submissions index"). No accession is
pinned — there is no earlier NFLX fixture to match; a
different document appearing later is a new build's problem,
not this freeze's.

Freeze procedure (same as 24.2, pre-registered): the flattened
classifier first; if it fails, the HTML reader (provenance
method, ``toolkit/html_headings.py``); if both fail, NFLX is
UNKNOWN with the reason recorded. No Item 8 substitution. No
filer substitution after the fact — a substitution would be
outcome-tuning. A span is frozen ONLY if
``verify_frozen_span`` passes for it. A span the verifier
rejects is NOT frozen — the filer stays UNKNOWN with the
reason recorded.

The diagnosis (start/end markers, offsets, which method froze
the span) is recorded in the fixture's ``mda.html`` field
BEFORE the freeze is used — the survey and the body read read
the frozen fixture, never the live filing.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_annual_mda_26_2.py [--output-dir DIR]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 if the live fetch fails; exit 0
otherwise. A filer UNKNOWN by markers still gets its fixture
written.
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
from scripts import fetch_annual_mda_24_2 as fetch_24_2
from toolkit import edgar
from toolkit import guidance as guidance_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-11"

# Fixed target (protocol §26.2): Netflix, Inc., named in the
# protocol before any inspection of its MD&A content.
TARGET = {"ticker": "NFLX", "cik": 1065280, "form": "10-K"}


def _html_occurrence(text, heading, source_note):
    """An ``mda_record`` occurrence entry for an HTML-structure
    heading, in the flattened classifier's shape, so
    ``verify_frozen_span`` can check it."""
    flat_span = heading["flat_span"]
    return {
        "span_start": flat_span[0],
        "span_end": flat_span[1],
        "matched": text[flat_span[0]:flat_span[1]],
        "classification": "heading",
        "reason": source_note,
        "source": "html_structure",
        "html_block": {
            "tag": heading["block_tag"],
            "id": heading["block_id"],
            "block_index": heading["block_index"],
            "html_offset": heading["html_offset"],
            "block_text": heading["block_text"],
        },
    }


def freeze_from_html(text, mda_record, html):
    """Complete NFLX's freeze with the HTML-structure reader.

    The flattened classifier failed (no start heading, no end
    heading after the start, or the verifier rejected its
    span). The HTML reader locates BOTH markers in HTML
    structure (``fetch_24_2.locate_html_heading`` — provenance
    mapping, never text alone) and the span is built from
    them: the start heading's flat span to the end heading's
    flat span. Either marker missing in HTML leaves the filer
    UNKNOWN with the reason recorded; an end heading at or
    before the start does the same. A span is frozen ONLY if
    ``verify_frozen_span`` passes for it. Returns
    (mda_text_or_None, mda_record, html_diagnosis).
    """
    start_marker = fetch_20_1.MARKERS["10-K"][0]
    end_marker = fetch_20_1.MARKERS["10-K"][1]
    start_heading, start_diagnosis = fetch_24_2.locate_html_heading(
        html, text, start_marker)
    end_heading, end_diagnosis = fetch_24_2.locate_html_heading(
        html, text, end_marker)
    html_diagnosis = {
        "start": {
            "source": "html_structure",
            "diagnosis": start_diagnosis,
            "heading": start_heading,
        },
        "end": {
            "source": "html_structure",
            "diagnosis": end_diagnosis,
            "heading": end_heading,
        },
    }
    flat_reason = mda_record.get("reason", "")
    if start_heading is None:
        mda_record["html"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                "HTML structure: the Item 7 start marker has "
                "no section-heading occurrence in the HTML "
                "structure either (flattened classifier: "
                f"{flat_reason}); no span is frozen and no "
                "Item 8 substitution is made (not "
                "pre-registered); the filer stays UNKNOWN"),
            "mda_chars": 0,
        })
        return None, mda_record, html_diagnosis
    if end_heading is None:
        mda_record["html"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                "HTML structure: the Item 7 start heading IS "
                "located in the HTML structure "
                f"(flat {start_heading['flat_span'][0]}-"
                f"{start_heading['flat_span'][1]}) but the "
                "Item 7A end marker has no section-heading "
                "occurrence after it in any representation "
                f"(flattened classifier: {flat_reason}); no "
                "end boundary exists for a frozen span — no "
                "span is frozen and no Item 8 substitution "
                "is made (not pre-registered); the filer "
                "stays UNKNOWN"),
            "mda_chars": 0,
        })
        return None, mda_record, html_diagnosis
    start_span = start_heading["flat_span"]
    end_span = end_heading["flat_span"]
    if end_span[0] <= start_span[0]:
        mda_record["html"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                "HTML structure: the Item 7A end heading "
                f"(flat {end_span[0]}-{end_span[1]}) lies at "
                "or before the Item 7 start heading "
                f"(flat {start_span[0]}-{start_span[1]}), so "
                "no span is frozen and no Item 8 substitution "
                "is made (not pre-registered); the filer "
                "stays UNKNOWN"),
            "mda_chars": 0,
        })
        return None, mda_record, html_diagnosis
    start_note = (
        "HTML structure: "
        f"<{start_heading['block_tag']} id="
        f"\"{start_heading['block_id']}\"> heading block; "
        "flat span by HTML position (provenance), verified "
        "against the block text")
    end_note = (
        "HTML structure: "
        f"<{end_heading['block_tag']} id="
        f"\"{end_heading['block_id']}\"> heading block; "
        "flat span by HTML position (provenance), verified "
        "against the block text")
    mda_record["start_occurrences"].append(
        _html_occurrence(text, start_heading, start_note))
    mda_record["end_occurrences"].append(
        _html_occurrence(text, end_heading, end_note))
    mda_record.update({
        "status": "frozen",
        "reason": ("MD&A section frozen: from the Item 7 "
                   "heading (HTML structure: "
                   f"<{start_heading['block_tag']} id="
                   f"\"{start_heading['block_id']}\">) to the "
                   "Item 7A heading (HTML structure: "
                   f"<{end_heading['block_tag']} id="
                   f"\"{end_heading['block_id']}\">)"),
        "start_span": [start_span[0], start_span[1]],
        "end_span": [end_span[0], end_span[1]],
        "start_marker_matched": text[start_span[0]:start_span[1]],
        "end_marker_matched": text[end_span[0]:end_span[1]],
        "mda_chars": end_span[0] - start_span[0],
        "html": html_diagnosis,
    })
    mda_text = text[start_span[0]:end_span[0]]
    mda_text, mda_record = fetch_21_1.verify_frozen_span(
        mda_text, mda_record)
    return mda_text, mda_record, html_diagnosis


def fetch_filer(target, user_agent):
    """Fetch NFLX's most recent 10-K and extract its MD&A with
    the flattened classifier first, then the HTML-structure
    reader. Returns (record, error_or_None)."""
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
    mda_text, mda_record = fetch_21_1.verify_frozen_span(
        mda_text, mda_record)
    method = "flattened classifier"
    if mda_record["status"] != "frozen":
        mda_text, mda_record, _ = freeze_from_html(
            text, mda_record, html)
        method = ("html_structure" if mda_record["status"]
                  == "frozen" else "unknown")
    mda_record["freeze_method"] = method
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
    try:
        record, error = fetch_filer(TARGET, user_agent)
    except Exception as exc:  # noqa: BLE001 — fetch failure
        # is the documented-failure path: UNKNOWN, no
        # substitute, survey continues over the rest.
        print(f"FAIL: live fetch for NFLX failed: {exc}")
        return 1
    if error is not None:
        print(f"FAIL: {error}")
        return 1
    output = (out_dir / f"annual-mda-nflx-{AS_OF}.json")
    payload = {
        "as_of": AS_OF,
        "source": ("EDGAR Archives (www.sec.gov), fetched "
                   f"{fetched}; most recent "
                   f"{TARGET['form']} per the submissions "
                   "index; MD&A section only, plain text via "
                   "toolkit.guidance.html_to_text + "
                   "redact_contact_emails + normalize_text; "
                   "headings located by the flattened "
                   "classifier first, then in HTML structure "
                   "via toolkit.html_headings (stdlib "
                   "html.parser; inline tags joined without "
                   "separator) and mapped to flattened-text "
                   "offsets by whitespace-insensitive search; "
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
        print(f"NFLX: {TARGET['form']} "
              f"{record['filing']['filed']} "
              f"({record['filing']['accession_number']}, "
              f"{record['filing']['document']}) -> MD&A frozen, "
              f"{mda['mda_chars']} chars, "
              f"{len(record['guidance'].get('figures', []))} "
              f"prose guidance figure(s), "
              f"method: {mda.get('freeze_method')}")
    else:
        print(f"NFLX: {TARGET['form']} "
              f"{record['filing']['filed']} "
              f"({record['filing']['accession_number']}, "
              f"{record['filing']['document']}) -> UNKNOWN: "
              f"{mda['reason']}")
    print(f"  wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
