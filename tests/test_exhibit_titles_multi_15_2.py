"""Tests for the Round 15.2 multi-quarter title feed (protocol §15.2).

Four earnings quarters per filer (Q3 2026, Q2 2026, Q1 2026,
Q4 2025), plus Microsoft as the fifth filer. These tests read
the COMMITTED fixtures only — no network. They pin the
selection (filed date + accession per filer per quarter, from
the committed submissions recordings), the title spans, the
Q3 2026 cross-checks against the frozen 14.2 / 14.3 fixtures,
and the per-quarter sentiment scores with the 13.3 lexicon
UNCHANGED under the substring convention in force at 15.2.
"""

import json
from pathlib import Path

from scripts import fetch_exhibit_titles_multi as multi_mod
from toolkit import exhibit_titles as titles_mod
from toolkit import headlines as headlines_mod

ROOT = Path(__file__).resolve().parent.parent
TITLES_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-12-06.json"
TITLES_14_2_FIXTURE = ROOT / "examples" / "exhibit-titles-2026-11-27.json"
GUIDANCE_TOYOTA_FIXTURE = (ROOT / "examples"
                            / "earnings-guidance-toyota-2026-12-01.json")
MSFT_SUBMISSIONS_FIXTURE = ROOT / "examples" / "real-msft-2026-12-06.json"
LEXICON_FIXTURE = ROOT / "examples" / "headline-sentiment-lexicon.json"

TARGET_QUARTERS = ("Q3 2026", "Q2 2026", "Q1 2026", "Q4 2025")

# The selected earnings filing per filer per quarter: (filed,
# accession_number, span_start, span_end). Pinned from the
# committed submissions recordings — the selection rules, not
# the titles, decide these.
EXPECTED_SELECTION = {
    ('AAPL', 'Q3 2026'): ('2026-11-02', '0000320193-26-000024', 68, 246),
    ('AAPL', 'Q2 2026'): ('2026-07-30', '0000320193-26-000018', 68, 242),
    ('AAPL', 'Q1 2026'): ('2026-04-30', '0000320193-26-000011', 68, 242),
    ('AAPL', 'Q4 2025'): ('2026-01-29', '0000320193-26-000005', 68, 229),
    ('ASML', 'Q3 2026'): ('2026-10-14', '0001628280-26-065813', 71, 311),
    ('ASML', 'Q2 2026'): ('2026-07-15', '0001628280-26-048235', 71, 330),
    ('ASML', 'Q1 2026'): ('2026-04-15', '0001628280-26-025147', 71, 315),
    ('ASML', 'Q4 2025'): ('2026-01-28', '0001628280-26-003701', 71, 311),
    ('SAP', 'Q3 2026'): ('2026-10-26', '0001104659-26-118617', 59, 657),
    ('SAP', 'Q2 2026'): ('2026-07-28', '0001104659-26-087251', 59, 658),
    ('SAP', 'Q1 2026'): ('2026-04-28', '0001104659-26-049650', 59, 657),
    ('SAP', 'Q4 2025'): ('2026-02-03', '0001104659-26-009465', 58, 657),
    ('TM', 'Q3 2026'): ('2026-11-05', '0001193125-26-448368', 8, 607),
    ('TM', 'Q2 2026'): ('2026-08-04', '0001193125-26-331392', 8, 607),
    ('TM', 'Q1 2026'): ('2026-05-08', '0001193125-26-213363', 8, 607),
    ('TM', 'Q4 2025'): ('2026-02-06', '0001193125-26-040201', 8, 607),
    ('MSFT', 'Q3 2026'): ('2026-10-28', '0001193125-26-436122', 55, 111),
    ('MSFT', 'Q2 2026'): ('2026-07-29', '0001193125-26-323632', 55, 130),
    ('MSFT', 'Q1 2026'): ('2026-04-29', '0001193125-26-191457', 55, 129),
    ('MSFT', 'Q4 2025'): ('2026-01-28', '0001193125-26-027198', 55, 131),
}

