"""Debate + risk-stance record builders, validators and veto gates.

Deterministic, stdlib-only, no LLM, no network. This module implements
the MECHANICAL rules stated by ``agents/debate-analyst.md`` and
``agents/risk-stance-analyst.md`` in finance-research-agents — it does
NOT reproduce the judgement, and it does not rewrite those agents'
"Requires an LLM" claim, which stays true:

- The adversarial argument itself (each side answering the other's
  strongest point in writing), the break-path chains, and the Risk
  Manager's veto reasons are written by an LLM (or a human) and
  supplied here as inputs. This module checks their structure, their
  sourcing, and the gates — it never writes the argument.
- What the code DOES enforce: an uncited argument loses automatically;
  a side with no sourced argument sends the report back, not out; a
  veto resting on an unsourced number sends the report back; a vague
  veto is not a veto; unanswered arguments block a Publish verdict;
  the losing side's best argument is preserved in the record, not
  deleted; the verdict is a thesis with a falsifier, never "buy" or
  "sell"; the Risk Veto verdict is publish / publish with stated
  limits / hold — the veto gates publication, never a trade.
- Risk-stance records: three scenarios (Risky, Safe, Neutral), each in
  the fixed shape (stance and its assumptions; break-path chain;
  sourced numbers or UNKNOWN labels; observable trigger; what it does
  NOT prove). A scenario with no chain is a worry, not a scenario; a
  scenario with no observable trigger is not a scenario (rewritten or
  cut); no scenario ends in a recommendation or a size; Nepal
  frictions (CGT, fees, circuit band, T+2) are checked where Nepal
  figures are involved; a scenario whose trigger already happened and
  the thesis survived is retired, with the resilience recorded.

Every number in a record comes from the toolkit: a number carries its
source + period, and may name the ``toolkit.*`` function that produced
it. A number with a real value and no source + period is unsourced —
struck from a debate argument, and downgrading a risk scenario to a
question. An UNKNOWN-labelled number needs no source.

Research only. Nothing in this module is a buy/sell recommendation,
a position size, or investment advice. Inputs are caller-supplied
(synthetic fixtures in the tests); nothing is fetched and nothing is
guessed — a missing input is UNKNOWN or a failed gate, never filled in.
"""

from __future__ import annotations

import re

__all__ = [
    "DEBATE_RISK_VERSION",
    "NEPAL_FRICTION_CHECKS",
    "RISK_STANCES",
    "TRIGGER_KINDS",
    "VETO_VERDICTS",
    "apply_trigger_falsifier",
    "build_debate_record",
    "build_risk_stance_record",
    "check_nepal_frictions",
    "gate_debate_record",
    "gate_risk_stance_record",
    "run_debate_risk_pass",
    "validate_debate_record",
    "validate_risk_stance_record",
    "validate_scenario",
]

DEBATE_RISK_VERSION = "1.0.0"

VETO_VERDICTS = ("publish", "publish with stated limits", "hold")
RISK_STANCES = ("Risky", "Safe", "Neutral")
NEPAL_FRICTION_CHECKS = ("cgt", "fees", "circuit_band", "settlement")
# Observable trigger kinds, from the agent files: "a filing, a price
# band, a policy notice" (debate-analyst) and "a dated filing, a stated
# band, a published rate" (risk-stance-analyst). "Market sentiment
# turns" is not a trigger — there is no kind for a feeling.
TRIGGER_KINDS = ("filing", "price_band", "policy_notice", "published_rate")

