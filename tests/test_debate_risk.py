"""Tests for the debate + risk-stance executables (Round 25.3).

Every mechanical rule from agents/debate-analyst.md and
agents/risk-stance-analyst.md in finance-research-agents, checked
against synthetic fixtures only — no LLM, no network, no real
company. The fixtures are invented numbers with invented sources;
they prove the structure and the gates, never a market claim.

The honest boundary, tested here too: the module checks structure,
sourcing and gates. The argument, the break path and the veto reason
are LLM/human judgement supplied as inputs — the module never writes
them, and nothing here claims the judgement is reproduced.
"""

import pytest

from toolkit import debate_risk
from toolkit.nepal_frictions import default_unknown_frictions, sourced_nepal_frictions

SOURCE = {"source": "SYNTHETIC 10-K, Item 7", "period": "FY2025"}
SOURCE2 = {"source": "SYNTHETIC earnings call", "period": "Q3 2026"}


def _arg(arg_id, text="Revenue grew", sources=(SOURCE,),
         numbers=None, answered_by=None):
    out = {"id": arg_id, "text": text, "sources": list(sources),
           "numbers": numbers or []}
    if answered_by is not None:
        out["answered_by"] = answered_by
    return out


def _number(label="revenue_growth_pct", value=8.0, source="SYNTHETIC 10-K",
            period="FY2025", toolkit_function="toolkit.ratios.growth"):
    out = {"label": label, "value": value}
    if source is not None:
        out["source"] = source
    if period is not None:
        out["period"] = period
    if toolkit_function is not None:
        out["toolkit_function"] = toolkit_function
    return out


def _veto(verdict="publish", reasons=None, limits=None):
    return {"verdict": verdict,
            "reasons": reasons if reasons is not None
            else [{"text": "Drawdown is bounded by the sourced "
                           "volatility read; correlation with the "
                           "watchlist is stated in the report.",
                   "sources": [SOURCE], "numbers": []}],
            "limits": limits if limits is not None else []}


def _verdict():
    return {"thesis": "SYNTHETIC thesis: the margin recovery holds "
                      "while input costs stay flat.",
            "falsifier": "Input costs rise above the FY2025 level for "
                         "two consecutive quarters."}


def _best(side="bear", arg_id="bear-1"):
    return {"side": side, "argument_id": arg_id,
            "text": "The bear's strongest point: input-cost pressure "
                    "returns if the supplier contract reprices.",
            "sources": [SOURCE]}


def _valid_debate():
    """A debate that should gate publish: both sides sourced and
    answered, veto sourced, best argument preserved, verdict a thesis
    with a falsifier."""
    answer = {"text": "Answered in writing: the cost pressure is "
                      "bounded by the contract term cited.",
              "sources": [SOURCE2]}
    return {
        "required_reports": ["Fundamentals", "News / sentiment",
                             "Technicals"],
        "reports_landed": ["Fundamentals", "News / sentiment",
                           "Technicals"],
        "bull": [_arg("bull-1", numbers=[_number()], answered_by=answer),
                 _arg("bull-2", text="Cash flow covers the dividend",
                      answered_by=answer)],
        "bear": [_arg("bear-1", text="Input costs may reprice",
                      answered_by=answer),
                 _arg("bear-2", text="A key customer is concentrated",
                      answered_by=answer)],
        "veto": _veto(),
        "losing_side_best_argument": _best(),
        "verdict": _verdict(),
    }


def _debate_record(**overrides):
    inputs = _valid_debate()
    inputs.update(overrides)
    return debate_risk.build_debate_record(
        "SYNTHETIC thesis", "2026-12-10",
        inputs["required_reports"], inputs["reports_landed"],
        inputs["bull"], inputs["bear"], inputs["veto"],
        inputs["losing_side_best_argument"], inputs["verdict"])