# Full titles for the two filers whose titles are one-line
# headlines; first-80-characters prefixes for the rest (the
# ASML/SAP titles run through the results summary and the
# Toyota titles are 600-character header blobs — the prefix
# pins the exhibit, the spans pin the extraction).
EXPECTED_TITLES = {
    ('AAPL', 'Q3 2026'): "Apple reports fourth quarter results September quarter records for total company revenue, iPhone revenue, and EPS Services revenue reaches new all-time high CUPERTINO, CALIFORNIA",
    ('AAPL', 'Q2 2026'): "Apple reports third quarter results June quarter records for total company revenue and EPS iPhone, Mac and Services revenue set new June quarter records CUPERTINO, CALIFORNIA",
    ('AAPL', 'Q1 2026'): "Apple reports second quarter results March quarter records for total company revenue, iPhone revenue, and EPS Services revenue reaches new all-time high CUPERTINO, CALIFORNIA",
    ('AAPL', 'Q4 2025'): "Apple reports first quarter results All-time records for total company revenue and EPS iPhone and Services revenue reach new all-time highs CUPERTINO, CALIFORNIA",
    ('MSFT', 'Q3 2026'): "Microsoft Announces First Quarter Results REDMOND, Wash.",
    ('MSFT', 'Q2 2026'): "Microsoft Cloud and AI Strength Fuels Fourth Quarter Results REDMOND, Wash.",
    ('MSFT', 'Q1 2026'): "Microsoft Cloud and AI Strength Fuels Third Quarter Results REDMOND, Wash.",
    ('MSFT', 'Q4 2025'): "Microsoft Cloud and AI Strength Drives Second Quarter Results REDMOND, Wash.",
}
EXPECTED_PREFIXES = {
    ('ASML', 'Q3 2026'): "ASML reports €11.7 billion total net sales and €5.0 billion net income in Q3 2026",
    ('ASML', 'Q2 2026'): "ASML reports €9.3 billion total net sales and €2.9 billion net income in Q2 2026",
    ('ASML', 'Q1 2026'): "ASML reports €8.8 billion total net sales and €2.8 billion net income in Q1 2026",
    ('ASML', 'Q4 2025'): "ASML reports €32.7 billion total net sales and €9.6 billion net income in 2025",
    ('SAP', 'Q3 2026'): "Quarterly Statement Q3 2026 Current cloud backlog of €24.1 billion, up 28%",
    ('SAP', 'Q2 2026'): "Quarterly Statement Q2 2026 Current cloud backlog of €22.9 billion, up 27%",
    ('SAP', 'Q1 2026'): "Quarterly Statement Q1 2026 Current cloud backlog of €21.9 billion, up 20%",
    ('SAP', 'Q4 2025'): "Quarterly Statement Q4 2025 SAP meets revenue and exceeds non-IFRS operating profit",
    ('TM', 'Q3 2026'): "3 d87505dex992.htm FY2027 SEMI-ANNUAL FINANCIAL SUMMARY",
    ('TM', 'Q2 2026'): "2 d258414dex991.htm FY2027 FIRST QUARTER FINANCIAL SUMMARY",
    ('TM', 'Q1 2026'): "2 d125424dex991.htm FY2026 FINANCIAL SUMMARY",
    ('TM', 'Q4 2025'): "2 d13088dex991.htm FY2026 THIRD QUARTER FINANCIAL SUMMARY",
}

# Per-quarter sentiment with the 13.3 lexicon UNCHANGED, under
# the substring convention in force at 15.2: (score, positive
# words sorted, negative words sorted).
EXPECTED_SCORES = {
    ('AAPL', 'Q3 2026'): (1.0, ["record"], []),
    ('AAPL', 'Q2 2026'): (1.0, ["record"], []),
    ('AAPL', 'Q1 2026'): (1.0, ["record"], []),
    ('AAPL', 'Q4 2025'): (1.0, ["record"], []),
    ('ASML', 'Q3 2026'): (None, [], []),
    ('ASML', 'Q2 2026'): (None, [], []),
    ('ASML', 'Q1 2026'): (None, [], []),
    ('ASML', 'Q4 2025'): (None, [], []),
    ('SAP', 'Q3 2026'): (1.0, ["outstanding", "profit", "rise"], []),
    ('SAP', 'Q2 2026'): (1.0, ["acquisition", "growth", "profit", "strong"], []),
    ('SAP', 'Q1 2026'): (1.0, ["momentum", "profit", "strong"], []),
    ('SAP', 'Q4 2025'): (1.0, ["profit"], []),
    ('TM', 'Q3 2026'): (None, [], []),
    ('TM', 'Q2 2026'): (None, [], []),
    ('TM', 'Q1 2026'): (None, [], []),
    ('TM', 'Q4 2025'): (None, [], []),
    ('MSFT', 'Q3 2026'): (None, [], []),
    ('MSFT', 'Q2 2026'): (None, [], []),
    ('MSFT', 'Q1 2026'): (None, [], []),
    ('MSFT', 'Q4 2025'): (None, [], []),
}