# Recommendation / sizing language. The check is deliberately narrow:
# a bare market word is analysis, a directive to trade is not. So
# "a sell-off in the sector", "buyers retreated", "the holding period"
# and "sell-side research" all pass, while "therefore sell", "buy the
# shares", "position size 2%" and "allocate 10%" are all caught.
_RECOMMENDATION_PATTERNS = (
    # Directive verb + trade verb ("should buy", "therefore sell").
    re.compile(r"\b(should|must|therefore|recommend\w*|suggest\w*|"
               r"advis\w*)\b[^.;]{0,40}\b(buy|sell|hold)\b",
               re.IGNORECASE),
    # Trade verb aimed at the instrument ("buy the shares").
    re.compile(r"\b(buy|sell|hold)\b\s+(the\s+)?"
               r"(shares?|stocks?|scrip|position|stake)\b",
               re.IGNORECASE),
    # Sentence-initial trade verb ("Buy on dips.").
    re.compile(r"(^|[.!?]\s+)(buy|sell|hold)\b", re.IGNORECASE),
    # Sizing / allocation language.
    re.compile(r"\bposition\s+siz\w*\b|\bsiz\w*\s+(a\s+|the\s+)?"
               r"(position|hedge|exposure)\b|\ballocat\w*\b|"
               r"\boverweight\b|\bunderweight\b|"
               r"\b(take|open|close)\s+(a\s+|the\s+)?position\b",
               re.IGNORECASE),
)


def _contains_recommendation(text):
    """True when free text carries a trade recommendation or a size."""
    if not text:
        return False
    return any(p.search(text) for p in _RECOMMENDATION_PATTERNS)


def _is_sourced(source_entry):
    """A source counts only with a non-empty source AND a period."""
    if not isinstance(source_entry, dict):
        return False
    source = str(source_entry.get("source") or "").strip()
    period = str(source_entry.get("period") or "").strip()
    return bool(source) and bool(period)


def _check_number(number):
    """Classify one number dict.

    Returns ("sourced", None) for a sourced value or an UNKNOWN label,
    ("unsourced", reason) for a real value with no source + period.
    A ``toolkit_function`` name, when present, must name a toolkit
    function — every number in a record comes from the toolkit.
    """
    value = number.get("value", "UNKNOWN")
    if value == "UNKNOWN" or value is None:
        return "sourced", None
    tool_fn = number.get("toolkit_function")
    if tool_fn is not None and not str(tool_fn).startswith("toolkit."):
        return ("unsourced",
                (f"number {number.get('label', '?')!r} names "
                 f"{tool_fn!r}, not a toolkit.* function"))
    if not _is_sourced(number):
        return ("unsourced",
                (f"number {number.get('label', '?')!r} has a value "
                 "but no source + period"))
    return "sourced", None


def _check_argument(argument):
    """Annotate one debate argument with its mechanical status.

    "sourced": at least one source with source + period, and every
    number sourced or UNKNOWN. "lost — uncited": no valid source —
    the argument loses automatically. "flagged — unsourced number":
    sourced, but one or more numbers are struck from the record.
    """
    sources = argument.get("sources") or []
    sourced = any(_is_sourced(s) for s in sources)
    struck = []
    for number in argument.get("numbers") or []:
        status, reason = _check_number(number)
        if status == "unsourced":
            struck.append(reason)
    if not sourced:
        status = "lost — uncited"
    elif struck:
        status = "flagged — unsourced number"
    else:
        status = "sourced"
    answered_by = argument.get("answered_by")
    answered = bool(answered_by) and bool(str(answered_by.get("text") or "")
                                           .strip())
    return {"id": argument.get("id", "UNKNOWN"),
            "text": argument.get("text", ""),
            "sources": sources,
            "numbers": argument.get("numbers") or [],
            "struck_numbers": struck,
            "status": status,
            "counts_as_sourced": sourced,
            "answered": answered,
            "answered_by": answered_by}


