"""MD&A body read (Round 22, PR 22.3, protocol §22.3).

The UNCHANGED 17.1 figure rule (+20.3 spelled-out rule)
is measured over the MD&A body — fixed 2,000-character
chunks 1-5 after the 600-char preamble the 21.2 passage
already read — for the 8 surveyed frozen MD&A exhibits
(4 from 20.1, 4 from 21.1). The rule is frozen: no
widening, no lexicon change, no threshold change.

The scorers are proven here on a SYNTHETIC figure-bearing
chunk first — the body read finds figures where the
preamble read None, and chunks that read None do so
because they carry no percentage-plus-direction-word, not
because the scorer is blind. The frozen exhibits are the
application, never the test. No network anywhere: every
test reads the committed fixtures.
"""

import json
from pathlib import Path

from toolkit import headlines
from toolkit import mda_body_read as body_mod
from toolkit import passage_sentiment as ps

ROOT = Path(__file__).resolve().parent.parent
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"

# Pinned per-chunk (lexicon, figure, combined) table, from
# the committed fixtures via the live scorers — the
# measurement itself. A 0.0 lexicon score is the live
# scorer's equal-pos-neg vote, not a missing score.
EXPECTED_CHUNKS = {
    "AAPL": [(-1.0, None, -1.0), (1.0, None, 1.0),
             (None, None, None), (-1.0, None, -1.0),
             (-1.0, None, -1.0)],
    "SAP": [(1.0, None, 1.0), (0.5, None, 1.0),
            (0.3333333333333333, None, 1.0), (1.0, None, 1.0),
            (1.0, None, 1.0)],
    "NVDA": [(1.0, None, 1.0), (0.0, None, 0.0),
             (-1.0, None, -1.0),
             (0.3333333333333333, 1.0, 1.0),
             (0.0, 1.0, None)],
    "AMZN": [(1.0, None, 1.0), (0.0, None, 0.0),
             (0.3333333333333333, None, 1.0), (1.0, None, 1.0),
             (1.0, None, 1.0)],
    "GOOGL": [(1.0, None, 1.0), (-1.0, None, -1.0),
              (0.5, None, 1.0), (-1.0, None, -1.0),
              (-1.0, None, -1.0)],
    "META": [(None, None, None), (-1.0, 1.0, None),
             (1.0, 1.0, 1.0), (None, None, None),
             (None, None, None)],
}


def _lexicon():
    return headlines.load_lexicon(LEXICON_FIXTURE)


def _body_read():
    return body_mod.run_mda_body_read(ROOT, _lexicon())


def test_chunking_boundaries():
    text = "P" * 600 + "A" * 2000 + "B" * 2000 + "C" * 2000
    chunks = body_mod.extract_body_chunks(text)
    assert len(chunks) == 5
    assert chunks[0] == {"chunk": 1, "char_start": 600,
                         "char_end": 2600, "chunk_length": 2000,
                         "chunk_text": "A" * 2000}
    assert chunks[1]["chunk"] == 2
    assert chunks[1]["char_start"] == 2600
    assert chunks[1]["char_end"] == 4600
    assert chunks[1]["chunk_text"] == "B" * 2000
    assert chunks[2]["chunk_text"] == "C" * 2000
    assert chunks[3]["chunk_text"] == ""
    assert chunks[3]["char_start"] == 6600
    assert chunks[3]["char_end"] == 6600
    assert chunks[4]["chunk_text"] == ""


def test_chunking_truncates_at_end_of_text():
    text = "P" * 600 + "X" * 500
    chunks = body_mod.extract_body_chunks(text)
    assert chunks[0]["chunk_text"] == "X" * 500
    assert chunks[0]["chunk_length"] == 500
    assert chunks[0]["char_start"] == 600
    assert chunks[0]["char_end"] == 1100
    for chunk in chunks[1:]:
        assert chunk["chunk_text"] == ""
        assert chunk["chunk_length"] == 0


def test_chunking_empty_text():
    chunks = body_mod.extract_body_chunks("")
    assert len(chunks) == 5
    assert chunks[0]["char_start"] == 600
    assert all(chunk["chunk_text"] == "" for chunk in chunks)
    assert body_mod.extract_body_chunks(None)[0]["chunk_text"] == ""


def test_synthetic_figure_bearing_chunk_scores():
    """The scorer CAN read a figure-bearing chunk: chunks
    that read None do so because they carry no
    percentage-plus-direction-word, not because the rule is
    blind. Synthetic chunk, invented figures — never the
    real cases."""
    chunk = (
        "Total net sales rose 12 percent in the quarter, "
        "driven by higher volumes.")
    scored = ps.score_passage(chunk, _lexicon(), date="2026-02-25")
    assert scored["score_figure"] == 1.0
    assert scored["figure_channel"] == "same_title_change"
    assert scored["figure_magnitude"] == "medium"
    assert scored["combined_score"] == 1.0
    assert scored["combined_reason"] == "figure_only"


