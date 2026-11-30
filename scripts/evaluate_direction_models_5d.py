"""Run the pre-registered 5-day direction-models evaluation (Round 11, PR 11.3).

Reads the protocol in docs/direction-models-5d-eval-protocol.md and
runs it, nothing else: SPY / AAPL / VT daily closes from the
committed fixture (``examples/direction-5d-2026-11-30.json``,
Yahoo 2y, fetched once at the Round 11 run date), expanding
walk-forward from 252 closes, four probabilistic 5-day-ahead
direction models (logistic gradient-descent, Gaussian naive
Bayes, fixed-weight score, regime-conditioned logistic),
scored by Brier (primary) and log score (secondary) against the
coin-flip, base-rate and pre-registered direction-rule
baselines, verdict by the protocol decision rule (pooled mean
Brier lower AND the 95% paired-bootstrap CI entirely below zero,
2000 resamples, seed 20261130 — AND the per-symbol check AND the
accuracy check; "edge" only when a model beats ALL THREE
baselines, else "no edge"). Reliability bins are reported as
diagnostics, never as verdict rules.

Stdlib only. No network: the fixture is read from disk. Exits
non-zero if the evaluation cannot be computed (missing fixture,
too few closes, no folds) — a missing evaluation is a failure,
not a "no edge". Prints the per-model tables in full and writes
``docs/direction-models-5d-eval-results.json``.

Usage:
  python3 scripts/evaluate_direction_models_5d.py
      [--fixture PATH] [--date YYYY-MM-DD] [--output PATH]
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import direction_models_5d as dm5

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FIXTURE = ROOT / "examples" / "direction-5d-2026-11-30.json"
DEFAULT_OUTPUT = ROOT / "docs" / "direction-models-5d-eval-results.json"
SYMBOLS = ("SPY", "AAPL", "VT")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", default=None,
                        help="input fixture path")
    parser.add_argument("--date", default=None,
                        help="run date YYYY-MM-DD (default: today UTC)")
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    args = parser.parse_args(argv)
    fixture_path = Path(args.fixture) if args.fixture else DEFAULT_FIXTURE
    run_date = args.date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    output = Path(args.output) if args.output else DEFAULT_OUTPUT

    if not fixture_path.exists():
        print(f"FAIL: fixture missing: {fixture_path}", file=sys.stderr)
        return 2
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    results = []
    per_symbol = []
    for symbol in SYMBOLS:
        record = fixture["series"].get(symbol)
        if record is None:
            print(f"FAIL: fixture has no series for {symbol}",
                  file=sys.stderr)
            return 2
        pairs = record["pairs"]
        closes = [float(close) for _date, close in pairs]
        try:
            wf = dm5.walk_forward_direction_5d(
                closes, symbol, train_size=dm5.TRAIN_SIZE_5D)
        except ValueError as exc:
            print(f"FAIL: {symbol}: {exc}", file=sys.stderr)
            return 2
        if wf["n_test"] == 0:
            print(f"FAIL: {symbol}: no walk-forward folds",
                  file=sys.stderr)
            return 2
        results.append(wf)
        outcomes = [f["outcome"] for f in wf["folds"]]
        per_symbol.append({
            "symbol": symbol,
            "n_closes": len(closes),
            "first_date": pairs[0][0],
            "last_date": pairs[-1][0],
            "n_test": wf["n_test"],
            "up_rate_5d": (sum(outcomes) / len(outcomes)
                           if outcomes else None),
            "mean_brier": {
                m: dm5.brier_score([f["probs"][m] for f in wf["folds"]],
                                   outcomes)
                for m in dm5.MODELS_5D
            },
            "mean_brier_baselines": {
                b: dm5.brier_score([f["baselines"][b] for f in wf["folds"]],
                                   outcomes)
                for b in dm5.BASELINES_5D
            },
            "accuracy_at_0.5": {
                m: sum(1.0 if (f["probs"][m] > 0.5) == (f["outcome"] == 1)
                       else 0.0 for f in wf["folds"]) / len(wf["folds"])
                for m in dm5.MODELS_5D
            },
            "n_high_regime_folds": sum(
                1 for f in wf["folds"] if f["regime"] == "high"),
        })
    comparison = dm5.compare_direction_models_5d(results)
    # Reliability bins per model, pooled across symbols.
    pooled_probs = {m: [] for m in dm5.MODELS_5D}
    pooled_outcomes = []
    for wf in results:
        for fold in wf["folds"]:
            pooled_outcomes.append(fold["outcome"])
            for m in dm5.MODELS_5D:
                pooled_probs[m].append(fold["probs"][m])
    reliability = {
        m: [{"bin": [b["bin"][0], b["bin"][1]], "count": b["count"],
             "mean_probability": b["mean_probability"],
             "observed_up_rate": b["observed_up_rate"]}
            for b in dm5.reliability_bins(pooled_probs[m], pooled_outcomes)]
        for m in dm5.MODELS_5D
    }
    out = {
        "protocol": "docs/direction-models-5d-eval-protocol.md",
        "run_date": run_date,
        "fixture": str(fixture_path),
        "fixture_run_date": fixture.get("run_date"),
        "symbols": list(SYMBOLS),
        "range": fixture.get("range"),
        "train_size": dm5.TRAIN_SIZE_5D,
        "horizon_days": dm5.HORIZON_5D,
        "evaluated_entries": list(dm5.MODELS_5D),
        "per_symbol": per_symbol,
        "pooled": {
            "n_folds": comparison["n_folds"],
            "n_symbols": comparison["n_symbols"],
            "models": {
                model: {
                    "mean_brier": m["mean_brier"],
                    "mean_log_score": m["mean_log_score"],
                    "accuracy_at_0.5": m["accuracy_at_0.5"],
                    "pooled_up_rate": m["pooled_up_rate"],
                    "accuracy_check_passes": m["accuracy_check_passes"],
                    "verdict": m["verdict"],
                    "per_baseline": {
                        b: {
                            "baseline_brier": pb["baseline_brier"],
                            "mean_brier_diff": pb["mean_brier_diff"],
                            "ci_95": list(pb["ci_95"]),
                            "per_symbol_beats": pb["per_symbol_beats"],
                            "beats_baseline": pb["beats_baseline"],
                        }
                        for b, pb in m["per_baseline"].items()
                    },
                }
                for model, m in comparison["models"].items()
            },
            "regime_conditioning": {
                "mean_brier_diff_vs_plain_logistic":
                    comparison["regime_conditioning"]
                    ["mean_brier_diff_vs_plain_logistic"],
                "ci_95": list(comparison["regime_conditioning"]["ci_95"]),
                "verdict": comparison["regime_conditioning"]["verdict"],
            },
        },
        "reliability_bins": reliability,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")

    print(f"Round 11.3 direction-models (5-day) eval — {run_date}")
    print(f"fixture: {fixture_path} "
          f"(run date {fixture.get('run_date')})")
    for row in per_symbol:
        print(f"\n[{row['symbol']}] {row['n_closes']} closes "
              f"{row['first_date']}..{row['last_date']}, "
              f"{row['n_test']} folds, 5-day up-rate "
              f"{row['up_rate_5d']:.4f}, "
              f"high-regime folds {row['n_high_regime_folds']}")
        for m in dm5.MODELS_5D:
            print(f"  {m}: Brier {row['mean_brier'][m]:.4f}, "
                  f"accuracy {row['accuracy_at_0.5'][m]:.4f}")
        for b in dm5.BASELINES_5D:
            print(f"  baseline {b}: "
                  f"Brier {row['mean_brier_baselines'][b]:.4f}")
    print(f"\n[pooled] {comparison['n_folds']} folds, "
          f"{comparison['n_symbols']} symbols")
    for model, m in comparison["models"].items():
        print(f"  {model}: Brier {m['mean_brier']:.4f}, "
              f"log score {m['mean_log_score']:.4f}, "
              f"accuracy {m['accuracy_at_0.5']:.4f} "
              f"(up-rate {m['pooled_up_rate']:.4f}, accuracy check "
              f"{'PASS' if m['accuracy_check_passes'] else 'FAIL'}) "
              f"-> {m['verdict'].upper()}")
        for b, pb in m["per_baseline"].items():
            print(f"    vs {b}: diff {pb['mean_brier_diff']:+.4f} "
                  f"CI [{pb['ci_95'][0]:+.4f}, {pb['ci_95'][1]:+.4f}] "
                  f"per-symbol beats {pb['per_symbol_beats']} "
                  f"-> {'beats' if pb['beats_baseline'] else 'does not beat'}")
    reg = comparison["regime_conditioning"]
    print(f"  [regime conditioning] logistic_regime vs logistic_gd: "
          f"diff {reg['mean_brier_diff_vs_plain_logistic']:+.4f} "
          f"CI [{reg['ci_95'][0]:+.4f}, {reg['ci_95'][1]:+.4f}] "
          f"-> {reg['verdict'].upper()}")
    print(f"\nVERDICT: "
          f"{'EDGE' if any(m['verdict'] == 'edge' for m in comparison['models'].values()) else 'NO EDGE'} "
          f"(per model: "
          + ", ".join(f"{m}={comparison['models'][m]['verdict']}"
                      for m in dm5.MODELS_5D) + ")")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
