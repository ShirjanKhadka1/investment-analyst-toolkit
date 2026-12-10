"""Figure-rule non-read diagnostic (Round 23, PR 23.3, protocol §23.3).

The 22.3 body read measured figure 4/30 over 30 chunks (6
exhibits x 5). This diagnostic answers, with evidence, why
26 of 30 chunks do not read — it does NOT change the rule.

The classifier is proven here on SYNTHETIC chunks first —
one per cause, plus both (d) sub-causes — so every branch
is covered even where the frozen run has zero instances
(cause (b) and the noise-band sub-cause never occur in the
30 frozen chunks). The frozen exhibits are the
application, never the test. The reproduction gate runs
FIRST: the diagnostic re-runs the 22.3 body read and must
reproduce the published reads exactly before any
classification is published. No network anywhere: every
test reads the committed fixtures.
"""

import copy
import json
from pathlib import Path

from toolkit import headlines
from toolkit import mda_figure_nonread_diagnostic as diag_mod
from toolkit import passage_sentiment as ps

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
EVAL_RESULTS = ROOT / "docs" / "personas-team-eval-results.json"

# Pinned per-chunk cause table, from the committed
# fixtures via the live scorers — the measurement itself.
# None marks a chunk that READS (cause is None, not a
# cause): NVDA chunks 4-5 and META chunks 2-3.
EXPECTED_CAUSES = {
    "AAPL": ["a", "c", "c", "c", "c"],
    "SAP": ["c", "d", "c", "c", "d"],
    "NVDA": ["a", "d", "c", None, None],
    "AMZN": ["c", "c", "c", "c", "c"],
    "GOOGL": ["a", "c", "c", "a", "a"],
    "META": ["a", None, None, "a", "a"],
}


def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _figure_score(chunk):
    return ps.score_passage(chunk, _lexicon(),
                            date="2026-02-25")["score_figure"]


def _diagnostic():
    return diag_mod.run_figure_nonread_diagnostic(ROOT, _lexicon())


def _published_22_3():
    return json.loads(
        EVAL_RESULTS.read_text(encoding="utf-8"))["round_22_3"]


def test_synthetic_cause_a_neither_token():
    """No percentage token, no direction word: cause (a)."""
    chunk = ("The company reports total net sales of 11.7 "
             "billion in the quarter.")
    assert _figure_score(chunk) is None
    row = diag_mod.classify_chunk(chunk, None)
    assert row["reads"] is False
    assert row["cause"] == "a"
    assert row["sub_cause"] == (
        "no percentage token and no direction word in the "
        "chunk")
    assert row["percent_tokens"] == []
    assert row["direction_words"] == []
    assert row["nearest_direction_distance"] is None


def test_synthetic_cause_b_percent_only():
    """Percentage token(s) present, no direction word:
    cause (b). Zero frozen chunks are (b) — this synthetic
    case is the only proof the branch exists."""
    chunk = ("Total net sales were 44 percent of revenue in "
             "the quarter.")
    assert _figure_score(chunk) is None
    row = diag_mod.classify_chunk(chunk, None)
    assert row["cause"] == "b"
    assert row["sub_cause"] == (
        "percentage token(s) present, no direction word in "
        "the chunk")
    assert row["percent_tokens"] == ["44 percent"]
    assert row["direction_words"] == []


def test_synthetic_cause_c_direction_only():
    """Direction word(s) present, no percentage token:
    cause (c)."""
    chunk = ("Total net sales grew in the quarter, driven by "
             "higher volumes.")
    assert _figure_score(chunk) is None
    row = diag_mod.classify_chunk(chunk, None)
    assert row["cause"] == "c"
    assert row["sub_cause"] == (
        "direction word(s) present, no percentage token in "
        "the chunk")
    assert row["percent_tokens"] == []
    assert row["direction_words"] == ["grew", "higher"]


