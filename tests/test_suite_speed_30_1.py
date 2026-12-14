"""Tests for the Round 30.1 suite-speed decisions (protocol §30.1).

§29.3 measured the single coverage run at 1761.46s local
uncontended — 38.54s inside the 1800s outer guard — and decided
LEAVE because its pre-registered 2-partition bound was
arithmetically unavailable. §30.1 pre-registered the two
candidates §29.3 recorded: a 3-way coverage partition
(PARTITION3) and removal of the repeated full personas-team
evaluation re-runs (EVAL-DEDUP), each adopted only if its
condition set held on the Round 29 main base. The §30.1
amendment (2026-12-14) records the measurements: fast suite
762.38s, single coverage run 2078.05s (278.05s past the 1800s
outer guard), 27 in-process eval re-runs aggregating 379.93s,
and the 3-way partition at 439.54s / 856.00s / 805.40s with
combined coverage identical to the single run. PARTITION3 (b)
fails — two partitions exceed the 720s bound because coverage
overhead concentrates in the eval-heavy files the fast-duration
greedy balance cannot see — so PARTITION3 is not adopted and
the single-run structure is unchanged. EVAL-DEDUP (a) holds at
379.93s against the 60s floor and is adopted: tests/conftest.py
computes the full evaluation once per pytest process for the
25 rewired tests, with the reproducibility and mocked-eval
tests keeping their own runs. These tests pin both outcomes:
the recorded measurements and arithmetic, the unchanged
structure and guard values, the re-armed watch, and the
once-per-process fixture with its recorded exceptions.
"""
import inspect
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import qa


def _amendment():
    text = (REPO_ROOT / "docs" / "round-30-protocol.md").read_text(
        encoding="utf-8")
    marker = "### 2026-12-14 — §30.1:"
    assert marker in text
    return text.split(marker, 1)[1]


def test_amendment_records_profile_and_measurements():
    text = _amendment()
    # Step-1 profile numbers, from script output.
    for needle in ("762.38s", "2078.05s", "379.93s", "2392 passed",
                   "149.29s", "751.06s", "13492", "1080"):
        assert needle in text, needle
    # Step-3 partition measurement: all three walls, the combine,
    # and the coverage-equality proof.
    for needle in ("439.54s", "856.00s", "805.40s", "2100.94s",
                   "0 differing rows"):
        assert needle in text, needle
    assert "combined coverage identical" in " ".join(text.split())


def test_amendment_records_condition_verdicts():
    text = _amendment()
    assert "PARTITION3 (a) holds" in text
    assert "PARTITION3 (b) fails" in text
    assert "PARTITION3 (c) holds" in text
    assert "PARTITION3 (d) is not reached" in text
    assert "EVAL-DEDUP (a) holds" in text
    assert "Decision: **PARTITION3 not adopted.**" in text
    assert "Decision: **EVAL-DEDUP** adopted." in text
    assert "No guard value is raised" in text


def test_amendment_lists_eval_rerun_node_ids():
    text = _amendment()
    # The step-2 list is fixed by the invocation rule: 27
    # in-process node ids, the subprocess test excluded by name,
    # and the two dedup exceptions recorded.
    assert text.count("::test_eval_") >= 25
    assert "test_eval_summary_reproducible" in text
    assert "test_eval_exits_nonzero_when_no_agreement_rate" in text
    assert "test_eval_script_exits_zero_under_cp1252_stdout" in text
    assert "Excluded by the" in text
    assert "379.93s" in text


def test_partition_arithmetic_is_the_recorded_reason():
    # The (b) failure is recorded so it cannot be re-litigated as
    # a split-choice question: the partition sum fits 3 x 720s,
    # but the pre-registered fast-duration greedy balance yields
    # two partitions above 720s because coverage overhead
    # concentrates in eval-heavy files (inflation 1.76x vs 3.42x
    # and 3.22x against equal fast loads).
    walls = (439.54, 856.00, 805.40)
    loads = (250.36, 250.35, 250.35)
    single_coverage = 2078.05
    assert sum(walls) <= 3 * 720
    assert walls[1] > 720 and walls[2] > 720  # PARTITION3 (b)
    assert single_coverage > 1200  # PARTITION3 (a)
    assert single_coverage > 1800  # past the outer guard itself
    inflation = [w / load for w, load in zip(walls, loads)]
    assert inflation[0] < 2.0 < inflation[1]
    assert inflation[2] > 3.0
    eval_aggregate = 379.93
    assert eval_aggregate >= 60  # EVAL-DEDUP (a)


