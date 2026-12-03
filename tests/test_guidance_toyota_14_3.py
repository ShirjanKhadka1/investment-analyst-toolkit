"""Tests for Round 14, PR 14.3: company guidance for Toyota.

Two parts, in protocol order: first the ¥ / JPY currency
extension on synthetic strings (specified generically before
the Toyota exhibit was parsed — no new metric keywords, no
new horizon phrases, no window changes), then the committed
Toyota fixture itself, then the wiring of the Toyota result
into the personas team eval.

The Toyota finding (see the fixture tests below): the
earnings 6-K's exhibit states its FY2027 forecast as a table
in millions of yen — no "expect" prose, no range, no
¥/billion unit next to a figure, and the FY2027 horizon is
outside the parser's fixed 2026 horizon vocabulary — so the
fixed parser returns no figure and the verdict is UNKNOWN
with the exact reason. The synthetic tests prove the ¥/JPY
extension itself works for prose-style yen guidance.
"""

import json
from pathlib import Path

from toolkit import guidance

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "examples" / "earnings-guidance-toyota-2026-12-01.json"


def _key(figure):
    return (figure["metric"], figure["horizon"],
            figure.get("low"), figure.get("high"),
            figure.get("value"), figure.get("unit"),
            figure.get("qualifier"))


# --- Synthetic ¥ / JPY strings: the currency extension ---------

def test_yen_between_range_trillion():
    figures = guidance.parse_guidance(
        "We expect full-year 2026 total net sales between "
        "¥14.2 trillion and ¥15.2 trillion.")
    assert len(figures) == 1
    figure = figures[0]
    assert _key(figure) == ("total net sales", "FY2026",
                            14.2, 15.2, None, "JPY trillion", None)
    assert figure["currency"] == "JPY"
    assert "14.2" in figure["span_text"]
    assert "15.2" in figure["span_text"]


def test_jpy_token_between_range_trillion():
    figures = guidance.parse_guidance(
        "We expect for 2026 total revenue between JPY 3.9 "
        "trillion and JPY 4.1 trillion.")
    assert len(figures) == 1
    assert _key(figures[0]) == ("total revenue", "FY2026",
                                3.9, 4.1, None, "JPY trillion", None)
    assert figures[0]["currency"] == "JPY"


def test_yen_range_of_operating_profit():
    figures = guidance.parse_guidance(
        "For 2026, Toyota expects operating profit in the "
        "outlook range of ¥3.9 - 4.1 trillion.")
    assert len(figures) == 1
    assert _key(figures[0]) == ("operating profit", "FY2026",
                                3.9, 4.1, None, "JPY trillion", None)
    assert figures[0]["currency"] == "JPY"


def test_yen_around_money():
    figures = guidance.parse_guidance(
        "For 2026, we expect R&D costs of around ¥1.2 trillion.")
    assert len(figures) == 1
    assert _key(figures[0]) == ("R&D costs", "FY2026", None, None,
                                1.2, "JPY trillion", "around")
    assert figures[0]["currency"] == "JPY"


def test_yen_range_then_metric_operating_profit():
    figures = guidance.parse_guidance(
        "For 2026, we expect ¥3.9 - 4.1 trillion operating "
        "profit.")
    assert len(figures) == 1
    assert _key(figures[0]) == ("operating profit", "FY2026",
                                3.9, 4.1, None, "JPY trillion", None)


def test_yen_billion_unit():
    figures = guidance.parse_guidance(
        "We expect Q4 2026 total net sales between ¥500 billion "
        "and ¥520 billion.")
    assert len(figures) == 1
    assert _key(figures[0]) == ("total net sales", "Q4 2026",
                                500.0, 520.0, None, "JPY billion",
                                None)
    assert figures[0]["currency"] == "JPY"


def test_yen_range_without_expect_context_is_not_guidance():
    figures = guidance.parse_guidance(
        "Total net sales between ¥14.2 trillion and ¥15.2 "
        "trillion were reported for the quarter.")
    assert figures == []
