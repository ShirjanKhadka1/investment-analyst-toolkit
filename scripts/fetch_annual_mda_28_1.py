"""Re-judge ASML and HMC under the heading-plus-subsection-
label freeze rule — Round 28, PR 28.1 (protocol §28.1).

Guidance remains Toyota-only across 15 filers in scope
including Toyota: 9 annual MD&As surveyed, 5 UNKNOWN (ASML,
JNJ, JPM, XOM, HMC), and the Toyota control. ASML and HMC
are UNKNOWN for the same recorded mechanical reason: the
Item 6 end heading (ASML: both Item 5 and Item 6 markers)
is followed by an index subsection label (``A.``), which
both the flattened classifier
(``fetch_annual_mda_20_1._classify_after``) and the
HTML-structure reader (``fetch_annual_mda_24_2``) read as a
mention. The recorded shapes differ in a way the current
rules cannot see: HMC's end candidate is block
``toc116494_21`` (a ``<p>`` carrying a table-of-contents
anchor id, the sibling of the accepted Item 5 heading
block ``toc116494_15``), while ASML's two candidates sit
~1000 flattened characters apart at offsets 1338202 and
1339205 — a back-index cross-reference listing, not a
section.

The pre-registered rule (protocol §28.1, thresholds fixed
before any Round 28 inspection; tuning any of them after
seeing ASML/HMC outcomes fails the item). The flattened
classifier is unchanged. A new classification path — the
successor classifier in this script — may return heading
for a marker occurrence that ends its block (or ends it
with a bare heading terminator) and whose next block
begins with a subsection label, only when ALL of R1–R5
hold; R6 is recorded for every candidate and rejects when
it mismatches:

- R1 (title line): the occurrence is outside any ``<a>``
  element and the marker ends its block, or ends it with
  only ``.`` or U+201D.
- R2 (subsection label): the next block's text matches
  ``^A\\.\\s+\\S``, is at most 160 characters, and contains
  no sentence-ending period after the label's own period
  (it is a label, not a paragraph). Only the ``A.`` label
  qualifies: a section's first subsection is ``A.``; a
  ``B.``-first sequence is an index fragment.
- R3 (narrative follows): the block after the label is
  narrative prose: at least 50 whitespace-separated words,
  at least two sentence terminators (``.`` ``!`` ``?``),
  does not begin with a digit, and is not itself a label
  or a marker occurrence.
- R4 (no second heading): the resulting frozen span
  passes the unchanged ``verify_frozen_span`` — no second
  heading occurrence of the start marker strictly inside
  the span.
- R5 (reads as narrative proper): the frozen span is at
  least 5000 flattened characters and contains at least
  20 narrative blocks (blocks of at least 50 words)
  between the chosen start and end headings. A span that
  is an index listing cannot satisfy this; a real MD&A
  exceeds it by an order of magnitude.
- R6 (anchor-target consistency, recorded): if any
  occurrence of the same marker in the document sits
  inside an ``<a>`` element with an ``href`` fragment,
  the candidate block's ``id`` must equal that fragment
  for the candidate to be accepted; if no such anchor
  occurrence exists, R6 is vacuous and the fact is
  recorded. A mismatch rejects the candidate.

Implementation shape (fixed by the task): the successor
classifier first applies the existing classification
(``fetch_annual_mda_24_2.classify_html_occurrence``, which
itself applies ``fetch_annual_mda_20_1._classify_after``)
and, only when an occurrence is a mention solely because
a subsection label follows, applies R1–R3 and R6; the
freeze then applies R4 (the unchanged
``verify_frozen_span`` from ``fetch_annual_mda_21_1``) and
R5 span checks. Every other occurrence keeps its existing
classification, so the new path can change only
label-mention outcomes. R6 needs anchor hrefs:
``toolkit/html_headings.py`` is extended additively
(``anchor_hrefs`` per block character, ``anchor_href``
per occurrence) without changing any existing field.

Procedure (pre-registered): encode R1–R6 with synthetic
tests first (genuine heading + ``A.`` label + narrative
accepts; back-index listing, short span, second start
heading inside the span, ``B.``-first label, in-anchor
candidate, anchor-target mismatch, and an over-long or
sentence-carrying label block all reject). If the
synthetic corpus shows the checks cannot separate the
genuine shape from the index shape, the rule is NOT
encoded and the Sony (SONY) fallback runs instead. The
synthetic corpus in ``tests/test_annual_mda_survey_28_1.py``
separates the shapes, so the rule is encoded here. The
recorded ASML (accession 0001628280-26-011378) and HMC
(0001193125-26-274991) filings are then re-fetched live
from EDGAR — the SAME filings their fixtures froze,
verified against those accessions before any file is
written; a different document STOPS the run for that
filer — and the full freeze procedure runs: flattened
first, HTML second, the new path third. No filer
substitution; no other filing is inspected under this
item. The new path may change only ASML's and HMC's
outcomes; every previously published freeze must
reproduce exactly (the survey and frozen re-evaluation
gates in the eval). A filer that stays UNKNOWN publishes
the complete mechanical reason under the new rule (which
of R1–R6 rejected, with the measured values) in its
fixture. The EDGAR contact email appears in no committed
file.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_annual_mda_28_1.py [--output-dir DIR]
The contact email goes into the SEC User-Agent only; it is never
written to any file. Exit 1 if a live fetch fails or an
accession does not match the frozen fixture (fixtures for the
filers that did freeze are still written); exit 0 otherwise.
A filer UNKNOWN by markers still gets its fixture written.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import fetch_annual_mda_20_1 as fetch_20_1
from scripts import fetch_annual_mda_21_1 as fetch_21_1
from scripts import fetch_annual_mda_24_2 as fetch_24_2
from scripts import fetch_annual_mda_27_2 as fetch_27_2
from toolkit import edgar
from toolkit import guidance as guidance_mod
from toolkit import html_headings as html_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-12"

# Fixed targets (protocol §28.1): the same two filers, the
# SAME filings their fixtures froze — the accession
# numbers below are the frozen fixtures' accessions,
# verified live before any fixture is written. No filer
# substitution; no other filing is inspected.
TARGETS = (
    {"ticker": "ASML", "cik": 937966, "form": "20-F",
     "accession_number": "0001628280-26-011378"},
    {"ticker": "HMC", "cik": 715153, "form": "20-F",
     "accession_number": "0001193125-26-274991"},
)

# Item labels per form, for the recorded reasons.
_ITEM_LABELS = {
    "20-F": ("Item 5", "Item 6"),
    "10-K": ("Item 7", "Item 7A"),
}

# --- The pre-registered thresholds (protocol §28.1) -------
# Fixed before inspection. Do not tune after seeing
# ASML/HMC outcomes.
LABEL_MAX_CHARS = 160          # R2
NARRATIVE_MIN_WORDS = 50       # R3 and R5's narrative block
NARRATIVE_MIN_TERMINATORS = 2  # R3
SPAN_MIN_CHARS = 5000          # R5
SPAN_MIN_NARRATIVE_BLOCKS = 20  # R5

# R2: only the "A." label qualifies.
_A_LABEL_RE = re.compile(r"^A\.\s+\S")
# R3: "not itself a label" — any single-capital label.
_ANY_LABEL_RE = re.compile(r"^[A-Z]\.\s+\S")
_SENTENCE_TERMINATORS = (".", "!", "?")

# The existing classifiers' reason wording for the one
# mention shape the new path may re-judge: a mention
# solely because a subsection label follows.
_LABEL_MENTION_MARK = "index subsection label"


def _word_count(text):
    return len(text.split())


def _is_narrative_block(block):
    """R5's narrative block: at least 50 words."""
    return _word_count(block["text"]) >= NARRATIVE_MIN_WORDS


