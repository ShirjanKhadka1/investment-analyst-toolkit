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

Round 23.2 extension (protocol §23.2): the fixed
classifier converts PG, so ``run_mda_body_read`` takes an
optional scope (``body_order`` / ``exhibit_as_of`` /
``expected_chunks`` / ``protocol`` / ``shortfall_note``)
and the 23.2 scope adds JPM + PG (10 exhibits, 50
expected chunks). The defaults are the 22.3 scope above
and the published 22.3 result never moves. PG is scored
(91,880 frozen chars, all 5 chunks full 2,000
characters); JPM is UNKNOWN (the fixed rule's freeze
attempt is rejected by the 21.1 mechanical verification),
so the mechanical read is 35 chunks, not the protocol's
"40 chunks if both land" — the shortfall is JPM, recorded
not repaired.

Round 24.2 extension (protocol §24.2): the HTML-structure
reader converts MSFT, so the 24.2 scope is the same 10
exhibits with the MSFT/JPM dates updated to the 2026-12-11
re-freeze (PG stays 2026-12-10). MSFT is scored (51,259
frozen chars, all 5 chunks full 2,000 characters); JPM is
UNKNOWN (no Item 7A end boundary exists after the true
MD&A start), so the mechanical read is 40 chunks (8
scored), not 50 — the shortfall is ASML and JPM, recorded
not repaired. The 23.2 scope is unchanged by this
extension.

Round 26.2 extension (protocol §26.2): the new exhibit NFLX
converts (flattened classifier first try, 37,511 frozen
chars), so the 26.2 scope is the same 10 exhibits as 24.2
plus NFLX. NFLX is scored (all 5 chunks full 2,000
characters); ASML and JPM stay UNKNOWN, so the mechanical
read is 45 chunks (9 scored), not 55 — the shortfall is
ASML and JPM, recorded not repaired. The 22.3, 23.2 and
24.2 scopes are unchanged by this extension.

Round 26.3 extension (protocol §26.3): the sign-only
direction channel. ``run_mda_body_read`` takes an
optional ``direction_fallback`` (default False): when
on, each chunk also carries the direction column —
``direction_sign`` (+1.0 / -1.0 / None),
``direction_words`` and ``direction_mixed``, computed
by ``figure_sentiment.score_direction`` from the FIXED
12-word list with the 16.2 negation check — and the
chunk's combined score is extended by the direction
fallback (18.1 first; the direction sign supplies the
score only when both components are None and there is
no component disagreement, reason ``"direction_only"``).
The default (off) is the unchanged 18.1 body read: the
chunk rows are byte-identical to the published 24.2
record, so every earlier section's frozen re-eval still
reproduces exactly. The figure rule is UNCHANGED —
``DIRECTION_WINDOW`` stays 3, no magnitude is scored
from direction words, no new words — and the 23.3
diagnostic's (a)–(d) classification is untouched: it
classifies the figure rule, which does not move. The
direction column is recorded in the ``round_26_3`` eval
section only.

Round 27.2 extension (protocol §27.2): the new exhibit
HMC is UNKNOWN — the Item 5 start heading is located in
both representations (flat 326237-326281) but the Item 6
end marker has no section-heading occurrence after it in
either (its section heading at flat 431577-431619 is
followed by an index subsection label 'A.', which the
established classifier reads as a mention — the ASML
shape), so no end boundary exists and no span is frozen.
The 27.2 scope is the same 11 exhibits as 26.2 plus HMC;
the mechanical read stays at 45 chunks (9 scored — ASML,
JPM and HMC UNKNOWN), recorded not repaired. The 22.3,
23.2, 24.2 and 26.2 scopes are unchanged by this
extension, and their published results never move.

Round 28.1 extension (protocol §28.1): ASML and HMC are
re-judged under the pre-registered
heading-plus-subsection-label rule (R1–R6) and neither
converts — ASML's candidates are rejected by R3 (the
block after each 'A.' label carries 5 and 2 words with
0 sentence terminators: the back-index listing), and
HMC's end candidate is rejected by R3 (the block after
the 'A. Directors and Senior Management' label carries
45 words with 1 sentence terminator, below R3's
pre-registered 50 words and two terminators; R1, R2 and
R6 all pass). The 28.1 scope is the same 12 exhibits as
27.2 with the ASML/HMC fixture dates updated to the
2026-12-12 re-judgement; the mechanical read stays at
45 chunks (9 scored — ASML, JPM and HMC UNKNOWN),
recorded not repaired. The 22.3, 23.2, 24.2, 26.2 and
27.2 scopes are unchanged by this extension, and their
published results never move.

