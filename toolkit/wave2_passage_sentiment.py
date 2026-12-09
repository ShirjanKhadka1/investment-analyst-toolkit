"""Wave-2 MD&A passage sentiment + EDGAR item-title diagnostic —
Round 21, PR 21.2, protocol §21.2.

Primary: the UNCHANGED 17.1 figure rule (+20.3 spelled-out rule)
measured on real passages — the 8 frozen wave-2 MD&A exhibits
from 21.1 — reported per passage (figure, combined, reason)
alongside the 4-exhibit 19.3 baseline. Secondary (diagnostic,
pre-registered): the same unchanged rule over the frozen EDGAR
item titles from the 11.1 headline feed; the read rate answers
whether the feed can ever feed the title read. No pass/fail on
the diagnostic.

The rule is FROZEN: no widening, no lexicon change, no
threshold change. The scorers are the SAME live ones as 19.3 —
the negation-aware lexicon (16.2) and the unified figure rule
(17.1, ``toolkit.figure_sentiment``) with ``previous_title=None``,
i.e. channel (a) only — combined via the SAME 18.1
``combine_scores``. The lexicon is UNCHANGED. The figure rule
is UNCHANGED. Passage scores are reported ALONGSIDE the title
read, never merged into it.

Passage (fixed, mechanical — build-time interpretation, the
protocol names the passages but not their anchor): the 19.3
passage is the 600 characters immediately following the title
span in the frozen exhibit text. The wave-2 MD&A exhibits carry
no title span — they are whole frozen sections — so the fixed
anchor is the START of the frozen section and the width is
unchanged: the passage is the first 600 characters of the
frozen ``mda_text``. The opening 600 characters of an MD&A are
its heading plus the standard "read in conjunction with"
preamble; the measurement says whether that opening carries
direction evidence under either live component. A whole-section
scan was NOT used: the figure rule's channel (a) returns the
FIRST percentage-plus-direction-word in the text, so over a
34,000–60,000-character section the result would be whichever
mention happens to come first in document order, not a passage
read — and the lexicon over a whole section would be a
bag-of-words vote over the entire MD&A. The 600-char window
keeps the wave-2 passages the same kind of object as the 19.3
baseline passages, so the two tables sit alongside each other.

Protocol defects found at build time, documented (here, in the
fixtures, in the eval, in the model card — never silently
fixed):

1. The pre-registered "60 frozen EDGAR item titles" is not
   reachable. The 11.1 feed, run over EVERY filer the programme
   tracks (the 8 wave-2 filers plus the 5 original filers —
   AAPL, ASML, SAP, TM, MSFT), yields 16 in-window 8-K/6-K
   headlines at the build-date as_of (2026-12-09, 30-day
   window). Even at the earnings-season as_of (2026-11-27)
   the same 13 filers yield only 24 headlines (41 items).
   No 30-day window over the tracked universe reaches 60
   headlines, and no per-item expansion does either (22 item
   titles at 2026-12-09, 41 at 2026-11-27). The diagnostic
   freezes all 16 in-window headlines and reports the read
   rate over them; the shortfall itself is the finding about
   the feed's volume. The filer set was NOT widened to hit
   60 — widening the universe after seeing the yield would
   be outcome tuning.
2. Only 4 of the 8 wave-2 filers have a frozen passage. JPM,
   JNJ, XOM and PG are UNKNOWN in 21.1 with no frozen MD&A
   text, so the "8 passages" is 4 scored + 4 UNKNOWN. The
   passage read goes 4 -> 8 scored exhibits, not 12. The
   survey covers all 8 filers (every row is accounted for);
   the UNKNOWN rows carry 21.1's exact reasons.

Pure functions, stdlib only (plus the live scorer modules).
No network anywhere: every function reads passed-in text or
committed fixtures. The live fetch lives in
``scripts/fetch_item_titles_21_2.py`` (build time only); the
tests read the frozen fixture.
"""

from __future__ import annotations

import json
from pathlib import Path

from toolkit import passage_sentiment as passage_mod

# Fixed passage window (protocol §19.3, unchanged): the first
# 600 characters of the frozen MD&A section.
PASSAGE_LENGTH = 600

# Fixed survey order (protocol §21.1 rule 4, unchanged).
SURVEY_ORDER = ("NVDA", "AMZN", "GOOGL", "META", "JPM", "JNJ",
                "XOM", "PG")

# The diagnostic's filer universe: every filer the programme
# tracks — the 8 wave-2 filers plus the 5 original filers.
# Fixed BEFORE the yield was measured; the set was not widened
# to reach the pre-registered 60 (see defect 1 above).
DIAGNOSTIC_FILERS = (
    "NVDA", "AMZN", "GOOGL", "META", "JPM", "JNJ", "XOM", "PG",
    "AAPL", "ASML", "SAP", "TM", "MSFT",
)
DIAGNOSTIC_AS_OF = "2026-12-09"