def test_frozen_body_read_covers_eight_exhibits_in_order():
    result = _body_read()
    assert result["survey_order"] == list(body_mod.BODY_ORDER)
    assert [row["ticker"] for row in result["per_exhibit"]] == list(
        body_mod.BODY_ORDER)
    assert result["n_exhibits"] == 8
    assert result["complete"] is True
    assert result["preamble_length"] == 600
    assert result["chunk_length"] == 2000
    assert result["n_chunks_per_exhibit"] == 5


def test_frozen_scored_exhibits_six_with_thirty_full_chunks():
    """Only 6 of the 8 exhibits have frozen MD&A (MSFT and
    ASML are UNKNOWN in 20.1), so the mechanical read is 30
    chunks, not the pre-registered 40 — and every one of
    the 30 is a full 2,000 characters, since all 6 scored
    exhibits carry more than 10,600 characters."""
    result = _body_read()
    assert result["n_scored"] == 6
    assert result["n_unknown"] == 2
    assert result["n_chunks"] == 30
    assert result["expected_chunks"] == 40
    assert result["chunks_shortfall"] == 10
    assert "MSFT and ASML are UNKNOWN in 20.1" in result[
        "shortfall_reason"]
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    assert set(scored) == {"AAPL", "SAP", "NVDA", "AMZN",
                           "GOOGL", "META"}
    for row in scored.values():
        assert row["n_chunks"] == 5
        assert len(row["chunks"]) == 5
        for i, chunk in enumerate(row["chunks"], start=1):
            assert chunk["chunk"] == i
            assert chunk["char_start"] == 600 + (i - 1) * 2000
            assert chunk["char_end"] == 600 + i * 2000
            assert chunk["chunk_length"] == 2000
            assert len(chunk["chunk_text"]) == 2000
            assert chunk["figure_channel"] in (
                "same_title_change", None)


def test_frozen_unknown_exhibits_carry_20_1_reasons():
    result = _body_read()
    unknown = {row["ticker"]: row for row in result["per_exhibit"]
               if row["status"] == "unknown"}
    assert set(unknown) == {"MSFT", "ASML"}
    for row in unknown.values():
        assert row["chunks"] is None
        assert row["n_chunks"] == 0
        assert row["reason"].startswith("no frozen MD&A body: ")
    assert "end marker" in unknown["MSFT"]["reason"]
    assert "never as a section heading" in unknown["MSFT"]["reason"]
    assert "start marker" in unknown["ASML"]["reason"]
    assert "never as a section heading" in unknown["ASML"]["reason"]


def test_pinned_per_chunk_table():
    """The measurement, pinned chunk by chunk: the body
    carries direction evidence the 600-char preamble never
    did — figure scores appear in NVDA chunks 4-5 and META
    chunks 2-3, and lexicon scores in 26 of 30 chunks."""
    result = _body_read()
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    assert set(scored) == set(EXPECTED_CHUNKS)
    for ticker, expected in EXPECTED_CHUNKS.items():
        chunks = scored[ticker]["chunks"]
        assert len(chunks) == 5
        for chunk, (lex, fig, comb) in zip(chunks, expected):
            assert chunk["score_lexicon_negation"] == lex, (
                ticker, chunk["chunk"], "lexicon")
            assert chunk["score_figure"] == fig, (
                ticker, chunk["chunk"], "figure")
            assert chunk["combined_score"] == comb, (
                ticker, chunk["chunk"], "combined")


def test_figure_evidence_pins():
    """The four figure reads, with their evidence: the
    first percentage-plus-direction-word in each chunk,
    exactly as channel (a) defines it."""
    result = _body_read()
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    nvda_4 = scored["NVDA"]["chunks"][3]
    assert nvda_4["figure_evidence"]["percent_token"] == "65%"
    assert nvda_4["figure_evidence"]["direction_word"] == "up"
    assert nvda_4["figure_magnitude"] == "large"
    assert nvda_4["figure_relative_change_pct"] == 65.0
    nvda_5 = scored["NVDA"]["chunks"][4]
    assert nvda_5["figure_evidence"]["percent_token"] == "41%"
    assert nvda_5["figure_evidence"]["direction_word"] == "up"
    assert nvda_5["figure_magnitude"] == "large"
    assert nvda_5["figure_relative_change_pct"] == 41.0
    meta_2 = scored["META"]["chunks"][1]
    assert meta_2["figure_evidence"]["percent_token"] == "22%"
    assert meta_2["figure_evidence"]["direction_word"] == "increase"
    assert meta_2["figure_magnitude"] == "large"
    assert meta_2["figure_relative_change_pct"] == 22.0
    meta_3 = scored["META"]["chunks"][2]
    assert meta_3["figure_evidence"]["percent_token"] == "6%"
    assert meta_3["figure_evidence"]["direction_word"] == "increase"
    assert meta_3["figure_magnitude"] == "medium"
    assert meta_3["figure_relative_change_pct"] == 6.0
    # No other chunk carries a figure.
    for ticker, row in scored.items():
        for chunk in row["chunks"]:
            if (ticker, chunk["chunk"]) not in {
                    ("NVDA", 4), ("NVDA", 5),
                    ("META", 2), ("META", 3)}:
                assert chunk["score_figure"] is None
                assert chunk["figure_evidence"] is None


