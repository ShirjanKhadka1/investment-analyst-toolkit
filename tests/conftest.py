"""Shared fixtures (Round 30.1, protocol §30.1 EVAL-DEDUP).

The personas-team evaluation (scripts/evaluate_personas_team.py)
is a full in-process computation — every round's verdict over the
committed fixtures — and 25 tests each re-ran it end to end to
check one round's section (§30.1 step-2 inspection; the band
measured in the §30.1 amendment). EVAL-DEDUP computes it once per
pytest process here and hands every affected test the same
(code, summary) pair; no assertion changes. Two in-process
invocations deliberately keep their own runs and are NOT served
by this fixture: test_eval_summary_reproducible (its assertion is
that two independent runs agree byte for byte — a shared result
would make it vacuous) and
test_eval_exits_nonzero_when_no_agreement_rate (it patches
run_personas_team, so its evaluation is a different one). The
cp1252 subprocess test runs the script as a real subprocess by
design and is likewise untouched. The committed eval JSON
(docs/personas-team-eval-results.json) is still regenerated only
by running the evaluation script, never by this fixture.

The fixture's --date is fixed: run_date reaches only
summary["date"] and the printed headers (verified by inspection
of scripts/evaluate_personas_team.py main()), and no rewired test
reads summary["date"], so one computation serves tests that
previously passed different --date values without changing any
asserted field.
"""
import copy
import json

import pytest

from scripts import evaluate_personas_team

# The latest --date any rewired test previously passed; the value
# stamps summary["date"] only (see module docstring).
EVAL_DATE = "2026-12-11"


@pytest.fixture(scope="session")
def _personas_team_eval_session(tmp_path_factory):
    output = (tmp_path_factory.mktemp("personas-team-eval")
              / "personas-team-eval-results.json")
    code = evaluate_personas_team.main(
        ["--date", EVAL_DATE, "--output", str(output)])
    summary = json.loads(output.read_text(encoding="utf-8"))
    return code, summary


@pytest.fixture()
def personas_team_eval(_personas_team_eval_session):
    """(exit code, summary dict) of the once-per-process full
    personas-team evaluation. Each test gets a deep copy, so no
    test can mutate another test's view of the shared result."""
    code, summary = _personas_team_eval_session
    return code, copy.deepcopy(summary)
