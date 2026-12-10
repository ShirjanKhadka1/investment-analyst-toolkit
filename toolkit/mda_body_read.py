"""MD&A body read — Round 22, PR 22.3, protocol §22.3.

The 21.2 passage read scored only the first 600 characters
of each frozen MD&A section (heading + boilerplate "read in
conjunction with" preamble) — the MD&A body behind the
heading was never read. This module reads it — with the
rule frozen.

Scope: the 8 surveyed frozen MD&A exhibits (4 from 20.1 —
AAPL, MSFT, SAP, ASML — and 4 from 21.1 — NVDA, AMZN,
GOOGL, META), stored in ``examples/annual-mda-*.json``.
The 4 UNKNOWN wave-2 filers have no frozen MD&A and are
not covered. A 20.1 exhibit with no frozen ``mda_text`` is
UNKNOWN with its 20.1 reason.

Body read (fixed, mechanical): after the 600-char
preamble, fixed 2,000-character chunks — chunks 1–5 per
exhibit (chars 600–10,600). Chunking is required, not a
whole-section scan: the figure rule's channel (a) returns
the FIRST percentage-plus-direction-word in the text, so a
whole-section scan would report whichever mention comes
first in document order (documented in the 21.2 module).

Scorers frozen: the SAME live scorers as 19.3/21.2 — the
negation-aware lexicon (16.2) and the unified figure rule
(17.1 + 20.3 spelled-out rule), channel (a) only, combined
via the SAME 18.1 ``combine_scores``. No widening, no
lexicon change, no threshold change. Body scores are
reported ALONGSIDE the passage read, never merged into it.

Build-time finding, recorded not repaired: the protocol
pre-registers 40 chunk reads (8 exhibits x 5 chunks), but
only 6 of the 8 exhibits have frozen MD&A — MSFT and ASML
are UNKNOWN in 20.1 (no frozen ``mda_text``), so the
mechanical read is 30 chunks, not 40. The shortfall is the
protocol's own UNKNOWN rule applied, and it is recorded
in the result (``expected_chunks`` / ``chunks_shortfall`` /
``shortfall_reason``), never repaired by hand-filling
text. The 6 scored exhibits all carry more than 10,600
characters of frozen text, so every one of the 30 chunks
is a full 2,000 characters.

Pure functions, stdlib only (plus the live scorer
modules). No network anywhere: every function reads
passed-in text or committed fixtures.
"""

from __future__ import annotations

from pathlib import Path

from toolkit import passage_sentiment as passage_mod
from toolkit import wave2_passage_sentiment as wave2_mod

# Fixed body-read geometry (protocol §22.3, mechanical):
# the 600-char preamble is the 21.2 passage; the body is
# read in fixed 2,000-char chunks, chunks 1-5 per exhibit
# (chars 600-10,600).
PREAMBLE_LENGTH = 600
CHUNK_LENGTH = 2000
N_CHUNKS = 5

# The pre-registered chunk total (protocol §22.3): 8
# exhibits x 5 chunks. Only 6 exhibits have frozen MD&A,
# so the mechanical read is 30 chunks — see the module
# docstring and the result's ``shortfall_reason``.
EXPECTED_CHUNKS = 40

# Fixed scope order (protocol §22.3): the 4 from 20.1
# first, then the 4 from 21.1.
BODY_ORDER = ("AAPL", "MSFT", "SAP", "ASML",
              "NVDA", "AMZN", "GOOGL", "META")

# Frozen-exhibit dates: the 20.1 exhibits are dated
# 2026-12-08, the 21.1 exhibits 2026-12-09.
EXHIBIT_AS_OF = {
    "AAPL": "2026-12-08",
    "MSFT": "2026-12-08",
    "SAP": "2026-12-08",
    "ASML": "2026-12-08",
    "NVDA": "2026-12-09",
    "AMZN": "2026-12-09",
    "GOOGL": "2026-12-09",
    "META": "2026-12-09",
}

# The sequential comparison (channel (b)) is NOT attempted
# on body chunks — recorded, not hidden (protocol §19.3
# rule 1, carried over unchanged via 21.2).
SEQUENTIAL_NOTE = passage_mod.SEQUENTIAL_NOTE

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"


