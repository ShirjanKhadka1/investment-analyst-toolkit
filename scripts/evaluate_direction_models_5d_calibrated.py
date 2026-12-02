"""Run the pre-registered calibrated 5-day direction-models evaluation (Round 12, PR 12.3).

Reads the protocol in docs/round-12-protocol.md §12.3 and runs
it, nothing else: SPY / AAPL / VT daily closes from the
committed fixture (``examples/direction-5d-2026-11-30.json`` —
the SAME fixture/window as 11.3: 499 closes/symbol,
2024-12-02..2026-11-27, 242 folds/symbol), expanding
walk-forward from 252 closes, the four 11.3 models with
expanding Platt calibration (fitted only on past walk-forward
folds, once >= 30 past folds exist — the 8.2 pattern), scored
by Brier (primary) and log score (secondary), calibrated vs
raw, out of sample, via the forecast harness's
``paired_bootstrap_ci`` (2000 resamples, seed 20261130).
Win condition: calibrated Brier beats raw Brier with the
bootstrap CI excluding zero. Beating raw is NOT beating the
coin flip: the calibrated-vs-coin-flip bar (Brier below 0.2500
with CI excluding zero AND a lower Brier on every symbol) is
reported separately, and the report says exactly which bar
each model clears: raw only, coin flip, or neither. Nothing
was tuned after seeing results: the calibration window (30
past folds) was fixed before the eval ran.

Stdlib only. No network: the fixture is read from disk. Exits
non-zero if the evaluation cannot be computed (missing fixture,
too few closes, no folds) — a missing evaluation is a failure,
not a "no edge". Prints the per-model tables in full and writes
``docs/direction-models-5d-calibrated-eval-results.json``.

Usage:
  python3 scripts/evaluate_direction_models_5d_calibrated.py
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
DEFAULT_OUTPUT = (ROOT / "docs"
                  / "direction-models-5d-calibrated-eval-results.json")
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
                closes, symbol, train_size=dm5.TRAIN_SIZE_5D,
                calibrate=True)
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
            "n_calibrated_folds": sum(
                1 for f in wf["folds"]
                if f["calibrated"][dm5.MODELS_5D[0]]),
            "up_rate_5d": (sum(outcomes) / len(outcomes)
                           if outcomes else None),
            "mean_brier_calibrated": {
                m: dm5.brier_score([f["probs"][m] for f in wf["folds"]],
                                   outcomes)
                for m in dm5.MODELS_5D
            },
            "mean_brier_raw": {
                m: dm5.brier_score([f["raw_probs"][m] for f in wf["folds"]],
                                   outcomes)
                for m in dm5.MODELS_5D
            },
            "mean_log_score_calibrated": {
                m: dm5.log_score([f["probs"][m] for f in wf["folds"]],
                                 outcomes)
                for m in dm5.MODELS_5D
            },
            "mean_log_score_raw": {
                m: dm5.log_score([f["raw_probs"][m] for f in wf["folds"]],
                                 outcomes)
                for m in dm5.MODELS_5D
            },
            "mean_brier_baselines": {
                b: dm5.brier_score([f["baselines"][b] for f in wf["folds"]],
                                   outcomes)
                for b in dm5.BASELINES_5D
            },
        })
    comparison = dm5.compare_calibrated_direction_models_5d(results)
    # Reliability bins for the calibrated probabilities, pooled
    # across symbols (diagnostic, never a verdict rule).
    pooled_cal = {m: [] for m in dm5.MODELS_5D}
    pooled_outcomes = []
    for wf in results:
        for fold in wf["folds"]:
            pooled_outcomes.append(fold["outcome"])
            for m in dm5.MODELS_5D:
                pooled_cal[m].append(fold["probs"][m])
    reliability = {
        m: [{"bin": [b["bin"][0], b["bin"][1]], "count": b["count"],
             "mean_probability": b["mean_probability"],
             "observed_up_rate": b["observed_up_rate"]}
            for b in dm5.reliability_bins(pooled_cal[m], pooled_outcomes)]
        for m in dm5.MODELS_5D
    }
    out = {
        "protocol": "docs/round-12-protocol.md",
        "protocol_section": "12.3",
        "run_date": run_date,
        "fixture": str(fixture_path),
        "fixture_run_date": fixture.get("run_date"),
        "symbols": list(SYMBOLS),
        "range": fixture.get("range"),
        "train_size": dm5.TRAIN_SIZE_5D,
        "horizon_days": dm5.HORIZON_5D,
        "calibration": {
            "method": "expanding Platt (logistic) calibration, "
                      "fitted only on past walk-forward folds",
            "min_past_folds": dm5.CALIBRATION_MIN_FOLDS_5D,
            "bootstrap_resamples":
                dm5.CALIBRATED_BOOTSTRAP_RESAMPLES_5D,
            "bootstrap_seed": dm5.CALIBRATED_BOOTSTRAP_SEED_5D,
            "comparison": "toolkit.forecast_harness."
                          "paired_bootstrap_ci",
        },
        "evaluated_entries": list(dm5.MODELS_5D),
        "per_symbol": per_symbol,
        "pooled": {
            "n_folds": comparison["n_folds"],
            "n_symbols": comparison["n_symbols"],
            "n_calibrated_folds": comparison["n_calibrated_folds"],
            "models": {
                model: {
                    "mean_brier_calibrated":
                        m["mean_brier_calibrated"],
                    "mean_brier_raw": m["mean_brier_raw"],
                    "mean_log_score_calibrated":
                        m["mean_log_score_calibrated"],
                    "mean_log_score_raw": m["mean_log_score_raw"],
                    "mean_brier_diff": m["mean_brier_diff"],
                    "ci_95": list(m["ci_95"]),
                    "beats_raw": m["beats_raw"],
                    "vs_coin_flip": {
                        "coin_flip_brier":
                            m["vs_coin_flip"]["coin_flip_brier"],
                        "mean_brier_diff":
                            m["vs_coin_flip"]["mean_brier_diff"],
                        "ci_95": list(
                            m["vs_coin_flip"]["ci_95"]),
                        "per_symbol_brier_calibrated":
                            m["vs_coin_flip"]
                            ["per_symbol_brier_calibrated"],
                        "per_symbol_beats_coin_flip":
                            m["vs_coin_flip"]
                            ["per_symbol_beats_coin_flip"],
                        "beats_coin_flip":
                            m["vs_coin_flip"]["beats_coin_flip"],
                    },
                    "per_symbol_brier_calibrated":
                        m["per_symbol_brier_calibrated"],
                    "per_symbol_brier_raw":
                        m["per_symbol_brier_raw"],
                    "bar_cleared": m["bar_cleared"],
                    "calibrated_only": (
                        None if m["calibrated_only"] is None else {
                            "n_folds":
                                m["calibrated_only"]["n_folds"],
                            "mean_brier_calibrated":
                                m["calibrated_only"]
                                ["mean_brier_calibrated"],
                            "mean_brier_raw":
                                m["calibrated_only"]["mean_brier_raw"],
                            "mean_log_score_calibrated":
                                m["calibrated_only"]
                                ["mean_log_score_calibrated"],
                            "mean_log_score_raw":
                                m["calibrated_only"]
                                ["mean_log_score_raw"],
                            "mean_brier_diff":
                                m["calibrated_only"]
                                ["mean_brier_diff"],
                            "ci_95": list(
                                m["calibrated_only"]["ci_95"]),
                            "beats_raw":
                                m["calibrated_only"]["beats_raw"],
                        }),
                }
                for model, m in comparison["models"].items()
            },
        },
        "reliability_bins": reliability,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")

    print(f"Round 12.3 calibrated direction-models (5-day) eval "
          f"— {run_date}")
    print(f"fixture: {fixture_path} "
          f"(run date {fixture.get('run_date')})")
    for row in per_symbol:
        print(f"\n[{row['symbol']}] {row['n_closes']} closes "
              f"{row['first_date']}..{row['last_date']}, "
              f"{row['n_test']} folds "
              f"({row['n_calibrated_folds']} calibrated), "
              f"5-day up-rate {row['up_rate_5d']:.4f}")
        for m in dm5.MODELS_5D:
            print(f"  {m}: Brier cal "
                  f"{row['mean_brier_calibrated'][m]:.4f} vs raw "
                  f"{row['mean_brier_raw'][m]:.4f}, log cal "
                  f"{row['mean_log_score_calibrated'][m]:.4f} vs raw "
                  f"{row['mean_log_score_raw'][m]:.4f}")
        for b in dm5.BASELINES_5D:
            print(f"  baseline {b}: "
                  f"Brier {row['mean_brier_baselines'][b]:.4f}")
    print(f"\n[pooled] {comparison['n_folds']} folds, "
          f"{comparison['n_symbols']} symbols, "
          f"{comparison['n_calibrated_folds']} calibrated folds")
    for model, m in comparison["models"].items():
        print(f"  {model}: Brier cal {m['mean_brier_calibrated']:.4f} "
              f"vs raw {m['mean_brier_raw']:.4f}, "
              f"diff {m['mean_brier_diff']:+.4f} "
              f"CI [{m['ci_95'][0]:+.4f}, {m['ci_95'][1]:+.4f}] "
              f"-> {'beats raw' if m['beats_raw'] else 'does not beat raw'}; "
              f"vs coin flip diff "
              f"{m['vs_coin_flip']['mean_brier_diff']:+.4f} "
              f"CI [{m['vs_coin_flip']['ci_95'][0]:+.4f}, "
              f"{m['vs_coin_flip']['ci_95'][1]:+.4f}] "
              f"per-symbol beats "
              f"{m['vs_coin_flip']['per_symbol_beats_coin_flip']} "
              f"-> bar cleared: {m['bar_cleared']}")
    print("\nVERDICT: "
          + ", ".join(f"{m}={comparison['models'][m]['bar_cleared']}"
                      for m in dm5.MODELS_5D))
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
