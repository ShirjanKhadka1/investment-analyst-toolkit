"""Tests for the Round 14.2 exhibit-title extractor (protocol §14.2).

The rule is mechanical and fixed before any title was read:
strip the EDGAR header (drop everything up to and including
the last "99.1" within the first 250 characters), then take
the text up to the first " - " within the next 600 characters
— or the first 600 characters when no " - " occurs. A title
the rule cannot extract is UNKNOWN with a reason, never
hand-filled. These tests pin the exact titles and spans on
the frozen 13.3 fixture, the header-strip and dateline-cut
edge cases, and the sentiment re-run on the extracted titles
with the 13.3 lexicon UNCHANGED.
"""

import json
from pathlib import Path

from scripts import extract_exhibit_titles
from toolkit import exhibit_titles as titles_mod
from toolkit import headlines as headlines_mod

ROOT = Path(__file__).resolve().parent.parent
GUIDANCE_FIXTURE = ROOT / "examples" / "earnings-guidance-2026-11-27.json"
TITLES_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-11-27.json"
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"

# Exact titles on the frozen fixture, produced by the rule —
# asserted verbatim, with their spans into exhibit_text.
EXPECTED = {
    "AAPL": (
        ("Apple reports fourth quarter results September quarter "
         "records for total company revenue, iPhone revenue, and "
         "EPS Services revenue reaches new all-time high "
         "CUPERTINO, CALIFORNIA"),
        68, 246,
    ),
    "ASML": (
        ("ASML reports \u20ac11.7 billion total net sales and "
         "\u20ac5.0 billion net income in Q3 2026 Full-year 2026 "
         "total net sales expected to be between \u20ac44 billion "
         "and \u20ac45 billion, with a gross margin around 56% "
         "VELDHOVEN, the Netherlands, October 14, 2026"),
        71, 311,
    ),
    "SAP": (
        'Quarterly Statement Q3 2026 Current cloud backlog of €24.1 billion, up 28% and up 26% at constant currencies Cloud revenue up 26% and up 25% at constant currencies Cloud ERP Suite revenue up 29% and up 28% at constant currencies Total revenue up 13% and up 12% at constant currencies IFRS operating profit up 18%, non-IFRS operating profit up 18%, both at nominal and constant currencies SAP updates its 2026 cloud revenue and cloud and software revenue outlook Christian Klein, CEO: Q3 was an outstanding quarter, with current cloud backlog up 26% at constant currencies. Our Autonomous Enterprise',
        59, 657,
    ),
}

# The 13.3 lexicon, pinned in full: 14.2 scores with it
# UNCHANGED — no word added, removed or changed.
EXPECTED_POSITIVE_EN = [
    "growth", "profit", "record", "surge", "gain", "rise",
    "dividend", "bonus", "expansion", "recovery", "strong",
    "acquisition", "completion", "momentum", "outstanding",
    "best",
]
EXPECTED_NEGATIVE_EN = [
    "loss", "fall", "drop", "decline", "fraud", "default",
    "penalty", "probe", "crash", "slump", "weak", "lawsuit",
    "bankruptcy", "receivership", "termination", "impairment",
    "delisting", "failure", "violation", "suspension",
    "non-reliance", "triggering", "costs", "exit",
]


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _guidance_records():
    return {row["ticker"]: row
            for row in _load(GUIDANCE_FIXTURE)["filers"]}


def test_exact_titles_and_spans_on_frozen_fixture():
    records = _guidance_records()
    for ticker, (title, start, end) in EXPECTED.items():
        result = titles_mod.extract_exhibit_title(
            records[ticker]["exhibit_text"])
        assert result["status"] == "extracted"
        assert result["title"] == title
        assert result["span_start"] == start
        assert result["span_end"] == end
        # The span contract: the title is exactly the slice.
        assert records[ticker]["exhibit_text"][start:end] == title


def test_asml_title_ends_at_dateline_not_body():
    # ASML's title runs through the guidance sentence and stops
    # at the dateline dash — the body ("Today, ASML...") is not
    # part of the title.
    title, _, _ = EXPECTED["ASML"]
    assert title.endswith("October 14, 2026")
    assert "Today, ASML" not in title


def test_sap_title_uses_600_char_fallback():
    # SAP's exhibit carries no early dateline dash, so the rule
    # takes the first 600 characters after the header (598
    # after the whitespace strip) — cut mid-sentence, honestly.
    title, start, end = EXPECTED["SAP"]
    assert end - start == 598
    assert title.endswith("Our Autonomous Enterprise")
    assert title.startswith("Quarterly Statement Q3 2026")


