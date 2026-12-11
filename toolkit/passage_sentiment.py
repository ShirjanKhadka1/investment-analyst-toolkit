"""Body-passage sentiment — Round 19, PR 19.3, protocol §19.3.

21 of 30 titles stay None under both live components — no
honest reading rule reaches them from the title alone. But
the title is not the whole record: the four frozen exhibit
texts (AAPL, ASML, SAP Q3 2026 in
``examples/earnings-guidance-2026-11-27.json``; TM Nov 2026
in ``examples/earnings-guidance-toyota-2026-12-01.json``)
carry the bodies behind four of the 30 titles. This module
asks whether the body carries direction evidence the title
lacks — by reading a FIXED passage behind each title with
the SAME live scorers, and reporting the passage score
ALONGSIDE the title score, never merged into it.

Passage (fixed, mechanical, protocol §19.3): for each of
the four frozen exhibits, the passage is the 600 characters
immediately following the title span in the frozen exhibit
text — ``exhibit_text[span_end : span_end+600]``. The
600-char window is the established sweep width (15.2:
SAP's titles came from 600-char sweeps). The title is
matched to its frozen exhibit by accession number (the
30-title fixture records the filing accession per title;
the guidance fixtures record theirs).

Span verification FIRST: ``exhibit_text[span_start :
span_end]`` must equal the title. If it does not verify
for an exhibit, that exhibit is UNKNOWN with the reason
and the survey continues over the rest — no hand-fill, no
re-spanning.

Scorers (fixed, UNCHANGED): the SAME live scorers run on
the passage string — the negation-aware lexicon (16.2) and
the unified figure rule (17.1, ``toolkit.figure_sentiment``)
with ``previous_title=None``, i.e. channel (a) only
(percentage + direction word). The sequential comparison
(channel (b)) is NOT attempted on passages: no
previous-quarter passage exists in the frozen record, and
a cross-filer comparison would be meaningless — recorded,
not hidden. Combined via the SAME 18.1 ``combine_scores``
(tie-break: disagreement abstains, recorded). The lexicon
is UNCHANGED. The figure rule is UNCHANGED. Title scores
stay the historical record; the passage score is reported
ALONGSIDE the title score, never merged into it.

No new lexicon words — widening the word list to fit
these titles is forbidden. No sequential comparison on
passages. The passage read does NOT replace the title read.

Pure functions, stdlib only (plus the live scorer
modules). No network anywhere: every function reads
passed-in text or fixtures.
"""

from toolkit import figure_sentiment as figure_mod
from toolkit import headlines as headlines_mod

# Fixed passage window (protocol §19.3): the 600 characters
# immediately following the title span.
PASSAGE_LENGTH = 600

# Fixed survey order (the 18.3 order, Toyota control last
# there; here the four exhibits in filer order).
SURVEY_ORDER = ("AAPL", "ASML", "SAP", "TM")

# The sequential comparison (channel (b)) is NOT attempted
# on passages — recorded, not hidden (protocol §19.3 rule 1).
SEQUENTIAL_NOTE = (
    "channel (b) NOT attempted on passages: no "
    "previous-quarter passage exists in the frozen record, "
    "and a cross-filer comparison would be meaningless")


def verify_span(exhibit_text, span_start, span_end, title):
    """Verify the title span against the frozen exhibit text.

    ``exhibit_text[span_start : span_end]`` must equal the
    title exactly. Returns a dict with ``verified`` (bool),
    the sliced ``span_text``, and a ``reason`` (None when
    verified). Never re-spans: a failed verification is
    reported, not repaired.
    """
    text = exhibit_text or ""
    span_text = text[span_start:span_end]
    if span_text == title:
        return {"verified": True, "span_text": span_text,
                "reason": None}
    return {
        "verified": False,
        "span_text": span_text,
        "reason": (
            f"span does not verify: exhibit_text"
            f"[{span_start}:{span_end}] is "
            f"{span_text[:120]!r}, expected title "
            f"{(title or '')[:120]!r}"),
    }


def extract_passage(exhibit_text, span_end, length=PASSAGE_LENGTH):
    """The fixed passage: ``length`` characters immediately
    following the title span end in the frozen exhibit text."""
    return (exhibit_text or "")[span_end:span_end + length]