EXPECTED_NON_NONE = {
    "AAPL": 4, "ASML": 0, "SAP": 4, "TM": 0, "MSFT": 0,
}


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _records():
    data = _load(TITLES_FIXTURE)
    return {(row["ticker"], row["quarter"]): row
            for row in data["filers"]}


def test_quarter_label_boundaries():
    assert multi_mod.quarter_label("2026-11-02") == "Q3 2026"
    assert multi_mod.quarter_label("2026-10-14") == "Q3 2026"
    assert multi_mod.quarter_label("2026-07-30") == "Q2 2026"
    assert multi_mod.quarter_label("2026-07-01") == "Q2 2026"
    assert multi_mod.quarter_label("2026-06-30") == "Q2 2026"
    assert multi_mod.quarter_label("2026-04-30") == "Q1 2026"
    assert multi_mod.quarter_label("2026-04-01") == "Q1 2026"
    assert multi_mod.quarter_label("2026-03-31") == "Q1 2026"
    assert multi_mod.quarter_label("2026-01-29") == "Q4 2025"
    assert multi_mod.quarter_label("2026-01-01") == "Q4 2025"
    assert multi_mod.quarter_label("2025-12-31") == "Q4 2025"


def test_earnings_test_asml_primary_document():
    filer = {"ticker": "ASML",
             "earnings": ("primary_document",
                          "form6-kquarterlyfilings.htm")}
    assert multi_mod._passes_earnings_test(
        filer, "form6-kquarterlyfilings.htm")
    assert not multi_mod._passes_earnings_test(filer, "form6-kagm.htm")
    assert not multi_mod._passes_earnings_test(
        filer, "form6-kannualreportbasedon.htm")


def test_earnings_test_sap_quarterly_statement():
    filer = {"ticker": "SAP",
             "earnings": ("filing_text", "Quarterly Statement")}
    assert multi_mod._passes_earnings_test(
        filer, "tm2612672d1_6k.htm",
        "FORM 6-K ... Exhibit 99.1 Quarterly Statement Q1 2026")
    assert not multi_mod._passes_earnings_test(
        filer, "tm2613731d1_6k.htm",
        "FORM 6-K ... Annual General Meeting Voting results")
    assert not multi_mod._passes_earnings_test(
        filer, "tm2613731d1_6k.htm", None)


def test_earnings_test_passthrough_for_other_filers():
    for ticker in ("AAPL", "TM", "MSFT"):
        filer = {"ticker": ticker, "earnings": None}
        assert multi_mod._passes_earnings_test(filer, "anything.htm")


def test_fixture_has_four_quarters_per_filer_all_extracted():
    records = _records()
    assert len(records) == 20
    for ticker in ("AAPL", "ASML", "SAP", "TM", "MSFT"):
        quarters = sorted(q for (t, q) in records if t == ticker)
        assert quarters == sorted(TARGET_QUARTERS)
        for quarter in TARGET_QUARTERS:
            record = records[(ticker, quarter)]
            assert record["status"] == "extracted"
            assert record["reason"] is None
            assert record["title"]
            assert record["span_end"] > record["span_start"]
            assert record["filing"] is not None


def test_selection_pinned_per_filer_per_quarter():
    records = _records()
    for key, (filed, accession, start, end) in \
            EXPECTED_SELECTION.items():
        record = records[key]
        filing = record["filing"]
        assert filing["filed"] == filed
        assert filing["accession_number"] == accession
        assert record["span_start"] == start
        assert record["span_end"] == end


def test_titles_pinned():
    records = _records()
    for key, title in EXPECTED_TITLES.items():
        assert records[key]["title"] == title
    for key, prefix in EXPECTED_PREFIXES.items():
        assert records[key]["title"].startswith(prefix)


