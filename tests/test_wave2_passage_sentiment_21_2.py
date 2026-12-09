"""Wave-2 MD&A passage sentiment + EDGAR item-title diagnostic
(Round 21, PR 21.2, protocol §21.2).

The UNCHANGED 17.1 figure rule (+20.3 spelled-out rule) is
measured on the 8 frozen wave-2 MD&A passages from 21.1 and,
as a pre-registered diagnostic, on the frozen EDGAR item
titles from the 11.1 headline feed. The rule is frozen: no
widening, no lexicon change, no threshold change. The passage
is FIXED (the first 600 characters of the frozen MD&A
section — the section start is the anchor, since the MD&A
exhibits carry no title span).

The scorers are proven here on a SYNTHETIC figure-bearing
passage first — the frozen passages read None because their
openings are boilerplate, not because the scorer is blind.
The frozen exhibits are the application, never the test. No
network anywhere: every test reads the committed fixtures.
"""

import json
from pathlib import Path

from toolkit import headlines
from toolkit import passage_sentiment as ps
from toolkit import wave2_passage_sentiment as wave2_mod

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
TITLES_FIXTURE = ROOT / "examples" / "edgar-item-titles-2026-12-09.json"

# The first 60 characters of each scored passage, pinned from
# the committed fixtures — the anchor (section start) and the
# boilerplate opening, never re-derived.
EXPECTED_PREFIXES = {
    "NVDA": "Management's Discussion and Analysis of Financial "
            "Condition ",
    "AMZN": "Management\u2019s Discussion and Analysis of Financial "
            "Condition ",
    "GOOGL": "MANAGEMENT\u2019S DISCUSSION AND ANALYSIS OF FINANCIAL "
             "CONDITION ",
    "META": "Management's Discussion and Analysis of Financial "
            "Condition ",
}


def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _survey():
    return wave2_mod.run_wave2_survey(ROOT, _lexicon())


def _diagnostic():
    return wave2_mod.run_item_title_diagnostic(TITLES_FIXTURE,
                                               _lexicon())


def test_passage_is_first_600_chars_of_section():
    text = "A" * 600 + "B" * 600
    assert wave2_mod.extract_wave2_passage(text) == "A" * 600
    assert len(wave2_mod.extract_wave2_passage(text)) == 600


def test_passage_truncates_at_end_of_text():
    assert wave2_mod.extract_wave2_passage("short") == "short"
    assert wave2_mod.extract_wave2_passage("") == ""
    assert wave2_mod.extract_wave2_passage(None) == ""


def test_synthetic_figure_bearing_passage_scores():
    """The scorer CAN read a figure-bearing passage: the frozen
    passages read None because their openings are boilerplate,
    not because the rule is blind. Synthetic passage, invented
    figures — never the real cases."""
    passage = (
        "Management's Discussion and Analysis of Financial "
        "Condition and Results of Operations. Total net sales "
        "rose 12 percent in the quarter, driven by higher "
        "volumes.")
    scored = ps.score_passage(passage, _lexicon(), date="2026-02-25")
    assert scored["score_figure"] == 1.0
    assert scored["figure_channel"] == "same_title_change"
    assert scored["figure_magnitude"] == "medium"
    assert scored["combined_score"] == 1.0
    assert scored["combined_reason"] == "figure_only"


def test_frozen_survey_covers_eight_filers_in_order():
    survey = _survey()
    assert survey["survey_order"] == list(wave2_mod.SURVEY_ORDER)
    assert [row["ticker"] for row in survey["per_filer"]] == list(
        wave2_mod.SURVEY_ORDER)
    assert survey["n_filers"] == 8
    assert survey["complete"] is True
    assert survey["passage_length"] == 600


def test_frozen_scored_passages_all_none():
    """All four frozen passages read None on both components:
    their openings are the heading plus the standard 'read in
    conjunction with' preamble — no figure, no direction word,
    no lexicon word."""
    survey = _survey()
    assert survey["n_scored"] == 4
    assert survey["n_gained"] == 0
    scored = {row["ticker"]: row for row in survey["per_filer"]
              if row["status"] == "scored"}
    assert set(scored) == {"NVDA", "AMZN", "GOOGL", "META"}
    for ticker, row in scored.items():
        assert row["passage_score_lexicon_negation"] is None
        assert row["passage_score_figure"] is None
        assert row["passage_combined_score"] is None
        assert row["passage_combined_reason"] == "both_none"
        assert row["passage_figures"] == []
        assert len(row["passage"]) == 600
        assert row["passage"][:60] == EXPECTED_PREFIXES[ticker]