def _scenario(stance="Risky", chain=("Costs reprice", "Margin compresses",
                                     "Coverage falls below 1.5x"),
              trigger_kind="filing", trigger_event="Supplier files a "
              "price-rise notice", numbers=None, nepal_figures=False,
              frictions_checked=None, does_not_prove="This does not "
              "prove the thesis is wrong — only that this path breaks it.",
              occurred=False, thesis_survived=None, resilience=None):
    trigger = {"kind": trigger_kind, "event": trigger_event,
               "source": "SYNTHETIC filing", "occurred": occurred,
               "thesis_survived": thesis_survived,
               "resilience": resilience}
    return {"stance": stance,
            "assumptions": ["Optimistic input costs hold",
                            "No new supplier enters"],
            "break_path": list(chain),
            "numbers": numbers if numbers is not None
            else [_number("input_cost_index", 112.0)],
            "trigger": trigger,
            "does_not_prove": does_not_prove,
            "nepal_figures": nepal_figures,
            "frictions_checked": frictions_checked or []}


def _valid_scenarios():
    return [_scenario("Risky"),
            _scenario("Safe", chain=("Cautious demand falls",
                                     "Volumes drop 10%",
                                     "Fixed costs bite")),
            _scenario("Neutral", chain=("Demand flatlines",
                                        "Pricing power fades",
                                        "Margins narrow"))]


def _risk_record(scenarios=None):
    return debate_risk.build_risk_stance_record(
        "SYNTHETIC thesis", "2026-12-10",
        scenarios if scenarios is not None else _valid_scenarios())


# --- Debate: the happy path and the record shape ------------------------


def test_valid_debate_gates_publish():
    record = _debate_record()
    assert record["gate"]["decision"] == "publish"
    assert record["reports"]["blocked"] is False
    assert record["unanswered_arguments"] == []
    # The losing side's best argument survives in the record.
    assert record["losing_side_best_argument"]["argument_id"] == "bear-1"


def test_debate_record_carries_version_and_honest_boundary():
    record = _debate_record()
    assert record["debate_risk_version"] == debate_risk.DEBATE_RISK_VERSION
    assert "judgement" in record["llm"]
    assert "never a trade" in record["note"]


# --- Debate: uncited arguments lose, automatically ----------------------


def test_uncited_argument_loses_automatically():
    answer = {"text": "answered", "sources": [SOURCE]}
    record = _debate_record(
        bull=[_arg("bull-1", sources=[], answered_by=answer),
              _arg("bull-2", answered_by=answer)])
    bull1 = next(a for a in record["bull"] if a["id"] == "bull-1")
    assert bull1["status"] == "lost — uncited"
    assert bull1["counts_as_sourced"] is False
    # The side still has one sourced argument, so the record stands.
    assert record["gate"]["decision"] == "publish"


def test_side_with_no_sourced_argument_sends_report_back():
    record = _debate_record(
        bear=[_arg("bear-1", sources=[]),
              _arg("bear-2", sources=[{"source": "", "period": ""}])])
    assert record["gate"]["decision"] == "send_back"
    assert any("bear side has no sourced argument" in r
               for r in record["gate"]["reasons"])


def test_source_without_period_does_not_count():
    record = _debate_record(
        bull=[_arg("bull-1", sources=[{"source": "SYNTHETIC 10-K",
                                       "period": ""}])])
    bull1 = record["bull"][0]
    assert bull1["status"] == "lost — uncited"
    assert record["gate"]["decision"] == "send_back"


# --- Debate: numbers — sourced, UNKNOWN, or struck ----------------------


def test_unsourced_number_is_struck_but_argument_survives():
    record = _debate_record(
        bull=[_arg("bull-1",
                   numbers=[_number(source=None, period=None)],
                   answered_by={"text": "answered", "sources": [SOURCE]})])
    bull1 = record["bull"][0]
    assert bull1["status"] == "flagged — unsourced number"
    assert bull1["counts_as_sourced"] is True
    assert len(bull1["struck_numbers"]) == 1
    assert record["gate"]["decision"] == "publish"


def test_unknown_labelled_number_needs_no_source():
    record = _debate_record(
        bull=[_arg("bull-1",
                   numbers=[{"label": "guidance", "value": "UNKNOWN"}],
                   answered_by={"text": "answered", "sources": [SOURCE]})])
    assert record["bull"][0]["status"] == "sourced"
    assert record["gate"]["decision"] == "publish"


