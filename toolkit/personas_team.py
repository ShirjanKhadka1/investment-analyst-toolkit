"""Personas team run — run the five global personas on real inputs,
score them, and measure cross-persona agreement.

Round 10, PR 10.3. Deterministic and offline: inputs come only
from the committed fixtures (the real AAPL recording from 10.2 and
the market-context recording from this PR). No network, no LLM.
The personas are the deterministic rules functions in
``toolkit.rules_mode`` (``GLOBAL_TEAM``); this module builds their
inputs from the fixtures, scores each persona section, reduces
each section to a stance by the fixed rules in
``docs/round-10-protocol.md`` section 10.3, and measures how
often the personas agree.

The agreement rate is a MEASUREMENT, not a consensus and not a
recommendation: it says how often the five personas' coarse
stances match on this one company on this one date. It is not
evidence about the company, and it is never presented as a
signal, a rating, or investment advice. Forcing agreement would
be gaming; disagreement between a fundamentals read and a
risk-regime read is itself informative.
"""

from __future__ import annotations

import itertools
import math
from pathlib import Path

from toolkit import dossier as dossier_mod
from toolkit import edgar as edgar_mod
from toolkit import guidance as guidance_mod
from toolkit import headlines as headlines_mod
from toolkit import rules_mode

LEXICON_FIXTURE = (Path(__file__).resolve().parent.parent
                   / "examples" / "headline-sentiment-lexicon.json")

__all__ = [
    "agreement_rate",
    "build_personas_team_inputs",
    "run_personas_team",
    "score_persona_section",
    "stance_for_persona",
]

# Persona keys, in the GLOBAL_TEAM order.
PERSONA_KEYS = (
    "us_large_cap_fundamentals",
    "etf_index",
    "fx_macro",
    "crypto",
    "earnings",
)

# Chance agreement between two personas with three stances.
CHANCE_BASELINE = 1.0 / 3.0

RUN_ID = "personas-team-aapl-2026-11-27"
RUN_ID_ASML = "personas-team-asml-2026-11-27"
RUN_ID_SAP = "personas-team-sap-2026-11-27"
RUN_ID_TM = "personas-team-toyota-2026-12-01"

# AAPL's fixed derivation dates (Round 10, PR 10.3): the FY2026
# year-end read before the FY2026 10-K was filed, and the Q3
# quarter ends for the year-to-date subtraction. A filer with no
# quarterly XBRL (ASML: no 10-Q, no XBRL in its 6-K filings)
# passes quarter_end=None and gets no earnings events at all.
PRIOR_AS_OF_AAPL = "2026-09-26"
QUARTER_END_AAPL = "2026-06-27"
PRIOR_QUARTER_END_AAPL = "2025-06-28"
# ASML's prior-year revenue date: the FY2025 year-end, read
# before the FY2025 20-F was filed (filed 2026-02-25), so the
# latest annual filed by then is FY2024.
PRIOR_AS_OF_ASML = "2025-12-31"
# SAP's prior-year revenue date: the same FY2025 year-end, read
# before SAP's FY2025 20-F was filed (filed 2026-02-26), so the
# latest annual filed by then is FY2024. SAP files no 10-Q and
# no XBRL in its 6-K filings, like ASML, so it also passes
# quarter_end=None and gets no earnings events.
PRIOR_AS_OF_SAP = "2025-12-31"
# Toyota's prior-year revenue date: the FY2025 fiscal year-end
# (2025-03-31), read before Toyota's FY2025 20-F was filed
# (filed 2025-06-18), so the latest annual filed by then is
# FY2024. Toyota files no 10-Q and no XBRL in its 6-K filings,
# like ASML and SAP, so it also passes quarter_end=None and gets
# no earnings events.
PRIOR_AS_OF_TM = "2025-03-31"


# --- Input building -------------------------------------------------------
# Every value here comes from a committed fixture (the real AAPL
# recording from 10.2, the market-context recording from this PR).
# Nothing is typed, nothing is fetched, nothing is guessed. A
# metric that cannot be derived from the fixtures is omitted, so
# the persona's check reports it UNKNOWN — never filled in.

def _annual_value(facts, tags, as_of):
    """Freshest annual value for a concept, or None when absent."""
    try:
        value, _taxonomy, _tag = edgar_mod.freshest_annual_value_as_of(
            facts, tags, as_of)
    except (ValueError, KeyError, TypeError):
        return None
    return value