def evaluate_label_candidate(blocks, occurrence, occurrences,
                             other_occurrences=()):
    """Evaluate R1–R3 and R6 for one label-mention candidate.

    ``occurrence`` is a marker occurrence the existing
    classification read as a mention solely because a
    subsection label follows; ``occurrences`` is every
    occurrence of the SAME marker (R6 reads their anchor
    hrefs); ``other_occurrences`` is every occurrence of
    the OTHER marker (R3's "not itself a marker
    occurrence" covers both markers). Returns the measured
    record: per-rule pass/fail with the measured values,
    ``accepted`` (R1 and R2 and R3 and R6 all hold), and
    ``rejected_by`` (the failing rule names, in order).
    R4 and R5 are span checks, applied by the freeze, not
    here.
    """
    index = occurrence["block_index"]
    block = blocks[index]
    next_block = (blocks[index + 1]
                  if index + 1 < len(blocks) else None)
    after_block = (blocks[index + 2]
                   if index + 2 < len(blocks) else None)

    # R1 (title line): outside any <a>; the marker ends its
    # block, or ends it with only "." or U+201D.
    rest = block["text"][occurrence["span_end"]:].lstrip(
        " \t\r\n\u200b")
    ends_block = (rest == ""
                  or rest in fetch_20_1._HEADING_TERMINATORS)
    r1 = {
        "passed": (not occurrence["in_anchor"]) and ends_block,
        "in_anchor": occurrence["in_anchor"],
        "marker_ends_block": ends_block,
        "block_remainder": rest[:40],
        "block_remainder_chars": len(rest),
    }

    # R2 (subsection label): the next block matches
    # ^A\.\s+\S, is at most 160 chars, and carries no
    # sentence-ending period after the label's own period.
    if next_block is None:
        r2 = {
            "passed": False,
            "next_block_present": False,
            "next_block_text": None,
            "matches_a_label": False,
            "next_block_chars": None,
            "periods_after_label": None,
        }
    else:
        label_text = next_block["text"]
        periods_after = label_text[2:].count(".")
        matches_a = bool(_A_LABEL_RE.match(label_text))
        r2 = {
            "passed": (matches_a
                       and len(label_text) <= LABEL_MAX_CHARS
                       and periods_after == 0),
            "next_block_present": True,
            "next_block_text": label_text[:200],
            "matches_a_label": matches_a,
            "matches_any_label": bool(
                _ANY_LABEL_RE.match(label_text)),
            "next_block_chars": len(label_text),
            "periods_after_label": periods_after,
        }

    # R3 (narrative follows): the block after the label is
    # narrative prose — >=50 words, >=2 sentence
    # terminators, does not begin with a digit, not itself
    # a label or a marker occurrence.
    if after_block is None:
        r3 = {
            "passed": False,
            "after_block_present": False,
            "after_block_words": None,
            "sentence_terminators": None,
            "begins_with_digit": None,
            "is_label": None,
            "is_marker_occurrence": None,
        }
    else:
        after_text = after_block["text"]
        words = _word_count(after_text)
        terminators = sum(after_text.count(c)
                          for c in _SENTENCE_TERMINATORS)
        begins_digit = after_text[:1].isdigit()
        is_label = bool(_ANY_LABEL_RE.match(after_text))
        is_marker = any(
            o["block_index"] == index + 2
            for o in list(occurrences) + list(other_occurrences))
        r3 = {
            "passed": (words >= NARRATIVE_MIN_WORDS
                       and terminators
                       >= NARRATIVE_MIN_TERMINATORS
                       and not begins_digit
                       and not is_label
                       and not is_marker),
            "after_block_present": True,
            "after_block_words": words,
            "sentence_terminators": terminators,
            "begins_with_digit": begins_digit,
            "is_label": is_label,
            "is_marker_occurrence": is_marker,
        }

    # R6 (anchor-target consistency, recorded): if any
    # occurrence of the same marker sits inside an <a>
    # with an href fragment, the candidate block's id must
    # equal that fragment; no such anchor occurrence makes
    # R6 vacuous (recorded).
    fragments = sorted({
        o["anchor_href"][1:]
        for o in occurrences
        if o.get("in_anchor")
        and (o.get("anchor_href") or "").startswith("#")})
    candidate_id = block["attrs"].get("id")
    if not fragments:
        r6 = {
            "passed": True,
            "vacuous": True,
            "anchor_fragments": [],
            "candidate_block_id": candidate_id,
        }
    else:
        r6 = {
            "passed": candidate_id in fragments,
            "vacuous": False,
            "anchor_fragments": fragments,
            "candidate_block_id": candidate_id,
        }

    record = {
        "applicable": True,
        "r1": r1,
        "r2": r2,
        "r3": r3,
        "r6": r6,
    }
    record["rejected_by"] = [
        name for name in ("r1", "r2", "r3", "r6")
        if not record[name]["passed"]]
    record["accepted"] = not record["rejected_by"]
    return record


