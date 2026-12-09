"""Body-passage sentiment (Round 19, PR 19.3, protocol §19.3).

21 of 30 titles stay None under both live components. The
four frozen exhibit texts carry the bodies behind four of
the 30 titles — the question is whether the body carries
direction evidence the title lacks. The passage is FIXED
(the 600 characters immediately following the title span),
the scorers are the SAME live ones (negation-aware lexicon
16.2 + unified figure rule 17.1 with previous_title=None,
i.e. channel (a) only), combined via the SAME 18.1
combine_scores. The lexicon is UNCHANGED. The figure rule
is UNCHANGED. Title scores stay the historical record; the
passage score is reported ALONGSIDE the title score, never
merged into it.

The passage scorers are proven here on SYNTHETIC passages
first — the six pre-registered cases — with invented
figures and quarters (never the real cases); the frozen
exhibits are the application, never the test. No network
anywhere: every test reads the committed fixtures.
"""

import json
from pathlib import Path

from toolkit import headlines
from toolkit import passage_sentiment as ps

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
TITLES_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-12-07.json"
GUIDANCE_FIXTURE = ROOT / "examples" / "earnings-guidance-2026-11-27.json"
TOYOTA_GUIDANCE_FIXTURE = (ROOT / "examples"
                            / "earnings-guidance-toyota-2026-12-01.json")


def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _frozen_exhibits():
    """The four frozen exhibits in survey order, from the
    committed guidance fixtures (never re-fetched)."""
    exhibits = []
    for path in (GUIDANCE_FIXTURE, TOYOTA_GUIDANCE_FIXTURE):
        data = json.loads(path.read_text(encoding="utf-8"))
        for filer in data["filers"]:
            exhibits.append({
                "ticker": filer["ticker"],
                "accession_number": filer["filing"][
                    "accession_number"],
                "exhibit_text": filer["exhibit_text"],
            })
    return exhibits


def _frozen_title_combined():
    """Title combined scores for the four Q3 2026 titles,
    from the LIVE scorers on the frozen fixture — the same
    pair the 18.1 record carries (lexicon negation +
    figure with the previous quarter's title, combined via
    combine_scores). The 18.1 record is the historical
    source of truth; this recomputation is only the test's
    way of stating the expected title side without copying
    numbers by hand.
    """
    from toolkit import figure_sentiment as fig

    lexicon = _lexicon()
    records = json.loads(
        TITLES_FIXTURE.read_text(encoding="utf-8"))["filers"]
    figure_results = fig.score_titles(records)
    combined_by_key = {}
    for record, figure_result in zip(records, figure_results):
        lexicon_score = headlines.lexicon_sentiment(
            [{"text": record["title"], "date": "2026-01-01",
              "source": "synthetic"}],
            lexicon, word_boundary=True, negation=True)["score"]
        combined = fig.combine_scores(
            lexicon_score, figure_result["score"],
            figure_magnitude=figure_result["magnitude"])
        combined_by_key[(record["ticker"], record["quarter"])] = {
            "score_lexicon_negation": lexicon_score,
            "score_figure": figure_result["score"],
            "combined_score": combined["combined_score"],
        }
    return records, combined_by_key


# --- Synthetic-first: the passage window ----------------------------


def test_passage_is_600_chars_after_span_end():
    text = "T" * 100 + "X" * 600 + "Y" * 100
    assert ps.extract_passage(text, 100) == "X" * 600
    assert len(ps.extract_passage(text, 100)) == 600


def test_passage_truncates_at_end_of_text():
    text = "T" * 100 + "short"
    assert ps.extract_passage(text, 100) == "short"


def test_verify_span_matches_exactly():
    text = "prefix TITLE HERE suffix"
    verified = ps.verify_span(text, 7, 17, "TITLE HERE")
    assert verified["verified"] is True
    assert verified["span_text"] == "TITLE HERE"
    assert verified["reason"] is None


