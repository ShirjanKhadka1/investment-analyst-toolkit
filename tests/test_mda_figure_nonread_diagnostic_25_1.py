"""Figure-rule widening, against the 40-chunk baseline
(Round 25, PR 25.1, protocol §25.1).

The 24.2 body read measured figure 4/40, combined 32/40,
lexicon 34/40 over 40 chunks (8 exhibits x 5). This round
re-classifies every non-reading chunk in the 40-chunk set
with the 23.3 classifier — PG's and MSFT's chunks for the
first time — and decides, by measurement, whether any
widening is justified. It is not: the window distances
(10/30/176 tokens) admit no principled value and the
nearest case is a false pairing, and a direction-only
channel would invent both the magnitude and, in 4 of 17
chunks, the sign. The rule is UNCHANGED; the outcome is
a documented negative result, published as the
round_25_1 record.

The diagnostic's 23.3 defaults are pinned here first:
the default call still reproduces the published 23.3
diagnostic exactly (30 chunks, same counts) — the 25.1
scope is passed explicitly and never rewrites the
defaults to force 35 or 40. No network anywhere: every
test reads the committed fixtures.
"""

import json
from pathlib import Path

from toolkit import figure_sentiment as figure_mod
from toolkit import headlines
from toolkit import mda_body_read as body_mod
from toolkit import mda_figure_nonread_diagnostic as diag_mod

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"
EVAL_RESULTS = ROOT / "docs" / "personas-team-eval-results.json"

# Pinned per-chunk cause table for the 40-chunk set, from
# the committed fixtures via the live scorers — the
# measurement itself. None marks a chunk that READS
# (cause is None, not a cause): NVDA chunks 4-5 and META
# chunks 2-3.
EXPECTED_CAUSES_40 = {
    "AAPL": ["a", "c", "c", "c", "c"],
    "MSFT": ["b", "c", "a", "c", "a"],
    "SAP": ["c", "d", "c", "c", "d"],
    "NVDA": ["a", "d", "c", None, None],
    "AMZN": ["c", "c", "c", "c", "c"],
    "GOOGL": ["a", "c", "c", "a", "a"],
    "META": ["a", None, None, "a", "a"],
    "PG": ["a", "a", "a", "a", "a"],
}


def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _published():
    return json.loads(
        EVAL_RESULTS.read_text(encoding="utf-8"))


def _diagnostic_25_1():
    return diag_mod.run_figure_nonread_diagnostic(
        ROOT, _lexicon(),
        published=diag_mod.load_published_round_24_2_body(ROOT),
        body_order=body_mod.BODY_ORDER_24_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_24_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_24_2,
        protocol="docs/round-25-protocol.md §25.1",
        shortfall_note=body_mod.SHORTFALL_NOTE_24_2,
        gate_label="24.2")


def test_defaults_still_reproduce_23_3():
    """The 23.3 defaults are NOT rewritten: the default
    call still reproduces the published 23.3 diagnostic
    exactly — 30 chunks, (a) 8 / (b) 0 / (c) 15 / (d) 3,
    gate against the published 22.3 record passing with 0
    mismatches."""
    result = diag_mod.run_figure_nonread_diagnostic(
        ROOT, _lexicon())
    published_23_3 = _published()["round_23_3"]
    assert result["protocol"] == (
        "docs/round-23-protocol.md §23.3")
    assert result["n_chunks"] == 30
    assert result["n_reading"] == 4
    assert result["n_nonreading"] == 26
    assert result["cause_counts"] == {"a": 8, "b": 0, "c": 15,
                                      "d": 3}
    assert result["d_subcause_counts"] == {"window": 3,
                                           "noise_band": 0,
                                           "other": 0}
    assert result["outcome"] == "classified"
    assert result["complete"] is True
    assert result["reproduction_gate"]["passed"] is True
    assert result["reproduction_gate"]["n_mismatches"] == 0
    assert result["reproduction_gate"] == (
        published_23_3["reproduction_gate"])
    assert result["reason"] == published_23_3["reason"]