def classify_html_occurrence_28_1(blocks, occurrence,
                                  occurrences,
                                  other_occurrences=()):
    """The successor classifier (protocol §28.1).

    First applies the existing classification
    (``fetch_24_2.classify_html_occurrence``). A heading
    stays a heading and a mention for any other reason
    stays a mention, with no rule record. Only a mention
    solely because a subsection label follows is re-judged
    under R1–R3 and R6. Returns (is_heading, reason,
    label_rule_record_or_None).
    """
    index = occurrence["block_index"]
    block = blocks[index]
    next_block = (blocks[index + 1]
                  if index + 1 < len(blocks) else None)
    is_heading, reason = fetch_24_2.classify_html_occurrence(
        block, occurrence, next_block)
    if is_heading or _LABEL_MENTION_MARK not in reason:
        return is_heading, reason, None
    record = evaluate_label_candidate(
        blocks, occurrence, occurrences, other_occurrences)
    if record["accepted"]:
        return True, (
            "heading-plus-subsection-label rule (28.1): the "
            "existing classification read this occurrence as "
            "a mention solely because a subsection label "
            "follows, and R1-R3 and R6 all hold (title line; "
            "'A.' label block; narrative prose after the "
            "label; anchor-target consistent)"), record
    return False, (
        f"{reason} | heading-plus-subsection-label rule "
        f"(28.1) rejected by "
        f"{', '.join(r.upper() for r in record['rejected_by'])}"
    ), record