Round 29.1 extension (protocol §29.1): ASML and HMC are
re-judged under the windowed-R3 rule (R3W replaces R3
on the heading-plus-label path only; constants 3
blocks / 5 words / 100 words / 50/2 pre-registered).
HMC converts — its end candidate's window holds the
45-word lead block as an opening fragment, then
narrative blocks of 190 and 171 words (first narrative
at position 2, window total 406), and the span passes
R4 and R5 (105,340 chars, 103 narrative blocks) — so
HMC is scored and contributes its five chunks. ASML
does not convert (the negative control): both
candidates' windows hold only short stubs and 1-word
digit-led page numbers before the next subsection's
label stops the window (window totals 6 and 3 words,
no narrative block), so ASML stays UNKNOWN with the
measured R3W reasons. The 29.1 scope is the same 12
exhibits as 28.1 with the ASML/HMC fixture dates
updated to the 2026-12-13 re-judgement; the mechanical
read is 50 chunks (10 scored — ASML and JPM UNKNOWN),
recorded not repaired. The 22.3, 23.2, 24.2, 26.2,
27.2 and 28.1 scopes are unchanged by this extension,
and their published results never move.

Pure functions, stdlib only (plus the live scorer
modules). No network anywhere: every function reads
passed-in text or committed fixtures.
"""

from __future__ import annotations

from pathlib import Path

from toolkit import figure_sentiment as figure_mod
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

# Round 23.2 extension (protocol §23.2): the fixed
# classifier converts PG, so the body read extends to the
# two re-frozen exhibits — JPM (UNKNOWN: the fixed rule's
# freeze attempt is rejected by the mechanical verification)
# and PG (frozen 2026-12-10). The extended scope is 10
# exhibits x 5 chunks = 50 expected; the protocol's "40
# chunks if both land" is the expected SCORED count (8
# scored exhibits), and the mechanical read is 35 (7
# scored — JPM joins MSFT and ASML as UNKNOWN). The 22.3
# scope above is the default and the published 22.3 result
# never moves.
BODY_ORDER_23_2 = BODY_ORDER + ("JPM", "PG")
EXHIBIT_AS_OF_23_2 = {
    **EXHIBIT_AS_OF,
    "JPM": "2026-12-10",
    "PG": "2026-12-10",
}
EXPECTED_CHUNKS_23_2 = 50
SHORTFALL_NOTE_23_2 = (
    "MSFT, ASML and JPM are UNKNOWN (MSFT and ASML in 20.1, "
    "JPM in 21.1 as re-frozen in 23.2 — no frozen mda_text)")

# Round 24.2 extension (protocol §24.2): the HTML-structure
# reader converts MSFT, so the body read extends to the two
# re-frozen exhibits — MSFT (frozen 2026-12-11) and JPM
# (UNKNOWN: the Item 7A end marker has no section-heading
# occurrence after the true MD&A start in any
# representation, so no end boundary exists for a frozen
# span). The scope is the same 10 exhibits as 23.2 with the
# MSFT/JPM dates updated (PG stays 2026-12-10); the
# mechanical read is 40 chunks (8 scored — JPM joins ASML
# as UNKNOWN). The 22.3 scope above is the default and the
# published 22.3 result never moves; the 23.2 scope is
# unchanged by this extension.
BODY_ORDER_24_2 = BODY_ORDER_23_2
EXHIBIT_AS_OF_24_2 = {
    **EXHIBIT_AS_OF_23_2,
    "MSFT": "2026-12-11",
    "JPM": "2026-12-11",
}
EXPECTED_CHUNKS_24_2 = 50
SHORTFALL_NOTE_24_2 = (
    "ASML and JPM are UNKNOWN (ASML in 20.1, JPM in 21.1 "
    "as re-frozen in 24.2 — no frozen mda_text)")

# Round 26.2 extension (protocol §26.2): the new exhibit
# NFLX converts, so the body read extends to the one new
# re-frozen exhibit — NFLX (frozen 2026-12-11, 37,511 chars,
# flattened classifier first try). The scope is the same 10
# exhibits as 24.2 plus NFLX; the mechanical read is 45
# chunks (9 scored — ASML and JPM stay UNKNOWN). The 22.3,
# 23.2 and 24.2 scopes are unchanged by this extension, and
# their published results never move.
BODY_ORDER_26_2 = BODY_ORDER_24_2 + ("NFLX",)
EXHIBIT_AS_OF_26_2 = {
    **EXHIBIT_AS_OF_24_2,
    "NFLX": "2026-12-11",
}
EXPECTED_CHUNKS_26_2 = 55
SHORTFALL_NOTE_26_2 = (
    "ASML and JPM are UNKNOWN (ASML in 20.1, JPM in 21.1 "
    "as re-frozen in 24.2 — no frozen mda_text)")

# Round 27.2 extension (protocol §27.2): the new exhibit
# HMC is UNKNOWN (frozen attempt 2026-12-11: the Item 5
# start heading is located in both representations, flat
# 326237-326281, but the Item 6 end marker has no
# section-heading occurrence after it in either — its
# section heading at flat 431577-431619 is followed by an
# index subsection label 'A.', read as a mention, the ASML
# shape — so no end boundary exists and no span is
# frozen). The scope is the same 11 exhibits as 26.2 plus
# HMC; the mechanical read stays at 45 chunks (9 scored —
# ASML, JPM and HMC UNKNOWN). The 22.3, 23.2, 24.2 and
# 26.2 scopes are unchanged by this extension, and their
# published results never move.
BODY_ORDER_27_2 = BODY_ORDER_26_2 + ("HMC",)
EXHIBIT_AS_OF_27_2 = {
    **EXHIBIT_AS_OF_26_2,
    "HMC": "2026-12-11",
}
EXPECTED_CHUNKS_27_2 = 60
SHORTFALL_NOTE_27_2 = (
    "ASML, JPM and HMC are UNKNOWN (ASML in 20.1, JPM in "
    "21.1 as re-frozen in 24.2, HMC in 27.2 — no frozen "
    "mda_text)")

# Round 28.1 extension (protocol §28.1): ASML and HMC are
# re-judged under the heading-plus-subsection-label rule
# (R1-R6, thresholds pre-registered) and neither converts
# — ASML's candidates are rejected by R3 (5 and 2 words,
# 0 sentence terminators after the 'A.' labels: the
# back-index listing) and HMC's end candidate is
# rejected by R3 (45 words, 1 sentence terminator after
# the label, below R3's 50-word / two-terminator minimum;
# R1, R2 and R6 pass). The scope is the same 12 exhibits
# as 27.2 with the ASML/HMC fixture dates updated to the
# 2026-12-12 re-judgement; the mechanical read stays at
# 45 chunks (9 scored — ASML, JPM and HMC UNKNOWN). The
# 22.3, 23.2, 24.2, 26.2 and 27.2 scopes are unchanged
# by this extension, and their published results never
# move.
BODY_ORDER_28_1 = BODY_ORDER_27_2
EXHIBIT_AS_OF_28_1 = {
    **EXHIBIT_AS_OF_27_2,
    "ASML": "2026-12-12",
    "HMC": "2026-12-12",
}
EXPECTED_CHUNKS_28_1 = 60
SHORTFALL_NOTE_28_1 = (
    "ASML, JPM and HMC are UNKNOWN (ASML and HMC "
    "re-judged under the 28.1 heading-plus-label rule "
    "and rejected by R3, JPM in 21.1 as re-frozen in "
    "24.2 — no frozen mda_text)")

# Round 29.1 extension (protocol §29.1): ASML and HMC
# are re-judged under the windowed-R3 rule (R3W: 3-block
# window, 5-word fragment floor, 100-word window total;
# constants pre-registered). HMC converts — its end
# candidate's window holds the 45-word lead fragment,
# then 190- and 171-word narrative blocks (total 406),
# and the span passes R4/R5 (105,340 chars, 103
# narrative blocks) — and is scored. ASML stays UNKNOWN
# (the negative control: window totals 6 and 3 words,
# no narrative block before the next subsection's label
# stops the window). The scope is the same 12 exhibits
# as 28.1 with the ASML/HMC fixture dates updated to
# the 2026-12-13 re-judgement; the mechanical read is
# 50 chunks (10 scored — ASML and JPM UNKNOWN). The
# 22.3, 23.2, 24.2, 26.2, 27.2 and 28.1 scopes are
# unchanged by this extension, and their published
# results never move.
BODY_ORDER_29_1 = BODY_ORDER_28_1
EXHIBIT_AS_OF_29_1 = {
    **EXHIBIT_AS_OF_28_1,
    "ASML": "2026-12-13",
    "HMC": "2026-12-13",
}
EXPECTED_CHUNKS_29_1 = 60
SHORTFALL_NOTE_29_1 = (
    "ASML and JPM are UNKNOWN (ASML re-judged under "
    "the 29.1 windowed-R3 rule and rejected by R3W, "
    "JPM in 21.1 as re-frozen in 24.2 — no frozen "
    "mda_text)")

# Round 30.3 extension (protocol §30.3): the named
# exhibit Sony (SONY) is UNKNOWN (attempted
# 2026-12-14, Form 20-F accession 0001193125-26-274893:
# the Item 5 start heading is located, flat
# 342865-342909, but the Item 6 end candidate is
# rejected by R2, R3W and R6 — the block after the
# marker is a bare 'A.' with the label text in the
# following block, the R3W window totals 66 words with
# no narrative block, and the contents fragment
# 'txa28719_20' does not match the candidate block's
# missing id — so no end boundary exists and no span
# is frozen). The scope is the same 12 exhibits as
# 29.1 plus SONY; the mechanical read stays at 50
# chunks (10 scored — ASML, JPM and SONY UNKNOWN). The
# 22.3, 23.2, 24.2, 26.2, 27.2, 28.1 and 29.1 scopes
# are unchanged by this extension, and their published
# results never move.
BODY_ORDER_30_3 = BODY_ORDER_29_1 + ("SONY",)
EXHIBIT_AS_OF_30_3 = {
    **EXHIBIT_AS_OF_29_1,
    "SONY": "2026-12-14",
}
EXPECTED_CHUNKS_30_3 = 65
SHORTFALL_NOTE_30_3 = (
    "ASML, JPM and SONY are UNKNOWN (ASML re-judged "
    "under the 29.1 windowed-R3 rule and rejected by "
    "R3W, JPM in 21.1 as re-frozen in 24.2, SONY "
    "attempted in 30.3 and rejected by R2/R3W/R6 — "
    "no frozen mda_text)")

# The sequential comparison (channel (b)) is NOT attempted
# on body chunks — recorded, not hidden (protocol §19.3
# rule 1, carried over unchanged via 21.2).
SEQUENTIAL_NOTE = passage_mod.SEQUENTIAL_NOTE

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"


def fixture_path(root, ticker, exhibit_as_of=None):
    """Frozen MD&A fixture for one surveyed exhibit.

    ``exhibit_as_of`` maps tickers to fixture dates; the
    default is the 22.3 map. The Round 23.2 extension passes
    the 23.2 map (JPM/PG 2026-12-10)."""
    dates = exhibit_as_of or EXHIBIT_AS_OF
    return (Path(root) / "examples"
            / f"annual-mda-{ticker.lower()}-"
            f"{dates[ticker]}.json")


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


def run_mda_body_read(root=ROOT, lexicon=None, body_order=None,
                      exhibit_as_of=None, expected_chunks=None,
                      protocol=None, shortfall_note=None,
                      direction_fallback=False):
    """Read the MD&A body of the surveyed frozen exhibits.

    ``lexicon`` is the loaded (UNCHANGED) lexicon. Per
    exhibit, in scope order: a frozen MD&A with non-empty
    text is read in 5 fixed 2,000-char chunks after the
    600-char preamble, each chunk scored with the SAME live
    scorers as 19.3/21.2 (lexicon negation-aware + figure
    rule channel (a) only, combined via 18.1). An exhibit
    with no frozen text is UNKNOWN with its 20.1/21.1
    reason, and the survey continues over the rest —
    nothing is hand-filled.

    ``body_order`` / ``exhibit_as_of`` / ``expected_chunks``
    / ``protocol`` / ``shortfall_note`` default to the 22.3
    scope; the Round 23.2 extension passes the 23.2 scope
    (10 exhibits incl. JPM/PG, 50 expected chunks). The
    defaults reproduce the published 22.3 result exactly.

    ``direction_fallback`` (Round 26.3, protocol §26.3):
    when True, each chunk also carries the sign-only
    direction column (``direction_sign`` /
    ``direction_words`` / ``direction_mixed`` /
    ``direction_evidence``) and its combined score is
    extended by the direction fallback — 18.1 first, the
    direction sign only when both components are None and
    there is no component disagreement. The result then
    also carries ``n_direction_non_none`` and
    ``direction_read_rate``. When False (the default) the
    chunk rows are exactly the 18.1 body read and no
    direction key appears anywhere, so every earlier
    section reproduces its published record byte for byte.

    Returns the per-exhibit table (per chunk: figure,
    combined, reason) plus the read rates. The outcome is
    ``"measured"`` when the table covers all exhibits in
    scope — the win condition is the published measurement
    itself; there is no pass/fail on the rate.
    """
    body_order = body_order or BODY_ORDER
    exhibit_as_of = exhibit_as_of or EXHIBIT_AS_OF
    expected_chunks = (EXPECTED_CHUNKS if expected_chunks is None
                       else expected_chunks)
    protocol = protocol or "docs/round-22-protocol.md §22.3"
    if shortfall_note is None:
        shortfall_note = (
            "MSFT and ASML are UNKNOWN in 20.1 "
            "(no frozen mda_text)")
    per_exhibit = []
    for ticker in body_order:
        exhibit = wave2_mod.load_wave2_exhibit(
            fixture_path(root, ticker, exhibit_as_of))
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
            direction = None
            if direction_fallback:
                direction = figure_mod.score_direction(
                    chunk["chunk_text"])
            scored = passage_mod.score_passage(
                chunk["chunk_text"], lexicon,
                date=(exhibit["filed"] or "2026-01-01"),
                direction_score=(
                    direction["direction_sign"]
                    if direction is not None else None))
            row = {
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
            }
            if direction is not None:
                row["direction_sign"] = direction[
                    "direction_sign"]
                row["direction_words"] = direction[
                    "direction_words"]
                row["direction_mixed"] = direction[
                    "direction_mixed"]
                row["direction_evidence"] = direction[
                    "direction_evidence"]
            chunks.append(row)
        base["chunks"] = chunks
        base["n_chunks"] = len(chunks)
        base["n_figure_non_none"] = sum(
            1 for row in chunks if row["score_figure"] is not None)
        base["n_combined_non_none"] = sum(
            1 for row in chunks if row["combined_score"] is not None)
        base["n_lexicon_non_none"] = sum(
            1 for row in chunks
            if row["score_lexicon_negation"] is not None)
        if direction_fallback:
            base["n_direction_non_none"] = sum(
                1 for row in chunks
                if row["direction_sign"] is not None)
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
    n_direction = None
    if direction_fallback:
        n_direction = sum(
            row.get("n_direction_non_none", 0)
            for row in per_exhibit)
    complete = (
        len(per_exhibit) == len(body_order)
        and {row["ticker"] for row in per_exhibit}
        == set(body_order))
    if not complete:
        outcome = "incomplete"
        reason = (
            f"body read incomplete: {len(per_exhibit)} "
            f"exhibit row(s), expected {len(body_order)} "
            f"({', '.join(body_order)})")
    else:
        outcome = "measured"
        reason = (
            f"body read published for all {len(body_order)} "
            f"surveyed exhibits ({n_scored} scored, "
            f"{n_unknown} UNKNOWN with 20.1/21.1 reasons; "
            f"{n_chunks} chunk reads): figure "
            f"{n_figure}/{n_chunks}, combined "
            f"{n_combined}/{n_chunks}, lexicon "
            f"{n_lexicon}/{n_chunks}")
        if direction_fallback:
            reason += (f", direction {n_direction}/{n_chunks}")
    result = {
        "protocol": protocol,
        "preamble_length": PREAMBLE_LENGTH,
        "chunk_length": CHUNK_LENGTH,
        "n_chunks_per_exhibit": N_CHUNKS,
        "body_definition": (
            f"fixed {CHUNK_LENGTH}-character chunks 1-"
            f"{N_CHUNKS} after the {PREAMBLE_LENGTH}-char "
            f"preamble (chars {PREAMBLE_LENGTH}-"
            f"{PREAMBLE_LENGTH + N_CHUNKS * CHUNK_LENGTH}) "
            f"of the frozen MD&A section"),
        "survey_order": list(body_order),
        "sequential_note": SEQUENTIAL_NOTE,
        "per_exhibit": per_exhibit,
        "n_exhibits": len(per_exhibit),
        "n_scored": n_scored,
        "n_unknown": n_unknown,
        "n_chunks": n_chunks,
        "expected_chunks": expected_chunks,
        "chunks_shortfall": expected_chunks - n_chunks,
        "shortfall_reason": (
            f"the protocol pre-registers {expected_chunks} "
            f"chunk reads ({len(body_order)} exhibits x "
            f"{N_CHUNKS} chunks), but only {n_scored} exhibits "
            f"have frozen MD&A — {shortfall_note} — so the "
            f"mechanical read is {n_chunks} chunks; the "
            f"shortfall is the protocol's own UNKNOWN rule "
            f"applied, not a repair"),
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
    if direction_fallback:
        result["n_direction_non_none"] = n_direction
        result["direction_read_rate"] = (
            (n_direction / n_chunks) if n_chunks else None)
        if n_chunks:
            result["finding"] = (
                f"body read over {n_chunks} chunks from "
                f"{n_scored} scored exhibits: figure "
                f"{n_figure}/{n_chunks}, combined "
                f"{n_combined}/{n_chunks}, lexicon "
                f"{n_lexicon}/{n_chunks}, direction "
                f"{n_direction}/{n_chunks} — the MD&A body "
                f"carries direction evidence the 600-char "
                f"preamble never did")
    return result