def test_committed_fixture_matches_extractor():
    committed = _load(TITLES_FIXTURE)
    assert committed["as_of"] == "2026-11-27"
    records = titles_mod.extract_titles_from_guidance_fixture(
        _load(GUIDANCE_FIXTURE))
    assert committed["filers"] == records


def test_extractor_script_regenerates_fixture_byte_identical(tmp_path):
    output = tmp_path / "exhibit-titles-2026-11-27.json"
    code = extract_exhibit_titles.main(["--output", str(output)])
    assert code == 0
    assert output.read_bytes() == TITLES_FIXTURE.read_bytes()


def test_header_strip_uses_last_99_1_within_250():
    text = ("EX-99.1 header 99.1 Document Exhibit 99.1 "
            "Real Title Here - DATELINE rest")
    result = titles_mod.extract_exhibit_title(text)
    assert result["status"] == "extracted"
    assert result["title"] == "Real Title Here"
    assert text[result["span_start"]:result["span_end"]] == \
        "Real Title Here"


def test_header_marker_beyond_250_is_ignored():
    text = "x" * 260 + " 99.1 Late Title - rest"
    result = titles_mod.extract_exhibit_title(text)
    assert result["status"] == "UNKNOWN"
    assert result["title"] is None
    assert "99.1" in result["reason"]


def test_no_header_marker_is_unknown():
    result = titles_mod.extract_exhibit_title(
        "A press release with no exhibit header at all.")
    assert result["status"] == "UNKNOWN"
    assert result["title"] is None
    assert result["span_start"] is None
    assert result["span_end"] is None


def test_dateline_cut_at_first_separator():
    result = titles_mod.extract_exhibit_title(
        "EX-99.1 Title One - CITY, PLACE - body text here")
    assert result["title"] == "Title One"


def test_no_dateline_within_600_takes_600_chars():
    # The 600-character window runs from just after the header
    # marker, so it includes the single space after "99.1";
    # the strip then leaves 599 letters.
    body = "B" * 700
    result = titles_mod.extract_exhibit_title("EX-99.1 " + body)
    assert result["title"] == "B" * 599
    assert result["span_end"] - result["span_start"] == 599


def test_dateline_beyond_600_is_ignored():
    body = "C" * 601 + " - tail"
    result = titles_mod.extract_exhibit_title("EX-99.1 " + body)
    assert result["title"] == "C" * 599


def test_empty_title_after_header_is_unknown():
    result = titles_mod.extract_exhibit_title("EX-99.1  - tail")
    assert result["status"] == "UNKNOWN"
    assert result["title"] is None
    assert "empty" in result["reason"]


def test_non_string_input_is_unknown_not_a_crash():
    result = titles_mod.extract_exhibit_title(None)
    assert result["status"] == "UNKNOWN"


def test_lexicon_unchanged_from_13_3():
    raw = _load(LEXICON_FIXTURE)
    assert raw["positive_en"] == EXPECTED_POSITIVE_EN
    assert raw["negative_en"] == EXPECTED_NEGATIVE_EN
    assert len(raw["positive_ne"]) == 10
    assert len(raw["negative_ne"]) == 10


def test_sentiment_on_extracted_titles():
    # Scored with the 13.3 lexicon UNCHANGED, via the same
    # toolkit.headlines scoring the eval uses. 2 of 3 non-None.
    lexicon = headlines_mod.load_lexicon(LEXICON_FIXTURE)
    titles = titles_mod.load_exhibit_titles_fixture(TITLES_FIXTURE)
    expected = {
        "AAPL": (1.0, ["record"], []),
        "ASML": (None, [], []),
        "SAP": (1.0, ["profit", "rise", "outstanding"], []),
    }
    n_scored = 0
    for ticker, (score, pos, neg) in expected.items():
        record = titles[ticker]
        assert record["status"] == "extracted"
        result = headlines_mod.lexicon_sentiment(
            [{"text": record["title"],
              "date": record["filing"]["filed"],
              "source": "EDGAR exhibit 99.1 press release"}],
            lexicon)
        assert result["score"] == score
        assert result["items"][0]["pos_words"] == pos
        assert result["items"][0]["neg_words"] == neg
        if score is not None:
            n_scored += 1
    assert n_scored == 2