def locate_html_heading_28_1(html, flat_text, marker,
                             other_marker=None):
    """Locate a marker's section heading with the successor
    classifier.

    Mirrors ``fetch_24_2.locate_html_heading`` — provenance
    mapping, never text alone; the provenance flattening
    must be byte-identical to ``flat_text`` or no mapping
    is trusted; a mapped slice is accepted only when its
    whitespace-insensitive form equals the block's text —
    with the 28.1 successor classifier in place of the
    24.2 classifier, so a heading the label rule accepts
    is located here and nowhere else. The diagnosis
    records every occurrence, its classification, and the
    measured R1–R3/R6 record for every label-mention
    candidate, so a non-location is auditable rule by
    rule. Returns (heading_or_None, diagnosis).
    """
    blocks = html_mod.parse_html_blocks(html)
    prov_text, provenance = html_mod.flatten_with_provenance(html)
    diagnosis = {
        "n_blocks": len(blocks),
        "n_occurrences": 0,
        "provenance_matches_pipeline": prov_text == flat_text,
        "occurrences": [],
        "headings": [],
    }
    if prov_text != flat_text:
        diagnosis["error"] = (
            "provenance flattening disagrees with the "
            "standard pipeline; no HTML mapping trusted")
        return None, diagnosis
    occurrences = html_mod.find_marker_occurrences(blocks, marker)
    other_occurrences = (
        html_mod.find_marker_occurrences(blocks, other_marker)
        if other_marker else [])
    diagnosis["n_occurrences"] = len(occurrences)
    heading = None
    for occurrence in occurrences:
        block = blocks[occurrence["block_index"]]
        is_heading, reason, label_record = (
            classify_html_occurrence_28_1(
                blocks, occurrence, occurrences,
                other_occurrences))
        entry = {
            "block_index": occurrence["block_index"],
            "block_tag": block["tag"],
            "block_id": block["attrs"].get("id"),
            "html_offset": block["html_start"],
            "matched": occurrence["matched"],
            "in_anchor": occurrence["in_anchor"],
            "anchor_href": occurrence.get("anchor_href"),
            "classification": ("heading" if is_heading
                               else "mention"),
            "reason": reason,
            "label_rule": label_record,
        }
        diagnosis["occurrences"].append(entry)
        if not is_heading:
            continue
        block_span, error = html_mod.block_flat_span(
            blocks, occurrence["block_index"], flat_text,
            provenance, len(html))
        entry["block_flat_span"] = (
            list(block_span) if block_span else None)
        entry["flat_error"] = error
        if block_span is None:
            continue
        block_flat = flat_text[block_span[0]:block_span[1]]
        rel_spans = html_mod.despaced_flat_spans(
            occurrence["matched"], block_flat)
        if len(rel_spans) != 1:
            entry["flat_error"] = (
                f"marker occurs {len(rel_spans)} time(s) "
                "inside the block's flattened text")
            continue
        flat_span = (block_span[0] + rel_spans[0][0],
                     block_span[0] + rel_spans[0][1])
        entry["flat_span"] = list(flat_span)
        entry["flat_error"] = None
        record = {
            "block_tag": block["tag"],
            "block_id": block["attrs"].get("id"),
            "block_index": occurrence["block_index"],
            "html_offset": block["html_start"],
            "block_text": block["text"],
            "matched": occurrence["matched"],
            "reason": reason,
            "block_flat_span": list(block_span),
            "flat_span": list(flat_span),
            "via_label_rule": label_record is not None,
            "label_rule": label_record,
        }
        diagnosis["headings"].append(record)
        if heading is None:
            heading = record
    return heading, diagnosis


