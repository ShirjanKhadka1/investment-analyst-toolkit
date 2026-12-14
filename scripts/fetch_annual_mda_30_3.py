"""Attempt the Sony (SONY) exhibit under the established
freeze rules — Round 30, PR 30.3 (protocol §30.3).

Sony Group Corporation (SONY) was named in §28.1's
fallback and again in §29.1's, and remains uninspected:
no Sony filing has been fetched, frozen, or surveyed
under any round. §29.1's R3W converted HMC (the ASML
negative control holds) and HMC surveyed NEGATIVE, so
guidance remains Toyota-only across 10 surveyed filers
with 4 UNKNOWN (ASML, JNJ, JPM, XOM). This item attempts
Sony — a foreign private issuer filing on Form 20-F —
under the now-established rules, unchanged: the
flattened classifier first, HTML structure second, the
heading-plus-subsection-label path with R3W third
(R1/R2/R4/R5/R6 and the R3W constants 3 blocks / 5 words
/ 100 words / 50–2 exactly as registered in §29.1;
nothing re-tuned for Sony). No substitute filer may be
chosen after inspection.

Procedure (pre-registered, protocol §30.3): resolve
ticker, CIK, and form from the EDGAR submissions index
only (the ticker table maps SONY to its CIK; the
submissions index names the most recent annual filing);
record the accession number. If no EDGAR annual filing
can be resolved for Sony, the item records the
documented non-attempt with the resolution evidence and
stops. Freeze the MD&A-equivalent section (Item 5,
Operating and Financial Review and Prospects) by the
established procedure; every candidate's measured values
are recorded. If the freeze fails, Sony is UNKNOWN with
the complete mechanical reason published in its fixture
(which rule rejected, with measurements) — a valid
documented outcome. No Item 8 or financial-statements
substitution. The EDGAR contact email appears in no
committed file.

Implementation shape: this successor reuses the §29.1
machinery verbatim — the successor classifier
(``fetch_annual_mda_29_1.classify_html_occurrence_29_1``),
R3W (``evaluate_r3w``), the label-rule evaluation
(``evaluate_label_candidate_29_1``), the heading locator
(``locate_html_heading_29_1``), R4 (the unchanged
``verify_frozen_span`` from ``fetch_annual_mda_21_1``),
and the unchanged R5 span constants — so no constant
can drift. Only the target, the resolution step, and
the recorded provenance are new.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_annual_mda_30_3.py [--output-dir DIR]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 if the live fetch fails or no
annual filing resolves; exit 0 otherwise. A filer UNKNOWN by
markers still gets its fixture written.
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
from scripts import fetch_annual_mda_27_2 as fetch_27_2
from scripts import fetch_annual_mda_29_1 as fetch_29_1
from toolkit import edgar
from toolkit import guidance as guidance_mod
from toolkit import html_headings as html_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-14"

# Fixed target (protocol §30.3): Sony Group Corporation
# (SONY), named before any inspection. The CIK is
# resolved live from the EDGAR ticker table and the
# annual filing from the submissions index; nothing
# about the filing is assumed in advance beyond the
# expected form (20-F, foreign private issuer).
TICKER = "SONY"
EXPECTED_FORM = "20-F"

# Item labels per form, for the recorded reasons.
_ITEM_LABELS = {
    "20-F": ("Item 5", "Item 6"),
    "10-K": ("Item 7", "Item 7A"),
}

# The pre-registered constants, reused from §29.1
# unchanged (protocol §30.3 step 2).
WINDOW_MAX_BLOCKS = fetch_29_1.WINDOW_MAX_BLOCKS
FRAGMENT_MIN_WORDS = fetch_29_1.FRAGMENT_MIN_WORDS
WINDOW_MIN_TOTAL_WORDS = fetch_29_1.WINDOW_MIN_TOTAL_WORDS
NARRATIVE_MIN_WORDS = fetch_29_1.NARRATIVE_MIN_WORDS
NARRATIVE_MIN_TERMINATORS = fetch_29_1.NARRATIVE_MIN_TERMINATORS
SPAN_MIN_CHARS = fetch_29_1.SPAN_MIN_CHARS
SPAN_MIN_NARRATIVE_BLOCKS = fetch_29_1.SPAN_MIN_NARRATIVE_BLOCKS


def resolve_sony(user_agent):
    """Resolve ticker, CIK, and the most recent annual
    filing from EDGAR only.

    The ticker table maps SONY to its CIK; the
    submissions index names the most recent Form 20-F.
    Returns (resolution, error_or_None). The resolution
    record carries the evidence either way, so a
    non-attempt is documented, never silent.
    """
    resolution = {
        "ticker": TICKER,
        "expected_form": EXPECTED_FORM,
        "source": ("EDGAR ticker table "
                   "(www.sec.gov/files/company_tickers.json) "
                   "and submissions index "
                   "(data.sec.gov/submissions)"),
    }
    try:
        cik = edgar.ticker_to_cik(TICKER, user_agent=user_agent)
    except Exception as exc:  # noqa: BLE001 — resolution
        # failure is the documented non-attempt path.
        resolution["cik"] = None
        resolution["error"] = f"ticker resolution failed: {exc}"
        return resolution, resolution["error"]
    resolution["cik"] = cik
    try:
        submissions = edgar.fetch_submissions(
            cik, user_agent=user_agent)
    except Exception as exc:  # noqa: BLE001
        resolution["error"] = f"submissions fetch failed: {exc}"
        return resolution, resolution["error"]
    resolution["registrant_name"] = submissions.get("name")
    resolution["tickers"] = submissions.get("tickers")
    filing = fetch_20_1._most_recent(submissions, EXPECTED_FORM)
    if filing is None:
        resolution["filing"] = None
        resolution["error"] = (
            f"no {EXPECTED_FORM} in the submissions index "
            f"for CIK {cik}")
        return resolution, resolution["error"]
    resolution["filing"] = filing
    resolution["error"] = None
    return resolution, None


def _html_occurrence_30_3(text, heading, source_note):
    """An ``mda_record`` occurrence entry for a 30.3 HTML
    heading, in the flattened classifier's shape, so
    ``verify_frozen_span`` (R4) can check it."""
    flat_span = heading["flat_span"]
    return {
        "span_start": flat_span[0],
        "span_end": flat_span[1],
        "matched": text[flat_span[0]:flat_span[1]],
        "classification": "heading",
        "reason": source_note,
        "source": "html_structure_30_3",
        "via_label_rule": heading["via_label_rule"],
        "label_rule": heading["label_rule"],
        "html_block": {
            "tag": heading["block_tag"],
            "id": heading["block_id"],
            "block_index": heading["block_index"],
            "html_offset": heading["html_offset"],
            "block_text": heading["block_text"],
        },
    }


def freeze_from_html_30_3(text, mda_record, html, form="20-F"):
    """Complete a freeze with the §29.1 windowed
    heading-plus-label path, recorded under §30.3.

    Runs only after the flattened classifier and the
    24.2 HTML reader both failed to freeze. Both markers
    are located with the 29.1 successor classifier
    (``locate_html_heading_29_1``, reused verbatim); the
    span then faces R4 (the unchanged
    ``verify_frozen_span``) and R5 (span >= 5000
    flattened chars and >= 20 narrative blocks between
    the headings; enforced when either heading came via
    the label rule, measured and recorded either way).
    A span R4 or R5 rejects is NOT frozen — Sony stays
    UNKNOWN with the measured reason. Returns
    (mda_text_or_None, mda_record, html_diagnosis).
    """
    start_marker = fetch_20_1.MARKERS[form][0]
    end_marker = fetch_20_1.MARKERS[form][1]
    start_label, end_label = _ITEM_LABELS[form]
    start_heading, start_diagnosis = (
        fetch_29_1.locate_html_heading_29_1(
            html, text, start_marker, other_marker=end_marker))
    end_heading, end_diagnosis = (
        fetch_29_1.locate_html_heading_29_1(
            html, text, end_marker, other_marker=start_marker))
    html_diagnosis = {
        "start": {
            "source": "html_structure_30_3",
            "diagnosis": start_diagnosis,
            "heading": start_heading,
        },
        "end": {
            "source": "html_structure_30_3",
            "diagnosis": end_diagnosis,
            "heading": end_heading,
        },
    }
    mda_record["label_rule"] = {
        "start": fetch_29_1._label_rule_summary(start_diagnosis),
        "end": fetch_29_1._label_rule_summary(end_diagnosis),
        "r4": None,
        "r5": None,
    }
    flat_reason = mda_record.get("reason", "")
    rule_name = ("Heading-plus-subsection-label rule with "
                 "windowed R3 (29.1 machinery, applied "
                 "under 30.3)")
    if start_heading is None:
        mda_record["html_30_3"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                f"{rule_name}: "
                f"the {start_label} start marker has no "
                "section-heading occurrence under the "
                "successor classifier either (flattened "
                f"classifier: {flat_reason}); start "
                f"label-rule candidates: "
                f"{mda_record['label_rule']['start']}; no "
                "span is frozen and no Item 8 substitution "
                "is made (not pre-registered); the filer "
                "stays UNKNOWN"),
            "mda_chars": 0,
        })
        return None, mda_record, html_diagnosis
    if end_heading is None:
        mda_record["html_30_3"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                f"{rule_name}: "
                f"the {start_label} start heading IS located "
                f"(flat {start_heading['flat_span'][0]}-"
                f"{start_heading['flat_span'][1]}) but the "
                f"{end_label} end marker has no "
                "section-heading occurrence after it under "
                "the successor classifier either (flattened "
                f"classifier: {flat_reason}); end "
                f"label-rule candidates: "
                f"{mda_record['label_rule']['end']}; no end "
                "boundary exists for a frozen span — no "
                "span is frozen and no Item 8 substitution "
                "is made (not pre-registered); the filer "
                "stays UNKNOWN"),
            "mda_chars": 0,
        })
        return None, mda_record, html_diagnosis
    start_span = start_heading["flat_span"]
    end_span = end_heading["flat_span"]
    if end_span[0] <= start_span[0]:
        mda_record["html_30_3"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                f"{rule_name}: "
                f"the {end_label} end heading "
                f"(flat {end_span[0]}-{end_span[1]}) lies at "
                f"or before the {start_label} start heading "
                f"(flat {start_span[0]}-{start_span[1]}), so "
                "no span is frozen and no Item 8 substitution "
                "is made (not pre-registered); the filer "
                "stays UNKNOWN"),
            "mda_chars": 0,
        })
        return None, mda_record, html_diagnosis

    def _note(heading, label):
        via = (" via the heading-plus-subsection-label "
               "rule with windowed R3 (R1/R2/R3W/R6 hold)"
               if heading["via_label_rule"] else "")
        return (
            f"HTML structure (30.3): <{heading['block_tag']} "
            f"id=\"{heading['block_id']}\"> {label} heading "
            f"block{via}; flat span by HTML position "
            "(provenance), verified against the block text")

    mda_record["start_occurrences"].append(
        _html_occurrence_30_3(
            text, start_heading, _note(start_heading, start_label)))
    mda_record["end_occurrences"].append(
        _html_occurrence_30_3(
            text, end_heading, _note(end_heading, end_label)))
    via_label = (start_heading["via_label_rule"]
                 or end_heading["via_label_rule"])
    mda_record.update({
        "status": "frozen",
        "reason": (f"MD&A section frozen: from the "
                   f"{start_label} heading (HTML structure "
                   f"30.3: <{start_heading['block_tag']} id="
                   f"\"{start_heading['block_id']}\">"
                   f"{' via the label rule' if start_heading['via_label_rule'] else ''}) "
                   f"to the {end_label} heading (HTML "
                   f"structure 30.3: "
                   f"<{end_heading['block_tag']} id="
                   f"\"{end_heading['block_id']}\">"
                   f"{' via the label rule' if end_heading['via_label_rule'] else ''})"),
        "start_span": [start_span[0], start_span[1]],
        "end_span": [end_span[0], end_span[1]],
        "start_marker_matched": text[start_span[0]:start_span[1]],
        "end_marker_matched": text[end_span[0]:end_span[1]],
        "mda_chars": end_span[0] - start_span[0],
        "html_30_3": html_diagnosis,
    })
    mda_text = text[start_span[0]:end_span[0]]
    # R4: the unchanged verifier — no second heading
    # occurrence of the start marker strictly inside.
    mda_text, mda_record = fetch_21_1.verify_frozen_span(
        mda_text, mda_record)
    mda_record["label_rule"]["r4"] = {
        "passed": mda_record["status"] == "frozen",
        "verifier": "fetch_annual_mda_21_1.verify_frozen_span "
                    "(unchanged)",
    }
    if mda_record["status"] != "frozen":
        mda_record["reason"] = (
            f"{rule_name}: "
            "R4 rejected the candidate span — "
            + mda_record["reason"])
        return None, mda_record, html_diagnosis
    # R5: reads as narrative proper — span >= 5000
    # flattened chars and >= 20 narrative blocks between
    # the chosen start and end headings. Measured always;
    # enforced when either heading came via the label
    # rule (the label path's span).
    blocks = html_mod.parse_html_blocks(html)
    between = blocks[start_heading["block_index"] + 1:
                     end_heading["block_index"]]
    n_narrative = sum(1 for b in between
                      if fetch_29_1._is_narrative_block(b))
    span_chars = end_span[0] - start_span[0]
    r5_passed = (span_chars >= SPAN_MIN_CHARS
                 and n_narrative >= SPAN_MIN_NARRATIVE_BLOCKS)
    mda_record["label_rule"]["r5"] = {
        "passed": r5_passed,
        "enforced": via_label,
        "span_chars": span_chars,
        "min_span_chars": SPAN_MIN_CHARS,
        "n_narrative_blocks": n_narrative,
        "min_narrative_blocks": SPAN_MIN_NARRATIVE_BLOCKS,
        "n_blocks_between": len(between),
    }
    if via_label and not r5_passed:
        mda_record.update({
            "status": "unknown",
            "reason": (
                f"{rule_name}: "
                "R5 rejected the candidate span — the span "
                f"is {span_chars} flattened chars (minimum "
                f"{SPAN_MIN_CHARS}) with {n_narrative} "
                f"narrative blocks between the headings "
                f"(minimum {SPAN_MIN_NARRATIVE_BLOCKS}), so "
                "it does not read as narrative proper; no "
                "span is frozen and no Item 8 substitution "
                "is made (not pre-registered); the filer "
                "stays UNKNOWN"),
            "mda_chars": 0,
        })
        return None, mda_record, html_diagnosis
    return mda_text, mda_record, html_diagnosis


def fetch_sony(user_agent):
    """Resolve Sony from EDGAR, fetch its most recent
    annual filing, and extract its Item 5 section:
    flattened first, HTML second, the windowed
    heading-plus-label path third. Returns (record,
    error_or_None). On a resolution failure the record
    is None and the error carries the documented
    non-attempt evidence."""
    resolution, error = resolve_sony(user_agent)
    if error is not None:
        return None, (f"{TICKER}: documented non-attempt — "
                      f"{error} (resolution evidence: "
                      f"{json.dumps(resolution, sort_keys=True)})")
    cik = resolution["cik"]
    filing = resolution["filing"]
    form = EXPECTED_FORM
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
        mda_text, mda_record, _ = fetch_27_2.freeze_from_html(
            text, mda_record, html, form=form)
        method = ("html_structure" if mda_record["status"]
                  == "frozen" else "unknown")
    if mda_record["status"] != "frozen":
        mda_text, mda_record, _ = freeze_from_html_30_3(
            text, mda_record, html, form=form)
        if mda_record["status"] == "frozen":
            via_label = (
                mda_record["html_30_3"]["start"]["heading"]
                ["via_label_rule"]
                or mda_record["html_30_3"]["end"]["heading"]
                ["via_label_rule"])
            method = ("html_structure_30_3_label_rule"
                      if via_label else "html_structure_30_3")
        else:
            method = "unknown"
    mda_record["freeze_method"] = method
    filing_record = {
        "form": form,
        "accession_number": filing["accession_number"],
        "document": filing["document"],
        "filed": filing["filed"],
        "url": url,
    }
    record = {
        "ticker": TICKER,
        "as_of": AS_OF,
        "resolution": resolution,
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
                        help="directory for the frozen fixture "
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
        record, error = fetch_sony(user_agent)
    except Exception as exc:  # noqa: BLE001 — fetch failure
        # is the documented-failure path: UNKNOWN, no
        # substitute, survey continues over the rest.
        print(f"FAIL: live fetch for {TICKER} failed: {exc}")
        return 1
    if error is not None:
        print(f"FAIL: {error}")
        return 1
    output = out_dir / f"annual-mda-{TICKER.lower()}-{AS_OF}.json"
    payload = {
        "as_of": AS_OF,
        "source": ("EDGAR Archives (www.sec.gov), fetched "
                   f"{fetched}; ticker, CIK and form resolved "
                   "from the EDGAR ticker table and "
                   "submissions index only "
                   f"({record['filing']['form']}, accession "
                   f"{record['filing']['accession_number']}); "
                   "Item 5 (Operating and Financial Review "
                   "and Prospects) section only, plain text "
                   "via toolkit.guidance.html_to_text + "
                   "redact_contact_emails + normalize_text; "
                   "headings located by the flattened "
                   "classifier first, then in HTML structure "
                   "via toolkit.html_headings (stdlib "
                   "html.parser; inline tags joined without "
                   "separator), then by the 29.1 "
                   "heading-plus-subsection-label successor "
                   "classifier with windowed R3 (R1/R2/R3W/"
                   "R4/R5/R6, protocol §29.1, applied "
                   "unchanged under §30.3), and mapped to "
                   "flattened-text offsets by HTML position "
                   "(provenance); contact email addresses "
                   "redacted at record time ([email "
                   "redacted] — the secrets gate forbids "
                   "email addresses in the tree); spans are "
                   "offsets into the stored mda_text"),
        "filers": [record],
    }
    output.write_text(json.dumps(payload, indent=2, sort_keys=True)
                      + "\n", encoding="utf-8")
    mda = record["mda"]
    if mda["status"] == "frozen":
        print(f"{TICKER}: {record['filing']['form']} "
              f"{record['filing']['filed']} "
              f"({record['filing']['accession_number']}, "
              f"{record['filing']['document']}) -> Item 5 "
              f"frozen, {mda['mda_chars']} chars, "
              f"{len(record['guidance'].get('figures', []))} "
              f"prose guidance figure(s), method: "
              f"{mda.get('freeze_method')}")
    else:
        print(f"{TICKER}: {record['filing']['form']} "
              f"{record['filing']['filed']} "
              f"({record['filing']['accession_number']}, "
              f"{record['filing']['document']}) -> "
              f"UNKNOWN: {mda['reason']}")
    print(f"  wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