def test_synthetic_cause_d_window():
    """Both present but the direction word sits outside the
    3-token window: cause (d), window sub-cause, with the
    nearest distance measured (9 tokens here — the same
    10-token order of miss as NVDA chunk 2)."""
    chunk = ("Total net sales were 25 percent of revenue in "
             "the quarter, and margins were higher than last "
             "year.")
    assert _figure_score(chunk) is None
    row = diag_mod.classify_chunk(chunk, None)
    assert row["cause"] == "d"
    assert row["d_subcause"] == "window"
    assert row["sub_cause"] == (
        "no direction word within 3 tokens of any "
        "percentage token (nearest: 9 tokens)")
    assert row["percent_tokens"] == ["25 percent"]
    assert row["direction_words"] == ["higher"]
    assert row["nearest_direction_distance"] == 9
    assert row["first_direction_carrying_percent"] is None


def test_synthetic_cause_d_noise_band():
    """Both present, the first direction-carrying percentage
    below the 1% noise band: cause (d), noise-band
    sub-cause. Zero frozen chunks are noise-band — this
    synthetic case is the only proof the branch exists."""
    chunk = ("Total net sales rose 0.5 percent in the "
             "quarter.")
    assert _figure_score(chunk) is None
    row = diag_mod.classify_chunk(chunk, None)
    assert row["cause"] == "d"
    assert row["d_subcause"] == "noise_band"
    assert row["sub_cause"] == (
        "first direction-carrying percentage below the 1% "
        "noise band (0.5 percent)")
    assert row["percent_tokens"] == ["0.5 percent"]
    assert row["direction_words"] == ["rose"]
    assert row["first_direction_carrying_percent"] == {
        "percent_token": "0.5 percent", "value": 0.5,
        "direction_word": "rose", "distance": 1}


def test_synthetic_reading_chunk_not_classified():
    """A chunk the rule reads is not classified: ``reads``
    True, cause None — the classification covers
    non-reading chunks only."""
    chunk = ("Total net sales rose 12 percent in the "
             "quarter, driven by higher volumes.")
    assert _figure_score(chunk) == 1.0
    row = diag_mod.classify_chunk(chunk, 1.0)
    assert row["reads"] is True
    assert row["cause"] is None
    assert row["sub_cause"] is None
    assert row["percent_tokens"] == ["12 percent"]
    assert row["direction_words"] == ["rose", "higher"]


def test_spelled_out_percent_uses_the_20_3_matcher():
    """The diagnostic uses the frozen 20.3 matcher, not a
    copy: "8 per cent" is one percentage token, and "rose"
    is a direction word — so the chunk reads; with the
    direction word moved outside the window it is (d)."""
    reads = "Total net sales rose 8 per cent in the quarter."
    assert _figure_score(reads) == 1.0
    row = diag_mod.classify_chunk(reads, 1.0)
    assert row["reads"] is True
    assert row["percent_tokens"] == ["8 per cent"]
    assert row["direction_words"] == ["rose"]
    window = ("Total net sales were 8 per cent of revenue "
              "in the quarter, and margins were higher than "
              "last year.")
    assert _figure_score(window) is None
    row = diag_mod.classify_chunk(window, None)
    assert row["cause"] == "d"
    assert row["d_subcause"] == "window"
    assert row["percent_tokens"] == ["8 per cent"]
    assert row["nearest_direction_distance"] == 9


def test_reproduction_gate_passes():
    """The sanity gate, run first: the diagnostic
    reproduces the 22.3 reads exactly — figure 4/30,
    combined 24/30, lexicon 26/30, 0 per-chunk mismatches
    over the 30 published chunks, the same four figure
    reads, no new chunks."""
    result = _diagnostic()
    gate = result["reproduction_gate"]
    assert gate["passed"] is True
    assert gate["n_published_chunks"] == 30
    assert gate["n_checked"] == 30
    assert gate["n_mismatches"] == 0
    assert gate["mismatches"] == []
    assert gate["totals_match"] is True
    assert gate["totals"] == [
        {"field": "n_figure_non_none", "published": 4,
         "rerun": 4, "match": True},
        {"field": "n_combined_non_none", "published": 24,
         "rerun": 24, "match": True},
        {"field": "n_lexicon_non_none", "published": 26,
         "rerun": 26, "match": True},
    ]
    assert gate["figure_reads_match"] is True
    assert gate["figure_reads"] == [
        {"ticker": "NVDA", "chunk": 4, "percent_token": "65%",
         "direction_word": "up", "magnitude": "large",
         "match": True},
        {"ticker": "NVDA", "chunk": 5, "percent_token": "41%",
         "direction_word": "up", "magnitude": "large",
         "match": True},
        {"ticker": "META", "chunk": 2, "percent_token": "22%",
         "direction_word": "increase", "magnitude": "large",
         "match": True},
        {"ticker": "META", "chunk": 3, "percent_token": "6%",
         "direction_word": "increase", "magnitude": "medium",
         "match": True},
    ]
    assert gate["n_new_chunks"] == 0
    assert gate["new_chunks"] == []
    assert result["outcome"] == "classified"
    assert result["complete"] is True