def _label_rule_summary(diagnosis):
    """One-line measured summary of a diagnosis's label-rule
    candidates, for the recorded UNKNOWN reason."""
    parts = []
    for entry in diagnosis["occurrences"]:
        record = entry.get("label_rule")
        if not record:
            continue
        if record["accepted"]:
            parts.append(
                f"block {entry['block_index']} "
                f"(id={entry['block_id']!r}) accepted by "
                "R1-R3/R6")
        else:
            parts.append(
                f"block {entry['block_index']} "
                f"(id={entry['block_id']!r}) rejected by "
                f"{', '.join(r.upper() for r in record['rejected_by'])} "
                f"(R1 in_anchor={record['r1']['in_anchor']}, "
                f"ends_block={record['r1']['marker_ends_block']}; "
                f"R2 next={record['r2']['next_block_text']!r} "
                f"chars={record['r2']['next_block_chars']} "
                f"periods_after_label="
                f"{record['r2']['periods_after_label']}; "
                f"R3 words={record['r3']['after_block_words']} "
                f"terminators="
                f"{record['r3']['sentence_terminators']} "
                f"digit={record['r3']['begins_with_digit']} "
                f"label={record['r3']['is_label']} "
                f"marker={record['r3']['is_marker_occurrence']}; "
                f"R6 vacuous={record['r6']['vacuous']} "
                f"fragments={record['r6']['anchor_fragments']} "
                f"candidate_id="
                f"{record['r6']['candidate_block_id']!r})")
    return "; ".join(parts) if parts else "no label-rule candidate"