def _fiscal_ytd_value(facts, tag, quarter_end, as_of):
    """Year-to-date value for a flow concept through a quarter end.

    Among the 10-Q values for ``tag`` ending on ``quarter_end``
    and filed by ``as_of``, the year-to-date figure is the one
    covering the longest span — the earliest ``start`` date (the
    fiscal-year start). The single-quarter figure starts at the
    quarter start. Returns the value dict, or None.
    """
    entries = facts.get("facts", {}).get("us-gaap", {}).get(tag, {})
    candidates = []
    for rows in entries.get("units", {}).values():
        for row in rows:
            if (row.get("form") == "10-Q"
                    and row.get("end") == quarter_end
                    and row.get("filed", "") <= as_of
                    and row.get("start")):
                candidates.append(row)
    if not candidates:
        return None
    candidates.sort(key=lambda r: (r["start"], r["filed"]))
    return candidates[0]


def _window_return(pairs):
    """Return over a fetched closes window, in percent.

    ``pairs`` is [[date, close], ...] oldest first. The base is
    the earliest bar in the window (the fetched 1y window starts
    one trading day after the 1y-ago date for US equities, because
    the 1y-ago date was a market holiday). Returns
    (return_pct, base_date, last_date).
    """
    if len(pairs) < 2:
        raise ValueError("need at least 2 closes for a window return")
    base_date, base = pairs[0]
    last_date, last = pairs[-1]
    if base == 0:
        raise ValueError("base close is 0")
    return (last / base - 1.0) * 100.0, base_date, last_date


def _realised_vol_30d_daily_pct(closes):
    """Population std of the last 30 daily simple returns, in percent.

    Same population-variance convention as
    ``toolkit.rules_mode.technical_read``. Needs 31 closes.
    """
    if len(closes) < 31:
        return None
    rets = [closes[i] / closes[i - 1] - 1.0
            for i in range(len(closes) - 30, len(closes))
            if closes[i - 1] != 0]
    if len(rets) < 30:
        return None
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / len(rets)
    return math.sqrt(var) * 100.0


def _fundamentals_metrics(facts, as_of, prior_as_of=PRIOR_AS_OF_AAPL):
    """The six us_fundamentals_check metrics, from EDGAR facts.

    Only metrics derivable from the committed recording are
    returned. Interest coverage and return on invested capital
    need interest expense and income-tax expense, which the 10.2
    recording does not carry (it subsets to the dossier's concept
    map) — those two are omitted, so the check reports them
    UNKNOWN. Revenue growth compares the latest annual filing
    with the prior-year filing (read at ``prior_as_of`` — the
    year-end before the latest annual filing was filed, so the
    prior year is what is read, not the latest year twice).
    """
    concepts = dossier_mod.DOSSIER_EDGAR_CONCEPTS
    revenue = _annual_value(facts, concepts["revenue"], as_of)
    net_income = _annual_value(facts, concepts["net_income"], as_of)
    ocf = _annual_value(facts, concepts["operating_cash_flow"], as_of)
    capex = _annual_value(facts, concepts["capex"], as_of)
    liabilities = _annual_value(
        facts, concepts["total_liabilities"], as_of)
    equity = _annual_value(facts, concepts["equity"], as_of)
    metrics = {}
    if revenue is not None and net_income is not None:
        metrics["net_margin_pct"] = (
            net_income["value"] / revenue["value"] * 100.0
            if revenue["value"] else None)
    if (revenue is not None and ocf is not None
            and capex is not None
            and ocf.get("end") == capex.get("end")):
        # Round 13, PR 13.2 (Toyota): the free-cash-flow margin
        # needs both legs from the same fiscal year — Toyota's
        # capex resolves to a stale FY2020 us-gaap value (no
        # ifrs-full capex tag exists), so a margin built from
        # FY2025 operating cash flow minus FY2020 capex would be
        # a mixed-year fabrication. Same-period only; the
        # dossier's derived-values guard states the same rule.
        fcf = ocf["value"] - capex["value"]
        metrics["free_cash_flow_margin_pct"] = (
            fcf / revenue["value"] * 100.0 if revenue["value"] else None)
    if liabilities is not None and equity is not None and equity["value"]:
        metrics["debt_to_equity"] = liabilities["value"] / equity["value"]
    prior_revenue = _annual_value(facts, concepts["revenue"], prior_as_of)
    if (revenue is not None and prior_revenue is not None
            and prior_revenue["value"]):
        metrics["revenue_growth_pct"] = (
            (revenue["value"] - prior_revenue["value"])
            / prior_revenue["value"] * 100.0)
    return {k: v for k, v in metrics.items() if v is not None}


