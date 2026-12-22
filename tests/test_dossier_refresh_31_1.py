"""Dossier-refresh verdict-vs-fault semantics (Round 31, §31.1).

Pre-registered distinction: an eval run is a *verdict* when
its VERDICT line parses to win / no edge, its output file
exists and parses as JSON, and its exit code is consistent
(0 with win, 1 with no edge). Anything else is a *fault*.
The refresh records verdicts (including no-edge) and passes;
a fault fails loudly with no stale eval file left as fresh.
The eval scripts' standalone exit semantics are unchanged.

Evidence for the fix: runs 49261428585 and 49333640122
(2026-12-14) published to data/dossier-refresh and then
failed on personas_eval exit 1 ("no edge").
"""
import importlib.util
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_refresh = _load_module(
    "dossier_refresh_31_1", REPO_ROOT / "scripts" / "dossier_refresh.py")


def _output(tmp_path, content='{"ok": true}'):
    path = tmp_path / "eval-results.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    return path


def test_classifier_win_is_verdict(tmp_path):
    classification, _detail = _refresh._classify_eval(
        0, "win", _output(tmp_path))
    assert classification == "verdict"


def test_classifier_no_edge_is_verdict(tmp_path):
    classification, _detail = _refresh._classify_eval(
        1, "no edge", _output(tmp_path))
    assert classification == "verdict"


def test_classifier_no_verdict_line_is_fault(tmp_path):
    classification, detail = _refresh._classify_eval(
        1, "unknown", _output(tmp_path))
    assert classification == "fault"
    assert "no parseable verdict" in detail


def test_classifier_unparseable_verdict_is_fault(tmp_path):
    classification, _detail = _refresh._classify_eval(
        0, "something else", _output(tmp_path))
    assert classification == "fault"


def test_classifier_missing_output_is_fault(tmp_path):
    classification, detail = _refresh._classify_eval(
        0, "win", _output(tmp_path, content=None))
    assert classification == "fault"
    assert "missing" in detail


def test_classifier_unparseable_output_is_fault(tmp_path):
    classification, detail = _refresh._classify_eval(
        1, "no edge", _output(tmp_path, content='{"partial": '))
    assert classification == "fault"
    assert "does not parse" in detail


def test_classifier_exit_2_with_verdict_is_fault(tmp_path):
    classification, detail = _refresh._classify_eval(
        2, "win", _output(tmp_path))
    assert classification == "fault"
    assert "inconsistent" in detail


def test_classifier_exit_0_with_no_edge_is_fault(tmp_path):
    classification, _detail = _refresh._classify_eval(
        0, "no edge", _output(tmp_path))
    assert classification == "fault"


def test_classifier_exit_1_with_win_is_fault(tmp_path):
    classification, _detail = _refresh._classify_eval(
        1, "win", _output(tmp_path))
    assert classification == "fault"


def test_standalone_eval_exit_semantics_unchanged(tmp_path):
    """Run directly, the personas eval still exits 1 on
    NO EDGE: §31.1 changes the refresh's consumption of
    verdicts, not the evals' own exit codes. The emptied
    AAPL headlines yield a genuine NO EDGE verdict with a
    parseable output — a verdict, and the standalone exit
    code stays 1. (Emptying companyfacts instead crashes
    the dossier eval with no output: a fault under §31.1,
    pinned by the classifier tests above.)"""
    import copy
    examples = REPO_ROOT / "examples"
    headlines = json.loads(
        (examples / "headlines-aapl-2026-11-27.json")
        .read_text(encoding="utf-8"))
    headlines = copy.deepcopy(headlines)
    headlines["headlines"] = []
    broken = tmp_path / "headlines-aapl-empty.json"
    broken.write_text(json.dumps(headlines), encoding="utf-8")
    output = tmp_path / "personas-team-eval-results.json"
    code, verdict, _out = _refresh._run_eval(
        _refresh.PERSONAS_EVAL,
        ["--aapl-fixture",
         examples / "real-aapl-2026-11-27.json",
         "--asml-fixture", examples / "real-asml-2026-11-27.json",
         "--market-fixture",
         examples / "personas-team-inputs-2026-11-27.json",
         "--headlines-fixture", broken,
         "--headlines-asml-fixture",
         examples / "headlines-asml-2026-11-27.json",
         "--date", "2026-12-15",
         "--output", output])
    assert verdict == "no edge"
    assert code == 1
    classification, _detail = _refresh._classify_eval(
        code, verdict, output)
    assert classification == "verdict"


def test_noop_after_no_edge_recorded_run(tmp_path):
    """A recorded run whose verdicts include no-edge still
    no-ops on identical fingerprints (§31.1 step 4): the
    second run writes nothing."""
    import copy
    examples = REPO_ROOT / "examples"
    fixtures = {
        "aapl": examples / "real-aapl-2026-11-27.json",
        "asml": examples / "real-asml-2026-11-27.json",
        "market": examples / "personas-team-inputs-2026-11-27.json",
        "headlines_aapl": examples / "headlines-aapl-2026-11-27.json",
        "headlines_asml": examples / "headlines-asml-2026-11-27.json",
    }

    def fake_fetchers():
        def make(name):
            def fetch(requested_as_of, dated_dir):
                recording = json.loads(
                    fixtures[name].read_text(encoding="utf-8"))
                recording = copy.deepcopy(recording)
                recording["as_of"] = requested_as_of
                if name == "headlines_aapl":
                    # Genuine personas NO EDGE verdict (headline
                    # half), parseable output — not a crash.
                    recording["headlines"] = []
                out = dated_dir / _refresh.FILENAME[name].format(
                    as_of=requested_as_of)
                out.write_text(json.dumps(recording), encoding="utf-8")
                return recording
            return fetch
        return {name: make(name) for name in fixtures}

    out = tmp_path / "refresh"
    first = _refresh.run_refresh(out, as_of="2026-11-27",
                                 fetchers=fake_fetchers())
    assert first["action"] == "recorded"
    assert first["personas_eval"]["verdict"] == "no edge"
    dated = out / "2026-11-27"
    before = {str(p.relative_to(dated)): p.read_bytes()
              for p in sorted(dated.rglob("*")) if p.is_file()}
    second = _refresh.run_refresh(out, as_of="2026-11-27",
                                  fetchers=fake_fetchers())
    assert second["action"] == "no-op"
    assert second["personas_eval"]["verdict"] == "no edge"
    after = {str(p.relative_to(dated)): p.read_bytes()
             for p in sorted(dated.rglob("*")) if p.is_file()}
    assert after == before