def test_component_disagreements_abstain():
    """The 18.1 tie-break, live: NVDA chunk 5 (lexicon 0.0
    vs figure +1.0) and META chunk 2 (lexicon -1.0 vs figure
    +1.0) disagree, so the combined score abstains — while
    META chunk 3 agrees (+1.0 / +1.0) and scores +1.0."""
    result = _body_read()
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    nvda_5 = scored["NVDA"]["chunks"][4]
    assert nvda_5["component_disagreement"] is True
    assert nvda_5["combined_score"] is None
    assert nvda_5["combined_reason"] == "component_disagreement"
    meta_2 = scored["META"]["chunks"][1]
    assert meta_2["component_disagreement"] is True
    assert meta_2["combined_score"] is None
    assert meta_2["combined_reason"] == "component_disagreement"
    meta_3 = scored["META"]["chunks"][2]
    assert meta_3["component_disagreement"] is False
    assert meta_3["combined_score"] == 1.0
    assert meta_3["combined_reason"] == "agreement"


def test_read_rates():
    result = _body_read()
    assert result["n_figure_non_none"] == 4
    assert result["n_combined_non_none"] == 24
    assert result["n_lexicon_non_none"] == 26
    assert result["figure_read_rate"] == 4 / 30
    assert result["combined_read_rate"] == 24 / 30
    assert result["lexicon_read_rate"] == 26 / 30


def test_chunk_spans_match_frozen_text():
    """The anchor check: chunk text is exactly the frozen
    section slice [600:2600] etc. — no re-spanning, no
    hand-filled text."""
    result = _body_read()
    scored = {row["ticker"]: row for row in result["per_exhibit"]
              if row["status"] == "scored"}
    for ticker in ("AAPL", "SAP", "NVDA", "AMZN", "GOOGL", "META"):
        exhibit_path = body_mod.fixture_path(ROOT, ticker)
        data = json.loads(exhibit_path.read_text(encoding="utf-8"))
        text = data["filers"][0]["mda_text"]
        assert len(text) > 10600
        for chunk in scored[ticker]["chunks"]:
            assert chunk["chunk_text"] == text[
                chunk["char_start"]:chunk["char_end"]]
    assert scored["AAPL"]["chunks"][0]["chunk_text"].startswith(
        "l Report on Form 10-K for the fiscal year ended "
        "September 27, 2025")
    assert scored["META"]["chunks"][2]["chunk_text"].startswith(
        "ded December 31, 2025")


def test_body_read_outcome_measured():
    """No pass/fail on the rate — the win condition is the
    published measurement itself."""
    result = _body_read()
    assert result["outcome"] == "measured"
    assert result["complete"] is True
    assert "figure 4/30, combined 24/30, lexicon 26/30" in result[
        "reason"]


def test_no_email_address_in_results():
    result = json.dumps(_body_read())
    assert "@" not in result


def test_eval_round_22_3_verdict_and_earlier_verdicts(tmp_path):
    """The eval script reports the 22.3 verdict in a new
    round_22_3 section (win: the body-read table covers all
    8 surveyed exhibits with the read rates published — the
    measurement is the win, the 20.1/21.1 precedent for
    publishing measurements as wins), keeps the earlier
    verdicts, and still exits 0 on the 11.1/11.2/12.2 win
    rule."""
    from scripts import evaluate_personas_team

    output = tmp_path / "personas-team-eval-results.json"
    code = evaluate_personas_team.main(
        ["--date", "2026-12-10", "--output", str(output)])
    assert code == 0
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["verdict"] == "win"
    round_22_3 = summary["round_22_3"]
    assert round_22_3["verdict"] == "win"
    assert round_22_3["outcome"] == "measured"
    assert round_22_3["n_exhibits"] == 8
    assert round_22_3["n_scored"] == 6
    assert round_22_3["n_unknown"] == 2
    assert round_22_3["n_chunks"] == 30
    assert round_22_3["expected_chunks"] == 40
    assert round_22_3["chunks_shortfall"] == 10
    assert round_22_3["n_figure_non_none"] == 4
    assert round_22_3["n_combined_non_none"] == 24
    assert round_22_3["n_lexicon_non_none"] == 26
    assert round_22_3["complete"] is True
    # Earlier verdicts still report.
    assert summary["round_21_2"]["verdict"] == "win"
    assert summary["round_21_1"]["verdict"] == "win"
    assert summary["round_21_1"]["outcome"] == "negative"
    assert summary["round_20_1"]["verdict"] == "win"
    assert summary["round_20_1"]["outcome"] == "negative"
    assert summary["round_19_3"]["verdict"] == "win"