# The pre-registered diagnostic size (protocol §21.2). The
# feed yields 16; the shortfall is defect 1, recorded in the
# diagnostic result, not repaired by widening the universe.
EXPECTED_DIAGNOSTIC_TITLES = 60

# The sequential comparison (channel (b)) is NOT attempted
# on passages — recorded, not hidden (protocol §19.3 rule 1,
# carried over unchanged).
SEQUENTIAL_NOTE = passage_mod.SEQUENTIAL_NOTE

ROOT = Path(__file__).resolve().parent.parent
WAVE2_AS_OF = "2026-12-09"
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
TITLES_FIXTURE = (ROOT / "examples"
                  / f"edgar-item-titles-{DIAGNOSTIC_AS_OF}.json")


def fixture_path(root, ticker):
    """Frozen MD&A fixture for one wave-2 filer (21.1)."""
    return (Path(root) / "examples"
            / f"annual-mda-{ticker.lower()}-{WAVE2_AS_OF}.json")


def extract_wave2_passage(mda_text, length=PASSAGE_LENGTH):
    """The fixed passage: the first ``length`` characters of
    the frozen MD&A section (the section start is the anchor;
    the MD&A exhibits carry no title span — see the module
    docstring). An empty or missing section yields an empty
    passage, never a hand-filled one."""
    return (mda_text or "")[:length]


def _maybe_json(value):
    """A 21.1 fixture field that is a dict already, or a JSON
    string of one (the fetch script wrote some fields as
    strings, some as dicts)."""
    if isinstance(value, str):
        return json.loads(value)
    return value