def _quarter_values(facts, annual_as_of, ytd_quarter_end, as_of):
    """One fiscal quarter, derived: annual filing minus YTD 10-Q.

    ``annual_as_of`` is the ranking date for the annual filing
    (the fiscal year-end, read before the next year's filing);
    ``ytd_quarter_end`` is the Q3 quarter end whose year-to-date
    figure is subtracted. EPS uses the dossier's convention (net
    income / shares outstanding). Returns {"revenue", "net_income",
    "eps"} (EPS rounded to 2dp, the dossier convention), or None
    when any leg cannot be derived from the filings.
    """
    concepts = dossier_mod.DOSSIER_EDGAR_CONCEPTS
    revenue = _annual_value(facts, concepts["revenue"], annual_as_of)
    net_income = _annual_value(facts, concepts["net_income"], annual_as_of)
    shares = _annual_value(
        facts, concepts["shares_outstanding"], annual_as_of)
    if revenue is None or net_income is None or shares is None:
        return None
    revenue_ytd = _fiscal_ytd_value(
        facts, "RevenueFromContractWithCustomerExcludingAssessedTax",
        ytd_quarter_end, as_of)
    income_ytd = _fiscal_ytd_value(
        facts, "NetIncomeLoss", ytd_quarter_end, as_of)
    if revenue_ytd is None or income_ytd is None:
        return None
    q_revenue = revenue["value"] - revenue_ytd["val"]
    q_income = net_income["value"] - income_ytd["val"]
    if not shares["value"]:
        return None
    return {"revenue": q_revenue, "net_income": q_income,
            "eps": round(q_income / shares["value"], 2)}


def _attach_guidance(event, parsed, reason=None):
    """Attach a parsed guidance record to an earnings event.

    ``parsed`` is ``toolkit.guidance.guidance_for_record`` output
    (or None when no guidance record was supplied for this
    filer). Grounded guidance is carried as the parsed dict —
    company guidance, labelled as such, with its figures and
    source spans — never called consensus. UNKNOWN guidance
    stays the string "UNKNOWN" with the reason on
    ``guidance_reason``. The scoring rule is unchanged: only
    computed comparisons source the earnings section, so
    guidance alone never flips the section to sourced.
    """
    if parsed is None:
        return
    if parsed.get("status") == "grounded":
        event["guidance"] = parsed
    else:
        event["guidance"] = "UNKNOWN"
        event["guidance_reason"] = (
            reason or parsed.get("reason", "guidance UNKNOWN"))


def _guidance_only_event(guidance_record, parsed):
    """An earnings event that carries guidance and nothing else.

    For a filer with no quarterly XBRL (ASML, SAP) there is no
    derivable quarter, but the 6-K press release IS an earnings
    event — it reports the quarter and gives guidance. The
    event records the filing date and the guidance, with
    reported/expected values absent (UNKNOWN surprises), never
    invented. The earnings persona stays UNKNOWN on stance and
    score for such a filer; only the guidance field is filled.
    """
    filing = (guidance_record or {}).get("filing") or {}
    filed = filing.get("filed") or (
        (parsed or {}).get("source") or {}).get("filed")
    # The exhibit number comes from the record, not a
    # hardcoded "99.1": ASML/SAP file exhibit 99.1, Toyota
    # files its earnings release as exhibit 99.2 (14.3).
    exhibit = filing.get("exhibit") or "99.1"
    event = {
        "date": filed,
        "reported_revenue": None,
        "reported_eps": None,
        "expected_eps": None,
        "expected_revenue": None,
        "guidance": "UNKNOWN",
        "derivation": ("No quarterly XBRL: the earnings event is "
                       "the 6-K press-release filing itself "
                       f"(exhibit {exhibit}); reported values are "
                       "not derivable from the companyfacts record"),
    }
    _attach_guidance(event, parsed)
    return event