def test_guard_values_unchanged():
    assert qa.STATUS_PART_TIMEOUT == 1200
    assert "timeout=1800" in inspect.getsource(qa._run)
    assert qa.STATUS_PART_TIMEOUT < 1800


def test_qa_comment_records_30_1_measurements():
    text = (REPO_ROOT / "scripts" / "qa.py").read_text(encoding="utf-8")
    assert "Round 30.1 (protocol §30.1 amendment, 2026-12-14)" in text
    assert "2078.05s" in text
    assert "379.93s" in text
    assert "856.00s" in text


def test_structure_unchanged_single_coverage_run():
    # PARTITION3 not adopted: the REUSE structure stands —
    # gate_tests runs one plain suite and one coverage suite,
    # with no partition/combine machinery in the gate or status
    # paths (the §29.3 pin, re-asserted under §30.1's decision).
    qa_text = (REPO_ROOT / "scripts" / "qa.py").read_text(encoding="utf-8")
    gen_text = (REPO_ROOT / "scripts" / "generate_status.py").read_text(
        encoding="utf-8")
    for text in (qa_text, gen_text):
        assert '"combine"' not in text
        assert "coverage combine" not in text
        assert "data-file" not in text
        assert "xdist" not in text
    assert qa_text.count('"run", "-m", "pytest"') == 1
    assert gen_text.count('"run", "-m", "pytest"') == 1
    assert not (REPO_ROOT / "scripts"
                / "coverage_partitions.py").exists()
    assert not (REPO_ROOT / "scripts"
                / "coverage_partitions.json").exists()


