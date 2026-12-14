"""Re-judge ASML and HMC under the windowed-R3
heading-plus-subsection-label freeze rule — Round 29,
PR 29.1 (protocol §29.1).

§28.1 encoded R1–R6 and re-judged ASML and HMC: both
UNKNOWN, rejected by R3 alone. R3 as registered measures
only the block immediately after the label. HMC's Item 6
section plainly exists — its label is followed by a
45-word, one-terminator lead block and then 190- and
171-word narrative blocks — but R3 cannot see past the
lead block. ASML's candidates are a back-index listing
(5 and 2 words, no terminators). This item pre-registers
the question: can "narrative follows" be measured over
the label's subsection head — a small bounded window —
without letting an index listing through?

The pre-registered rule (protocol §29.1, constants fixed
before any Round 29 re-inspection; tuning any of them
after seeing ASML/HMC outcomes fails the item). R1, R2,
R4, R5, and R6 are unchanged from §28.1. The flattened
classifier is unchanged. On the heading-plus-label path
only, R3 is replaced by R3W:

- Window: the blocks after the label block, in document
  order, at most 3 blocks, stopping early at any block
  that is a heading candidate, a marker occurrence, or a
  subsection-label-shaped block (``^[A-Z]\\.\\s``). The
  window never crosses into the next subsection. A
  heading candidate is a block whose tag is ``h1``–``h6``
  or that carries a marker occurrence the existing
  classification reads as a heading; a marker occurrence
  is any occurrence of either marker in the block; a
  label-shaped block matches ``^[A-Z]\\.(?:\\s|$)`` (the
  protocol form, with the end-of-block case a stripped
  block text requires).
- R3W passes iff all of: (i) at least one block in the
  window is narrative prose by the existing definition —
  at least 50 whitespace-separated words, at least two
  sentence terminators (``.`` ``!`` ``?``), does not
  begin with a digit, and is not itself a label or a
  marker occurrence; (ii) every block before that first
  narrative block is an opening fragment — at least 5
  words, not digit-led, not a label, marker, or heading
  (a short lead sentence is an opening fragment; a link
  stub under 5 words is not); (iii) the window's total
  word count is at least 100 (two narrative blocks'
  worth of prose mass at the subsection head).
- Measured values are recorded for every candidate:
  window size, each examined block's word/terminator
  counts and stopper/narrative/fragment verdicts, the
  position of the first narrative block, the three
  condition verdicts, and the window total. The §28.1 R3
  measurement is recorded alongside as a reference; it
  does not decide.

Justification, fixed in the protocol: R3's purpose is
"narrative follows the label". A subsection head may
legitimately open with a one-sentence lead before its
first full paragraph; a 3-block window tests the head
without reaching into the body. The 50/2 narrative
definition is the existing constant, reused unchanged.
The 5-word fragment floor excludes link stubs. The
100-word window total requires prose mass, not
accumulated fragments. R4 (``verify_frozen_span``,
no-second-heading) and R5 (span at least 5000 flattened
characters, at least 20 narrative blocks) still guard
the frozen span, per the JPM lessons.

Implementation shape (fixed by the task): the successor
classifier first applies the existing classification
(``fetch_annual_mda_24_2.classify_html_occurrence``) and,
only when an occurrence is a mention solely because a
subsection label follows, applies R1, R2, R3W, and R6 —
R1, R2, and R6 reuse the §28.1 implementation
(``fetch_annual_mda_28_1.evaluate_label_candidate``)
verbatim, so they cannot drift; the freeze then applies
R4 (the unchanged ``verify_frozen_span`` from
``fetch_annual_mda_21_1``) and the unchanged R5 span
checks. Every other occurrence keeps its existing
classification, so the new path can change only
label-mention outcomes.

Procedure (pre-registered): encode R3W with synthetic
tests first (genuine label + narrative immediately;
label + short lead fragment + narrative; label + two
fragments + narrative at position 3; three fragments
totalling at least 100 words with no narrative block;
narrative at position 4; a fragment under 5 words
before the narrative block; digit-led narrative block;
narrative only after a ``B.`` label block; the ASML
back-index shape with 5- and 2-word blocks and no
narrative block; narrative in the window but a frozen
span under 5000 chars rejected by R5). If the corpus
shows R3W cannot separate the genuine shape from the
index shape, the rule is NOT encoded and the Sony
(SONY) fallback runs instead. The synthetic corpus in
``tests/test_annual_mda_survey_29_1.py`` separates the
shapes, so the rule is encoded here. The recorded ASML
(accession 0001628280-26-011378) and HMC
(0001193125-26-274991) filings are then re-fetched live
from EDGAR — the SAME filings their fixtures froze,
verified against those accessions before any file is
written; a different document STOPS the run for that
filer — and the full freeze procedure runs: flattened
first, HTML second, the heading-plus-label path with
R3W third. No filer substitution; no other filing is
inspected under this item. Negative control: ASML must
not freeze; if it does, the rule is withdrawn, the
failure is published with measured values, and the
fallback runs. ASML's R3W measured values are published
either way. R3W may change only ASML's and HMC's
outcomes; every previously published freeze must
reproduce exactly (the survey and frozen re-evaluation
gates in the eval). A filer that stays UNKNOWN
publishes the complete mechanical reason under R3W
(window measurements, which condition rejected) in its
fixture. The EDGAR contact email appears in no
committed file.

Usage:
  EDGAR_CONTACT_EMAIL=you@example.com \\
      python3 scripts/fetch_annual_mda_29_1.py [--output-dir DIR]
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
from scripts import fetch_annual_mda_28_1 as fetch_28_1
from toolkit import edgar
from toolkit import guidance as guidance_mod
from toolkit import html_headings as html_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-13"

# Fixed targets (protocol §29.1): the same two filers, the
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

# --- The pre-registered constants (protocol §29.1) -------
# Fixed before re-inspection. Do not tune after seeing
# ASML/HMC outcomes. The 50/2 narrative definition and
# the R5 span constants are the existing §28.1 constants,
# reused unchanged.
WINDOW_MAX_BLOCKS = 3          # R3W window size
FRAGMENT_MIN_WORDS = 5         # R3W condition (ii)
WINDOW_MIN_TOTAL_WORDS = 100   # R3W condition (iii)
NARRATIVE_MIN_WORDS = fetch_28_1.NARRATIVE_MIN_WORDS
NARRATIVE_MIN_TERMINATORS = fetch_28_1.NARRATIVE_MIN_TERMINATORS
SPAN_MIN_CHARS = fetch_28_1.SPAN_MIN_CHARS
SPAN_MIN_NARRATIVE_BLOCKS = fetch_28_1.SPAN_MIN_NARRATIVE_BLOCKS

# R3W window stopper / label shape: the protocol form
# ^[A-Z]\.\s, with the end-of-block case a stripped block
# text requires ("B." alone is label-shaped).
_LABEL_SHAPED_RE = re.compile(r"^[A-Z]\.(?:\s|$)")
_SENTENCE_TERMINATORS = (".", "!", "?")
_HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})

# The existing classifiers' reason wording for the one
# mention shape the new path may re-judge: a mention
# solely because a subsection label follows.
_LABEL_MENTION_MARK = "index subsection label"


def _word_count(text):
    return len(text.split())


def _terminator_count(text):
    return sum(text.count(c) for c in _SENTENCE_TERMINATORS)


def _is_narrative_block(block):
    """R5's narrative block: at least 50 words (unchanged)."""
    return fetch_28_1._is_narrative_block(block)


