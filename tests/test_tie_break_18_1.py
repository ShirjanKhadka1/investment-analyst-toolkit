"""Tie-break rule for component contradiction (Round 18, PR 18.1,
protocol §18.1).

The sentiment read is one unified rule (17.1) with two live
components — the negation-aware lexicon (16.2 machinery) and
the unified figure score (17.1) — but there was no rule for
what the combined score is when they point opposite ways.
The two components measure different horizons: the lexicon
reads a stated expectation, the figure rule reads a
sequential reported change. Both readings are honest; a
single ±1.0 score cannot represent both, and choosing one by
fiat would manufacture a signal. The pre-registered rule,
fixed in the protocol and mechanical:

1. Both components None → combined None.
2. Exactly one non-None → combined is that component's sign.
3. Both non-None and the signs AGREE → combined is that sign.
4. Both non-None and the signs DISAGREE → combined None
   (conflict → abstain), recorded with
   ``component_disagreement: true``, both component scores,
   both magnitudes, and ``combined_reason:
   "component_disagreement"``.

The word-boundary lexicon score (15.3) stays as the
historical record and is NOT part of the pair. The lexicon
is UNCHANGED. The figure rule is UNCHANGED — only the
combination layer changes.

The rule is proven here on SYNTHETIC headlines first, with
invented figures, metrics and quarters (never the real
cases); the frozen 30-title fixture is the application,
never the test. No network anywhere: every test reads the
committed fixtures.
"""

import json
from pathlib import Path

from toolkit import figure_sentiment as fig
from toolkit import headlines

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
TITLES_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-12-07.json"


def _lexicon_negation_score(title):
    """The live lexicon component: word-boundary + negation
    (16.2), from the UNCHANGED lexicon fixture."""
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    result = headlines.lexicon_sentiment(
        [{"text": title, "date": "2026-01-01", "source": "synthetic"}],
        lexicon, word_boundary=True, negation=True)
    return result["score"]


def _combined(records):
    """(lexicon_negation, figure, combined) per synthetic
    record, via the LIVE scorers plus ``combine_scores``."""
    figure_results = fig.score_titles(records)
    rows = []
    for record, figure_result in zip(records, figure_results):
        lexicon_score = _lexicon_negation_score(record["title"])
        combined = fig.combine_scores(
            lexicon_score, figure_result["score"],
            figure_magnitude=figure_result["magnitude"])
        rows.append((record, lexicon_score, figure_result, combined))
    return rows


# --- Synthetic-first: the pure combination function --------------------------


def test_combine_both_none():
    combined = fig.combine_scores(None, None)
    assert combined["combined_score"] is None
    assert combined["component_disagreement"] is False
    assert combined["combined_reason"] == "both_none"
    assert combined["lexicon_score"] is None
    assert combined["figure_score"] is None


def test_combine_lexicon_only():
    combined = fig.combine_scores(1.0, None)
    assert combined["combined_score"] == 1.0
    assert combined["component_disagreement"] is False
    assert combined["combined_reason"] == "lexicon_only"


def test_combine_figure_only():
    combined = fig.combine_scores(None, -1.0, figure_magnitude="small")
    assert combined["combined_score"] == -1.0
    assert combined["component_disagreement"] is False
    assert combined["combined_reason"] == "figure_only"
    assert combined["figure_magnitude"] == "small"


def test_combine_agreement_positive():
    combined = fig.combine_scores(1.0, 1.0, figure_magnitude="large")
    assert combined["combined_score"] == 1.0
    assert combined["component_disagreement"] is False
    assert combined["combined_reason"] == "agreement"


def test_combine_agreement_negative():
    combined = fig.combine_scores(-1.0, -1.0, figure_magnitude="medium")
    assert combined["combined_score"] == -1.0
    assert combined["component_disagreement"] is False
    assert combined["combined_reason"] == "agreement"