def build_debate_record(thesis, as_of, required_reports, reports_landed,
                        bull, bear, veto, losing_side_best_argument,
                        verdict):
    """Build a structured Bull vs Bear debate record, checked by code.

    ``bull`` / ``bear`` are lists of argument dicts with ``id``,
    ``text``, ``sources`` ([{"source", "period"}]), optional
    ``numbers`` ([{"label", "value", "source", "period",
    "toolkit_function"}]) and optional ``answered_by`` ({"text",
    "sources"}) — the other side's answer to this argument, or None
    when the argument stands unanswered. ``veto`` is {"verdict":
    publish / publish with stated limits / hold, "reasons": [{"text",
    "sources", "numbers"}], "limits": [str]}. ``verdict`` is
    {"thesis": str, "falsifier": str} — a thesis with a falsifier,
    never "buy" or "sell". ``losing_side_best_argument`` is {"side":
    "bull" | "bear", "argument_id": str, "text": str, "sources": [...]}.

    The builder annotates; it never invents an argument, a source, or
    a veto reason. The gate (``gate_debate_record``) decides publish /
    publish with stated limits / hold / send_back.
    """
    missing = [r for r in required_reports if r not in reports_landed]
    bull_checked = [_check_argument(a) for a in bull]
    bear_checked = [_check_argument(a) for a in bear]
    record = {
        "thesis": thesis,
        "as_of": as_of,
        "debate_risk_version": DEBATE_RISK_VERSION,
        "llm": ("arguments, break paths and veto reasons are LLM/human "
                "judgement; this record checks structure, sourcing and "
                "gates only — see toolkit/debate_risk.py"),
        "reports": {"required": list(required_reports),
                    "landed": list(reports_landed),
                    "missing": missing,
                    "blocked": bool(missing)},
        "bull": bull_checked,
        "bear": bear_checked,
        "unanswered_arguments": [
            {"side": side, "id": a["id"]}
            for side, args in (("bull", bull_checked),
                               ("bear", bear_checked))
            for a in args if not a["answered"]],
        "veto": veto,
        "losing_side_best_argument": losing_side_best_argument,
        "verdict": verdict,
        "note": ("research only — the veto gates publication, never "
                 "a trade; no buy/sell recommendation anywhere in "
                 "this record"),
    }
    record["gate"] = gate_debate_record(record)
    return record