def _earnings_events(facts, as_of,
                      quarter_end=QUARTER_END_AAPL,
                      prior_as_of=PRIOR_AS_OF_AAPL,
                      prior_quarter_end=PRIOR_QUARTER_END_AAPL,
                      guidance_record=None):
    """The most recent earnings event, from the filer's filings.

    Q4 FY2026 is reported only inside the FY2026 10-K (annual
    total), so the quarter is DERIVED: the annual filing minus
    the 9-month year-to-date figure from the Q3 10-Q. EPS uses
    the dossier's convention (net income / shares outstanding).
    No consensus estimates exist in any public source this
    programme uses, so expected EPS/revenue are absent and the
    surprises are UNKNOWN — the event is recorded with its
    reported values, never with an invented expectation. The
    event date is the 10-K filed date: the sourced date the Q4
    results entered the filed record.

    Round 11.1 fallback: the same derivation is run for the
    prior-year same quarter (Q4 FY2025 = FY2025 annual minus Q3
    FY2025 YTD), so the earnings persona can compare reported
    against prior-year. The comparison is labelled PRIOR-YEAR in
    every output and is never called a consensus surprise.
    Round 13.3 guidance: when ``guidance_record`` is supplied
    (one row of ``examples/earnings-guidance-2026-11-27.json``),
    the parsed guidance is attached to the event as
    ``guidance`` — grounded figures with exhibit spans, or
    "UNKNOWN" with ``guidance_reason`` when the exhibit carries
    no guidance figure (AAPL: exhibit 99.1 gives no forward
    guidance figures at all).

    A filer with no quarterly XBRL at all (ASML: no 10-Q, and
    its 6-K filings carry no XBRL in the companyfacts record)
    passes ``quarter_end=None`` and gets no derived quarter —
    but when a guidance record exists it gets a guidance-only
    event (the 6-K press release itself), so the guidance is
    wired into the earnings persona instead of dropped. Without
    a guidance record either, the filer gets no events and the
    earnings persona stays UNKNOWN on that filer, honestly,
    instead of a quarter invented from annual totals.
    """
    parsed = None
    if guidance_record is not None:
        parsed = guidance_mod.guidance_for_record(guidance_record)
    if quarter_end is None:
        if parsed is None:
            return []
        return [_guidance_only_event(guidance_record, parsed)]
    current = _quarter_values(facts, as_of, quarter_end, as_of)
    if current is None:
        return []
    revenue = _annual_value(
        facts, dossier_mod.DOSSIER_EDGAR_CONCEPTS["revenue"], as_of)
    event = {
        "date": revenue.get("filed", as_of),
        "reported_revenue": current["revenue"],
        "reported_eps": current["eps"],
        "expected_eps": None,
        "expected_revenue": None,
        "guidance": "UNKNOWN",
        "derivation": "Q4 FY2026 = FY2026 annual filing minus "
                      "9-month year-to-date (Q3 10-Q); EPS = Q4 net "
                      "income / shares outstanding (dossier convention)",
    }
    _attach_guidance(event, parsed)
    prior = _quarter_values(facts, prior_as_of, prior_quarter_end, as_of)
    if prior is not None:
        event["prior_year_eps"] = prior["eps"]
        event["prior_year_revenue"] = prior["revenue"]
        event["comparison"] = "PRIOR-YEAR"
        event["prior_year_derivation"] = (
            "Q4 FY2025 = FY2025 annual filing minus 9-month "
            "year-to-date (Q3 FY2025 10-Q); EPS = Q4 net income / "
            "shares outstanding (dossier convention)")
    return [event]