def test_m1_gate_reproduces_published_24_2_body():
    """M1: the frozen re-eval over the 40-chunk
    post-HTML-fix baseline reproduces the published
    round_24_2 rates — figure 4/40, combined 32/40,
    lexicon 34/40 — with zero mismatches over the
    published record and the same four figure reads."""
    result = _diagnostic_25_1()
    gate = result["reproduction_gate"]
    assert gate["passed"] is True
    assert gate["n_published_chunks"] == 40
    assert gate["n_checked"] == 40
    assert gate["n_mismatches"] == 0
    assert gate["mismatches"] == []
    assert gate["totals_match"] is True
    assert gate["totals"] == [
        {"field": "n_figure_non_none", "published": 4,
         "rerun": 4, "match": True},
        {"field": "n_combined_non_none", "published": 32,
         "rerun": 32, "match": True},
        {"field": "n_lexicon_non_none", "published": 34,
         "rerun": 34, "match": True},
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
    assert result["protocol"] == (
        "docs/round-25-protocol.md §25.1")


def test_m2_cause_counts_over_40_chunks():
    """M2: every non-reading chunk in the 40-chunk set is
    classified — (a) 15, (b) 1, (c) 17, (d) 3 — and the
    (d) sub-causes are all window (3), never noise band
    (0) or other (0)."""
    result = _diagnostic_25_1()
    assert result["n_chunks"] == 40
    assert result["n_reading"] == 4
    assert result["n_nonreading"] == 36
    assert result["cause_counts"] == {"a": 15, "b": 1, "c": 17,
                                      "d": 3}
    assert result["d_subcause_counts"] == {"window": 3,
                                           "noise_band": 0,
                                           "other": 0}
    per_exhibit = {row["ticker"]: row for row in
                   result["per_exhibit"]}
    assert per_exhibit["AAPL"]["cause_counts"] == {
        "a": 1, "b": 0, "c": 4, "d": 0}
    assert per_exhibit["MSFT"]["cause_counts"] == {
        "a": 2, "b": 1, "c": 2, "d": 0}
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
    assert per_exhibit["PG"]["cause_counts"] == {
        "a": 5, "b": 0, "c": 0, "d": 0}
    assert per_exhibit["ASML"]["cause_counts"] == {
        "a": 0, "b": 0, "c": 0, "d": 0}
    assert per_exhibit["JPM"]["cause_counts"] == {
        "a": 0, "b": 0, "c": 0, "d": 0}


def test_m2_per_chunk_cause_table():
    """The per-chunk classification, pinned: the 4 reading
    chunks carry no cause, the other 36 carry (a)/(b)/(c)/
    (d) exactly as measured."""
    result = _diagnostic_25_1()
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    assert set(scored) == set(EXPECTED_CAUSES_40)
    for ticker, expected in EXPECTED_CAUSES_40.items():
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


def test_m2_pg_and_msft_classified_for_the_first_time():
    """PG's chunks are classified for the first time — all
    5 are (a): PG's MD&A body carries no percentage token
    and no direction word in any chunk. MSFT's chunks are
    classified for the first time — (a) 2, (b) 1, (c) 2 —
    including the set's only (b) chunk."""
    result = _diagnostic_25_1()
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    pg = scored["PG"]["chunks"]
    assert len(pg) == 5
    for chunk in pg:
        assert chunk["cause"] == "a"
        assert chunk["percent_tokens"] == []
        assert chunk["direction_words"] == []
    msft = scored["MSFT"]["chunks"]
    assert [chunk["cause"] for chunk in msft] == [
        "b", "c", "a", "c", "a"]
    msft_1 = msft[0]
    assert msft_1["cause"] == "b"
    assert msft_1["percent_tokens"] == [
        "27%", "84%", "17%", "28%", "11%", "18%", "41%",
        "5%", "12%"]
    assert msft_1["direction_words"] == []


def test_m2_d_subcauses_window_distances():
    """The three (d) chunks, with the miss measured: the
    nearest direction word sits 10, 176 and 30 tokens from
    the nearest percentage token — all outside the 3-token
    window, none below the noise band."""
    result = _diagnostic_25_1()
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    nvda_2 = scored["NVDA"]["chunks"][1]
    assert nvda_2["cause"] == "d"
    assert nvda_2["d_subcause"] == "window"
    assert nvda_2["percent_tokens"] == ["25%"]
    assert nvda_2["direction_words"] == ["higher", "rise"]
    assert nvda_2["nearest_direction_distance"] == 10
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


def test_m3_nearest_window_case_is_a_false_pairing():
    """The M3 amendment's key evidence, pinned on the
    frozen chunk text: NVDA chunk 2's '25%' is a tariff
    rate, not a change figure, and the 'rise' 10 tokens
    away belongs to a different sentence about
    open-source models. Widening the window to 10 would
    score a tariff rate as a +25% change."""
    result = _diagnostic_25_1()
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    nvda_2 = scored["NVDA"]["chunks"][1]
    text = nvda_2["chunk_text"]
    assert ("subject to a 25% tariff upon importation into "
            "the United States") in text
    assert ("The recent rise in high-quality open-source "
            "foundation models") in text
    assert figure_mod.magnitude_band(25.0) == "large"


def test_m3_direction_only_chunks_mixed_sign_and_combined():
    """The M3 amendment's second rejection, measured from
    the frozen 24.2-scope body read: 4 of the 17 (c)
    chunks carry conflicting direction words (both +1 and
    -1), so even the sign is undefined without inventing
    an aggregation rule — and 16 of the 17 already read
    via the combined (lexicon) channel, so a
    direction-only channel would add exactly one new
    combined read (AAPL chunk 3)."""
    rerun = body_mod.run_mda_body_read(
        ROOT, _lexicon(), body_order=body_mod.BODY_ORDER_24_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_24_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_24_2,
        protocol="docs/round-24-protocol.md §24.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_24_2)
    n_c = 0
    mixed = []
    n_combined_read = 0
    combined_none = []
    for exhibit in rerun["per_exhibit"]:
        if exhibit["status"] != "scored":
            continue
        for chunk in exhibit["chunks"]:
            classified = diag_mod.classify_chunk(
                chunk["chunk_text"], chunk["score_figure"],
                figure_reason=chunk["figure_reason"])
            if classified["cause"] != "c":
                continue
            n_c += 1
            signs = sorted(
                {figure_mod.DIRECTION_WORDS[word]
                 for word in classified["direction_words"]})
            if len(signs) > 1:
                mixed.append((exhibit["ticker"],
                              chunk["chunk"],
                              classified["direction_words"]))
            if chunk["combined_score"] is not None:
                n_combined_read += 1
            else:
                combined_none.append(
                    (exhibit["ticker"], chunk["chunk"]))
    assert n_c == 17
    assert mixed == [
        ("MSFT", 2, ["increase", "decrease", "increase"]),
        ("AMZN", 3, ["decrease", "lower", "increase",
                     "increase"]),
        ("AMZN", 5, ["higher", "lower"]),
        ("GOOGL", 2, ["higher", "lower", "increase",
                      "increase", "increase"]),
    ]
    assert n_combined_read == 16
    assert combined_none == [("AAPL", 3)]


def test_m5_frozen_reeval_all_three_scopes():
    """M5: the frozen re-eval proves no previously-
    published score moves — the 22.3 rates over the same
    30 chunks, the 23.2 rates over the same 35, and the
    24.2 rates over the same 40 reproduce chunk-by-chunk
    with zero mismatches in each scope."""
    published = _published()
    lexicon = _lexicon()
    body_22_3 = body_mod.run_mda_body_read(ROOT, lexicon)
    gate_22_3 = diag_mod.check_reproduction(
        body_22_3, published["round_22_3"])
    assert gate_22_3["passed"] is True
    assert gate_22_3["n_mismatches"] == 0
    assert gate_22_3["totals"] == [
        {"field": "n_figure_non_none", "published": 4,
         "rerun": 4, "match": True},
        {"field": "n_combined_non_none", "published": 24,
         "rerun": 24, "match": True},
        {"field": "n_lexicon_non_none", "published": 26,
         "rerun": 26, "match": True},
    ]
    body_23_2 = body_mod.run_mda_body_read(
        ROOT, lexicon, body_order=body_mod.BODY_ORDER_23_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_23_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_23_2,
        protocol="docs/round-23-protocol.md §23.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_23_2)
    gate_23_2 = diag_mod.check_reproduction(
        body_23_2, published["round_23_2"]["body"])
    assert gate_23_2["passed"] is True
    assert gate_23_2["n_mismatches"] == 0
    assert gate_23_2["totals"] == [
        {"field": "n_figure_non_none", "published": 4,
         "rerun": 4, "match": True},
        {"field": "n_combined_non_none", "published": 28,
         "rerun": 28, "match": True},
        {"field": "n_lexicon_non_none", "published": 30,
         "rerun": 30, "match": True},
    ]
    body_24_2 = body_mod.run_mda_body_read(
        ROOT, lexicon, body_order=body_mod.BODY_ORDER_24_2,
        exhibit_as_of=body_mod.EXHIBIT_AS_OF_24_2,
        expected_chunks=body_mod.EXPECTED_CHUNKS_24_2,
        protocol="docs/round-24-protocol.md §24.2",
        shortfall_note=body_mod.SHORTFALL_NOTE_24_2)
    gate_24_2 = diag_mod.check_reproduction(
        body_24_2, published["round_24_2"]["body"])
    assert gate_24_2["passed"] is True
    assert gate_24_2["n_mismatches"] == 0
    assert gate_24_2["totals"] == [
        {"field": "n_figure_non_none", "published": 4,
         "rerun": 4, "match": True},
        {"field": "n_combined_non_none", "published": 32,
         "rerun": 32, "match": True},
        {"field": "n_lexicon_non_none", "published": 34,
         "rerun": 34, "match": True},
    ]


def test_no_email_address_in_results():
    result = json.dumps(_diagnostic_25_1())
    assert "@" not in result


def test_eval_round_25_1_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 25.1 verdict in a new
    round_25_1 section (win: the documented negative
    result — the gate passed, every non-reading chunk is
    classified, and the frozen re-eval passes with 0
    mismatches in all three scopes), leaves the published
    22.3/23.2/23.3/24.2 sections byte-identical, keeps
    the earlier verdicts, and still exits 0 on the
    11.1/11.2/12.2 win rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-10", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    round_25_1 = summary["round_25_1"]
    assert round_25_1["verdict"] == "win"
    assert round_25_1["outcome"] == "negative"
    assert round_25_1["diagnostic_outcome"] == "classified"
    assert round_25_1["reproduction_gate"]["passed"] is True
    assert round_25_1["reproduction_gate"]["n_mismatches"] == 0
    assert round_25_1["frozen_reeval"]["passed"] is True
    assert round_25_1["frozen_reeval"]["n_mismatches"] == 0
    assert round_25_1["frozen_reeval"]["round_22_3"][
        "n_mismatches"] == 0
    assert round_25_1["frozen_reeval"]["round_23_2"][
        "n_mismatches"] == 0
    assert round_25_1["frozen_reeval"]["round_24_2"][
        "n_mismatches"] == 0
    assert round_25_1["n_chunks"] == 40
    assert round_25_1["n_reading"] == 4
    assert round_25_1["n_nonreading"] == 36
    assert round_25_1["cause_counts"] == {"a": 15, "b": 1,
                                          "c": 17, "d": 3}
    assert round_25_1["d_subcause_counts"] == {
        "window": 3, "noise_band": 0, "other": 0}
    assert round_25_1["complete"] is True
    assert round_25_1["no_rule_change"] is True
    assert round_25_1["intended_conversions"] == []
    assert [
        (row["ticker"], row["chunk"],
         row["nearest_direction_distance"])
        for row in round_25_1["window_cases"]] == [
            ("SAP", 2, 176), ("SAP", 5, 30), ("NVDA", 2, 10)]
    assert round_25_1["direction_only_evidence"]["n_c"] == 17
    assert round_25_1["direction_only_evidence"][
        "n_mixed_sign"] == 4
    assert round_25_1["direction_only_evidence"][
        "n_already_combined_read"] == 16
    assert round_25_1["direction_only_evidence"][
        "combined_none_chunks"] == ["AAPL chunk 3"]
    # The published sections are the reproduction targets,
    # not inputs to edit.
    published = _published()
    assert summary["round_22_3"] == published["round_22_3"]
    assert summary["round_23_2"] == published["round_23_2"]
    assert summary["round_23_3"] == published["round_23_3"]
    assert summary["round_24_2"] == published["round_24_2"]
    # Earlier verdicts still report.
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