def validate_debate_record(record):
    """Validate a debate record. Returns issues (send back) and warnings.

    Issues — each sends the report back, not out (the falsifier):
    a missing analyst report blocks the debate; a side with no sourced
    argument; a veto verdict outside publish / publish with stated
    limits / hold; a veto with no valid reason (a vague veto is not a
    veto); a veto reason resting on an unsourced number; a verdict
    with no thesis or no falsifier, or carrying a recommendation; a
    missing or unreferenced losing side's best argument; a "publish
    with stated limits" veto with no limits stated.
    Warnings — downgrade, never send back: unanswered arguments block
    a Publish verdict (the gate downgrades it); uncited arguments
    lost automatically; unsourced numbers struck from the record.
    """
    issues = []
    warnings = []
    reports = record.get("reports") or {}
    if reports.get("missing"):
        issues.append(f"debate blocked: analyst reports missing: "
                      f"{reports['missing']}")
    for side in ("bull", "bear"):
        args = record.get(side) or []
        if not any(a.get("counts_as_sourced") for a in args):
            issues.append(f"{side} side has no sourced argument — "
                          "report goes back, not out")
        for arg in args:
            if arg.get("status") == "lost — uncited":
                warnings.append(f"{side} argument {arg.get('id')!r} lost "
                                "— uncited (no source + period)")
            for reason in arg.get("struck_numbers") or []:
                warnings.append(f"{side} argument {arg.get('id')!r}: "
                                f"{reason} — number struck from the record")
    veto = record.get("veto") or {}
    verdict_value = veto.get("verdict")
    if verdict_value not in VETO_VERDICTS:
        issues.append(f"veto verdict {verdict_value!r} is not one of "
                      f"{list(VETO_VERDICTS)}")
    reasons = veto.get("reasons") or []
    valid_reasons = 0
    for reason in reasons:
        text = str(reason.get("text") or "").strip()
        sources = reason.get("sources") or []
        if not text or not any(_is_sourced(s) for s in sources):
            issues.append("vague veto reason is not a veto: a reason "
                          "needs specific text and a source + period")
            continue
        unsourced_numbers = []
        for number in reason.get("numbers") or []:
            _, number_reason = _check_number(number)
            if number_reason is not None:
                unsourced_numbers.append(number_reason)
        if unsourced_numbers:
            issues.append("veto rests on an unsourced number: "
                          f"{unsourced_numbers[0]} — report goes back, "
                          "not out")
            continue
        valid_reasons += 1
    if not reasons or valid_reasons == 0:
        issues.append("veto has no valid, sourced reason — a vague "
                      "veto is not a veto")
    if verdict_value == "publish with stated limits" \
            and not veto.get("limits"):
        issues.append("veto verdict is 'publish with stated limits' "
                      "but no limits are stated")
    verdict = record.get("verdict") or {}
    if not str(verdict.get("thesis") or "").strip():
        issues.append("verdict has no thesis")
    if not str(verdict.get("falsifier") or "").strip():
        issues.append("verdict has no falsifier")
    verdict_text = (str(verdict.get("thesis") or "") + " "
                    + str(verdict.get("falsifier") or ""))
    if _contains_recommendation(verdict_text):
        issues.append("verdict carries a recommendation — the verdict "
                      "is a thesis with a falsifier, never buy/sell")
    best = record.get("losing_side_best_argument") or {}
    side = best.get("side")
    arg_id = best.get("argument_id")
    if not side or not arg_id or not str(best.get("text") or "").strip():
        issues.append("losing side's best argument is missing — it "
                      "survives in the report, it is never deleted")
    elif side not in ("bull", "bear"):
        issues.append(f"losing side {side!r} is not 'bull' or 'bear'")
    else:
        args = record.get(side) or []
        target = next((a for a in args if a.get("id") == arg_id), None)
        if target is None:
            issues.append(f"losing side's best argument {arg_id!r} "
                          f"is not a {side} argument")
        elif not target.get("counts_as_sourced"):
            issues.append(f"losing side's best argument {arg_id!r} is "
                          "unsourced — an uncited argument lost")
    unanswered = record.get("unanswered_arguments") or []
    if unanswered:
        warnings.append("unanswered arguments block a Publish verdict: "
                        f"{unanswered}")
    return {"status": "send_back" if issues else "valid",
            "issues": issues, "warnings": warnings}


def gate_debate_record(record):
    """The Risk Veto gate: publish / publish with stated limits / hold /
    send_back. Unanswered arguments downgrade a Publish verdict to
    publish with stated limits, with the unanswered arguments named as
    the limits. The veto gates publication, never a trade.
    """
    validation = validate_debate_record(record)
    if validation["status"] == "send_back":
        return {"decision": "send_back",
                "reasons": validation["issues"],
                "limits": []}
    veto = record.get("veto") or {}
    verdict_value = veto.get("verdict")
    unanswered = record.get("unanswered_arguments") or []
    limits = list(veto.get("limits") or [])
    if unanswered:
        limits = limits + [f"unanswered argument: {u['side']} "
                           f"{u['id']}" for u in unanswered]
    if verdict_value == "hold":
        return {"decision": "hold",
                "reasons": ["risk veto: hold"] + validation["warnings"],
                "limits": limits}
    if verdict_value == "publish with stated limits":
        return {"decision": "publish with stated limits",
                "reasons": validation["warnings"],
                "limits": limits}
    if unanswered:
        return {"decision": "publish with stated limits",
                "reasons": [("unanswered arguments block a Publish "
                             "verdict")] + validation["warnings"],
                "limits": limits}
    return {"decision": "publish",
            "reasons": validation["warnings"],
            "limits": []}