def test_verify_span_fails_on_mismatch():
    text = "prefix TITLE HERE suffix"
    verified = ps.verify_span(text, 7, 17, "OTHER TITLE")
    assert verified["verified"] is False
    assert verified["reason"] is not None
    assert "span does not verify" in verified["reason"]


# --- Synthetic-first: the six pre-registered passage cases ---------


def test_synthetic_percentage_plus_direction_word_scores():
    # (a) A passage with a percentage + direction word.
    passage = ("The company posted revenue of $10.0 billion, "
               "up 12% year over year.")
    scored = ps.score_passage(passage, _lexicon())
    assert scored["score_figure"] == 1.0
    assert scored["figure_channel"] == "same_title_change"
    assert scored["figure_magnitude"] == "medium"
    assert scored["figure_relative_change_pct"] == 12.0
    assert scored["score_lexicon_negation"] is None
    assert scored["combined_score"] == 1.0
    assert scored["combined_reason"] == "figure_only"
    assert scored["component_disagreement"] is False


def test_synthetic_negated_direction_word_flips():
    # (b) A negated direction word flips the figure sign.
    passage = ("The company posted revenue of $10.0 billion, "
               "not up 12% year over year.")
    scored = ps.score_passage(passage, _lexicon())
    assert scored["score_figure"] == -1.0
    assert scored["figure_channel"] == "same_title_change"
    assert scored["figure_evidence"]["negated"] is True
    assert scored["figure_evidence"]["direction_word"] == "up"
    assert scored["combined_score"] == -1.0
    assert scored["combined_reason"] == "figure_only"


def test_synthetic_bare_figure_with_no_percentage_is_none():
    # (c) A bare figure with no percentage is None.
    passage = ("The company posted revenue of $114.5 billion "
               "and gross margin was 47.9 percent.")
    scored = ps.score_passage(passage, _lexicon())
    assert scored["score_figure"] is None
    assert scored["figure_channel"] is None
    assert scored["score_lexicon_negation"] is None
    assert scored["combined_score"] is None
    assert scored["combined_reason"] == "both_none"


def test_synthetic_range_construction_excluded():
    # (d) A range construction: range figures excluded.
    passage = ("The company expects total net sales between "
               "€14.2 billion and €15.2 billion next quarter.")
    scored = ps.score_passage(passage, _lexicon())
    assert scored["score_figure"] is None
    assert scored["figures"] == []
    assert len(scored["range_figures"]) == 2
    assert scored["combined_score"] is None


def test_synthetic_no_direction_evidence_is_none():
    # (e) A passage with no direction evidence is None.
    passage = ("Company name: Example Corp. Stock exchanges on "
               "which the shares are listed: Tokyo and Nagoya. "
               "Code number: 7203. Filing date of semi-annual "
               "securities report: November 12, 2026.")
    scored = ps.score_passage(passage, _lexicon())
    assert scored["score_figure"] is None
    assert scored["score_lexicon_negation"] is None
    assert scored["combined_score"] is None
    assert scored["combined_reason"] == "both_none"


def test_synthetic_lexicon_figure_disagreement_abstains():
    # (f) Lexicon and figure disagree: abstains, recorded.
    passage = ("The company posted record revenue of "
               "$10.0 billion, down 12% year over year.")
    scored = ps.score_passage(passage, _lexicon())
    assert scored["score_lexicon_negation"] == 1.0
    assert scored["score_figure"] == -1.0
    assert scored["combined_score"] is None
    assert scored["component_disagreement"] is True
    assert scored["combined_reason"] == "component_disagreement"


def test_synthetic_passage_never_uses_sequential_channel():
    # Channel (b) is NOT attempted on passages: no
    # previous-quarter passage exists in the frozen record.
    # Even a passage whose figure rose against the previous
    # quarter's title scores only via channel (a) — here
    # there is no percentage, so it is None, not sequential.
    passage = "The company posted revenue of $10.0 billion."
    scored = ps.score_passage(passage, _lexicon())
    assert scored["figure_channel"] is None
    assert scored["figure_channel"] != "sequential"