def build_personas_team_inputs(filer_fixture, market_fixture,
                               headlines_fixture=None,
                               prior_as_of=PRIOR_AS_OF_AAPL,
                               quarter_end=QUARTER_END_AAPL,
                               prior_quarter_end=PRIOR_QUARTER_END_AAPL,
                               guidance_record=None):
    """Inputs for run_global_rules_team, from the fixtures.

    ``filer_fixture`` is the real-filer recording
    (``examples/real-aapl-2026-11-27.json`` for AAPL,
    ``examples/real-asml-2026-11-27.json`` for ASML);
    ``market_fixture`` is the 10.3 recording
    (``examples/personas-team-inputs-2026-11-27.json`` — the
    market-wide series SPY / EURUSD=X / BTC-USD, shared by both
    filers since they share as_of 2026-11-27); the optional
    ``headlines_fixture`` is the 11.1 recording for AAPL or the
    11.2 recording for ASML. All share as_of 2026-11-27.
    Without a headlines fixture the team carries no headlines,
    exactly as in 10.3. ``prior_as_of`` is the year-end the
    prior-year revenue is read at (AAPL: the FY2026 year-end;
    ASML: the FY2025 year-end); ``quarter_end=None`` means the
    filer has no quarterly XBRL and gets no derived earnings
    event. ``guidance_record`` is one row of the 13.3 guidance
    fixture (``examples/earnings-guidance-2026-11-27.json``)
    for this filer; without it the earnings event carries
    guidance "UNKNOWN", exactly as before 13.3.
    """
    as_of = filer_fixture["as_of"]
    if market_fixture["as_of"] != as_of:
        raise ValueError(
            "market fixture as_of "
            f"{market_fixture['as_of']} != filer as_of {as_of}")
    headline_rows = []
    if headlines_fixture is not None:
        if headlines_fixture["as_of"] != as_of:
            raise ValueError(
                "headlines fixture as_of "
                f"{headlines_fixture['as_of']} != filer as_of {as_of}")
        headline_rows = headlines_mod.in_window(
            headlines_fixture.get("headlines") or [], as_of)
    facts = filer_fixture["edgar_facts"]
    closes = [float(close) for _date, close
              in filer_fixture["prices"]["pairs"]]

    spy = market_fixture["series"]["SPY"]["pairs"]
    spy_return, spy_base, _spy_last = _window_return(spy)
    eurusd = market_fixture["series"]["EURUSD=X"]["pairs"]
    fx_change, fx_base, _fx_last = _window_return(eurusd)
    btc_pairs = market_fixture["series"]["BTC-USD"]["pairs"]
    btc_closes = [float(close) for _date, close in btc_pairs]
    crypto = {
        "price_usd": btc_closes[-1],
        "all_time_high_usd": max(btc_closes),
    }
    if len(btc_closes) >= 200:
        crypto["mean_200d_usd"] = (
            sum(btc_closes[-200:]) / 200.0)
    vol_30d = _realised_vol_30d_daily_pct(btc_closes)
    if vol_30d is not None:
        crypto["realised_vol_30d_daily_pct"] = vol_30d

    return {
        "closes": closes,
        "fundamentals_metrics": _fundamentals_metrics(
            facts, as_of, prior_as_of=prior_as_of),
        "etf_metrics": {"index_return_1y_pct": spy_return},
        "fx_inputs": {"base_currency": "EUR", "quote_currency": "USD",
                      "pair_change_1y_pct": fx_change},
        "crypto_metrics": crypto,
        "earnings_events": _earnings_events(
            facts, as_of, quarter_end=quarter_end,
            prior_as_of=prior_as_of,
            prior_quarter_end=prior_quarter_end,
            guidance_record=guidance_record),
        "headlines": headline_rows,
        "_provenance": {
            "as_of": as_of,
            "spy_window": {"base_date": spy_base, "last_date": as_of,
                           "n_bars": len(spy)},
            "eurusd_window": {"base_date": fx_base, "last_date": as_of,
                              "n_bars": len(eurusd)},
            "btc_window": {"base_date": btc_pairs[0][0],
                           "last_date": as_of,
                           "n_bars": len(btc_pairs)},
            "headline_count": len(headline_rows),
            "headline_sources": sorted(
                {h.get("source", "UNKNOWN") for h in headline_rows}),
        },
    }


# --- Scoring ---------------------------------------------------------------
# A persona section is "sourced" when it carries at least one
# concrete value traced to an input row or tool output; otherwise
# "UNKNOWN" (no evaluable input). The concrete values are named,
# so the score is auditable, not a bare count.

def _sourced_metric_rows(section, key="metrics"):
    rows = section.get(key)
    if not isinstance(rows, list):
        return []
    return [row["metric"] for row in rows if row.get("sourced")]