def test_combine_disagreement_lexicon_positive_figure_negative():
    # Protocol §18.1 rule 4: lexicon +1.0 / figure −1.0 →
    # combined None, disagreement recorded with both scores
    # and both magnitudes.
    combined = fig.combine_scores(1.0, -1.0, figure_magnitude="small")
    assert combined["combined_score"] is None
    assert combined["component_disagreement"] is True
    assert combined["combined_reason"] == "component_disagreement"
    assert combined["lexicon_score"] == 1.0
    assert combined["figure_score"] == -1.0
    assert combined["lexicon_magnitude"] is None
    assert combined["figure_magnitude"] == "small"


def test_combine_disagreement_lexicon_negative_figure_positive():
    # The other direction: lexicon −1.0 / figure +1.0 → the
    # same abstention, by the same mechanical rule.
    combined = fig.combine_scores(-1.0, 1.0, figure_magnitude="medium")
    assert combined["combined_score"] is None
    assert combined["component_disagreement"] is True
    assert combined["combined_reason"] == "component_disagreement"
    assert combined["lexicon_score"] == -1.0
    assert combined["figure_score"] == 1.0
    assert combined["figure_magnitude"] == "medium"


# --- Synthetic-first: end to end through the live scorers --------------------


def test_synthetic_disagreement_lexicon_positive_figure_negative():
    # Invented disagreement, direction 1: the lexicon reads
    # "growth of around 15%" (+1.0) while the figure rule
    # reads a sequential fall (€7.5bn vs €7.7bn, −1.0).
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2025",
            "title": "Globex reports €7.7 billion total net sales in Q1 2025",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2025",
            "title": "Globex reports €7.5 billion total net sales in "
                      "Q2 2025, growth of around 15%",
        },
    ]
    rows = _combined(records)
    _, lexicon_score, figure_result, combined = rows[1]
    assert lexicon_score == 1.0
    assert figure_result["score"] == -1.0
    assert figure_result["channel"] == "sequential"
    assert combined["combined_score"] is None
    assert combined["component_disagreement"] is True
    assert combined["combined_reason"] == "component_disagreement"


def test_synthetic_disagreement_lexicon_negative_figure_positive():
    # Invented disagreement, direction 2: the lexicon reads a
    # "decline" (−1.0) while the figure rule reads a
    # sequential rise ($3.2bn vs $2.9bn, +1.0).
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $2.9 billion total net sales in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $3.2 billion total net sales in "
                      "Q2 2026 despite a decline in orders",
        },
    ]
    rows = _combined(records)
    _, lexicon_score, figure_result, combined = rows[1]
    assert lexicon_score == -1.0
    assert figure_result["score"] == 1.0
    assert figure_result["channel"] == "sequential"
    assert combined["combined_score"] is None
    assert combined["component_disagreement"] is True
    assert combined["combined_reason"] == "component_disagreement"


def test_synthetic_negated_lexicon_disagreement():
    # The lexicon score is FLIPPED by negation ("did not see
    # growth" → −1.0, "growth" listed as negated) while the
    # figure rule reads a sequential rise (+1.0): the pair
    # disagrees, so the tie-break abstains — the negation flip
    # is what creates the disagreement, and the rule applies
    # to the flipped score, not the un-negated one.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $2.9 billion total net sales in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex did not see growth, reports $3.2 billion "
                      "total net sales in Q2 2026",
        },
    ]
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    negated = headlines.lexicon_sentiment(
        [{"text": records[1]["title"], "date": "2026-01-01",
          "source": "synthetic"}],
        lexicon, word_boundary=True, negation=True)
    assert negated["score"] == -1.0
    assert negated["items"][0]["negated_words"] == ["growth"]
    rows = _combined(records)
    _, lexicon_score, figure_result, combined = rows[1]
    assert lexicon_score == -1.0
    assert figure_result["score"] == 1.0
    assert combined["combined_score"] is None
    assert combined["component_disagreement"] is True
    assert combined["combined_reason"] == "component_disagreement"


