"""Tests for the earnings-guidance parser (Round 13, PR 13.3).

Every test reads the committed exhibit fixture or a synthetic
snippet — no network anywhere. The headline rule: a parsed
figure must carry its exhibit span, and the span text must
contain the figure; a figure that cannot be traced to a span
is never emitted.
"""

import json
from pathlib import Path

from toolkit import guidance

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "examples" / "earnings-guidance-2026-11-27.json"


def _load():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _record(ticker):
    for row in _load()["filers"]:
        if row["ticker"] == ticker:
            return row
    raise AssertionError(f"no {ticker} record in the fixture")


def _key(figure):
    return (figure["metric"], figure["horizon"],
            figure.get("low"), figure.get("high"),
            figure.get("value"), figure.get("unit"),
            figure.get("qualifier"))


# --- html -> text ------------------------------------------------------------

def test_html_to_text_strips_tags_and_unescapes():
    html = "<p>We expect <b>revenue</b> &amp; growth.</p><p>Next</p>"
    assert guidance.html_to_text(html) == \
        "We expect revenue & growth. Next"
    # Deterministic: same input, same output, twice.
    assert guidance.html_to_text(html) == guidance.html_to_text(html)


def test_normalize_text_dashes_and_nbsp():
    assert guidance.normalize_text("€25.8\u00a0–\u00a026.2\tbillion") == \
        "€25.8 - 26.2 billion"
    assert guidance.normalize_text("  already   normal  ") == \
        "already normal"


# --- Synthetic snippets: one pattern at a time -------------------------------

def test_between_range_with_expect_context():
    figures = guidance.parse_guidance(
        "We expect Q4 2026 total net sales between €14.2 billion "
        "and €15.2 billion.")
    assert len(figures) == 1
    figure = figures[0]
    assert _key(figure) == ("total net sales", "Q4 2026",
                            14.2, 15.2, None, "EUR billion", None)
    assert "14.2" in figure["span_text"]
    assert "15.2" in figure["span_text"]


def test_range_without_expect_context_is_not_guidance():
    # Reported results carry ranges too ("revenue was $X and $Y"
    # in a table); without "expect" nearby they are not guidance.
    figures = guidance.parse_guidance(
        "Total net sales between €14.2 billion and €15.2 billion "
        "were reported for the quarter.")
    assert figures == []


def test_range_with_no_metric_is_skipped_not_invented():
    figures = guidance.parse_guidance(
        "We expect between €14.2 billion and €15.2 billion.")
    assert figures == []


def test_margin_around_and_around_money():
    figures = guidance.parse_guidance(
        "We expect fourth-quarter 2026 total net sales between "
        "€14.2 billion and €15.2 billion, with a gross margin "
        "around 57%. We expect R&D costs of around €1.2 billion.")
    keys = {_key(f) for f in figures}
    assert ("gross margin", "Q4 2026", None, None, 57.0,
            "percent", "around") in keys
    assert ("R&D costs", "Q4 2026", None, None, 1.2,
            "EUR billion", "around") in keys


def test_range_of_with_upper_end_qualifier_and_growth():
    figures = guidance.parse_guidance(
        "For 2026, SAP is updating its cloud revenue outlook and "
        "now expects: To generate cloud revenue towards the upper "
        "end of the outlook range of €25.8 - 26.2 billion at "
        "constant currencies (2025: €21.02 billion), up 23% to "
        "25% at constant currencies.")
    keys = {_key(f) for f in figures}
    assert ("cloud revenue", "FY2026", 25.8, 26.2, None,
            "EUR billion", "towards the upper end") in keys
    assert ("cloud revenue growth", "FY2026", 23.0, 25.0, None,
            "percent", None) in keys


def test_range_then_metric_operating_profit():
    figures = guidance.parse_guidance(
        "For 2026, SAP continues to expect: €11.8 - 12.2 billion "
        "operating profit (non-IFRS) at constant currencies.")
    assert len(figures) == 1
    assert _key(figures[0]) == (
        "operating profit (non-IFRS)", "FY2026", 11.8, 12.2, None,
        "EUR billion", None)


def test_duplicate_statements_deduplicate_to_earliest_span():
    figures = guidance.parse_guidance(
        "Full-year 2026 total net sales expected to be between "
        "€44 billion and €45 billion. We expect total net sales "
        "for 2026 to be between €44 billion and €45 billion.")
    assert len(figures) == 1
    assert figures[0]["span_text"].startswith("total net sales")