def check_nepal_frictions(frictions):
    """Which Nepal friction checks a NepalFrictions instance covers.

    Maps ``toolkit.nepal_frictions.NepalFrictions`` onto the four
    checks the risk-stance agent requires where Nepal figures are
    involved: CGT, fees (brokerage + SEBON + DP), circuit band, and
    T+2 settlement. A check is True only when its rates are known —
    UNKNOWN is never treated as covered. Uses the sourced schedule
    via ``sourced_nepal_frictions()`` when the caller supplies it;
    the default all-UNKNOWN instance covers nothing.
    """
    from .nepal_frictions import settlement_status

    fees = frictions.is_cost_known()
    cgt = frictions.cgt_known()
    circuit = (frictions.circuit_limit_up is not None
               and frictions.circuit_limit_down is not None)
    settlement = (settlement_status(frictions)["status"] == "KNOWN")
    unknown = [name for name, ok in
               (("cgt", cgt), ("fees", fees),
                ("circuit_band", circuit), ("settlement", settlement))
               if not ok]
    return {"cgt": cgt, "fees": fees, "circuit_band": circuit,
            "settlement": settlement, "unknown": unknown}


def _scenario_text(scenario):
    """Every free-text field of a scenario, for the recommendation scan."""
    parts = [str(scenario.get("does_not_prove") or "")]
    parts += [str(a) for a in scenario.get("assumptions") or []]
    parts += [str(s) for s in scenario.get("break_path") or []]
    trigger = scenario.get("trigger") or {}
    parts.append(str(trigger.get("event") or ""))
    return " ".join(parts)


def validate_scenario(scenario):
    """Validate one risk-stance scenario against the fixed shape.

    Statuses: "valid"; "question" (built on an unsourced number —
    downgraded, not deleted); "incomplete" (Nepal frictions unchecked,
    or a retired scenario with no resilience recorded); "cut" (no
    chain, no observable trigger, or the fixed shape incomplete — a
    worry, not a scenario); "rejected" (ends in a recommendation or a
    size); "retired" (its trigger already happened and the thesis
    survived — the resilience is recorded, the scenario is not quietly
    dropped); "triggered" (its trigger already happened and the thesis
    did NOT survive — the falsifier fired).
    """
    stance = scenario.get("stance")
    if stance not in RISK_STANCES:
        return {"stance": stance, "status": "cut",
                "reasons": [(f"stance {stance!r} is not one of "
                             f"{list(RISK_STANCES)}")]}
    reasons = []
    if not scenario.get("assumptions"):
        reasons.append("no assumptions stated for the stance")
    if not str(scenario.get("does_not_prove") or "").strip():
        reasons.append("missing 'what it does NOT prove'")
    if reasons:
        return {"stance": stance, "status": "cut", "reasons": reasons}
    if _contains_recommendation(_scenario_text(scenario)):
        return {"stance": stance, "status": "rejected",
                "reasons": [("scenario ends in a recommendation or a "
                             "size — scenarios are analysis, not advice")]}
    chain = scenario.get("break_path") or []
    if len(chain) < 2:
        return {"stance": stance, "status": "cut",
                "reasons": [("no break-path chain — a scenario with no "
                             "chain is a worry, not a scenario")]}
    trigger = scenario.get("trigger") or {}
    kind = trigger.get("kind")
    event = str(trigger.get("event") or "").strip()
    if kind not in TRIGGER_KINDS or not event:
        return {"stance": stance, "status": "cut",
                "reasons": [("no observable trigger — a scenario with "
                             "no observable trigger is not a scenario")]}
    if trigger.get("occurred"):
        if trigger.get("thesis_survived"):
            resilience = str(trigger.get("resilience") or "").strip()
            if not resilience:
                return {"stance": stance, "status": "incomplete",
                        "reasons": [("trigger already happened and the "
                                     "thesis survived, but the resilience "
                                     "is not recorded")]}
            return {"stance": stance, "status": "retired",
                    "reasons": [("trigger already happened and the thesis "
                                 "survived — scenario retired, resilience "
                                 "recorded")],
                    "resilience": resilience}
        return {"stance": stance, "status": "triggered",
                "reasons": [("trigger already happened and the thesis "
                             "did NOT survive — the falsifier fired")]}
    unsourced = []
    for number in scenario.get("numbers") or []:
        _, reason = _check_number(number)
        if reason is not None:
            unsourced.append(reason)
    if unsourced:
        return {"stance": stance, "status": "question",
                "reasons": [("built on an unsourced number — downgraded "
                             f"to a question: {unsourced[0]}")]}
    if scenario.get("nepal_figures"):
        checked = scenario.get("frictions_checked") or []
        checked_names = set()
        for entry in checked:
            if isinstance(entry, dict):
                if _is_sourced(entry):
                    checked_names.add(entry.get("check"))
            elif isinstance(entry, str):
                checked_names.add(entry)
        missing = [c for c in NEPAL_FRICTION_CHECKS
                   if c not in checked_names]
        if missing:
            return {"stance": stance, "status": "incomplete",
                    "reasons": [(f"Nepal figures involved but frictions "
                                 f"not checked: {missing} — a Nepal "
                                 "downside that ignores CGT, fees, or the "
                                 "circuit band is incomplete")]}
    return {"stance": stance, "status": "valid", "reasons": []}