def test_synthetic_agreement_positive():
    # Both components +1.0: the lexicon reads "rise", the
    # figure rule reads the same-title "rise 22%".
    records = [{
        "ticker": "GLOBEX",
        "quarter": "Q2 2026",
        "title": "Globex sales rise 22% in Q2 2026",
    }]
    rows = _combined(records)
    _, lexicon_score, figure_result, combined = rows[0]
    assert lexicon_score == 1.0
    assert figure_result["score"] == 1.0
    assert figure_result["channel"] == "same_title_change"
    assert combined["combined_score"] == 1.0
    assert combined["component_disagreement"] is False
    assert combined["combined_reason"] == "agreement"


def test_synthetic_agreement_negative():
    # Both components −1.0: the lexicon reads "fall", the
    # figure rule reads the same-title "fall 22%".
    records = [{
        "ticker": "GLOBEX",
        "quarter": "Q2 2026",
        "title": "Globex sales fall 22% in Q2 2026",
    }]
    rows = _combined(records)
    _, lexicon_score, figure_result, combined = rows[0]
    assert lexicon_score == -1.0
    assert figure_result["score"] == -1.0
    assert figure_result["channel"] == "same_title_change"
    assert combined["combined_score"] == -1.0
    assert combined["component_disagreement"] is False
    assert combined["combined_reason"] == "agreement"


def test_synthetic_lexicon_only():
    # "growth" with no figure and no percentage: the lexicon
    # reads +1.0, the figure rule reads None, combined is the
    # lexicon's sign.
    records = [{
        "ticker": "GLOBEX",
        "quarter": "Q2 2026",
        "title": "Globex reports growth in Q2 2026",
    }]
    rows = _combined(records)
    _, lexicon_score, figure_result, combined = rows[0]
    assert lexicon_score == 1.0
    assert figure_result["score"] is None
    assert combined["combined_score"] == 1.0
    assert combined["combined_reason"] == "lexicon_only"


def test_synthetic_figure_only():
    # A bare reported figure with no lexicon word: the figure
    # rule reads a sequential rise (+1.0), the lexicon reads
    # None, combined is the figure's sign.
    records = [
        {
            "ticker": "GLOBEX",
            "quarter": "Q1 2026",
            "title": "Globex reports $2.9 billion total net sales in Q1 2026",
        },
        {
            "ticker": "GLOBEX",
            "quarter": "Q2 2026",
            "title": "Globex reports $3.2 billion total net sales in Q2 2026",
        },
    ]
    rows = _combined(records)
    _, lexicon_score, figure_result, combined = rows[1]
    assert lexicon_score is None
    assert figure_result["score"] == 1.0
    assert combined["combined_score"] == 1.0
    assert combined["combined_reason"] == "figure_only"


def test_synthetic_both_none():
    # No lexicon word, no figure, no percentage: both None,
    # combined None, no disagreement.
    records = [{
        "ticker": "GLOBEX",
        "quarter": "Q2 2026",
        "title": "Globex reports results in Q2 2026",
    }]
    rows = _combined(records)
    _, lexicon_score, figure_result, combined = rows[0]
    assert lexicon_score is None
    assert figure_result["score"] is None
    assert combined["combined_score"] is None
    assert combined["component_disagreement"] is False
    assert combined["combined_reason"] == "both_none"


# --- Fixture: the frozen 30-title re-score (application, never the test) ------


def _fixture_rows():
    records = json.loads(
        TITLES_FIXTURE.read_text(encoding="utf-8"))["filers"]
    figure_results = fig.score_titles(records)
    lexicon = headlines.load_lexicon(LEXICON_FIXTURE)
    rows = []
    for record, figure_result in zip(records, figure_results):
        filing = record.get("filing") or {}
        old_wb = headlines.lexicon_sentiment(
            [{"text": record["title"], "date": filing.get("filed", "UNKNOWN"),
              "source": "EDGAR exhibit press release"}],
            lexicon, word_boundary=True)["score"]
        negation = headlines.lexicon_sentiment(
            [{"text": record["title"], "date": filing.get("filed", "UNKNOWN"),
              "source": "EDGAR exhibit press release"}],
            lexicon, word_boundary=True, negation=True)["score"]
        combined = fig.combine_scores(
            negation, figure_result["score"],
            figure_magnitude=figure_result["magnitude"])
        rows.append({
            "ticker": record.get("ticker"),
            "quarter": record.get("quarter"),
            "title": record.get("title"),
            "score_lexicon_word_boundary": old_wb,
            "score_lexicon_negation": negation,
            "score_figure": figure_result["score"],
            "figure_magnitude": figure_result["magnitude"],
            **combined,
        })
    return rows