def score_passage(passage, lexicon, date="2026-01-01",
                  direction_score=None):
    """Score one passage with the SAME live scorers as the
    titles — the negation-aware lexicon (16.2) and the
    unified figure rule (17.1) with ``previous_title=None``,
    i.e. channel (a) only. Combined via the SAME 18.1
    ``combine_scores``. The lexicon and the figure rule are
    UNCHANGED; this function only applies them to a passage
    string instead of a title string.

    ``direction_score`` (Round 26.3, protocol §26.3) is
    the optional sign-only direction read for the passage:
    it is passed through to ``combine_scores``, which uses
    it ONLY when both components are None and there is no
    component disagreement (reason ``"direction_only"``).
    The default None leaves the combination exactly 18.1 —
    the 19.3/21.2 passage reads are unchanged.

    Returns a dict with the passage, both component scores
    (with their evidence), and the combined score with its
    reason. The figure channel is never ``"sequential"``:
    no previous-quarter passage is passed in.
    """
    passage = passage or ""
    lexicon_result = headlines_mod.lexicon_sentiment(
        [{"text": passage, "date": date,
          "source": "EDGAR exhibit body passage"}],
        lexicon, word_boundary=True, negation=True)
    lexicon_item = lexicon_result["items"][0]
    lexicon_score = lexicon_result["score"]
    figure_result = figure_mod.score_title(
        passage, previous_title=None)
    figure_score = figure_result["score"]
    combined = figure_mod.combine_scores(
        lexicon_score, figure_score,
        figure_magnitude=figure_result["magnitude"],
        direction_score=direction_score)
    return {
        "passage": passage,
        "score_lexicon_negation": lexicon_score,
        "matched_words_negation": {
            "positive": sorted(
                lexicon_item.get("pos_words") or []),
            "negative": sorted(
                lexicon_item.get("neg_words") or []),
        },
        "negated_words": sorted(
            lexicon_item.get("negated_words") or []),
        "score_figure": figure_score,
        "figure_channel": figure_result["channel"],
        "figure_magnitude": figure_result["magnitude"],
        "figure_relative_change_pct": figure_result[
            "relative_change_pct"],
        "figure_evidence": figure_result["evidence"],
        "figure_reason": figure_result["reason"],
        "figures": figure_result["figures"],
        "range_figures": figure_result["range_figures"],
        "unattributed_figures": figure_result[
            "unattributed_figures"],
        "combined_score": combined["combined_score"],
        "component_disagreement": combined[
            "component_disagreement"],
        "combined_reason": combined["combined_reason"],
    }