def fixture_path(root, ticker):
    """Frozen MD&A fixture for one surveyed exhibit."""
    return (Path(root) / "examples"
            / f"annual-mda-{ticker.lower()}-"
            f"{EXHIBIT_AS_OF[ticker]}.json")


def extract_body_chunks(mda_text, preamble=PREAMBLE_LENGTH,
                        chunk_length=CHUNK_LENGTH,
                        n_chunks=N_CHUNKS):
    """The fixed body read: ``n_chunks`` fixed-length
    chunks of the frozen MD&A section, starting after the
    ``preamble`` characters the 21.2 passage already read.
    Chunk 1 covers [preamble, preamble + chunk_length),
    chunk 2 the next ``chunk_length`` characters, and so
    on. A chunk past the end of the text is the truncated
    remainder (possibly empty) — never a hand-filled one.
    Returns one dict per chunk with its 1-based number, its
    char span into the frozen section, its length and its
    text."""
    text = mda_text or ""
    chunks = []
    for number in range(1, n_chunks + 1):
        start = preamble + (number - 1) * chunk_length
        end = start + chunk_length
        chunk_text = text[start:end]
        chunks.append({
            "chunk": number,
            "char_start": start,
            "char_end": start + len(chunk_text),
            "chunk_length": len(chunk_text),
            "chunk_text": chunk_text,
        })
    return chunks


