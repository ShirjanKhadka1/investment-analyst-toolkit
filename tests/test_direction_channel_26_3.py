"""Direction channel: hear what the prose states
(Round 26, PR 26.3, protocol §26.3).

The 25.1 evidence leaves one honest channel unbuilt:
the direction words the prose already states. This
round adds it as a SIGN-ONLY column — no magnitude, no
invented sign — and folds it into combined as a third
fallback. It does NOT widen the figure rule (25.1 is
closed: ``DIRECTION_WINDOW`` stays 3, no new words, no
magnitude scored from direction words) and does NOT
re-litigate 25.1.

Pre-registered rule, tested synthetic-first here and
then on the frozen 40 chunks: ``score_direction``
collects every direction word from the figure rule's
FIXED 12-word list, flips negated ones by the exact
16.2 machinery, reads the sign when they agree, and
returns None with ``direction_mixed`` True when they
conflict — never forced. ``combine_scores`` gains the
optional third component: 18.1 first, and ONLY when
both components are None AND there is no component
disagreement does the direction sign supply the score
(reason ``"direction_only"``). The direction channel
NEVER overrides a disagreement.

One measurement finding, recorded not hidden: the
pre-registered direction expectation was 20/40 (24
chunks carry direction words, 4 mixed). The run finds
18/40 — 6 mixed, not 4: NVDA chunks 4 and 5, two of
the four figure-reading chunks, are mixed-sign too, and
the pre-registration counted mixed only among the (c)
chunks. Both already read via combined, so the
combined rate is unaffected (32/40 → 33/40 on exactly
the one intended conversion, AAPL chunk 3). No network
anywhere: every test reads the committed fixtures.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from toolkit import figure_sentiment as figure_mod
from toolkit import headlines
from toolkit import mda_body_read as body_mod
from toolkit import mda_figure_nonread_diagnostic as diag_mod
from toolkit import passage_sentiment as passage_mod

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
EVAL_RESULTS = ROOT / "docs" / "personas-team-eval-results.json"

# The FIXED direction-word list and its sign, from
# toolkit.figure_sentiment.DIRECTION_WORDS — the list is
# asserted whole here so a silent drift is caught.
EXPECTED_DIRECTION_WORDS = {
    "up": 1, "rise": 1, "rose": 1, "increase": 1,
    "grew": 1, "higher": 1,
    "down": -1, "fall": -1, "fell": -1, "decrease": -1,
    "declined": -1, "lower": -1,
}

# The one pre-registered intended conversion (protocol
# §26.3): AAPL chunk 3, combined None → the direction
# sign as computed (expected +1, "higher" ×5, pending
# the negation check).
ALLOWED_26_3 = [{
    "ticker": "AAPL", "chunk": 3,
    "field": "combined_score", "published": None}]


def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _published():
    return json.loads(
        EVAL_RESULTS.read_text(encoding="utf-8"))


def _body_26_3():
    return body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_24_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_24_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_24_2,
        protocol="docs/round-26-protocol.md §26.3",
        shortfall_note=body_mod.SHORTFALL_NOTE_24_2,
        direction_fallback=True)


def _chunk(body, ticker, number):
    for row in body["per_exhibit"]:
        if row["ticker"] == ticker and row["status"] == "scored":
            return row["chunks"][number - 1]
    raise AssertionError(f"{ticker} chunk {number} not scored")


# --- score_direction, synthetic-first ---

def test_direction_word_list_is_the_fixed_twelve():
    assert figure_mod.DIRECTION_WORDS == EXPECTED_DIRECTION_WORDS


@pytest.mark.parametrize("word,sign", sorted(
    EXPECTED_DIRECTION_WORDS.items()))
def test_each_direction_word_reads_its_sign(word, sign):
    result = figure_mod.score_direction(
        f"Revenue {word} this year.")
    assert result["direction_sign"] == float(sign)
    assert result["direction_words"] == [word]
    assert result["direction_mixed"] is False


def test_single_positive_word_reads_plus_one():
    result = figure_mod.score_direction(
        "Revenue grew this year.")
    assert result["direction_sign"] == 1.0
    assert result["direction_words"] == ["grew"]
    assert result["direction_mixed"] is False
    assert result["direction_evidence"][0]["word"] == "grew"
    assert result["direction_evidence"][0]["sign"] == 1.0
    assert result["direction_evidence"][0]["negated"] is False


def test_single_negative_word_reads_minus_one():
    result = figure_mod.score_direction(
        "Margins fell this year.")
    assert result["direction_sign"] == -1.0
    assert result["direction_words"] == ["fell"]
    assert result["direction_mixed"] is False


def test_multiple_agreeing_words_read_their_sign():
    result = figure_mod.score_direction(
        "Revenue rose and sales grew, with higher margins.")
    assert result["direction_sign"] == 1.0
    assert result["direction_words"] == [
        "rose", "grew", "higher"]
    assert result["direction_mixed"] is False


def test_mixed_sign_is_undefined_never_forced():
    result = figure_mod.score_direction(
        "Revenue rose but margins fell and costs grew.")
    assert result["direction_sign"] is None
    assert result["direction_mixed"] is True
    assert result["direction_words"] == [
        "rose", "fell", "grew"]


def test_no_direction_words_is_none_not_mixed():
    result = figure_mod.score_direction(
        "Revenue was $5 billion with no change stated.")
    assert result["direction_sign"] is None
    assert result["direction_words"] == []
    assert result["direction_mixed"] is False
    assert result["direction_evidence"] == []


def test_empty_text_is_none_not_mixed():
    result = figure_mod.score_direction("")
    assert result["direction_sign"] is None
    assert result["direction_words"] == []
    assert result["direction_mixed"] is False


def test_negated_direction_word_flips():
    # The 17.1 precedent: "sales never fell 5%" scores
    # +1.0 — "fell" is -1, negated by "never" it flips.
    result = figure_mod.score_direction("Sales never fell.")
    assert result["direction_sign"] == 1.0
    assert result["direction_words"] == ["fell"]
    assert result["direction_evidence"][0]["negated"] is True
    assert result["direction_evidence"][0]["sign"] == 1.0
    # And the other way: a negated positive word flips
    # negative.
    result = figure_mod.score_direction(
        "Sales did not increase.")
    assert result["direction_sign"] == -1.0
    assert result["direction_evidence"][0]["negated"] is True
    assert result["direction_evidence"][0]["sign"] == -1.0


def test_double_negation_cancels():
    # Two negation tokens in the window cancel (16.2):
    # "not" + "never" before "fall" leaves the -1 sign.
    result = figure_mod.score_direction(
        "Sales did not never fall.")
    assert result["direction_sign"] == -1.0
    assert result["direction_evidence"][0]["negated"] is False


def test_negation_applies_per_word():
    # One negated, one plain: the signs conflict after
    # the flip, so the read is undefined — never forced.
    result = figure_mod.score_direction(
        "Revenue rose, but sales did not increase.")
    assert result["direction_sign"] is None
    assert result["direction_mixed"] is True
    assert [entry["sign"]
            for entry in result["direction_evidence"]] == [
                1.0, -1.0]


def test_case_insensitive_and_word_boundary():
    # "HIGHER" reads; "upward" is not the word "up".
    result = figure_mod.score_direction(
        "HIGHER margins and an upward trend.")
    assert result["direction_sign"] == 1.0
    assert result["direction_words"] == ["higher"]


def test_direction_read_carries_no_magnitude():
    # Sign-only by design (25.1): the record carries no
    # magnitude key at all — none is invented.
    result = figure_mod.score_direction("Revenue rose.")
    assert "magnitude" not in result
    assert "relative_change_pct" not in result


# --- combine_scores with the direction fallback ---

def test_direction_only_fires_when_both_components_none():
    combined = figure_mod.combine_scores(
        None, None, direction_score=1.0)
    assert combined["combined_score"] == 1.0
    assert combined["combined_reason"] == "direction_only"
    assert combined["component_disagreement"] is False
    assert combined["direction_score"] == 1.0


def test_direction_only_supplies_minus_one():
    combined = figure_mod.combine_scores(
        None, None, direction_score=-1.0)
    assert combined["combined_score"] == -1.0
    assert combined["combined_reason"] == "direction_only"


def test_both_none_no_direction_stays_both_none():
    combined = figure_mod.combine_scores(None, None)
    assert combined["combined_score"] is None
    assert combined["combined_reason"] == "both_none"
    assert combined["direction_score"] is None


def test_direction_does_not_override_lexicon_only():
    combined = figure_mod.combine_scores(
        1.0, None, direction_score=-1.0)
    assert combined["combined_score"] == 1.0
    assert combined["combined_reason"] == "lexicon_only"


def test_direction_does_not_override_figure_only():
    combined = figure_mod.combine_scores(
        None, -1.0, figure_magnitude="large",
        direction_score=1.0)
    assert combined["combined_score"] == -1.0
    assert combined["combined_reason"] == "figure_only"


def test_direction_does_not_override_agreement():
    combined = figure_mod.combine_scores(
        1.0, 1.0, figure_magnitude="large",
        direction_score=-1.0)
    assert combined["combined_score"] == 1.0
    assert combined["combined_reason"] == "agreement"


def test_disagreement_guard_holds_despite_direction():
    # The falsifier: a component disagreement stays None
    # whatever the direction sign says — NVDA 5 and META 2
    # are the frozen cases.
    combined = figure_mod.combine_scores(
        -1.0, 1.0, figure_magnitude="large",
        direction_score=1.0)
    assert combined["combined_score"] is None
    assert combined["component_disagreement"] is True
    assert combined["combined_reason"] == "component_disagreement"
    combined = figure_mod.combine_scores(
        0.0, 1.0, figure_magnitude="large",
        direction_score=1.0)
    assert combined["combined_score"] is None
    assert combined["component_disagreement"] is True
    assert combined["combined_reason"] == "component_disagreement"


def test_direction_recorded_even_when_unused():
    combined = figure_mod.combine_scores(
        1.0, None, direction_score=-1.0)
    assert combined["direction_score"] == -1.0


# --- score_passage with the direction fallback ---

def test_score_passage_direction_fallback():
    # No lexicon word, no percentage: both components
    # None — the direction sign supplies the score.
    passage = "Revenue was higher and higher and higher."
    plain = passage_mod.score_passage(passage, _lexicon())
    assert plain["score_lexicon_negation"] is None
    assert plain["score_figure"] is None
    assert plain["combined_score"] is None
    assert plain["combined_reason"] == "both_none"
    directed = passage_mod.score_passage(
        passage, _lexicon(), direction_score=1.0)
    assert directed["combined_score"] == 1.0
    assert directed["combined_reason"] == "direction_only"
    assert directed["score_lexicon_negation"] is None
    assert directed["score_figure"] is None


def test_score_passage_default_is_exactly_18_1():
    # The default (no direction) is byte-identical
    # behaviour to before: the 19.3 passage read is
    # unchanged by the new parameter.
    passage = "Revenue grew strongly this quarter."
    assert passage_mod.score_passage(
        passage, _lexicon()) == passage_mod.score_passage(
            passage, _lexicon(), direction_score=None)


# --- the frozen 40 chunks ---

def test_direction_column_on_frozen_40_chunks():
    body = _body_26_3()
    assert body["n_chunks"] == 40
    assert body["n_figure_non_none"] == 4
    assert body["n_lexicon_non_none"] == 34
    # The measured direction rate is 18/40, not the
    # pre-registered 20/40: 24 chunks carry direction
    # words, 6 are mixed-sign (not 4 — NVDA chunks 4 and
    # 5 are mixed too), 16 carry none. Reported from the
    # run, not typed.
    assert body["n_direction_non_none"] == 18
    assert body["direction_read_rate"] == 18 / 40
    assert body["n_combined_non_none"] == 33
    assert body["combined_read_rate"] == 33 / 40
    assert body["complete"] is True
    assert body["outcome"] == "measured"


def test_aapl_chunk_3_converts_via_direction_only():
    body = _body_26_3()
    chunk = _chunk(body, "AAPL", 3)
    # None of the five "higher" is negated — the 16.2
    # check runs per word and flips nothing — so the sign
    # is +1.0 as pre-registered.
    assert chunk["direction_sign"] == 1.0
    assert chunk["direction_words"] == ["higher"] * 5
    assert chunk["direction_mixed"] is False
    assert all(not entry["negated"]
               for entry in chunk["direction_evidence"])
    assert chunk["score_lexicon_negation"] is None
    assert chunk["score_figure"] is None
    assert chunk["combined_score"] == 1.0
    assert chunk["combined_reason"] == "direction_only"


def test_mixed_chunks_are_undefined_never_forced():
    body = _body_26_3()
    mixed = {("MSFT", 2), ("NVDA", 4), ("NVDA", 5),
             ("AMZN", 3), ("AMZN", 5), ("GOOGL", 2)}
    n_mixed = 0
    for exhibit in body["per_exhibit"]:
        if exhibit["status"] != "scored":
            continue
        for chunk in exhibit["chunks"]:
            key = (exhibit["ticker"], chunk["chunk"])
            if key in mixed:
                n_mixed += 1
                assert chunk["direction_sign"] is None, key
                assert chunk["direction_mixed"] is True, key
            else:
                assert chunk["direction_mixed"] is False, key
    assert n_mixed == 6
    # The two the pre-registration missed: NVDA 4 carries
    # "Up" ×10 plus "The gross margin decrease ...";
    # NVDA 5 carries "up", "higher" against "down" (in
    # "write-down") and "lower" (in "lower of cost").
    nvda_4 = _chunk(body, "NVDA", 4)
    assert nvda_4["direction_words"].count("up") == 10
    assert "decrease" in nvda_4["direction_words"]
    nvda_5 = _chunk(body, "NVDA", 5)
    assert sorted(nvda_5["direction_words"]) == [
        "down", "higher", "lower", "up"]


def test_disagreement_guard_holds_on_frozen_chunks():
    body = _body_26_3()
    # NVDA 5: figure +1.0 vs lexicon 0.0. META 2: figure
    # +1.0 vs lexicon -1.0 — and META 2's direction sign
    # is +1, which must NOT override the disagreement.
    nvda_5 = _chunk(body, "NVDA", 5)
    assert nvda_5["component_disagreement"] is True
    assert nvda_5["combined_score"] is None
    assert nvda_5["combined_reason"] == "component_disagreement"
    meta_2 = _chunk(body, "META", 2)
    assert meta_2["direction_sign"] == 1.0
    assert meta_2["component_disagreement"] is True
    assert meta_2["combined_score"] is None
    assert meta_2["combined_reason"] == "component_disagreement"


def test_other_combined_none_chunks_do_not_move():
    body = _body_26_3()
    for ticker, number in (("MSFT", 3), ("META", 1),
                           ("META", 4), ("META", 5),
                           ("PG", 5)):
        chunk = _chunk(body, ticker, number)
        assert chunk["combined_score"] is None, (ticker, number)
        assert chunk["direction_sign"] is None, (ticker, number)
        assert chunk["direction_words"] == [], (ticker, number)
        assert chunk["direction_mixed"] is False, (ticker, number)


def test_body_read_default_reproduces_24_2_exactly():
    # No flag: the 18.1 body read, byte-identical chunk
    # rows — no direction key appears anywhere, so every
    # earlier section's frozen re-eval still reproduces.
    body = body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_24_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_24_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_24_2,
        protocol="docs/round-24-protocol.md §24.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_24_2)
    assert body["n_combined_non_none"] == 32
    assert "n_direction_non_none" not in body
    assert "direction_read_rate" not in body
    for exhibit in body["per_exhibit"]:
        assert "n_direction_non_none" not in exhibit
        for chunk in exhibit.get("chunks") or []:
            assert "direction_sign" not in chunk
            assert "direction_words" not in chunk
            assert "direction_mixed" not in chunk


def test_no_email_address_in_direction_results():
    assert "@" not in json.dumps(_body_26_3())


# --- the frozen re-eval gate with allowed conversions ---

def test_frozen_reeval_all_three_scopes_one_conversion():
    published = _published()
    allowed = ALLOWED_26_3
    body_22_3 = body_mod.run_mda_body_read(
        ROOT, _lexicon(), direction_fallback=True)
    gate_22_3 = diag_mod.check_reproduction_with_allowed_conversions(
        body_22_3, published["round_22_3"], allowed)
    assert gate_22_3["passed"] is True
    assert gate_22_3["n_mismatches"] == 0
    assert gate_22_3["allowed_conversions"] == [{
        "ticker": "AAPL", "chunk": 3,
        "field": "combined_score", "published": None,
        "rerun": 1.0}]
    assert gate_22_3["missing_conversions"] == []
    assert gate_22_3["totals"] == [
        {"field": "n_figure_non_none", "published": 4,
         "rerun": 4, "expected": 4, "match": True},
        {"field": "n_combined_non_none", "published": 24,
         "rerun": 25, "expected": 25, "match": True},
        {"field": "n_lexicon_non_none", "published": 26,
         "rerun": 26, "expected": 26, "match": True},
    ]
    body_23_2 = body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_23_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_23_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_23_2,
        protocol="docs/round-23-protocol.md §23.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_23_2,
        direction_fallback=True)
    gate_23_2 = diag_mod.check_reproduction_with_allowed_conversions(
        body_23_2, published["round_23_2"]["body"], allowed)
    assert gate_23_2["passed"] is True
    assert gate_23_2["n_mismatches"] == 0
    assert gate_23_2["allowed_conversions"] == [{
        "ticker": "AAPL", "chunk": 3,
        "field": "combined_score", "published": None,
        "rerun": 1.0}]
    assert gate_23_2["totals"][1] == {
        "field": "n_combined_non_none", "published": 28,
        "rerun": 29, "expected": 29, "match": True}
    gate_24_2 = diag_mod.check_reproduction_with_allowed_conversions(
        _body_26_3(), published["round_24_2"]["body"], allowed)
    assert gate_24_2["passed"] is True
    assert gate_24_2["n_mismatches"] == 0
    assert gate_24_2["allowed_conversions"] == [{
        "ticker": "AAPL", "chunk": 3,
        "field": "combined_score", "published": None,
        "rerun": 1.0}]
    assert gate_24_2["totals"][1] == {
        "field": "n_combined_non_none", "published": 32,
        "rerun": 33, "expected": 33, "match": True}
    assert gate_24_2["figure_reads_match"] is True


def test_gate_fails_on_an_unexpected_move():
    published = _published()
    body = _body_26_3()
    # A second combined move, on a chunk the protocol
    # says must not move: the gate must fail, not absorb
    # it into the allowed set.
    chunk = _chunk(body, "META", 1)
    chunk["combined_score"] = 1.0
    gate = diag_mod.check_reproduction_with_allowed_conversions(
        body, published["round_24_2"]["body"], ALLOWED_26_3)
    assert gate["passed"] is False
    assert gate["n_mismatches"] == 1
    assert gate["mismatches"][0]["ticker"] == "META"
    assert gate["mismatches"][0]["chunk"] == 1
    assert gate["mismatches"][0]["field"] == "combined_score"


def test_gate_fails_when_the_conversion_is_missing():
    # The default (18.1) body read against the published
    # 24.2 body with the allowed conversion listed: AAPL
    # chunk 3 does not move, so the conversion is missing
    # and the gate fails — a missing intended conversion
    # is a failure, not a pass.
    published = _published()
    body = body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_24_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_24_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_24_2,
        protocol="docs/round-24-protocol.md §24.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_24_2)
    gate = diag_mod.check_reproduction_with_allowed_conversions(
        body, published["round_24_2"]["body"], ALLOWED_26_3)
    assert gate["passed"] is False
    assert gate["missing_conversions"] == [{
        "ticker": "AAPL", "chunk": 3,
        "field": "combined_score", "published": None}]


# --- the eval script ---

def test_eval_round_26_3_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 26.3 verdict in a new
    round_26_3 section (win: the direction column is
    measured at 18/40 with the 20/40 expectation
    discrepancy explained, combined moves 32/40 → 33/40
    on exactly the one intended conversion, and the
    frozen re-eval passes in all three scopes), leaves
    the published 22.3/23.2/23.3/24.2/25.1/25.2 sections
    byte-identical, keeps the earlier verdicts, and still
    exits 0 on the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-11", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    round_26_3 = summary["round_26_3"]
    assert round_26_3["verdict"] == "win"
    assert round_26_3["outcome"] == "measured"
    assert round_26_3["frozen_reeval"]["passed"] is True
    assert round_26_3["frozen_reeval"]["n_mismatches"] == 0
    assert round_26_3["frozen_reeval"]["round_22_3"][
        "n_allowed_conversions"] == 1
    assert round_26_3["frozen_reeval"]["round_23_2"][
        "n_allowed_conversions"] == 1
    assert round_26_3["frozen_reeval"]["round_24_2"][
        "n_allowed_conversions"] == 1
    body = round_26_3["body"]
    assert body["n_chunks"] == 40
    assert body["n_figure_non_none"] == 4
    assert body["n_combined_non_none"] == 33
    assert body["n_lexicon_non_none"] == 34
    assert body["n_direction_non_none"] == 18
    assert body["direction_read_rate"] == 18 / 40
    assert body["complete"] is True
    assert body["outcome"] == "measured"
    conversion = round_26_3["intended_conversion"]
    assert conversion["ticker"] == "AAPL"
    assert conversion["chunk"] == 3
    assert conversion["direction_sign"] == 1.0
    assert conversion["direction_words"] == ["higher"] * 5
    assert conversion["combined_score_old"] is None
    assert conversion["combined_score"] == 1.0
    assert conversion["combined_reason"] == "direction_only"
    assert len(round_26_3["mixed_sign_chunks"]) == 6
    assert round_26_3["figure_rule_unchanged"] is True
    # The published sections are the reproduction targets,
    # not inputs to edit.
    published = _published()
    assert summary["round_22_3"] == published["round_22_3"]
    assert summary["round_23_2"] == published["round_23_2"]
    assert summary["round_23_3"] == published["round_23_3"]
    assert summary["round_24_2"] == published["round_24_2"]
    assert summary["round_25_1"] == published["round_25_1"]
    assert summary["round_25_2"] == published["round_25_2"]
    # Earlier verdicts still report.
    assert summary["round_25_2"]["verdict"] == "accepted-unknown"
    assert summary["round_25_1"]["verdict"] == "win"
    assert summary["round_24_2"]["verdict"] == "partial"
    assert summary["round_23_3"]["verdict"] == "win"
    assert summary["round_23_2"]["verdict"] == "partial"
    assert summary["round_22_3"]["verdict"] == "win"
    assert summary["round_21_2"]["verdict"] == "win"
    assert summary["round_21_1"]["verdict"] == "win"
    assert summary["round_21_1"]["outcome"] == "negative"
    assert summary["round_20_1"]["verdict"] == "win"
    assert summary["round_20_1"]["outcome"] == "negative"
    assert summary["round_19_3"]["verdict"] == "win"


# --- Windows stdout encoding (26.3 fix) ---
# The 26.3 print block put a U+2192 arrow ("->") in the
# printed reason and notes. On Linux/macOS stdout is
# UTF-8 and that prints fine; on the Windows runners
# stdout is cp1252, where U+2192 is unrepresentable, so
# the eval script crashed with UnicodeEncodeError (exit
# 1) when run as a subprocess — which is exactly how
# the dossier-refresh runner calls it. CI on the pushed
# head failed only the five dossier-refresh tests on
# windows-3.11 with action "failed", while M3's
# windows-3.11 job had passed. The fix: the 26.3 reason
# and notes use ASCII "->" (the 20.3 convention), so
# every string the eval script prints is cp1252
# encodable. These two tests pin that: the fast
# invariant on the recorded strings, and the true
# reproduction — the eval script as a subprocess under
# a cp1252 stdout, exiting 0.

def test_round_26_3_printed_strings_are_cp1252_encodable(tmp_path):
    """The 26.3 reason and notes — the strings the print
    block writes to stdout — encode as cp1252, the
    Windows runner's stdout encoding. A character
    outside cp1252 (e.g. U+2192) crashes the eval script
    when the dossier-refresh runner spawns it on
    Windows."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-11", "--output", str(output)])
    assert code == 0
    round_26_3 = json.loads(
        output.read_text(encoding="utf-8"))["round_26_3"]
    printed = [round_26_3["reason"], *round_26_3["notes"]]
    for text in printed:
        text.encode("cp1252")


def test_eval_script_exits_zero_under_cp1252_stdout(tmp_path):
    """The eval script, run as a real subprocess with a
    cp1252 stdout (the Windows runner's encoding),
    exits 0 — the exact reproduction of the CI
    windows-3.11 dossier-refresh failure."""
    output = tmp_path / "personas-team-eval-results.json"
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "cp1252"
    proc = subprocess.run(
        [sys.executable,
         str(ROOT / "scripts" / "evaluate_personas_team.py"),
         "--date", "2026-12-11", "--output", str(output)],
        check=False, capture_output=True, cwd=str(ROOT), env=env)
    out = proc.stdout.decode("cp1252", errors="replace")
    err = proc.stderr.decode("cp1252", errors="replace")
    assert proc.returncode == 0, out[-2000:] + err[-2000:]
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    assert summary["round_26_3"]["verdict"] == "win"