def score_persona_section(persona_key, section):
    """Score one persona section: sourced vs UNKNOWN."""
    if persona_key == "us_large_cap_fundamentals":
        sourced = _sourced_metric_rows(section)
    elif persona_key == "etf_index":
        sourced = _sourced_metric_rows(section)
        if section.get("etf_minus_index_1y_pct") is not None:
            sourced = sourced + ["etf_minus_index_1y_pct"]
    elif persona_key == "fx_macro":
        sourced = _sourced_metric_rows(section, key="rows")
        if section.get("rate_differential_bps") is not None:
            sourced = sourced + ["rate_differential_bps"]
    elif persona_key == "crypto":
        sourced = _sourced_metric_rows(section)
        sourced = sourced + sorted(
            k for k, v in (section.get("computed") or {}).items()
            if v is not None)
    elif persona_key == "earnings":
        # Only the COMPUTED comparisons count: a surprise against
        # a consensus expectation, or a comparison against the
        # prior-year same quarter (Round 11.1 fallback). Reported
        # values alone never source the section (the 10.3 rule):
        # they are recorded in the input builder, not laundered
        # into the section.
        sourced = []
        for event in section.get("events") or []:
            for name in ("eps_surprise_pct", "revenue_surprise_pct",
                         "eps_vs_prior_year_pct",
                         "revenue_vs_prior_year_pct"):
                if isinstance(event.get(name), (int, float)):
                    sourced.append(f"{event.get('date')}:{name}")
    else:
        raise ValueError(f"unknown persona {persona_key!r}")
    if sourced:
        return {"persona": persona_key, "score": "sourced",
                "sourced_values": sorted(set(sourced)),
                "reason": f"{len(set(sourced))} concrete value(s) "
                          "traced to an input"}
    return {"persona": persona_key, "score": "UNKNOWN",
            "sourced_values": [],
            "reason": "no concrete value traced to an input"}


# --- Stances ---------------------------------------------------------------
# Fixed rules, stated in docs/round-10-protocol.md section 10.3
# BEFORE the run. No rule is chosen after seeing outputs.
# A stance is a coarse reduction of a section, not the section
# itself: a persona's full section always carries more than its
# stance.

def _metric_value(section, name, key="metrics"):
    rows = section.get(key)
    if not isinstance(rows, list):
        return None
    for row in rows:
        if row.get("metric") == name:
            value = row.get("value")
            return value if isinstance(value, (int, float)) else None
    return None


def _stance_from_sign(value):
    if value is None:
        return "UNKNOWN"
    if value > 0:
        return "constructive"
    if value < 0:
        return "cautious"
    return "neutral"