def test_frozen_cause_counts():
    """Every non-reading chunk classified: (a) 8, (b) 0,
    (c) 15, (d) 3 — and the (d) sub-causes are all window
    (3), never noise band (0) or other (0)."""
    result = _diagnostic()
    assert result["n_chunks"] == 30
    assert result["n_reading"] == 4
    assert result["n_nonreading"] == 26
    assert result["cause_counts"] == {"a": 8, "b": 0, "c": 15,
                                      "d": 3}
    assert result["d_subcause_counts"] == {"window": 3,
                                           "noise_band": 0,
                                           "other": 0}
    per_exhibit = {row["ticker"]: row for row in
                   result["per_exhibit"]}
    assert per_exhibit["AAPL"]["cause_counts"] == {
        "a": 1, "b": 0, "c": 4, "d": 0}
    assert per_exhibit["SAP"]["cause_counts"] == {
        "a": 0, "b": 0, "c": 3, "d": 2}
    assert per_exhibit["NVDA"]["cause_counts"] == {
        "a": 1, "b": 0, "c": 1, "d": 1}
    assert per_exhibit["AMZN"]["cause_counts"] == {
        "a": 0, "b": 0, "c": 5, "d": 0}
    assert per_exhibit["GOOGL"]["cause_counts"] == {
        "a": 3, "b": 0, "c": 2, "d": 0}
    assert per_exhibit["META"]["cause_counts"] == {
        "a": 3, "b": 0, "c": 0, "d": 0}
    assert per_exhibit["MSFT"]["cause_counts"] == {
        "a": 0, "b": 0, "c": 0, "d": 0}
    assert per_exhibit["ASML"]["cause_counts"] == {
        "a": 0, "b": 0, "c": 0, "d": 0}


def test_frozen_per_chunk_cause_table():
    """The per-chunk classification, pinned: the 4 reading
    chunks carry no cause, the other 26 carry (a)/(b)/(c)/
    (d) exactly as measured."""
    result = _diagnostic()
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    assert set(scored) == set(EXPECTED_CAUSES)
    for ticker, expected in EXPECTED_CAUSES.items():
        chunks = scored[ticker]["chunks"]
        assert len(chunks) == 5
        for chunk, cause in zip(chunks, expected):
            assert chunk["cause"] == cause, (
                ticker, chunk["chunk"], "cause")
            assert chunk["reads"] == (cause is None), (
                ticker, chunk["chunk"], "reads")
            if cause is None:
                assert chunk["score_figure"] == 1.0
            else:
                assert chunk["score_figure"] is None
                assert len(chunk["chunk_text"]) == 2000
                assert chunk["figure_reason"] is not None


def test_frozen_d_subcauses():
    """The three (d) chunks, with the miss measured: the
    nearest direction word sits 10, 176 and 30 tokens from
    the nearest percentage token — all outside the 3-token
    window, none below the noise band."""
    result = _diagnostic()
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    nvda_2 = scored["NVDA"]["chunks"][1]
    assert nvda_2["cause"] == "d"
    assert nvda_2["d_subcause"] == "window"
    assert nvda_2["percent_tokens"] == ["25%"]
    assert nvda_2["direction_words"] == ["higher", "rise"]
    assert nvda_2["nearest_direction_distance"] == 10
    assert nvda_2["sub_cause"] == (
        "no direction word within 3 tokens of any "
        "percentage token (nearest: 10 tokens)")
    sap_2 = scored["SAP"]["chunks"][1]
    assert sap_2["cause"] == "d"
    assert sap_2["d_subcause"] == "window"
    assert sap_2["percent_tokens"] == ["44%", "22%"]
    assert sap_2["direction_words"] == ["grew"]
    assert sap_2["nearest_direction_distance"] == 176
    sap_5 = scored["SAP"]["chunks"][4]
    assert sap_5["cause"] == "d"
    assert sap_5["d_subcause"] == "window"
    assert sap_5["percent_tokens"] == ["10%", "11%", "29%",
                                       "25%"]
    assert sap_5["direction_words"] == ["lower"]
    assert sap_5["nearest_direction_distance"] == 30