def test_no_new_dependency_for_speed():
    # pytest-xdist and any other new dependency were excluded by
    # name in §30.1; EVAL-DEDUP is a stdlib pytest fixture.
    for name in ("requirements-dev.txt", "pyproject.toml"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        assert "xdist" not in text, name


def test_watch_state_recorded_as_live():
    text = _amendment()
    assert "Watch state (recorded, live)" in text
    assert "278.05s" in text
    # The future candidates are recorded as candidates for a new
    # pre-registered item, not adopted under this one.
    assert "coverage-measured" in text
    assert "future" in text.lower()


REWIRED = [
    ("test_annual_mda_survey_20_1",
     "test_eval_round_20_1_verdict_and_earlier_verdicts"),
    ("test_annual_mda_survey_21_1",
     "test_eval_round_21_1_verdict_and_earlier_verdicts"),
    ("test_annual_mda_survey_23_2",
     "test_eval_round_23_2_verdict_and_earlier_verdicts"),
    ("test_annual_mda_survey_24_2",
     "test_eval_round_24_2_verdict_and_earlier_verdicts"),
    ("test_annual_mda_survey_26_2",
     "test_eval_round_26_2_verdict_and_earlier_verdicts"),
    ("test_annual_mda_survey_27_2",
     "test_eval_round_27_2_verdict_and_earlier_verdicts"),
    ("test_annual_mda_survey_28_1",
     "test_eval_round_28_1_verdict_and_earlier_verdicts"),
    ("test_annual_mda_survey_29_1",
     "test_eval_round_29_1_verdict_and_earlier_verdicts"),
    ("test_direction_channel_26_3",
     "test_eval_round_26_3_verdict_and_earlier_verdicts"),
    ("test_direction_channel_26_3",
     "test_round_26_3_printed_strings_are_cp1252_encodable"),
    ("test_forecast_table_survey_18_3",
     "test_eval_round_18_3_verdict_and_earlier_verdicts"),
    ("test_forecast_table_survey_19_1",
     "test_eval_round_19_1_verdict_and_earlier_verdicts"),
    ("test_guidance_toyota_14_3",
     "test_eval_round_14_3_now_grounded_and_13_3_unchanged"),
    ("test_jpm_mrm_25_2",
     "test_eval_round_25_2_verdict_and_earlier_verdicts"),
    ("test_mda_body_read_22_3",
     "test_eval_round_22_3_verdict_and_earlier_verdicts"),
    ("test_mda_figure_nonread_diagnostic_23_3",
     "test_eval_round_23_3_verdict_and_earlier_verdicts"),
    ("test_mda_figure_nonread_diagnostic_25_1",
     "test_eval_round_25_1_verdict_and_earlier_verdicts"),
    ("test_personas_team_eval",
     "test_eval_exits_zero_and_writes_summary"),
    ("test_personas_team_eval_14_2",
     "test_eval_reports_round_14_2_win_and_exits_zero"),
    ("test_personas_team_eval_14_2",
     "test_eval_14_2_changes_nothing_else"),
    ("test_table_guidance_15_1",
     "test_eval_round_15_1_verdict_and_earlier_verdicts"),
    ("test_table_guidance_16_3",
     "test_eval_round_16_3_verdict_and_earlier_verdicts"),
    ("test_table_subrows_17_2",
     "test_eval_round_17_2_verdict_and_earlier_verdicts"),
    ("test_table_supplemental_2_18_2",
     "test_eval_round_18_2_verdict_and_earlier_verdicts"),
    ("test_wave2_passage_sentiment_21_2",
     "test_eval_round_21_2_verdict_and_earlier_verdicts"),
]


def _function_source(module_file, func_name):
    text = (REPO_ROOT / "tests" / f"{module_file}.py").read_text(
        encoding="utf-8")
    match = re.search(rf"^def {func_name}\(([^)]*)\):(.*?)(?=^def |\Z)",
                      text, re.MULTILINE | re.DOTALL)
    assert match, func_name
    return match.group(1), match.group(2)


def test_rewired_eval_tests_use_shared_fixture():
    assert len(REWIRED) == 25
    for module_file, func_name in REWIRED:
        signature, body = _function_source(module_file, func_name)
        assert "personas_team_eval" in signature, func_name
        assert "evaluate_personas_team.main(" not in body, func_name
        assert "eval_mod.main(" not in body, func_name
        assert "_run_eval(" not in body, func_name
        # The assertions survive the rewiring: every rewired
        # test still checks the shared result with real assert
        # statements (the exit-code assert where the original
        # test had one; test_eval_14_2_changes_nothing_else
        # originally discarded the code and asserts verdict
        # fields only).
        assert body.count("assert ") >= 1, func_name


def test_eval_exceptions_keep_their_own_runs():
    # Recorded §30.1 exceptions: the reproducibility test asserts
    # two independent runs agree, and the no-agreement test
    # patches run_personas_team — neither is served by the shared
    # fixture, and the cp1252 test stays a real subprocess.
    _sig, body = _function_source(
        "test_personas_team_eval", "test_eval_summary_reproducible")
    assert body.count("_run_eval(") == 2
    _sig, body = _function_source(
        "test_personas_team_eval",
        "test_eval_exits_nonzero_when_no_agreement_rate")
    assert "mock.patch.object" in body
    _sig, body = _function_source(
        "test_direction_channel_26_3",
        "test_eval_script_exits_zero_under_cp1252_stdout")
    assert "subprocess.run" in body


def test_conftest_computes_eval_once_per_process():
    text = (REPO_ROOT / "tests" / "conftest.py").read_text(
        encoding="utf-8")
    assert 'scope="session"' in text
    assert text.count("evaluate_personas_team.main(") == 1
    assert "personas-team-eval-results.json" in text
    # The fixture writes only to a pytest temp directory: the
    # committed eval JSON is regenerated by the script, never
    # by the fixture (§30.1 condition (c)).
    assert "tmp_path_factory" in text
    assert "docs" not in text.split("def _personas_team_eval_session")[1]


def test_shared_eval_result_is_the_full_evaluation(
        personas_team_eval):
    code, summary = personas_team_eval
    assert code == 0
    assert summary["verdict"] == "win"
    assert summary["round_29_1"]["verdict"] == "win"
    assert summary["round_29_1"]["outcome"] == "negative"