def build_risk_stance_record(thesis, as_of, scenarios):
    """Build the three-scenario risk-stance record (Risky, Safe, Neutral).

    Each scenario is a dict with ``stance``, ``assumptions`` (list of
    str), ``break_path`` (ordered list of steps, at least two),
    ``numbers`` ([{"label", "value" | "UNKNOWN", "source", "period",
    "toolkit_function"}]), ``trigger`` ({"kind": filing | price_band |
    policy_notice | published_rate, "event": str, "source": str,
    "occurred": bool, "thesis_survived": bool | None, "resilience":
    str}), ``does_not_prove`` (one line), ``nepal_figures`` (bool)
    and, when Nepal figures are involved, ``frictions_checked``
    (entries naming cgt / fees / circuit_band / settlement, each with
    source + period — see ``check_nepal_frictions`` for the mapping
    from a ``NepalFrictions`` instance).

    The builder annotates each scenario with its validation status; it
    never writes a break path, a trigger, or an assumption. The gate
    (``gate_risk_stance_record``) decides publish / publish with
    stated limits / hold / send_back.
    """
    validated = [validate_scenario(s) for s in scenarios]
    record = {
        "thesis": thesis,
        "as_of": as_of,
        "debate_risk_version": DEBATE_RISK_VERSION,
        "llm": ("break paths, triggers and stance assumptions are "
                "LLM/human judgement; this record checks structure, "
                "sourcing and gates only — see toolkit/debate_risk.py"),
        "scenarios": scenarios,
        "scenario_statuses": validated,
        "note": ("research only — scenarios are analysis, not advice; "
                 "no scenario ends in a recommendation or a size"),
    }
    record["gate"] = gate_risk_stance_record(record)
    return record


def validate_risk_stance_record(record):
    """Validate a risk-stance record. Returns issues and warnings.

    Issues — each sends the record back, not out: the three stances
    are not each present exactly once; a scenario is cut (no chain,
    no observable trigger, fixed shape incomplete) or rejected (a
    recommendation or a size). Warnings — downgrade, never send back:
    a scenario downgraded to a question (unsourced number) or
    incomplete (Nepal frictions unchecked, resilience unrecorded);
    a scenario retired (trigger happened, thesis survived) is a
    finding, recorded, not a reason to send back; a scenario whose
    trigger fired and the thesis did not survive holds the record.
    """
    issues = []
    warnings = []
    scenarios = record.get("scenarios") or []
    statuses = record.get("scenario_statuses")
    if statuses is None:
        statuses = [validate_scenario(s) for s in scenarios]
    stances = [s.get("stance") for s in scenarios]
    for stance in RISK_STANCES:
        if stances.count(stance) != 1:
            issues.append(f"stance {stance!r} must appear exactly once "
                          f"(found {stances.count(stance)})")
    for result in statuses:
        stance = result.get("stance")
        status = result.get("status")
        reasons = result.get("reasons") or []
        if status in ("cut", "rejected"):
            issues.append(f"{stance} scenario {status}: {reasons[0]}"
                          if reasons else f"{stance} scenario {status}")
        elif status == "triggered":
            warnings.append(f"{stance} scenario: {reasons[0]}"
                            if reasons else "trigger fired")
        elif status in ("question", "incomplete"):
            warnings.append(f"{stance} scenario {status}: {reasons[0]}"
                            if reasons else "")
        elif status == "retired":
            warnings.append(f"{stance} scenario retired: {reasons[0]}"
                            if reasons else "")
    return {"status": "send_back" if issues else "valid",
            "issues": issues, "warnings": warnings}