def test_reproduction_gate_fails_on_divergent_published():
    """The gate stops the run: a published record that
    disagrees with the fresh read by even one chunk yields
    outcome "reproduction_failed", no classification rows,
    and a reason naming the divergence."""
    published = copy.deepcopy(_published_22_3())
    for exhibit in published["per_exhibit"]:
        if exhibit["ticker"] == "NVDA":
            exhibit["chunks"][3]["chunk_text"] += "X"
    result = diag_mod.run_figure_nonread_diagnostic(
        ROOT, _lexicon(), published=published)
    gate = result["reproduction_gate"]
    assert gate["passed"] is False
    assert gate["n_mismatches"] == 1
    assert gate["mismatches"][0]["ticker"] == "NVDA"
    assert gate["mismatches"][0]["chunk"] == 4
    assert gate["mismatches"][0]["field"] == "chunk_text"
    assert result["outcome"] == "reproduction_failed"
    assert result["per_exhibit"] == []
    assert result["n_nonreading"] == 0
    assert result["cause_counts"] == {"a": 0, "b": 0, "c": 0,
                                      "d": 0}
    assert "reproduction gate FAILED" in result["reason"]
    assert "NVDA" in result["reason"]
    assert "chunk_text" in result["reason"]


def test_gate_intersection_allows_new_chunks():
    """The rebase path: a published record covering only
    NVDA + META still gates exactly (their 10 chunks match,
    their totals 4/5/7 reproduce), the other 20 chunks are
    reported as new — and classified, not dropped."""
    published = _published_22_3()
    subset = {
        "per_exhibit": [row for row in
                        published["per_exhibit"]
                        if row["ticker"] in ("NVDA", "META")],
        "n_figure_non_none": 4,
        "n_combined_non_none": 5,
        "n_lexicon_non_none": 7,
    }
    result = diag_mod.run_figure_nonread_diagnostic(
        ROOT, _lexicon(), published=subset)
    gate = result["reproduction_gate"]
    assert gate["passed"] is True
    assert gate["n_published_chunks"] == 10
    assert gate["n_mismatches"] == 0
    assert gate["n_new_chunks"] == 20
    assert result["outcome"] == "classified"
    assert result["n_chunks"] == 30
    assert result["cause_counts"] == {"a": 8, "b": 0, "c": 15,
                                      "d": 3}


def test_no_email_address_in_results():
    result = json.dumps(_diagnostic())
    assert "@" not in result


def test_eval_round_23_3_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 23.3 verdict in a new
    round_23_3 section (win: the gate passed and every
    non-reading chunk is classified), leaves the published
    22.3 section byte-identical, keeps the earlier verdicts,
    and still exits 0 on the 11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-10", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    round_23_3 = summary["round_23_3"]
    assert round_23_3["verdict"] == "win"
    assert round_23_3["outcome"] == "classified"
    assert round_23_3["reproduction_gate"]["passed"] is True
    assert round_23_3["n_chunks"] == 30
    assert round_23_3["n_reading"] == 4
    assert round_23_3["n_nonreading"] == 26
    assert round_23_3["cause_counts"] == {"a": 8, "b": 0,
                                          "c": 15, "d": 3}
    assert round_23_3["d_subcause_counts"] == {
        "window": 3, "noise_band": 0, "other": 0}
    assert round_23_3["complete"] is True
    # The 22.3 published reads are the reproduction target,
    # not an input to edit.
    assert summary["round_22_3"] == _published_22_3()
    # Earlier verdicts still report.
    assert summary["round_22_3"]["verdict"] == "win"
    assert summary["round_21_2"]["verdict"] == "win"
    assert summary["round_21_1"]["verdict"] == "win"
    assert summary["round_21_1"]["outcome"] == "negative"
    assert summary["round_20_1"]["verdict"] == "win"
    assert summary["round_20_1"]["outcome"] == "negative"
    assert summary["round_19_3"]["verdict"] == "win"