def run_survey(title_records, exhibits, lexicon,
               title_combined_by_key):
    """Survey the four frozen exhibits' body passages.

    ``title_records`` is the 30-title fixture's ``"filers"``
    list; ``exhibits`` is a list of ``{"ticker",
    "accession_number", "exhibit_text"}`` dicts in survey
    order; ``lexicon`` is the loaded (UNCHANGED) lexicon;
    ``title_combined_by_key`` maps ``(ticker, quarter)`` to
    the title's 18.1 record — ``{"score_lexicon_negation",
    "score_figure", "combined_score"}`` — the historical
    record, reused here rather than recomputed.

    Per exhibit, in order: match the title by accession
    number (exactly one record must match), verify the span
    FIRST, extract the fixed 600-char passage, score it
    with the live scorers. A span that does not verify, a
    missing/ambiguous title match, or a missing title
    combined score makes that exhibit UNKNOWN with the
    reason — the survey continues over the rest, nothing is
    hand-filled and nothing is re-spanned.

    Returns the re-score table (title combined vs passage
    combined, per exhibit, both components recorded) plus
    the outcome: ``"gained"`` when >=1 previously-None
    title gains a combined score from its passage, ``"no_change"``
    when the table is complete and none does, ``"incomplete"``
    when the table does not cover all four exhibits.
    """
    per_exhibit = []
    for exhibit in exhibits:
        ticker = exhibit.get("ticker")
        accession = exhibit.get("accession_number")
        exhibit_text = exhibit.get("exhibit_text") or ""
        base = {
            "ticker": ticker,
            "accession_number": accession,
            "quarter": None,
            "title": None,
            "span_start": None,
            "span_end": None,
            "span_verified": False,
            "span_reason": None,
            "passage": None,
            "passage_length": PASSAGE_LENGTH,
            "title_score_lexicon_negation": None,
            "title_score_figure": None,
            "title_combined_score": None,
            "passage_score_lexicon_negation": None,
            "passage_matched_words_negation": None,
            "passage_negated_words": None,
            "passage_score_figure": None,
            "passage_figure_channel": None,
            "passage_figure_magnitude": None,
            "passage_figure_relative_change_pct": None,
            "passage_figure_evidence": None,
            "passage_figure_reason": None,
            "passage_figures": None,
            "passage_range_figures": None,
            "passage_unattributed_figures": None,
            "passage_combined_score": None,
            "passage_component_disagreement": None,
            "passage_combined_reason": None,
            "gained": False,
            "status": "unknown",
            "reason": None,
            "sequential_note": SEQUENTIAL_NOTE,
        }
        matches = [
            record for record in title_records
            if ((record.get("filing") or {}).get(
                    "accession_number") == accession)]
        if len(matches) != 1:
            base["reason"] = (
                f"{len(matches)} title record(s) in the "
                f"30-title fixture match accession "
                f"{accession}, expected exactly 1")
            per_exhibit.append(base)
            continue
        record = matches[0]
        base["quarter"] = record.get("quarter")
        base["title"] = record.get("title")
        base["span_start"] = record.get("span_start")
        base["span_end"] = record.get("span_end")
        span = verify_span(exhibit_text, record.get("span_start"),
                           record.get("span_end"),
                           record.get("title"))
        base["span_verified"] = span["verified"]
        base["span_reason"] = span["reason"]
        if not span["verified"]:
            base["reason"] = span["reason"]
            per_exhibit.append(base)
            continue
        title_key = (ticker, record.get("quarter"))
        title_combined = title_combined_by_key.get(title_key)
        if title_combined is None:
            base["reason"] = (
                f"no title combined score in the 18.1 record "
                f"for {ticker} {record.get('quarter')}")
            per_exhibit.append(base)
            continue
        base["title_score_lexicon_negation"] = title_combined.get(
            "score_lexicon_negation")
        base["title_score_figure"] = title_combined.get(
            "score_figure")
        base["title_combined_score"] = title_combined.get(
            "combined_score")
        passage = extract_passage(exhibit_text,
                                  record.get("span_end"))
        scored = score_passage(
            passage, lexicon,
            date=((record.get("filing") or {}).get("filed")
                  or "2026-01-01"))
        base["passage"] = scored["passage"]
        base["passage_score_lexicon_negation"] = scored[
            "score_lexicon_negation"]
        base["passage_matched_words_negation"] = scored[
            "matched_words_negation"]
        base["passage_negated_words"] = scored["negated_words"]
        base["passage_score_figure"] = scored["score_figure"]
        base["passage_figure_channel"] = scored["figure_channel"]
        base["passage_figure_magnitude"] = scored[
            "figure_magnitude"]
        base["passage_figure_relative_change_pct"] = scored[
            "figure_relative_change_pct"]
        base["passage_figure_evidence"] = scored["figure_evidence"]
        base["passage_figure_reason"] = scored["figure_reason"]
        base["passage_figures"] = scored["figures"]
        base["passage_range_figures"] = scored["range_figures"]
        base["passage_unattributed_figures"] = scored[
            "unattributed_figures"]
        base["passage_combined_score"] = scored["combined_score"]
        base["passage_component_disagreement"] = scored[
            "component_disagreement"]
        base["passage_combined_reason"] = scored["combined_reason"]
        base["gained"] = (
            base["title_combined_score"] is None
            and base["passage_combined_score"] is not None)
        base["status"] = "scored"
        per_exhibit.append(base)
    n_scored = sum(1 for row in per_exhibit
                   if row["status"] == "scored")
    n_span_verified = sum(1 for row in per_exhibit
                          if row["span_verified"])
    gained_rows = [row for row in per_exhibit if row["gained"]]
    complete = (
        len(per_exhibit) == len(SURVEY_ORDER)
        and {row["ticker"] for row in per_exhibit}
        == set(SURVEY_ORDER))
    if not complete:
        outcome = "incomplete"
        reason = (
            f"survey incomplete: {len(per_exhibit)} exhibit "
            f"row(s), expected {len(SURVEY_ORDER)} "
            f"({', '.join(SURVEY_ORDER)})")
    elif gained_rows:
        outcome = "gained"
        reason = (
            f"{len(gained_rows)} previously-None title(s) "
            f"gain(s) a combined score from the body passage: "
            + ", ".join(
                f"{row['ticker']} {row['quarter']} "
                f"(title None -> passage "
                f"{row['passage_combined_score']})"
                for row in gained_rows))
    else:
        outcome = "no_change"
        reason = (
            "re-score table published for all four frozen "
            "exhibits; no previously-None title gains a "
            "combined score from its passage")
    return {
        "protocol": "docs/round-19-protocol.md §19.3",
        "passage_length": PASSAGE_LENGTH,
        "survey_order": list(SURVEY_ORDER),
        "sequential_note": SEQUENTIAL_NOTE,
        "per_exhibit": per_exhibit,
        "n_exhibits": len(per_exhibit),
        "n_span_verified": n_span_verified,
        "n_scored": n_scored,
        "n_gained": len(gained_rows),
        "gained": [f"{row['ticker']} {row['quarter']}"
                   for row in gained_rows],
        "complete": complete,
        "outcome": outcome,
        "reason": reason,
    }