def _html_occurrence_28_1(text, heading, source_note):
    """An ``mda_record`` occurrence entry for a 28.1 HTML
    heading, in the flattened classifier's shape, so
    ``verify_frozen_span`` (R4) can check it."""
    flat_span = heading["flat_span"]
    return {
        "span_start": flat_span[0],
        "span_end": flat_span[1],
        "matched": text[flat_span[0]:flat_span[1]],
        "classification": "heading",
        "reason": source_note,
        "source": "html_structure_28_1",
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


def freeze_from_html_28_1(text, mda_record, html, form="20-F"):
    """Complete a freeze with the heading-plus-label path.

    Runs only after the flattened classifier and the 24.2
    HTML reader both failed to freeze. Both markers are
    located with the successor classifier; the span is
    built from the located headings and then faces R4
    (the unchanged ``verify_frozen_span``) and R5 (span
    >= 5000 flattened chars and >= 20 narrative blocks
    between the headings; enforced when either heading
    came via the label rule, measured and recorded
    either way). A span R4 or R5 rejects is NOT frozen —
    the filer stays UNKNOWN with the measured reason.
    Returns (mda_text_or_None, mda_record, html_diagnosis).
    """
    start_marker = fetch_20_1.MARKERS[form][0]
    end_marker = fetch_20_1.MARKERS[form][1]
    start_label, end_label = _ITEM_LABELS[form]
    start_heading, start_diagnosis = locate_html_heading_28_1(
        html, text, start_marker, other_marker=end_marker)
    end_heading, end_diagnosis = locate_html_heading_28_1(
        html, text, end_marker, other_marker=start_marker)
    html_diagnosis = {
        "start": {
            "source": "html_structure_28_1",
            "diagnosis": start_diagnosis,
            "heading": start_heading,
        },
        "end": {
            "source": "html_structure_28_1",
            "diagnosis": end_diagnosis,
            "heading": end_heading,
        },
    }
    mda_record["label_rule"] = {
        "start": _label_rule_summary(start_diagnosis),
        "end": _label_rule_summary(end_diagnosis),
        "r4": None,
        "r5": None,
    }
    flat_reason = mda_record.get("reason", "")
    if start_heading is None:
        mda_record["html_28_1"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                f"Heading-plus-subsection-label rule (28.1): "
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
        mda_record["html_28_1"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                f"Heading-plus-subsection-label rule (28.1): "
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
        mda_record["html_28_1"] = html_diagnosis
        mda_record.update({
            "status": "unknown",
            "reason": (
                f"Heading-plus-subsection-label rule (28.1): "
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
               "rule (R1-R3/R6 hold)" if heading["via_label_rule"]
               else "")
        return (
            f"HTML structure (28.1): <{heading['block_tag']} "
            f"id=\"{heading['block_id']}\"> {label} heading "
            f"block{via}; flat span by HTML position "
            "(provenance), verified against the block text")

    mda_record["start_occurrences"].append(
        _html_occurrence_28_1(
            text, start_heading, _note(start_heading, start_label)))
    mda_record["end_occurrences"].append(
        _html_occurrence_28_1(
            text, end_heading, _note(end_heading, end_label)))
    via_label = (start_heading["via_label_rule"]
                 or end_heading["via_label_rule"])
    mda_record.update({
        "status": "frozen",
        "reason": (f"MD&A section frozen: from the "
                   f"{start_label} heading (HTML structure "
                   f"28.1: <{start_heading['block_tag']} id="
                   f"\"{start_heading['block_id']}\">"
                   f"{' via the label rule' if start_heading['via_label_rule'] else ''}) "
                   f"to the {end_label} heading (HTML "
                   f"structure 28.1: "
                   f"<{end_heading['block_tag']} id="
                   f"\"{end_heading['block_id']}\">"
                   f"{' via the label rule' if end_heading['via_label_rule'] else ''})"),
        "start_span": [start_span[0], start_span[1]],
        "end_span": [end_span[0], end_span[1]],
        "start_marker_matched": text[start_span[0]:start_span[1]],
        "end_marker_matched": text[end_span[0]:end_span[1]],
        "mda_chars": end_span[0] - start_span[0],
        "html_28_1": html_diagnosis,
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
            "Heading-plus-subsection-label rule (28.1): "
            "R4 rejected the candidate span — "
            + mda_record["reason"])
        return None, mda_record, html_diagnosis
    # R5: reads as narrative proper — span >= 5000
    # flattened chars and >= 20 narrative blocks between
    # the chosen start and end headings. Measured always;
    # enforced when either heading came via the label
    # rule (the new path's span).
    blocks = html_mod.parse_html_blocks(html)
    between = blocks[start_heading["block_index"] + 1:
                     end_heading["block_index"]]
    n_narrative = sum(1 for b in between
                      if _is_narrative_block(b))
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
                "Heading-plus-subsection-label rule (28.1): "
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


def fetch_filer(target, user_agent):
    """Fetch one filer's recorded annual filing and extract
    its MD&A: flattened first, HTML second, the
    heading-plus-label path third. The accession must match
    the frozen fixture's — a different document stops the
    run for that filer. Returns (record, error_or_None)."""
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
            f"{filing['accession_number']}, not the frozen "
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
    method = "flattened classifier"
    if mda_record["status"] != "frozen":
        mda_text, mda_record, _ = fetch_27_2.freeze_from_html(
            text, mda_record, html, form=form)
        method = ("html_structure" if mda_record["status"]
                  == "frozen" else "unknown")
    if mda_record["status"] != "frozen":
        mda_text, mda_record, _ = freeze_from_html_28_1(
            text, mda_record, html, form=form)
        if mda_record["status"] == "frozen":
            via_label = (
                mda_record["html_28_1"]["start"]["heading"]
                ["via_label_rule"]
                or mda_record["html_28_1"]["end"]["heading"]
                ["via_label_rule"])
            method = ("html_structure_28_1_label_rule"
                      if via_label else "html_structure_28_1")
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
                       f"{fetched}; the recorded annual filing "
                       f"({record['filing']['form']}, accession "
                       f"{record['filing']['accession_number']}) "
                       "verified against the frozen fixture; "
                       "MD&A section only, plain text via "
                       "toolkit.guidance.html_to_text + "
                       "redact_contact_emails + normalize_text; "
                       "headings located by the flattened "
                       "classifier first, then in HTML structure "
                       "via toolkit.html_headings (stdlib "
                       "html.parser; inline tags joined without "
                       "separator), then by the 28.1 "
                       "heading-plus-subsection-label successor "
                       "classifier (R1-R6, protocol §28.1), and "
                       "mapped to flattened-text offsets by "
                       "HTML position (provenance); contact "
                       "email addresses redacted at record "
                       "time ([email redacted] — the secrets "
                       "gate forbids email addresses in the "
                       "tree); spans are offsets into the "
                       "stored mda_text"),
            "filers": [record],
        }
        output.write_text(json.dumps(payload, indent=2, sort_keys=True)
                          + "\n", encoding="utf-8")
        mda = record["mda"]
        if mda["status"] == "frozen":
            print(f"{ticker}: {record['filing']['form']} "
                  f"{record['filing']['filed']} "
                  f"({record['filing']['accession_number']}, "
                  f"{record['filing']['document']}) -> MD&A "
                  f"frozen, {mda['mda_chars']} chars, "
                  f"{len(record['guidance'].get('figures', []))} "
                  f"prose guidance figure(s), method: "
                  f"{mda.get('freeze_method')}")
        else:
            print(f"{ticker}: {record['filing']['form']} "
                  f"{record['filing']['filed']} "
                  f"({record['filing']['accession_number']}, "
                  f"{record['filing']['document']}) -> "
                  f"UNKNOWN: {mda['reason']}")
        print(f"  wrote {output}")
    if failures:
        print(f"FAIL: live fetch failed for: "
              f"{', '.join(failures)} (no fixture written for "
              "those filers; the survey records them UNKNOWN)")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