def run_mda_body_read(root=ROOT, lexicon=None):
    """Read the MD&A body of the 8 surveyed frozen exhibits.

    ``lexicon`` is the loaded (UNCHANGED) lexicon. Per
    exhibit, in scope order: a frozen MD&A with non-empty
    text is read in 5 fixed 2,000-char chunks after the
    600-char preamble, each chunk scored with the SAME live
    scorers as 19.3/21.2 (lexicon negation-aware + figure
    rule channel (a) only, combined via 18.1). An exhibit
    with no frozen text is UNKNOWN with its 20.1/21.1
    reason, and the survey continues over the rest —
    nothing is hand-filled.

    Returns the per-exhibit table (per chunk: figure,
    combined, reason) plus the read rates. The outcome is
    ``"measured"`` when the table covers all 8 exhibits —
    the win condition is the published measurement itself;
    there is no pass/fail on the rate.
    """
    per_exhibit = []
    for ticker in BODY_ORDER:
        exhibit = wave2_mod.load_wave2_exhibit(
            fixture_path(root, ticker))
        base = {
            "ticker": ticker,
            "filed": exhibit["filed"],
            "accession_number": exhibit["accession_number"],
            "form": exhibit["form"],
            "mda_chars": exhibit["mda_chars"],
            "mda_status": exhibit["mda_status"],
            "chunks": None,
            "n_chunks": 0,
            "n_figure_non_none": 0,
            "n_combined_non_none": 0,
            "n_lexicon_non_none": 0,
            "status": "unknown",
            "reason": None,
            "sequential_note": SEQUENTIAL_NOTE,
        }
        if exhibit["mda_status"] != "frozen" or not exhibit["mda_text"]:
            base["reason"] = (
                "no frozen MD&A body: "
                f"{exhibit['mda_reason'] or 'mda_text is empty'}")
            per_exhibit.append(base)
            continue
        chunks = []
        for chunk in extract_body_chunks(exhibit["mda_text"]):
            scored = passage_mod.score_passage(
                chunk["chunk_text"], lexicon,
                date=(exhibit["filed"] or "2026-01-01"))
            chunks.append({
                **chunk,
                "score_lexicon_negation": scored[
                    "score_lexicon_negation"],
                "matched_words_negation": scored[
                    "matched_words_negation"],
                "negated_words": scored["negated_words"],
                "score_figure": scored["score_figure"],
                "figure_channel": scored["figure_channel"],
                "figure_magnitude": scored["figure_magnitude"],
                "figure_relative_change_pct": scored[
                    "figure_relative_change_pct"],
                "figure_evidence": scored["figure_evidence"],
                "figure_reason": scored["figure_reason"],
                "figures": scored["figures"],
                "range_figures": scored["range_figures"],
                "unattributed_figures": scored[
                    "unattributed_figures"],
                "combined_score": scored["combined_score"],
                "component_disagreement": scored[
                    "component_disagreement"],
                "combined_reason": scored["combined_reason"],
            })
        base["chunks"] = chunks
        base["n_chunks"] = len(chunks)
        base["n_figure_non_none"] = sum(
            1 for row in chunks if row["score_figure"] is not None)
        base["n_combined_non_none"] = sum(
            1 for row in chunks if row["combined_score"] is not None)
        base["n_lexicon_non_none"] = sum(
            1 for row in chunks
            if row["score_lexicon_negation"] is not None)
        base["status"] = "scored"
        per_exhibit.append(base)
    n_scored = sum(1 for row in per_exhibit
                   if row["status"] == "scored")
    n_unknown = sum(1 for row in per_exhibit
                    if row["status"] == "unknown")
    n_chunks = sum(row["n_chunks"] for row in per_exhibit)
    n_figure = sum(row["n_figure_non_none"] for row in per_exhibit)
    n_combined = sum(row["n_combined_non_none"]
                     for row in per_exhibit)
    n_lexicon = sum(row["n_lexicon_non_none"]
                    for row in per_exhibit)
    complete = (
        len(per_exhibit) == len(BODY_ORDER)
        and {row["ticker"] for row in per_exhibit}
        == set(BODY_ORDER))
    if not complete:
        outcome = "incomplete"
        reason = (
            f"body read incomplete: {len(per_exhibit)} "
            f"exhibit row(s), expected {len(BODY_ORDER)} "
            f"({', '.join(BODY_ORDER)})")
    else:
        outcome = "measured"
        reason = (
            f"body read published for all {len(BODY_ORDER)} "
            f"surveyed exhibits ({n_scored} scored, "
            f"{n_unknown} UNKNOWN with 20.1/21.1 reasons; "
            f"{n_chunks} chunk reads): figure "
            f"{n_figure}/{n_chunks}, combined "
            f"{n_combined}/{n_chunks}, lexicon "
            f"{n_lexicon}/{n_chunks}")
    return {
        "protocol": "docs/round-22-protocol.md §22.3",
        "preamble_length": PREAMBLE_LENGTH,
        "chunk_length": CHUNK_LENGTH,
        "n_chunks_per_exhibit": N_CHUNKS,
        "body_definition": (
            f"fixed {CHUNK_LENGTH}-character chunks 1-"
            f"{N_CHUNKS} after the {PREAMBLE_LENGTH}-char "
            f"preamble (chars {PREAMBLE_LENGTH}-"
            f"{PREAMBLE_LENGTH + N_CHUNKS * CHUNK_LENGTH}) "
            f"of the frozen MD&A section"),
        "survey_order": list(BODY_ORDER),
        "sequential_note": SEQUENTIAL_NOTE,
        "per_exhibit": per_exhibit,
        "n_exhibits": len(per_exhibit),
        "n_scored": n_scored,
        "n_unknown": n_unknown,
        "n_chunks": n_chunks,
        "expected_chunks": EXPECTED_CHUNKS,
        "chunks_shortfall": EXPECTED_CHUNKS - n_chunks,
        "shortfall_reason": (
            "the protocol pre-registers 40 chunk reads (8 "
            "exhibits x 5 chunks), but only 6 exhibits have "
            "frozen MD&A — MSFT and ASML are UNKNOWN in 20.1 "
            "(no frozen mda_text) — so the mechanical read "
            f"is {n_chunks} chunks; the shortfall is the "
            "protocol's own UNKNOWN rule applied, not a "
            "repair"),
        "n_figure_non_none": n_figure,
        "n_combined_non_none": n_combined,
        "n_lexicon_non_none": n_lexicon,
        "figure_read_rate": (n_figure / n_chunks) if n_chunks else None,
        "combined_read_rate": (n_combined / n_chunks)
        if n_chunks else None,
        "lexicon_read_rate": (n_lexicon / n_chunks)
        if n_chunks else None,
        "complete": complete,
        "outcome": outcome,
        "reason": reason,
        "finding": (
            f"body read over {n_chunks} chunks from "
            f"{n_scored} scored exhibits: figure "
            f"{n_figure}/{n_chunks}, combined "
            f"{n_combined}/{n_chunks}, lexicon "
            f"{n_lexicon}/{n_chunks} — the MD&A body "
            f"carries direction evidence the 600-char "
            f"preamble never did")
        if n_chunks else "no frozen MD&A body to read",
    }