def test_number_naming_a_non_toolkit_function_is_unsourced():
    record = _debate_record(
        bull=[_arg("bull-1",
                   numbers=[_number(toolkit_function="pandas.mean")])])
    assert record["bull"][0]["status"] == "flagged — unsourced number"


# --- Debate: answers — unanswered blocks Publish ------------------------


def test_unanswered_argument_blocks_publish():
    record = _debate_record(
        bear=[_arg("bear-1", text="Input costs may reprice"),
              _arg("bear-2", text="A key customer is concentrated",
                   answered_by={"text": "answered", "sources": [SOURCE]})])
    assert record["unanswered_arguments"] == [
        {"side": "bear", "id": "bear-1"}]
    gate = record["gate"]
    assert gate["decision"] == "publish with stated limits"
    assert any("bear-1" in limit for limit in gate["limits"])


def test_all_answered_plus_hold_veto_stays_hold():
    record = _debate_record(veto=_veto(verdict="hold"))
    assert record["gate"]["decision"] == "hold"


def test_publish_with_stated_limits_keeps_the_limits():
    record = _debate_record(
        veto=_veto(verdict="publish with stated limits",
                   limits=["Publish only with the cost caveat stated."]))
    gate = record["gate"]
    assert gate["decision"] == "publish with stated limits"
    assert gate["limits"] == ["Publish only with the cost caveat stated."]


def test_publish_with_stated_limits_but_no_limits_sends_back():
    record = _debate_record(
        veto=_veto(verdict="publish with stated limits", limits=[]))
    assert record["gate"]["decision"] == "send_back"
    assert any("no limits are stated" in r
               for r in record["gate"]["reasons"])


# --- Debate: the veto ----------------------------------------------------


def test_vague_veto_is_not_a_veto():
    record = _debate_record(
        veto=_veto(reasons=[{"text": "", "sources": [], "numbers": []}]))
    assert record["gate"]["decision"] == "send_back"
    assert any("vague veto" in r for r in record["gate"]["reasons"])


def test_veto_reason_without_a_source_is_not_a_veto():
    record = _debate_record(
        veto=_veto(reasons=[{"text": "The risk is not priced.",
                             "sources": [], "numbers": []}]))
    assert record["gate"]["decision"] == "send_back"


def test_veto_resting_on_unsourced_number_sends_back():
    record = _debate_record(
        veto=_veto(reasons=[{
            "text": "Drawdown exceeds the sourced bound.",
            "sources": [SOURCE],
            "numbers": [_number("drawdown_pct", 25.0,
                                source=None, period=None)]}]))
    assert record["gate"]["decision"] == "send_back"
    assert any("unsourced number" in r
               for r in record["gate"]["reasons"])


def test_veto_with_sourced_number_passes():
    record = _debate_record(
        veto=_veto(reasons=[{
            "text": "Drawdown is bounded by the sourced read.",
            "sources": [SOURCE],
            "numbers": [_number("drawdown_pct", 12.0)]}]))
    assert record["gate"]["decision"] == "publish"


def test_invalid_veto_verdict_sends_back():
    record = _debate_record(veto=_veto(verdict="reject"))
    assert record["gate"]["decision"] == "send_back"


# --- Debate: blocked debate, verdict, best argument ---------------------


def test_missing_analyst_report_blocks_the_debate():
    record = _debate_record(reports_landed=["Fundamentals"])
    assert record["reports"]["blocked"] is True
    assert record["reports"]["missing"] == ["News / sentiment",
                                            "Technicals"]
    assert record["gate"]["decision"] == "send_back"


def test_verdict_with_no_falsifier_sends_back():
    record = _debate_record(
        verdict={"thesis": "SYNTHETIC thesis", "falsifier": ""})
    assert record["gate"]["decision"] == "send_back"
    assert any("no falsifier" in r for r in record["gate"]["reasons"])


def test_verdict_carrying_a_recommendation_sends_back():
    record = _debate_record(
        verdict={"thesis": "SYNTHETIC thesis: therefore buy the shares.",
                 "falsifier": "Input costs rise."})
    assert record["gate"]["decision"] == "send_back"
    assert any("recommendation" in r for r in record["gate"]["reasons"])