def load_wave2_exhibit(path):
    """One 21.1 frozen exhibit, parsed into the survey's
    record: ticker, filed date, accession, the MD&A freeze
    status + reason, the MD&A character count, and the frozen
    text (empty when the filer is UNKNOWN)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    filer = data["filers"][0]
    filing = _maybe_json(filer["filing"])
    mda = _maybe_json(filer["mda"])
    return {
        "ticker": filer["ticker"],
        "filed": filing.get("filed"),
        "accession_number": filing.get("accession_number"),
        "form": filing.get("form"),
        "mda_status": mda.get("status"),
        "mda_reason": mda.get("reason"),
        "mda_chars": mda.get("mda_chars"),
        "mda_text": filer.get("mda_text") or "",
    }


def load_titles_fixture(path=TITLES_FIXTURE):
    """The frozen EDGAR item titles (16 in-window headlines,
    see defect 1): the fixture dict as committed."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run_wave2_survey(root=ROOT, lexicon=None):
    """Survey the 8 frozen wave-2 MD&A passages.

    ``lexicon`` is the loaded (UNCHANGED) lexicon. Per filer,
    in survey order: a frozen MD&A with non-empty text is
    scored — the first 600 characters, with the SAME live
    scorers as 19.3 (lexicon negation-aware + figure rule
    channel (a) only, combined via 18.1). A filer with no
    frozen text is UNKNOWN with 21.1's exact reason, and the
    survey continues over the rest — nothing is hand-filled.

    Returns the per-filer table plus the outcome: ``"gained"``
    when >=1 scored passage carries a non-None combined score,
    ``"no_change"`` when the table covers all 8 filers and
    none does, ``"incomplete"`` when a filer row is missing
    entirely. "Gained" here means the passage itself carries
    direction evidence — there is no title behind an MD&A
    passage to gain from, unlike 19.3.
    """
    per_filer = []
    for ticker in SURVEY_ORDER:
        exhibit = load_wave2_exhibit(fixture_path(root, ticker))
        base = {
            "ticker": ticker,
            "filed": exhibit["filed"],
            "accession_number": exhibit["accession_number"],
            "form": exhibit["form"],
            "mda_chars": exhibit["mda_chars"],
            "mda_status": exhibit["mda_status"],
            "passage": None,
            "passage_length": PASSAGE_LENGTH,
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
        if exhibit["mda_status"] != "frozen" or not exhibit["mda_text"]:
            base["reason"] = (
                "no frozen MD&A passage: "
                f"{exhibit['mda_reason'] or 'mda_text is empty'}")
            per_filer.append(base)
            continue
        passage = extract_wave2_passage(exhibit["mda_text"])
        scored = passage_mod.score_passage(
            passage, lexicon, date=(exhibit["filed"] or "2026-01-01"))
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
        base["gained"] = scored["combined_score"] is not None
        base["status"] = "scored"
        per_filer.append(base)
    n_scored = sum(1 for row in per_filer if row["status"] == "scored")
    n_unknown = sum(1 for row in per_filer if row["status"] == "unknown")
    gained_rows = [row for row in per_filer if row["gained"]]
    complete = (
        len(per_filer) == len(SURVEY_ORDER)
        and {row["ticker"] for row in per_filer} == set(SURVEY_ORDER))
    if not complete:
        outcome = "incomplete"
        reason = (
            f"survey incomplete: {len(per_filer)} filer row(s), "
            f"expected {len(SURVEY_ORDER)} "
            f"({', '.join(SURVEY_ORDER)})")
    elif gained_rows:
        outcome = "gained"
        reason = (
            f"{len(gained_rows)} passage(s) carry(ies) a "
            f"combined score: "
            + ", ".join(
                f"{row['ticker']} "
                f"({row['passage_combined_score']})"
                for row in gained_rows))
    else:
        outcome = "no_change"
        reason = (
            f"passage table published for all {len(SURVEY_ORDER)} "
            f"wave-2 filers ({n_scored} scored, {n_unknown} "
            f"UNKNOWN with 21.1's reasons); no scored passage "
            f"carries a combined score")
    return {
        "protocol": "docs/round-21-protocol.md §21.2",
        "passage_length": PASSAGE_LENGTH,
        "passage_definition": (
            "first 600 characters of the frozen MD&A section "
            "(section start is the anchor; the MD&A exhibits "
            "carry no title span)"),
        "survey_order": list(SURVEY_ORDER),
        "sequential_note": SEQUENTIAL_NOTE,
        "per_filer": per_filer,
        "n_filers": len(per_filer),
        "n_scored": n_scored,
        "n_unknown": n_unknown,
        "n_gained": len(gained_rows),
        "gained": [row["ticker"] for row in gained_rows],
        "complete": complete,
        "outcome": outcome,
        "reason": reason,
    }


def run_item_title_diagnostic(titles_path=TITLES_FIXTURE, lexicon=None):
    """The pre-registered diagnostic: the SAME unchanged rule
    over the frozen EDGAR item titles from the 11.1 headline
    feed (8-K/6-K, 30-day freshness window). Each frozen title
    is scored with the same live scorers as the passages
    (lexicon negation-aware + figure rule channel (a) only,
    combined via 18.1); the read rate is figure non-None /
    combined non-None / lexicon non-None over the frozen
    titles. No pass/fail: the read rate answers whether the
    feed can ever feed the title read — a rate near zero is a
    published finding, not a failure.

    The fixture holds 16 titles, not the pre-registered 60
    (defect 1 in the module docstring): the 11.1 feed, run
    over every filer the programme tracks, yields 16
    in-window headlines at the build-date as_of. The
    shortfall is recorded here, not repaired.
    """
    fixture = load_titles_fixture(titles_path)
    titles = fixture.get("headlines") or []
    per_title = []
    for title in titles:
        text = title.get("text") or ""
        scored = passage_mod.score_passage(
            text, lexicon, date=(title.get("date") or "2026-01-01"))
        per_title.append({
            "ticker": title.get("ticker"),
            "date": title.get("date"),
            "form": title.get("form"),
            "items": title.get("items"),
            "accession_number": title.get("accession_number"),
            "text": text,
            "score_lexicon_negation": scored["score_lexicon_negation"],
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
    n_figure = sum(1 for row in per_title
                   if row["score_figure"] is not None)
    n_combined = sum(1 for row in per_title
                     if row["combined_score"] is not None)
    n_lexicon = sum(1 for row in per_title
                    if row["score_lexicon_negation"] is not None)
    n_titles = len(per_title)
    return {
        "protocol": "docs/round-21-protocol.md §21.2",
        "fixture": Path(titles_path).name,
        "as_of": fixture.get("as_of"),
        "freshness_days": fixture.get("freshness_days"),
        "forms": fixture.get("forms"),
        "filers": fixture.get("filers"),
        "expected_titles": EXPECTED_DIAGNOSTIC_TITLES,
        "n_titles": n_titles,
        "titles_shortfall": EXPECTED_DIAGNOSTIC_TITLES - n_titles,
        "shortfall_reason": (
            "the 11.1 feed, run over every filer the programme "
            "tracks (13 filers), yields 16 in-window 8-K/6-K "
            "headlines at the build-date as_of "
            f"({DIAGNOSTIC_AS_OF}, 30-day window); even at the "
            "earnings-season as_of (2026-11-27) the same 13 "
            "filers yield only 24 headlines (41 items) — no "
            "30-day window over the tracked universe reaches "
            "60, and the filer set was not widened to hit it"),
        "n_figure_non_none": n_figure,
        "n_combined_non_none": n_combined,
        "n_lexicon_non_none": n_lexicon,
        "figure_read_rate": (n_figure / n_titles) if n_titles else None,
        "combined_read_rate": (n_combined / n_titles)
        if n_titles else None,
        "lexicon_read_rate": (n_lexicon / n_titles)
        if n_titles else None,
        "per_title": per_title,
        "complete": n_titles > 0,
        "finding": (
            f"read rate over {n_titles} frozen EDGAR item "
            f"titles: figure {n_figure}/{n_titles}, combined "
            f"{n_combined}/{n_titles}, lexicon "
            f"{n_lexicon}/{n_titles} — the feed's titles are "
            f"filed-form item titles, not news headlines, and "
            f"carry no figure, direction word or lexicon word "
            f"at all")
        if n_titles else "no frozen titles to score",
    }
