"""Tests for the Round 15.2 title-rule generalisation (protocol §15.2).

The 14.2 rule changes in exactly one way: the header marker
becomes any exhibit number ``99.N`` (regex ``99\\.\\d+``, last
occurrence within the first 250 characters) instead of the
literal "99.1" — because 6-K exhibits are 99.2 and other
numbers. All other constants are unchanged: 250-character
header window, 600-character title window, " - " dateline
separator, whitespace-strip normalisation with the span
narrowed to the stripped text. These tests prove the
generalisation on synthetic headers, and prove the 14.2
fixture titles re-extract byte-identically under the new
rule (titles and spans unchanged).
"""

import json
from pathlib import Path

from toolkit import exhibit_titles as titles_mod

ROOT = Path(__file__).resolve().parent.parent
GUIDANCE_FIXTURE = ROOT / "examples" / "earnings-guidance-2026-11-27.json"
TITLES_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-11-27.json"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_header_99_2_extracts_title():
    # Toyota's earnings exhibit is 99.2: the generalised rule
    # must read it exactly as the 14.2 rule read 99.1.
    text = ("EX-99.2 FY2027 Semi-Annual Financial Summary "
            "Exhibit 99.2 Toyota Reports Second Quarter Results "
            "- TOKYO, November 5, 2026 body text here")
    result = titles_mod.extract_exhibit_title(text)
    assert result["status"] == "extracted"
    assert result["title"] == "Toyota Reports Second Quarter Results"
    assert text[result["span_start"]:result["span_end"]] == \
        "Toyota Reports Second Quarter Results"


def test_header_99_3_extracts_title():
    text = ("EX-99.3 header Exhibit 99.3 Third Quarter Release "
            "- CITY, PLACE body text here")
    result = titles_mod.extract_exhibit_title(text)
    assert result["status"] == "extracted"
    assert result["title"] == "Third Quarter Release"
    assert text[result["span_start"]:result["span_end"]] == \
        "Third Quarter Release"


def test_last_99_n_marker_wins_across_numbers():
    # The header names 99.1 first and 99.2 last: the title
    # starts after the LAST marker, whichever number it is.
    text = ("EX-99.1 header 99.1 Document Exhibit 99.2 "
            "Real Title Here - DATELINE rest")
    result = titles_mod.extract_exhibit_title(text)
    assert result["status"] == "extracted"
    assert result["title"] == "Real Title Here"
    assert text[result["span_start"]:result["span_end"]] == \
        "Real Title Here"


def test_99_without_number_is_not_a_marker():
    # "99" with no ".N" after it is not an exhibit number.
    result = titles_mod.extract_exhibit_title(
        "Exhibit 99 press release with no numbered exhibit.")
    assert result["status"] == "UNKNOWN"
    assert result["title"] is None
    assert "99.N" in result["reason"]


def test_99_n_marker_beyond_250_is_ignored():
    text = "x" * 260 + " 99.2 Late Title - rest"
    result = titles_mod.extract_exhibit_title(text)
    assert result["status"] == "UNKNOWN"
    assert result["title"] is None
    assert "99.N" in result["reason"]


def test_14_2_fixture_titles_re_extract_byte_identically():
    # The generalisation must not move a single 14.2 title or
    # span: re-extract from the frozen 13.3 fixture and compare
    # against the committed 14.2 fixture, title and spans.
    guidance = _load(GUIDANCE_FIXTURE)
    committed = {row["ticker"]: row
                 for row in _load(TITLES_FIXTURE)["filers"]}
    records = titles_mod.extract_titles_from_guidance_fixture(
        guidance)
    assert {row["ticker"] for row in records} == set(committed)
    for record in records:
        frozen = committed[record["ticker"]]
        assert record["title"] == frozen["title"]
        assert record["span_start"] == frozen["span_start"]
        assert record["span_end"] == frozen["span_end"]
        assert record["status"] == frozen["status"]
        assert record["reason"] == frozen["reason"]
        assert record["filing"] == frozen["filing"]
        # Span containment on the frozen exhibit text.
        text = next(row["exhibit_text"] for row in
                    guidance["filers"]
                    if row["ticker"] == record["ticker"])
        assert text[record["span_start"]:record["span_end"]] \
            == record["title"]