def test_missing_losing_side_best_argument_sends_back():
    record = _debate_record(losing_side_best_argument={})
    assert record["gate"]["decision"] == "send_back"
    assert any("best argument is missing" in r
               for r in record["gate"]["reasons"])


def test_best_argument_referencing_unknown_id_sends_back():
    record = _debate_record(losing_side_best_argument=_best(arg_id="nope"))
    assert record["gate"]["decision"] == "send_back"
    assert any("is not a bear argument" in r
               for r in record["gate"]["reasons"])


def test_best_argument_must_be_sourced():
    record = _debate_record(
        bear=[_arg("bear-1", sources=[])],
        losing_side_best_argument=_best(arg_id="bear-1"))
    assert record["gate"]["decision"] == "send_back"
    assert any("is unsourced" in r for r in record["gate"]["reasons"])


# --- Risk stance: the happy path -----------------------------------------


def test_valid_risk_record_gates_publish():
    record = _risk_record()
    assert [s["status"] for s in record["scenario_statuses"]] == \
        ["valid", "valid", "valid"]
    assert record["gate"]["decision"] == "publish"


def test_trigger_kinds_accepted():
    for kind in debate_risk.TRIGGER_KINDS:
        scenarios = _valid_scenarios()
        scenarios[0]["trigger"]["kind"] = kind
        record = _risk_record(scenarios)
        assert record["scenario_statuses"][0]["status"] == "valid", kind


# --- Risk stance: cut conditions -----------------------------------------


def test_scenario_with_no_chain_is_a_worry_not_a_scenario():
    scenarios = _valid_scenarios()
    scenarios[0]["break_path"] = ["Costs reprice"]
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "cut"
    assert record["gate"]["decision"] == "send_back"


def test_scenario_with_no_observable_trigger_is_cut():
    scenarios = _valid_scenarios()
    scenarios[1]["trigger"] = {"kind": "sentiment",
                               "event": "Market sentiment turns",
                               "source": None}
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][1]["status"] == "cut"
    assert record["gate"]["decision"] == "send_back"


def test_scenario_with_empty_trigger_event_is_cut():
    scenarios = _valid_scenarios()
    scenarios[2]["trigger"]["event"] = ""
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][2]["status"] == "cut"


def test_missing_stance_sends_record_back():
    record = _risk_record(_valid_scenarios()[:2])
    assert record["gate"]["decision"] == "send_back"
    assert any("Neutral" in r for r in record["gate"]["reasons"])


def test_duplicate_stance_sends_record_back():
    scenarios = _valid_scenarios()
    scenarios[2]["stance"] = "Risky"
    record = _risk_record(scenarios)
    assert record["gate"]["decision"] == "send_back"


def test_missing_does_not_prove_is_cut():
    scenarios = _valid_scenarios()
    scenarios[0]["does_not_prove"] = ""
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "cut"


def test_missing_assumptions_is_cut():
    scenarios = _valid_scenarios()
    scenarios[0]["assumptions"] = []
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "cut"


# --- Risk stance: recommendation / size rejection ------------------------


@pytest.mark.parametrize("text", [
    "Costs reprice, therefore sell the shares.",
    "Buy the shares before the filing lands.",
    "Position size 2% of the portfolio.",
    "Allocate 10% to the hedge.",
])
def test_recommendation_or_size_in_scenario_is_rejected(text):
    scenarios = _valid_scenarios()
    scenarios[0]["break_path"] = ["Costs reprice", text]
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "rejected"
    assert record["gate"]["decision"] == "send_back"


@pytest.mark.parametrize("text", [
    "A sell-off in the sector follows the filing.",
    "Buyers retreated after the price band was hit.",
    "The holding period crosses the CGT threshold.",
    "Sell-side research notes the margin pressure.",
])
def test_market_words_alone_are_not_recommendations(text):
    scenarios = _valid_scenarios()
    scenarios[0]["break_path"] = ["Costs reprice", text]
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "valid"


# --- Risk stance: unsourced numbers downgrade to a question --------------