def test_fixture_only_the_disagreement_abstains():
    # Win condition (protocol §18.1): the tie-break changes
    # NO title's combined score except titles where the two
    # live components disagree in sign, which abstain with
    # the disagreement recorded. The "old" combined is the
    # 17.3 record — combined non-None ("either component
    # non-None") with its unambiguous sign; the one title
    # where the 17.3 record carries no single score is the
    # disagreement itself. Old combined non-None 10/30 →
    # new 9/30; the single change is the disagreement.
    rows = _fixture_rows()
    assert len(rows) == 30
    # Old combined sign per title, from the published 17.3
    # record: the unambiguous sign where one exists, None
    # where both components are None; the disagreement title
    # is marked, not given a single score.
    old_combined_non_none = {
        ("ASML", "Q3 2026"): 1.0,
        ("ASML", "Q2 2026"): 1.0,
        ("ASML", "Q3 2025"): "disagreement",
        ("ASML", "Q2 2025"): 1.0,
        ("SAP", "Q3 2026"): 1.0,
        ("SAP", "Q2 2026"): 1.0,
        ("SAP", "Q1 2026"): 1.0,
        ("SAP", "Q4 2025"): 1.0,
        ("SAP", "Q3 2025"): 1.0,
        ("SAP", "Q2 2025"): 1.0,
    }
    n_combined_old = 0
    n_combined_new = 0
    changed = []
    for row in rows:
        key = (row["ticker"], row["quarter"])
        old = old_combined_non_none.get(key)
        new = row["combined_score"]
        if old == "disagreement":
            # The 17.3 record counted this title as read with
            # no single score; the tie-break abstains.
            assert new is None
            assert row["component_disagreement"] is True
            assert row["combined_reason"] == "component_disagreement"
            assert row["score_lexicon_negation"] == 1.0
            assert row["score_figure"] == -1.0
            assert row["figure_magnitude"] == "small"
            n_combined_old += 1
            changed.append(key)
            continue
        if old is not None:
            n_combined_old += 1
        if new is not None:
            n_combined_new += 1
        assert new == old, key
        assert row["component_disagreement"] is False, key
    assert n_combined_old == 10
    assert n_combined_new == 9
    assert changed == [("ASML", "Q3 2025")]


def test_fixture_exactly_one_disagreement_recorded():
    # The 30-title feed carries exactly ONE component
    # disagreement (protocol §18.1, honest prior), and it is
    # recorded with both component scores and both magnitudes
    # — the lexicon carries no magnitude, so its magnitude is
    # None and the figure magnitude is the recorded band.
    rows = _fixture_rows()
    disagreements = [r for r in rows if r["component_disagreement"]]
    assert len(disagreements) == 1
    row = disagreements[0]
    assert (row["ticker"], row["quarter"]) == ("ASML", "Q3 2025")
    assert row["score_lexicon_negation"] == 1.0
    assert row["score_figure"] == -1.0
    assert row["lexicon_magnitude"] is None
    assert row["figure_magnitude"] == "small"
    assert row["combined_score"] is None
    assert row["combined_reason"] == "component_disagreement"


def test_fixture_word_boundary_lexicon_not_in_the_pair():
    # The word-boundary lexicon score stays as the historical
    # record and is NOT part of the live pair: on all 30
    # titles it equals the negation score (0 titles affected
    # by negation, the 17.3 record), so swapping it in would
    # change nothing here — and the combined score is computed
    # from the NEGATION score, which the test above pins.
    rows = _fixture_rows()
    for row in rows:
        assert (row["score_lexicon_word_boundary"]
                == row["score_lexicon_negation"])