# --- Frozen exhibits: span verification, then the re-score table ----


def test_frozen_spans_all_verify():
    records = json.loads(
        TITLES_FIXTURE.read_text(encoding="utf-8"))["filers"]
    by_accession = {
        (record["filing"]["accession_number"]): record
        for record in records}
    for exhibit in _frozen_exhibits():
        record = by_accession[exhibit["accession_number"]]
        verified = ps.verify_span(
            exhibit["exhibit_text"], record["span_start"],
            record["span_end"], record["title"])
        assert verified["verified"] is True, (
            f"{exhibit['ticker']}: {verified['reason']}")


def test_frozen_survey_covers_four_exhibits_in_order():
    records, title_combined = _frozen_title_combined()
    result = ps.run_survey(records, _frozen_exhibits(),
                           _lexicon(), title_combined)
    assert result["complete"] is True
    assert result["n_exhibits"] == 4
    assert result["survey_order"] == ["AAPL", "ASML", "SAP", "TM"]
    assert [row["ticker"] for row in result["per_exhibit"]] == [
        "AAPL", "ASML", "SAP", "TM"]
    assert result["n_span_verified"] == 4
    assert result["n_scored"] == 4
    assert result["passage_length"] == 600
    for row in result["per_exhibit"]:
        assert row["status"] == "scored"
        assert len(row["passage"]) == 600
        assert row["passage_figure_channel"] != "sequential"


def test_frozen_rescore_table():
    # The re-score table, per exhibit: title combined vs
    # passage combined, both components recorded. The title
    # side is the historical record (18.1); the passage side
    # is this round's read. AAPL's title is None under both
    # components and its passage carries the lexicon word
    # "record" — the passage gains a combined score the
    # title lacks. ASML's title already scores (+1.0, the
    # sequential figure read against Q2 2026), so its
    # passage score is not a gain. SAP's title already
    # scores (+1.0, both components agreeing), so its
    # passage score is not a gain. TM stays None on both
    # sides.
    records, title_combined = _frozen_title_combined()
    result = ps.run_survey(records, _frozen_exhibits(),
                           _lexicon(), title_combined)
    by_ticker = {row["ticker"]: row
                 for row in result["per_exhibit"]}
    aapl = by_ticker["AAPL"]
    assert aapl["title_combined_score"] is None
    assert aapl["passage_score_lexicon_negation"] == 1.0
    assert aapl["passage_matched_words_negation"] == {
        "positive": ["record"], "negative": []}
    # Round 20.3 (§20.3): the widened figure rule reads the
    # spelled-out "up 12 percent" — figure +1.0, medium —
    # so the passage combined is now an agreement of the
    # two components, not lexicon-only. The gain itself
    # (title None -> passage +1.0) is unchanged.
    assert aapl["passage_score_figure"] == 1.0
    assert aapl["passage_figure_channel"] == "same_title_change"
    assert aapl["passage_figure_magnitude"] == "medium"
    assert aapl["passage_figure_relative_change_pct"] == 12.0
    assert aapl["passage_combined_score"] == 1.0
    assert aapl["passage_combined_reason"] == "agreement"
    assert aapl["gained"] is True
    asml = by_ticker["ASML"]
    assert asml["title_combined_score"] == 1.0
    assert asml["title_score_figure"] == 1.0
    assert asml["passage_combined_score"] is None
    assert asml["passage_combined_reason"] == "both_none"
    assert asml["gained"] is False
    sap = by_ticker["SAP"]
    assert sap["title_combined_score"] == 1.0
    assert sap["passage_score_lexicon_negation"] == 1.0
    assert sap["passage_combined_score"] == 1.0
    assert sap["gained"] is False
    tm = by_ticker["TM"]
    assert tm["title_combined_score"] is None
    assert tm["passage_combined_score"] is None
    assert tm["gained"] is False
    assert result["n_gained"] == 1
    assert result["gained"] == ["AAPL Q3 2026"]
    assert result["outcome"] == "gained"