def _marker_block_indexes(occurrences, other_occurrences):
    """Block indexes carrying a marker occurrence (either
    marker), mapped to their occurrence dicts."""
    by_block = {}
    for occurrence in list(occurrences) + list(other_occurrences):
        by_block.setdefault(occurrence["block_index"], []).append(
            occurrence)
    return by_block


def _is_heading_candidate(blocks, block_index, marker_by_block):
    """A heading candidate (protocol §29.1): an ``h1``–``h6``
    block, or a block carrying a marker occurrence the
    existing classification reads as a heading."""
    block = blocks[block_index]
    if block["tag"] in _HEADING_TAGS:
        return True
    next_block = (blocks[block_index + 1]
                  if block_index + 1 < len(blocks) else None)
    for occurrence in marker_by_block.get(block_index, []):
        is_heading, _reason = fetch_24_2.classify_html_occurrence(
            block, occurrence, next_block)
        if is_heading:
            return True
    return False


def _measure_window_block(blocks, block_index, position,
                          marker_by_block):
    """Measure one block after the label for R3W: word and
    terminator counts, digit/label/marker/heading flags,
    the stopper verdict, and the narrative/fragment
    verdicts (meaningful only inside the window)."""
    block = blocks[block_index]
    text = block["text"]
    words = _word_count(text)
    terminators = _terminator_count(text)
    begins_digit = text[:1].isdigit()
    is_label = bool(_LABEL_SHAPED_RE.match(text))
    is_marker = block_index in marker_by_block
    is_heading = _is_heading_candidate(
        blocks, block_index, marker_by_block)
    stopper_reasons = []
    if is_heading:
        stopper_reasons.append("heading candidate")
    if is_marker:
        stopper_reasons.append("marker occurrence")
    if is_label:
        stopper_reasons.append("subsection-label-shaped")
    is_narrative = (
        words >= NARRATIVE_MIN_WORDS
        and terminators >= NARRATIVE_MIN_TERMINATORS
        and not begins_digit
        and not is_label
        and not is_marker)
    fragment_failures = []
    if words < FRAGMENT_MIN_WORDS:
        fragment_failures.append(
            f"words {words} < {FRAGMENT_MIN_WORDS}")
    if begins_digit:
        fragment_failures.append("digit-led")
    if is_label:
        fragment_failures.append("label")
    if is_marker:
        fragment_failures.append("marker")
    if is_heading:
        fragment_failures.append("heading")
    return {
        "position": position,
        "block_index": block_index,
        "block_tag": block["tag"],
        "block_id": block["attrs"].get("id"),
        "block_text": text[:200],
        "words": words,
        "sentence_terminators": terminators,
        "begins_with_digit": begins_digit,
        "is_label": is_label,
        "is_marker_occurrence": is_marker,
        "is_heading_candidate": is_heading,
        "stopper": bool(stopper_reasons),
        "stopper_reasons": stopper_reasons,
        "in_window": False,
        "is_narrative": is_narrative,
        "is_fragment": not fragment_failures,
        "fragment_failures": fragment_failures,
    }