def test_q3_2026_matches_frozen_14_2_fixture():
    records = _records()
    frozen = {row["ticker"]: row
              for row in _load(TITLES_14_2_FIXTURE)["filers"]}
    for ticker in ("AAPL", "ASML", "SAP"):
        record = records[(ticker, "Q3 2026")]
        old = frozen[ticker]
        assert record["title"] == old["title"]
        assert record["span_start"] == old["span_start"]
        assert record["span_end"] == old["span_end"]
        assert record["filing"] == old["filing"]


def test_tm_q3_2026_matches_frozen_14_3_fixture():
    records = _records()
    guidance = _load(GUIDANCE_TOYOTA_FIXTURE)
    toyota = next(row for row in guidance["filers"]
                  if row["ticker"] == "TM")
    re_extracted = titles_mod.extract_exhibit_title(
        toyota["exhibit_text"])
    record = records[("TM", "Q3 2026")]
    assert record["title"] == re_extracted["title"]
    assert record["span_start"] == re_extracted["span_start"]
    assert record["span_end"] == re_extracted["span_end"]
    assert record["filing"]["accession_number"] == \
        toyota["filing"]["accession_number"]
    assert record["filing"]["document"] == \
        toyota["filing"]["document"]


def test_per_quarter_scores_with_lexicon_unchanged():
    lexicon = headlines_mod.load_lexicon(LEXICON_FIXTURE)
    records = _records()
    for key, (score, pos, neg) in EXPECTED_SCORES.items():
        record = records[key]
        result = headlines_mod.lexicon_sentiment(
            [{"text": record["title"],
              "date": record["filing"]["filed"],
              "source": "EDGAR exhibit press release"}],
            lexicon)
        assert result["score"] == score, key
        item = result["items"][0]
        assert sorted(item.get("pos_words") or []) == pos, key
        assert sorted(item.get("neg_words") or []) == neg, key


def test_per_filer_non_none_rates():
    lexicon = headlines_mod.load_lexicon(LEXICON_FIXTURE)
    records = _records()
    for ticker, expected in EXPECTED_NON_NONE.items():
        n = 0
        for quarter in TARGET_QUARTERS:
            record = records[(ticker, quarter)]
            result = headlines_mod.lexicon_sentiment(
                [{"text": record["title"],
                  "date": record["filing"]["filed"],
                  "source": "EDGAR exhibit press release"}],
                lexicon)
            if result["score"] is not None:
                n += 1
        assert n == expected, ticker


def test_win_condition_coverage():
    # Protocol §15.2: titles extracted for at least 3 of the 4
    # quarters for EACH of AAPL/ASML/SAP/TM (MSFT reported
    # separately: added with at least 3 quarters).
    records = _records()
    for ticker in ("AAPL", "ASML", "SAP", "TM", "MSFT"):
        n = sum(1 for quarter in TARGET_QUARTERS
                if records[(ticker, quarter)]["status"]
                == "extracted")
        assert n >= 3, ticker
        assert n == 4, ticker


def test_msft_submissions_fixture_selection():
    data = _load(MSFT_SUBMISSIONS_FIXTURE)
    assert data["cik"] == 789019
    assert data["as_of"] == "2026-12-06"
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "feg", ROOT / "scripts" / "fetch_earnings_guidance.py")
    feg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(feg)
    candidates = feg._filing_candidates(
        MSFT_SUBMISSIONS_FIXTURE, "8-K", ("2.02",), "2026-12-06")
    assert [c[0] for c in candidates[:4]] == [
        "2026-10-28", "2026-07-29", "2026-04-29", "2026-01-28"]
    assert [c[1] for c in candidates[:4]] == [
        "0001193125-26-436122", "0001193125-26-323632",
        "0001193125-26-191457", "0001193125-26-027198"]


def test_no_email_addresses_in_new_fixtures():
    # The secrets gate forbids email addresses in the tree;
    # the contact email goes into the SEC User-Agent only.
    for path in (TITLES_FIXTURE, MSFT_SUBMISSIONS_FIXTURE):
        assert "@" not in Path(path).read_text(encoding="utf-8")