def test_frozen_aapl_spelled_out_percent_read_20_3():
    # Round 20.3 (§20.3) replaces the pinned 19.3 test
    # below: the widened figure rule reads the spelled-out
    # "up 12 percent" in AAPL's passage — figure +1.0,
    # medium — so the passage combined is an agreement of
    # lexicon (+1.0, "record") and figure (+1.0), not
    # lexicon-only. The 19.3 pinned expectation (figure
    # None) was the UNCHANGED rule; this round's rule is
    # the deliberate, pre-registered widening.
    records, title_combined = _frozen_title_combined()
    result = ps.run_survey(records, _frozen_exhibits(),
                           _lexicon(), title_combined)
    aapl = result["per_exhibit"][0]
    assert "up 12 percent" in aapl["passage"]
    assert aapl["passage_score_figure"] == 1.0
    assert aapl["passage_figure_channel"] == "same_title_change"
    assert aapl["passage_figure_magnitude"] == "medium"
    assert aapl["passage_figure_relative_change_pct"] == 12.0
    assert aapl["passage_figure_evidence"]["percent_token"] == (
        "12 percent")
    assert aapl["passage_figure_evidence"]["direction_word"] == "up"
    assert aapl["passage_combined_score"] == 1.0
    assert aapl["passage_combined_reason"] == "agreement"


def test_frozen_asml_range_figures_excluded():
    # ASML's passage carries its Q4 outlook as a range
    # ("between €14.2 billion and €15.2 billion") and its
    # full-year outlook as a range (€44–45 billion): all
    # four range figures are excluded by the UNCHANGED
    # 17.1 range guard, never attached.
    records, title_combined = _frozen_title_combined()
    result = ps.run_survey(records, _frozen_exhibits(),
                           _lexicon(), title_combined)
    asml = result["per_exhibit"][1]
    assert [f["value"] for f in asml["passage_range_figures"]] == [
        14.2, 15.2, 44.0, 45.0]
    assert asml["passage_score_figure"] is None


def test_survey_unknown_on_unverified_span():
    # Span verification FIRST: an exhibit whose span does
    # not verify is UNKNOWN with the reason, and the survey
    # continues over the rest — no hand-fill, no re-spanning.
    records, title_combined = _frozen_title_combined()
    exhibits = _frozen_exhibits()
    exhibits[0] = dict(exhibits[0])
    corrupted = exhibits[0]["exhibit_text"]
    # Corrupt one character INSIDE the title span (span
    # 68-246), so the span no longer verifies.
    exhibits[0]["exhibit_text"] = (
        corrupted[:100] + "X" + corrupted[101:])
    result = ps.run_survey(records, exhibits, _lexicon(),
                           title_combined)
    assert result["per_exhibit"][0]["status"] == "unknown"
    assert result["per_exhibit"][0]["span_verified"] is False
    assert "span does not verify" in (
        result["per_exhibit"][0]["reason"] or "")
    assert result["per_exhibit"][1]["status"] == "scored"
    assert result["per_exhibit"][2]["status"] == "scored"
    assert result["per_exhibit"][3]["status"] == "scored"
    assert result["complete"] is True
    assert result["n_scored"] == 3


def test_survey_unknown_on_missing_title_match():
    records, title_combined = _frozen_title_combined()
    exhibits = _frozen_exhibits()
    exhibits[1] = dict(exhibits[1])
    exhibits[1]["accession_number"] = "0000000000-00-000000"
    result = ps.run_survey(records, exhibits, _lexicon(),
                           title_combined)
    assert result["per_exhibit"][1]["status"] == "unknown"
    assert "0 title record(s)" in (
        result["per_exhibit"][1]["reason"] or "")
    assert result["per_exhibit"][0]["status"] == "scored"
    assert result["complete"] is True