def test_frozen_unknown_filers_carry_21_1_reasons():
    survey = _survey()
    assert survey["n_unknown"] == 4
    unknown = {row["ticker"]: row for row in survey["per_filer"]
               if row["status"] == "unknown"}
    assert set(unknown) == {"JPM", "JNJ", "XOM", "PG"}
    for row in unknown.values():
        assert row["passage"] is None
        assert row["passage_score_figure"] is None
        assert row["passage_combined_score"] is None
        assert row["reason"].startswith("no frozen MD&A passage: ")
    assert "end marker" in unknown["JPM"]["reason"]
    assert "absent from the flattened" in unknown["JNJ"]["reason"]
    assert "frozen span rejected" in unknown["XOM"]["reason"]
    assert "never as a section heading" in unknown["PG"]["reason"]


def test_survey_outcome_no_change():
    survey = _survey()
    assert survey["outcome"] == "no_change"
    assert survey["gained"] == []
    assert "4 scored, 4 UNKNOWN" in survey["reason"]


def test_diagnostic_fixture_provenance():
    fixture = json.loads(TITLES_FIXTURE.read_text(encoding="utf-8"))
    assert fixture["as_of"] == "2026-12-09"
    assert fixture["freshness_days"] == 30
    assert fixture["forms"] == ["8-K", "6-K"]
    assert fixture["filers"] == list(wave2_mod.DIAGNOSTIC_FILERS)
    assert len(fixture["filers"]) == 13
    assert fixture["expected_titles"] == 60
    assert fixture["fetch_failures"] == []
    assert len(fixture["headlines"]) == 16
    for head in fixture["headlines"]:
        assert head["form"] in ("8-K", "6-K")
        assert head["date"] <= "2026-12-09"
        assert head["date"] >= "2026-11-09"
        if head["form"] == "8-K":
            assert head["text"].startswith("Form 8-K - Item")
        else:
            assert head["text"] == (
                "Form 6-K - Report of foreign private issuer")


def test_diagnostic_read_rate_zero_on_all_components():
    """The published finding: 0/16 on figure, combined and
    lexicon alike. The feed's titles are filed-form item
    titles, not news headlines — they carry no figure, no
    direction word and no lexicon word at all."""
    diagnostic = _diagnostic()
    assert diagnostic["n_titles"] == 16
    assert diagnostic["n_figure_non_none"] == 0
    assert diagnostic["n_combined_non_none"] == 0
    assert diagnostic["n_lexicon_non_none"] == 0
    assert diagnostic["figure_read_rate"] == 0.0
    assert diagnostic["combined_read_rate"] == 0.0
    assert diagnostic["lexicon_read_rate"] == 0.0
    for row in diagnostic["per_title"]:
        assert row["score_figure"] is None
        assert row["combined_score"] is None
        assert row["score_lexicon_negation"] is None
        assert row["combined_reason"] == "both_none"
        assert row["figures"] == []


def test_diagnostic_shortfall_recorded():
    diagnostic = _diagnostic()
    assert diagnostic["expected_titles"] == 60
    assert diagnostic["titles_shortfall"] == 44
    assert "13 filers" in diagnostic["shortfall_reason"]
    assert "24 headlines" in diagnostic["shortfall_reason"]
    assert diagnostic["complete"] is True


def test_no_email_address_in_fixtures_or_results():
    fixture_text = TITLES_FIXTURE.read_text(encoding="utf-8")
    assert "@" not in fixture_text
    survey = json.dumps(_survey())
    diagnostic = json.dumps(_diagnostic())
    assert "@" not in survey
    assert "@" not in diagnostic


def test_eval_round_21_2_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 21.2 verdict in a new
    round_21_2 section (win: the passage table covers all 8
    wave-2 filers and the diagnostic is complete over the
    frozen titles — the measurement is published with
    evidence, the 20.1/21.1 precedent for publishing
    measurements as wins), keeps the earlier verdicts, and
    still exits 0 on the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-09", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    round_21_2 = summary["round_21_2"]
    assert round_21_2["verdict"] == "win"
    assert round_21_2["outcome"] == "no_change"
    assert round_21_2["n_scored"] == 4
    assert round_21_2["n_unknown"] == 4
    assert round_21_2["n_gained"] == 0
    assert round_21_2["complete"] is True
    diagnostic = round_21_2["diagnostic"]
    assert diagnostic["n_titles"] == 16
    assert diagnostic["expected_titles"] == 60
    assert diagnostic["titles_shortfall"] == 44
    assert diagnostic["n_figure_non_none"] == 0
    assert diagnostic["n_combined_non_none"] == 0
    assert diagnostic["n_lexicon_non_none"] == 0
    baseline = round_21_2["baseline_19_3"]
    assert baseline["n_exhibits"] == 4
    assert baseline["n_scored"] == 4
    # Earlier verdicts still report.
    assert summary["round_19_3"]["verdict"] == "win"
    assert summary["round_20_1"]["verdict"] == "win"
    assert summary["round_20_1"]["outcome"] == "negative"
    assert summary["round_20_2"]["verdict"] == "win"
    assert summary["round_20_3"]["verdict"] == "win"
    assert summary["round_21_1"]["verdict"] == "win"
    assert summary["round_21_1"]["outcome"] == "negative"