def stance_for_persona(persona_key, section, symbol="AAPL"):
    """Reduce one persona section to a stance, by the fixed rule.

    The rules are the 10.3 rules, applied unchanged to every
    filer. ``symbol`` only changes the explanatory reason text:
    the FX rule was calibrated for a USD-reporting filer (a
    rising EUR/USD is a weakening dollar, constructive for
    AAPL's overseas earnings), and for any other filer the
    reason says so instead of naming the wrong company — the
    stance itself is the same sign rule either way (see the
    model card for the calibration limit this creates on ASML).
    """
    if persona_key == "us_large_cap_fundamentals":
        sourced = _sourced_metric_rows(section)
        if not sourced:
            return {"persona": persona_key, "stance": "UNKNOWN",
                    "reason": "no sourced metric to assess"}
        flagged = {f["metric"] for f in section.get("flags") or []}
        weak = [m for m in sourced if m in flagged]
        healthy = [m for m in sourced if m not in flagged]
        if len(healthy) > len(weak):
            stance = "constructive"
        elif len(weak) > len(healthy):
            stance = "cautious"
        else:
            stance = "neutral"
        return {"persona": persona_key, "stance": stance,
                "reason": f"{len(healthy)} healthy vs {len(weak)} "
                          "flagged of the sourced checks",
                "detail": {"healthy": sorted(healthy),
                           "weak": sorted(weak)}}
    if persona_key == "etf_index":
        value = _metric_value(section, "index_return_1y_pct")
        return {"persona": persona_key,
                "stance": _stance_from_sign(value),
                "reason": ("SPY 1y return "
                           f"{value if value is not None else 'UNKNOWN'}% — "
                           "rising is constructive, falling cautious, "
                           "flat neutral"),
                "detail": {"index_return_1y_pct": value}}
    if persona_key == "fx_macro":
        value = _metric_value(section, "pair_change_1y_pct", key="rows")
        if symbol == "AAPL":
            reason = ("EUR/USD 1y change "
                      f"{value if value is not None else 'UNKNOWN'}% — "
                      "a rising EUR/USD is a weakening dollar, "
                      "constructive for AAPL's overseas earnings; "
                      "a falling EUR/USD is a strengthening dollar, "
                      "cautious")
        else:
            reason = ("EUR/USD 1y change "
                      f"{value if value is not None else 'UNKNOWN'}% — "
                      "the fixed rule reads a rising EUR/USD as "
                      "constructive and a falling one as cautious; "
                      "the rule was calibrated for a USD-reporting "
                      f"filer (AAPL) and is applied unchanged to "
                      f"{symbol} (see the model card)")
        return {"persona": persona_key,
                "stance": _stance_from_sign(value),
                "reason": reason,
                "detail": {"pair_change_1y_pct": value}}
    if persona_key == "crypto":
        computed = section.get("computed") or {}
        value = computed.get("price_vs_mean_200d_pct")
        if not isinstance(value, (int, float)):
            value = None
        return {"persona": persona_key,
                "stance": _stance_from_sign(value),
                "reason": ("BTC price vs 200-day mean "
                           f"{value if value is not None else 'UNKNOWN'}% — "
                           "above the mean is a risk-on read, below it "
                           "risk-off, at it neutral"),
                "detail": {"price_vs_mean_200d_pct": value}}
    if persona_key == "earnings":
        events = section.get("events") or []
        if not events:
            return {"persona": persona_key, "stance": "UNKNOWN",
                    "reason": "no earnings event"}
        event = events[-1]
        surprises = [event[name] for name in
                     ("eps_surprise_pct", "revenue_surprise_pct")
                     if isinstance(event.get(name), (int, float))]
        if surprises:
            if all(s > 0 for s in surprises):
                stance = "constructive"
            elif all(s < 0 for s in surprises):
                stance = "cautious"
            else:
                stance = "neutral"
            return {"persona": persona_key, "stance": stance,
                    "basis": "consensus",
                    "reason": "most recent event surprises "
                              f"{surprises} against consensus "
                              "expectations",
                    "detail": {"event_date": event.get("date"),
                               "basis": "consensus",
                               "surprises": surprises}}
        # Round 11.1 fallback: no consensus source exists in the
        # programme (see docs/earnings-estimates-sources.md), so
        # the stance compares reported against the prior-year same
        # quarter. Labelled PRIOR-YEAR in every output; never
        # called a consensus surprise.
        prior = [event[name] for name in
                 ("eps_vs_prior_year_pct", "revenue_vs_prior_year_pct")
                 if isinstance(event.get(name), (int, float))]
        if prior:
            if all(p > 0 for p in prior):
                stance = "constructive"
            elif all(p < 0 for p in prior):
                stance = "cautious"
            else:
                stance = "neutral"
            return {"persona": persona_key, "stance": stance,
                    "basis": "PRIOR-YEAR",
                    "reason": ("PRIOR-YEAR: most recent event vs "
                               "prior-year same quarter "
                               f"{prior} (EPS, revenue) — beat on "
                               "both is constructive, miss on both "
                               "cautious, mixed neutral; never a "
                               "consensus surprise"),
                    "detail": {"event_date": event.get("date"),
                               "basis": "PRIOR-YEAR",
                               "eps_vs_prior_year_pct":
                                   event.get("eps_vs_prior_year_pct"),
                               "revenue_vs_prior_year_pct": event.get(
                                   "revenue_vs_prior_year_pct")}}
        return {"persona": persona_key, "stance": "UNKNOWN",
                "reason": "most recent event carries no computable "
                          "surprise (no consensus expectation in any "
                          "public source this programme uses) and no "
                          "derivable prior-year same-quarter values",
                "detail": {"event_date": event.get("date")}}
    raise ValueError(f"unknown persona {persona_key!r}")


# --- Agreement -------------------------------------------------------------

def agreement_rate(stances):
    """Pairwise agreement among the non-UNKNOWN stances.

    ``stances`` maps persona key -> stance string. Agreement is
    the fraction of unordered persona pairs (among personas with
    a non-UNKNOWN stance) whose stances match. Fewer than 2
    non-UNKNOWN stances means no rate exists. The chance baseline
    for three stances is 1/3; the rate is reported against it,
    never thresholded — a rate at chance is a measurement, not a
    failure.
    """
    present = {k: v for k, v in stances.items() if v != "UNKNOWN"}
    keys = sorted(present)
    pairs = []
    for a, b in itertools.combinations(keys, 2):
        pairs.append({"a": a, "b": b,
                      "stance_a": present[a], "stance_b": present[b],
                      "match": present[a] == present[b]})
    matching = sum(1 for p in pairs if p["match"])
    if len(keys) < 2:
        return {"rate": None, "pairs": pairs,
                "n_personas": len(keys), "n_pairs": len(pairs),
                "matching_pairs": matching,
                "chance_baseline": CHANCE_BASELINE,
                "reason": "fewer than 2 non-UNKNOWN stances — "
                          "no agreement rate exists"}
    return {"rate": matching / len(pairs), "pairs": pairs,
            "n_personas": len(keys), "n_pairs": len(pairs),
            "matching_pairs": matching,
            "chance_baseline": CHANCE_BASELINE,
            "reason": f"{matching} of {len(pairs)} persona pairs agree"}