def gate_risk_stance_record(record):
    """Gate a risk-stance record: publish / publish with stated limits /
    hold / send_back. A cut or rejected scenario sends the record back
    for rewrite. A triggered scenario (falsifier fired, thesis did not
    survive) holds it. Question / incomplete / retired scenarios
    publish with the downgrade stated as a limit — a retired scenario
    is a finding, not a deletion.
    """
    validation = validate_risk_stance_record(record)
    if validation["status"] == "send_back":
        return {"decision": "send_back",
                "reasons": validation["issues"],
                "limits": []}
    statuses = record.get("scenario_statuses") or []
    if any(s.get("status") == "triggered" for s in statuses):
        return {"decision": "hold",
                "reasons": validation["warnings"],
                "limits": []}
    limits = [w for w in validation["warnings"]]
    if limits:
        return {"decision": "publish with stated limits",
                "reasons": validation["warnings"],
                "limits": limits}
    return {"decision": "publish",
            "reasons": [],
            "limits": []}


def apply_trigger_falsifier(record):
    """Apply the risk-stance falsifier to a record and return it updated.

    A scenario whose trigger already happened and the thesis survived
    is retired, with the resilience recorded — not quietly dropped. A
    scenario whose trigger fired and the thesis did not survive stays
    in the record as "triggered" and holds the gate. Returns a new
    record dict (the input is not mutated) with fresh scenario
    statuses and a fresh gate.
    """
    updated = dict(record)
    updated["scenario_statuses"] = [
        validate_scenario(s) for s in record.get("scenarios") or []]
    retired = [s["stance"] for s in updated["scenario_statuses"]
               if s.get("status") == "retired"]
    updated["retired_scenarios"] = retired
    updated["gate"] = gate_risk_stance_record(updated)
    return updated


def run_debate_risk_pass(thesis, as_of, debate, risk):
    """Run the debate + risk-stance pass over supplied inputs, one dict out.

    ``debate`` carries the ``build_debate_record`` inputs (required_reports,
    reports_landed, bull, bear, veto, losing_side_best_argument,
    verdict); ``risk`` carries the ``build_risk_stance_record`` inputs
    (scenarios). The overall decision is the most restrictive of the
    two gates: send_back beats hold beats publish with stated limits
    beats publish. The veto gates publication, never a trade.
    """
    debate_record = build_debate_record(
        thesis, as_of, debate.get("required_reports") or [],
        debate.get("reports_landed") or [], debate.get("bull") or [],
        debate.get("bear") or [], debate.get("veto") or {},
        debate.get("losing_side_best_argument") or {},
        debate.get("verdict") or {})
    risk_record = build_risk_stance_record(
        thesis, as_of, risk.get("scenarios") or [])
    order = {"send_back": 0, "hold": 1, "publish with stated limits": 2,
             "publish": 3}
    decisions = [debate_record["gate"]["decision"],
                 risk_record["gate"]["decision"]]
    overall = min(decisions, key=lambda d: order[d])
    return {"thesis": thesis, "as_of": as_of,
            "debate_risk_version": DEBATE_RISK_VERSION,
            "debate": debate_record, "risk_stance": risk_record,
            "overall_decision": overall,
            "note": ("research only — the debate and risk-stance "
                     "components run the structure and the gates; the "
                     "judgement stays LLM-side")}