def evaluate_r3w(blocks, occurrence, occurrences,
                 other_occurrences=()):
    """Evaluate R3W for one label-mention candidate.

    The window is the blocks after the label block
    (``occurrence`` block + 1), at most 3, stopping early
    at the first heading-candidate / marker / label-shaped
    block (that block is examined and recorded as the
    stopper, but is not in the window). Returns the
    measured record: the examined blocks, the window
    blocks, the first narrative position, the three
    condition verdicts, and ``passed``.
    """
    index = occurrence["block_index"]
    label_index = index + 1
    marker_by_block = _marker_block_indexes(
        occurrences, other_occurrences)
    examined = []
    window = []
    stopper = None
    document_ended = False
    for position in range(1, WINDOW_MAX_BLOCKS + 1):
        block_index = label_index + position
        if block_index >= len(blocks):
            document_ended = True
            break
        entry = _measure_window_block(
            blocks, block_index, position, marker_by_block)
        examined.append(entry)
        if entry["stopper"]:
            stopper = {
                "block_index": block_index,
                "position": position,
                "reasons": entry["stopper_reasons"],
            }
            break
        entry["in_window"] = True
        window.append(entry)
    first_narrative = next(
        (e for e in window if e["is_narrative"]), None)
    window_total = sum(e["words"] for e in window)
    condition_i = first_narrative is not None
    if condition_i:
        prior = [e for e in window
                 if e["position"] < first_narrative["position"]]
        condition_ii = all(e["is_fragment"] for e in prior)
    else:
        prior = []
        condition_ii = False
    condition_iii = window_total >= WINDOW_MIN_TOTAL_WORDS
    return {
        "passed": condition_i and condition_ii and condition_iii,
        "window_max_blocks": WINDOW_MAX_BLOCKS,
        "fragment_min_words": FRAGMENT_MIN_WORDS,
        "window_min_total_words": WINDOW_MIN_TOTAL_WORDS,
        "narrative_min_words": NARRATIVE_MIN_WORDS,
        "narrative_min_terminators": NARRATIVE_MIN_TERMINATORS,
        "label_block_index": label_index,
        "examined_blocks": examined,
        "window_blocks": window,
        "window_size": len(window),
        "window_total_words": window_total,
        "stopper": stopper,
        "document_ended": document_ended,
        "first_narrative_position": (
            first_narrative["position"]
            if first_narrative is not None else None),
        "first_narrative_block_index": (
            first_narrative["block_index"]
            if first_narrative is not None else None),
        "condition_i_narrative_present": condition_i,
        "condition_ii_fragments_only": condition_ii,
        "condition_iii_window_total": condition_iii,
        "prior_block_positions": [e["position"] for e in prior],
    }