# --- The team run ----------------------------------------------------------

_SECTION_KEY = {
    "us_large_cap_fundamentals": "us_fundamentals",
    "etf_index": "etf_index",
    "fx_macro": "fx_macro",
    "crypto": "crypto",
    "earnings": "earnings",
}


def run_personas_team(filer_fixture, market_fixture,
                      headlines_fixture=None, lexicon=None,
                      run_id=RUN_ID, symbol="AAPL",
                      prior_as_of=PRIOR_AS_OF_AAPL,
                      quarter_end=QUARTER_END_AAPL,
                      prior_quarter_end=PRIOR_QUARTER_END_AAPL,
                      guidance_record=None):
    """Run the five personas on a real-filer fixture and score them.

    Returns a deterministic result dict (fixed run id, fixed
    as_of clock — no wall-clock time anywhere, so the same
    fixtures re-run byte-identically). Raises if any persona
    section crashes; a section a persona cannot evaluate is
    UNKNOWN with a reason, never a filled-in value.

    ``headlines_fixture`` is the 11.1 headline recording (AAPL)
    or the 11.2 recording (ASML); the sentiment is the lexicon
    score over its in-window headlines, labelled LOW-CONFIDENCE
    (``toolkit.headlines``), never a validated signal and never
    part of the agreement rate. ``lexicon`` defaults to the
    committed lexicon fixture. ``symbol`` is the filer's ticker
    (``"AAPL"`` by default; ``"ASML"`` with
    ``run_id=RUN_ID_ASML``, ``prior_as_of=PRIOR_AS_OF_ASML``
    and ``quarter_end=None`` for the second filer — ASML files
    no quarterly XBRL, so it gets no derived earnings event).
    ``guidance_record`` is one row of the 13.3 guidance fixture
    for this filer; it wires company guidance (grounded figures
    with exhibit spans, or UNKNOWN with a reason) into the
    earnings event — see ``_earnings_events``.
    """
    inputs = build_personas_team_inputs(
        filer_fixture, market_fixture, headlines_fixture,
        prior_as_of=prior_as_of, quarter_end=quarter_end,
        prior_quarter_end=prior_quarter_end,
        guidance_record=guidance_record)
    provenance = inputs.pop("_provenance")
    sections = rules_mode.run_global_rules_team(
        symbol, "us", inputs)
    scores = {}
    stances = {}
    for key in PERSONA_KEYS:
        section = sections[_SECTION_KEY[key]]
        scores[key] = score_persona_section(key, section)
        stances[key] = stance_for_persona(key, section, symbol=symbol)
    stance_values = {k: v["stance"] for k, v in stances.items()}
    agreement = agreement_rate(stance_values)
    technical = sections.get("technical") or {}
    if lexicon is None:
        lexicon = headlines_mod.load_lexicon(LEXICON_FIXTURE)
    sentiment = headlines_mod.lexicon_sentiment(
        inputs["headlines"], lexicon)
    return {
        "run_id": run_id,
        "symbol": symbol,
        "market": "us",
        "as_of": filer_fixture["as_of"],
        "filer": filer_fixture["company_name"],
        "sic": filer_fixture["sic"],
        "sic_description": filer_fixture["sic_description"],
        "last_close": filer_fixture["prices"]["pairs"][-1][1],
        "scores": scores,
        "stances": stances,
        "agreement": agreement,
        "technical": {
            "momentum_20d_pct": technical.get("momentum_20d_pct"),
            "price_vs_mean_20d_pct":
                technical.get("price_vs_mean_20d_pct"),
            "rsi_14": technical.get("rsi_14"),
            "volatility_daily_pct":
                technical.get("volatility_daily_pct"),
            "n_bars": technical.get("n_bars"),
        },
        "sentiment": sentiment,
        "provenance": provenance,
        "sections": sections,
    }