def test_unsourced_number_downgrades_scenario_to_question():
    scenarios = _valid_scenarios()
    scenarios[0]["numbers"] = [_number(source=None, period=None)]
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "question"
    assert record["gate"]["decision"] == "publish with stated limits"
    assert any("question" in limit for limit in record["gate"]["limits"])


def test_unknown_labelled_number_keeps_scenario_valid():
    scenarios = _valid_scenarios()
    scenarios[0]["numbers"] = [{"label": "guidance", "value": "UNKNOWN"}]
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "valid"


# --- Risk stance: Nepal frictions ----------------------------------------


def test_nepal_figures_without_frictions_is_incomplete():
    scenarios = _valid_scenarios()
    scenarios[0]["nepal_figures"] = True
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "incomplete"
    assert record["gate"]["decision"] == "publish with stated limits"


def test_nepal_figures_with_all_frictions_checked_is_valid():
    checked = [{"check": name, "source": "SYNTHETIC NEPSE schedule",
                "period": "2026-10-28"}
               for name in debate_risk.NEPAL_FRICTION_CHECKS]
    scenarios = _valid_scenarios()
    scenarios[0]["nepal_figures"] = True
    scenarios[0]["frictions_checked"] = checked
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "valid"


def test_check_nepal_frictions_sourced_schedule_covers_all_four():
    status = debate_risk.check_nepal_frictions(
        sourced_nepal_frictions())
    assert status == {"cgt": True, "fees": True, "circuit_band": True,
                      "settlement": True, "unknown": []}


def test_check_nepal_frictions_unknown_covers_nothing():
    status = debate_risk.check_nepal_frictions(
        default_unknown_frictions())
    assert status["unknown"] == ["cgt", "fees", "circuit_band",
                                 "settlement"]


# --- Risk stance: the trigger falsifier ----------------------------------


def test_trigger_happened_and_thesis_survived_retires_scenario():
    scenarios = _valid_scenarios()
    scenarios[0]["trigger"]["occurred"] = True
    scenarios[0]["trigger"]["thesis_survived"] = True
    scenarios[0]["trigger"]["resilience"] = (
        "The filing landed and margins held — the cost pass-through "
        "worked as the bull case stated.")
    record = debate_risk.apply_trigger_falsifier(_risk_record(scenarios))
    assert record["scenario_statuses"][0]["status"] == "retired"
    assert record["retired_scenarios"] == ["Risky"]
    # Retirement is a finding, recorded — the record still publishes.
    assert record["gate"]["decision"] == "publish with stated limits"
    assert "resilience" in record["scenario_statuses"][0]


def test_retired_scenario_without_resilience_is_incomplete():
    scenarios = _valid_scenarios()
    scenarios[0]["trigger"]["occurred"] = True
    scenarios[0]["trigger"]["thesis_survived"] = True
    scenarios[0]["trigger"]["resilience"] = ""
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "incomplete"


def test_trigger_fired_and_thesis_did_not_survive_holds_record():
    scenarios = _valid_scenarios()
    scenarios[0]["trigger"]["occurred"] = True
    scenarios[0]["trigger"]["thesis_survived"] = False
    record = _risk_record(scenarios)
    assert record["scenario_statuses"][0]["status"] == "triggered"
    assert record["gate"]["decision"] == "hold"


# --- Combined pass --------------------------------------------------------


def test_run_debate_risk_pass_overall_is_most_restrictive():
    out = debate_risk.run_debate_risk_pass(
        "SYNTHETIC thesis", "2026-12-10",
        _valid_debate(), {"scenarios": _valid_scenarios()})
    assert out["overall_decision"] == "publish"
    assert out["debate"]["gate"]["decision"] == "publish"
    assert out["risk_stance"]["gate"]["decision"] == "publish"


def test_run_debate_risk_pass_send_back_beats_publish():
    scenarios = _valid_scenarios()
    scenarios[0]["break_path"] = ["Costs reprice"]
    out = debate_risk.run_debate_risk_pass(
        "SYNTHETIC thesis", "2026-12-10",
        _valid_debate(), {"scenarios": scenarios})
    assert out["overall_decision"] == "send_back"
    assert out["debate"]["gate"]["decision"] == "publish"