def evaluate_label_candidate_29_1(blocks, occurrence,
                                  occurrences,
                                  other_occurrences=()):
    """Evaluate R1, R2, R3W, and R6 for one label-mention
    candidate.

    R1, R2, and R6 reuse the §28.1 implementation
    verbatim; R3W replaces R3. The §28.1 R3 measurement
    is recorded as ``r3_28_1_reference`` — published for
    audit, never deciding. Returns the measured record
    with ``accepted`` (R1 and R2 and R3W and R6 all hold)
    and ``rejected_by``. R4 and R5 are span checks,
    applied by the freeze, not here.
    """
    base = fetch_28_1.evaluate_label_candidate(
        blocks, occurrence, occurrences, other_occurrences)
    r3w = evaluate_r3w(
        blocks, occurrence, occurrences, other_occurrences)
    record = {
        "applicable": True,
        "r1": base["r1"],
        "r2": base["r2"],
        "r3w": r3w,
        "r3_28_1_reference": base["r3"],
        "r6": base["r6"],
    }
    record["rejected_by"] = [
        name for name in ("r1", "r2", "r3w", "r6")
        if not record[name]["passed"]]
    record["accepted"] = not record["rejected_by"]
    return record


def classify_html_occurrence_29_1(blocks, occurrence,
                                  occurrences,
                                  other_occurrences=()):
    """The successor classifier (protocol §29.1).

    First applies the existing classification
    (``fetch_24_2.classify_html_occurrence``). A heading
    stays a heading and a mention for any other reason
    stays a mention, with no rule record. Only a mention
    solely because a subsection label follows is re-judged
    under R1, R2, R3W, and R6. Returns (is_heading,
    reason, label_rule_record_or_None).
    """
    index = occurrence["block_index"]
    block = blocks[index]
    next_block = (blocks[index + 1]
                  if index + 1 < len(blocks) else None)
    is_heading, reason = fetch_24_2.classify_html_occurrence(
        block, occurrence, next_block)
    if is_heading or _LABEL_MENTION_MARK not in reason:
        return is_heading, reason, None
    record = evaluate_label_candidate_29_1(
        blocks, occurrence, occurrences, other_occurrences)
    if record["accepted"]:
        return True, (
            "heading-plus-subsection-label rule with "
            "windowed R3 (29.1): the existing "
            "classification read this occurrence as a "
            "mention solely because a subsection label "
            "follows, and R1, R2, R3W and R6 all hold "
            "(title line; 'A.' label block; narrative "
            "prose within the 3-block window after the "
            "label, opening fragments only before it, "
            "window total at least 100 words; "
            "anchor-target consistent)"), record
    return False, (
        f"{reason} | heading-plus-subsection-label rule "
        f"with windowed R3 (29.1) rejected by "
        f"{', '.join(r.upper() for r in record['rejected_by'])}"
    ), record