def test_redact_contact_emails_removes_addresses():
    # example.com addresses: the secrets gate allowlists them,
    # so the test itself stays clean; the shape is identical.
    text = ("Press Contact: Nick Leahy Apple press@example.com "
            "(408) 862-5012 Investor Relations: Suhasini "
            "Chandramouli ir@example.com.")
    redacted = guidance.redact_contact_emails(text)
    assert "@" not in redacted
    assert redacted.count("[email redacted]") == 2
    assert "Nick Leahy Apple" in redacted
    assert "(408) 862-5012" in redacted


def test_redaction_does_not_change_the_parse():
    # The contact block carries no guidance figure: redacting
    # it must leave the parsed figures identical.
    text = ("Press Contact: Nick Leahy press@example.com. "
            "We expect Q4 2026 total net sales between €14.2 "
            "billion and €15.2 billion, with a gross margin "
            "around 57%.")
    before = guidance.parse_guidance(text)
    after = guidance.parse_guidance(
        guidance.redact_contact_emails(text))
    assert [(f["metric"], f["horizon"], f.get("low"), f.get("high"),
             f.get("value")) for f in before] == \
           [(f["metric"], f["horizon"], f.get("low"), f.get("high"),
             f.get("value")) for f in after]


# --- The committed fixture: exact figures, grounded spans --------------------

def test_fixture_asml_exact_figures():
    figures = guidance.parse_guidance(
        _record("ASML")["exhibit_text"])
    assert {_key(f) for f in figures} == {
        ("total net sales", "FY2026", 44.0, 45.0, None,
         "EUR billion", None),
        ("gross margin", "FY2026", None, None, 56.0,
         "percent", "around"),
        ("total net sales", "Q4 2026", 14.2, 15.2, None,
         "EUR billion", None),
        ("gross margin", "Q4 2026", None, None, 57.0,
         "percent", "around"),
        ("R&D costs", "Q4 2026", None, None, 1.2,
         "EUR billion", "around"),
        ("SG&A costs", "Q4 2026", None, None, 0.4,
         "EUR billion", "around"),
    }


def test_fixture_sap_exact_figures():
    figures = guidance.parse_guidance(
        _record("SAP")["exhibit_text"])
    assert {_key(f) for f in figures} == {
        ("cloud revenue", "FY2026", 25.8, 26.2, None,
         "EUR billion", "towards the upper end"),
        ("cloud revenue growth", "FY2026", 23.0, 25.0, None,
         "percent", None),
        ("cloud and software revenue", "FY2026", 36.3, 36.8, None,
         "EUR billion", "towards the upper end"),
        ("cloud and software revenue growth", "FY2026", 12.0, 13.0,
         None, "percent", None),
        ("operating profit (non-IFRS)", "FY2026", 11.8, 12.2, None,
         "EUR billion", None),
        ("operating profit growth", "FY2026", 13.0, 17.0, None,
         "percent", None),
    }


def test_fixture_aapl_no_guidance_figure():
    assert guidance.parse_guidance(
        _record("AAPL")["exhibit_text"]) == []


def test_fixture_every_figure_span_contains_the_figure():
    for row in _load()["filers"]:
        text = row["exhibit_text"]
        for figure in guidance.parse_guidance(text):
            span_text = figure["span_text"]
            # The span is an offset into the stored exhibit text.
            assert text[figure["span_start"]:figure["span_end"]] \
                == span_text
            for name in ("low", "high", "value"):
                value = figure.get(name)
                if value is not None:
                    shown = (str(int(value)) if value == int(value)
                             else str(value))
                    assert shown in span_text, figure
            assert figure["span_start"] < figure["span_end"]


def test_guidance_for_record_statuses_and_reasons():
    aapl = guidance.guidance_for_record(_record("AAPL"))
    assert aapl["status"] == "UNKNOWN"
    assert "no forward guidance figure" in aapl["reason"]
    asml = guidance.guidance_for_record(_record("ASML"))
    assert asml["status"] == "grounded"
    assert len(asml["figures"]) == 6
    assert asml["source"]["accession_number"] == \
        "0001628280-26-065813"
    assert asml["source"]["exhibit"] == "99.1"
    sap = guidance.guidance_for_record(_record("SAP"))
    assert sap["status"] == "grounded"
    assert len(sap["figures"]) == 6
    assert sap["source"]["url"].endswith("tm2628113d1_ex99-1.htm")
    assert guidance.guidance_for_record({})["status"] == "UNKNOWN"
    assert guidance.guidance_for_record(
        {"exhibit_text": ""})["status"] == "UNKNOWN"


def test_load_guidance_fixture_by_ticker():
    records = guidance.load_guidance_fixture(FIXTURE)
    assert sorted(records) == ["AAPL", "ASML", "SAP"]
    assert records["AAPL"]["filing"]["form"] == "8-K"
    assert records["ASML"]["filing"]["filed"] == "2026-10-14"
    assert records["SAP"]["filing"]["filed"] == "2026-10-26"