def locate_html_heading_29_1(html, flat_text, marker,
                             other_marker=None):
    """Locate a marker's section heading with the 29.1
    successor classifier.

    Mirrors ``fetch_annual_mda_28_1.locate_html_heading_28_1``
    — provenance mapping, never text alone; the provenance
    flattening must be byte-identical to ``flat_text`` or
    no mapping is trusted; a mapped slice is accepted only
    when its whitespace-insensitive form equals the
    block's text — with the 29.1 successor classifier in
    place of the 28.1 classifier, so a heading the
    windowed label rule accepts is located here and
    nowhere else. The diagnosis records every occurrence,
    its classification, and the measured R1/R2/R3W/R6
    record for every label-mention candidate, so a
    non-location is auditable rule by rule. Returns
    (heading_or_None, diagnosis).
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
            classify_html_occurrence_29_1(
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


def _r3w_summary(r3w):
    """One-line measured summary of an R3W record: window
    size and total, first narrative position, the three
    condition verdicts, each examined block's counts and
    verdicts, and the stopper."""
    blocks_part = "; ".join(
        f"pos{e['position']} block {e['block_index']} "
        f"words={e['words']} "
        f"terminators={e['sentence_terminators']} "
        f"digit={e['begins_with_digit']} "
        f"label={e['is_label']} "
        f"marker={e['is_marker_occurrence']} "
        f"heading={e['is_heading_candidate']} "
        f"narrative={e['is_narrative']} "
        f"fragment={e['is_fragment']}"
        + (f" stopper({', '.join(e['stopper_reasons'])})"
           if e["stopper"] else "")
        for e in r3w["examined_blocks"])
    stopper = r3w["stopper"]
    stopper_part = (
        f"block {stopper['block_index']} "
        f"({', '.join(stopper['reasons'])})"
        if stopper is not None else "none")
    return (
        f"window_size={r3w['window_size']} "
        f"window_total_words={r3w['window_total_words']} "
        f"first_narrative_position="
        f"{r3w['first_narrative_position']} "
        f"condition_i={r3w['condition_i_narrative_present']} "
        f"condition_ii={r3w['condition_ii_fragments_only']} "
        f"condition_iii={r3w['condition_iii_window_total']} "
        f"stopper={stopper_part} "
        f"document_ended={r3w['document_ended']} "
        f"blocks=[{blocks_part}]")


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
                "R1/R2/R3W/R6")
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
                f"R3W {_r3w_summary(record['r3w'])}; "
                f"R6 vacuous={record['r6']['vacuous']} "
                f"fragments={record['r6']['anchor_fragments']} "
                f"candidate_id="
                f"{record['r6']['candidate_block_id']!r})")
    return "; ".join(parts) if parts else "no label-rule candidate"


def _html_occurrence_29_1(text, heading, source_note):
    """An ``mda_record`` occurrence entry for a 29.1 HTML
    heading, in the flattened classifier's shape, so
    ``verify_frozen_span`` (R4) can check it."""
    flat_span = heading["flat_span"]
    return {
        "span_start": flat_span[0],
        "span_end": flat_span[1],
        "matched": text[flat_span[0]:flat_span[1]],
        "classification": "heading",
        "reason": source_note,
        "source": "html_structure_29_1",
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


def freeze_from_html_29_1(text, mda_record, html, form="20-F"):
    """Complete a freeze with the windowed heading-plus-
    label path.

    Runs only after the flattened classifier and the 24.2
    HTML reader both failed to freeze. Both markers are
    located with the 29.1 successor classifier; the span
    is built from the located headings and then faces R4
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
    start_heading, start_diagnosis = locate_html_heading_29_1(
        html, text, start_marker, other_marker=end_marker)
    end_heading, end_diagnosis = locate_html_heading_29_1(
        html, text, end_marker, other_marker=start_marker)
    html_diagnosis = {
        "start": {
            "source": "html_structure_29_1",
            "diagnosis": start_diagnosis,
            "heading": start_heading,
        },
        "end": {
            "source": "html_structure_29_1",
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
    rule_name = ("Heading-plus-subsection-label rule with "
                 "windowed R3 (29.1)")
    if start_heading is None:
        mda_record["html_29_1"] = html_diagnosis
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
        mda_record["html_29_1"] = html_diagnosis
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
        mda_record["html_29_1"] = html_diagnosis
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
            f"HTML structure (29.1): <{heading['block_tag']} "
            f"id=\"{heading['block_id']}\"> {label} heading "
            f"block{via}; flat span by HTML position "
            "(provenance), verified against the block text")

    mda_record["start_occurrences"].append(
        _html_occurrence_29_1(
            text, start_heading, _note(start_heading, start_label)))
    mda_record["end_occurrences"].append(
        _html_occurrence_29_1(
            text, end_heading, _note(end_heading, end_label)))
    via_label = (start_heading["via_label_rule"]
                 or end_heading["via_label_rule"])
    mda_record.update({
        "status": "frozen",
        "reason": (f"MD&A section frozen: from the "
                   f"{start_label} heading (HTML structure "
                   f"29.1: <{start_heading['block_tag']} id="
                   f"\"{start_heading['block_id']}\">"
                   f"{' via the label rule' if start_heading['via_label_rule'] else ''}) "
                   f"to the {end_label} heading (HTML "
                   f"structure 29.1: "
                   f"<{end_heading['block_tag']} id="
                   f"\"{end_heading['block_id']}\">"
                   f"{' via the label rule' if end_heading['via_label_rule'] else ''})"),
        "start_span": [start_span[0], start_span[1]],
        "end_span": [end_span[0], end_span[1]],
        "start_marker_matched": text[start_span[0]:start_span[1]],
        "end_marker_matched": text[end_span[0]:end_span[1]],
        "mda_chars": end_span[0] - start_span[0],
        "html_29_1": html_diagnosis,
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


def fetch_filer(target, user_agent):
    """Fetch one filer's recorded annual filing and extract
    its MD&A: flattened first, HTML second, the windowed
    heading-plus-label path third. The accession must
    match the frozen fixture's — a different document
    stops the run for that filer. Returns (record,
    error_or_None)."""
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
        mda_text, mda_record, _ = freeze_from_html_29_1(
            text, mda_record, html, form=form)
        if mda_record["status"] == "frozen":
            via_label = (
                mda_record["html_29_1"]["start"]["heading"]
                ["via_label_rule"]
                or mda_record["html_29_1"]["end"]["heading"]
                ["via_label_rule"])
            method = ("html_structure_29_1_label_rule"
                      if via_label else "html_structure_29_1")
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
                       "separator), then by the 29.1 "
                       "heading-plus-subsection-label successor "
                       "classifier with windowed R3 (R1/R2/R3W/"
                       "R4/R5/R6, protocol §29.1; R3W replaces "
                       "R3 on the label path only), and "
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
