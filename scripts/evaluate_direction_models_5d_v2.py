"""Run the pre-registered 5-day direction-models v2 evaluation (Round 13, PR 13.1).

Reads the protocol in docs/round-13-protocol.md §13.1 and runs
it, nothing else: SPY / AAPL / VT daily closes from the
committed 4-year fixture (``examples/direction-5d-4y-2026-12-03.json``
— Yahoo 4y, 1001 closes/symbol, 2022-12-05..2026-12-01, as_of
2026-12-03), expanding walk-forward from 252 closes, the four
11.3 models re-run on F5 plus the three new F8 entries (knn15,
adaboost_stumps, ensemble_mean), raw + expanding-Platt-calibrated
(the 8.2 pattern: Platt fitted only on past walk-forward folds,
once >= 30 past folds exist), scored by Brier (primary) and log
score (secondary) via the forecast harness's
``paired_bootstrap_ci`` (2000 resamples, seed 20261130).
Win condition (primary): a NEW model beats the coin flip
(0.2500) out-of-sample on the full extended window with the
paired-bootstrap CI excluding zero AND beats the coin flip on
every symbol — both conditions, or the verdict is "no edge".
The secondary bar (beat 12.3's gaussian_nb calibrated 0.2407 on
the overlapping 11.3 window, 2024-12-02..2026-11-27) is
reported, never presented as the win. The 11.3-window subset is
a comparability slice: its folds train on the expanding 4y
history, so they are not the 11.3 folds. Nothing was tuned
after seeing results: the feature sets, the model
hyperparameters and the win condition were fixed before the
eval ran.

Stdlib only. No network: the fixture is read from disk. Exits
non-zero if the evaluation cannot be computed (missing fixture,
fewer than 950 closes per symbol, no folds) — a missing
evaluation is a failure, not a "no edge". Prints the per-model
tables in full and writes
``docs/direction-models-5d-v2-eval-results.json``.

Usage:
  python3 scripts/evaluate_direction_models_5d_v2.py
      [--fixture PATH] [--date YYYY-MM-DD] [--output PATH]
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import direction_models_5d as dm5
from toolkit.forecast_harness import paired_bootstrap_ci

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FIXTURE = ROOT / "examples" / "direction-5d-4y-2026-12-03.json"
DEFAULT_OUTPUT = (ROOT / "docs"
                  / "direction-models-5d-v2-eval-results.json")
SYMBOLS = ("SPY", "AAPL", "VT")
MIN_CLOSES_5D_V2 = 950
# The 11.3 window, as a comparability slice on the 4y fixture.
WINDOW_11_3_START = "2024-12-02"
WINDOW_11_3_END = "2026-11-27"
# 12.3's best calibrated entry on the 11.3 window (report only).
SECONDARY_BAR_12_3 = 0.2407


def _subset_stats(folds, models, resamples, seed):
    """Pooled + per-symbol Brier on a fold subset, vs the coin flip.

    ``folds`` is a list of (symbol, fold) pairs. Returns the
    pooled Brier (issued and raw) per model, the per-symbol
    issued Brier per model, and — for the new models — the
    paired-bootstrap CI on (issued − coin flip) pooled.
    """
    out = {"n_folds": len(folds), "models": {}}
    for model in models:
        probs = [f["probs"][model] for _s, f in folds]
        raw = [f["raw_probs"][model] for _s, f in folds]
        outs = [f["outcome"] for _s, f in folds]
        coin = [f["baselines"]["coin_flip"] for _s, f in folds]
        per_symbol = {}
        for symbol in SYMBOLS:
            sym = [(f["probs"][model], f["outcome"])
                   for s, f in folds if s == symbol]
            if sym:
                per_symbol[symbol] = dm5.brier_score(
                    [p for p, _o in sym], [o for _p, o in sym])
        entry = {
            "mean_brier": dm5.brier_score(probs, outs),
            "mean_brier_raw": dm5.brier_score(raw, outs),
            "mean_log_score": dm5.log_score(probs, outs),
            "mean_log_score_raw": dm5.log_score(raw, outs),
            "per_symbol_brier": per_symbol,
        }
        if model in dm5.NEW_MODELS_5D_V2:
            diffs = [(p - o) ** 2 - (c - o) ** 2
                     for p, c, o in zip(probs, coin, outs)]
            mean_diff = sum(diffs) / len(diffs) if diffs else 0.0
            lo, hi = paired_bootstrap_ci(diffs, resamples=resamples,
                                         seed=seed)
            entry["vs_coin_flip"] = {
                "mean_brier_diff": mean_diff,
                "ci_95": [lo, hi],
                "per_symbol_beats_coin_flip": {
                    s: bool(b < 0.25) for s, b in per_symbol.items()},
                "beats_coin_flip": bool(
                    entry["mean_brier"] < 0.25 and mean_diff < 0
                    and hi < 0
                    and all(b < 0.25 for b in per_symbol.values())),
            }
        out["models"][model] = entry
    return out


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
    window_folds = []  # (symbol, fold) pairs in the 11.3 window
    for symbol in SYMBOLS:
        record = fixture["series"].get(symbol)
        if record is None:
            print(f"FAIL: fixture has no series for {symbol}",
                  file=sys.stderr)
            return 2
        pairs = record["pairs"]
        closes = [float(close) for _date, close in pairs]
        if len(closes) < MIN_CLOSES_5D_V2:
            print(f"FAIL: {symbol}: {len(closes)} closes, need "
                  f">= {MIN_CLOSES_5D_V2} (protocol §13.1: report "
                  "the shortfall and stop — no padding, no "
                  "substitution)", file=sys.stderr)
            return 2
        dates = [d for d, _c in pairs]
        try:
            wf = dm5.walk_forward_direction_5d_v2(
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
                if f["calibrated"][dm5.MODELS_5D_V2[0]]),
            "up_rate_5d": (sum(outcomes) / len(outcomes)
                           if outcomes else None),
            "mean_brier_calibrated": {
                m: dm5.brier_score([f["probs"][m] for f in wf["folds"]],
                                   outcomes)
                for m in dm5.MODELS_5D_V2
            },
            "mean_brier_raw": {
                m: dm5.brier_score([f["raw_probs"][m] for f in wf["folds"]],
                                   outcomes)
                for m in dm5.MODELS_5D_V2
            },
            "mean_log_score_calibrated": {
                m: dm5.log_score([f["probs"][m] for f in wf["folds"]],
                                 outcomes)
                for m in dm5.MODELS_5D_V2
            },
            "mean_log_score_raw": {
                m: dm5.log_score([f["raw_probs"][m] for f in wf["folds"]],
                                 outcomes)
                for m in dm5.MODELS_5D_V2
            },
            "mean_brier_baselines": {
                b: dm5.brier_score([f["baselines"][b] for f in wf["folds"]],
                                   outcomes)
                for b in dm5.BASELINES_5D
            },
        })
        for fold in wf["folds"]:
            origin_date = dates[fold["origin"]]
            if WINDOW_11_3_START <= origin_date <= WINDOW_11_3_END:
                window_folds.append((symbol, fold))
    comparison = dm5.compare_direction_models_5d_v2(results)
    window = _subset_stats(window_folds, dm5.MODELS_5D_V2,
                           dm5.BOOTSTRAP_RESAMPLES_5D,
                           dm5.BOOTSTRAP_SEED_5D)
    # Reliability bins for the issued (calibrated) probabilities,
    # pooled across symbols (diagnostic, never a verdict rule).
    # Computed for every entry; the model card shows the bins for
    # any model clearing a bar.
    pooled_cal = {m: [] for m in dm5.MODELS_5D_V2}
    pooled_outcomes = []
    for wf in results:
        for fold in wf["folds"]:
            pooled_outcomes.append(fold["outcome"])
            for m in dm5.MODELS_5D_V2:
                pooled_cal[m].append(fold["probs"][m])
    reliability = {
        m: [{"bin": [b["bin"][0], b["bin"][1]], "count": b["count"],
             "mean_probability": b["mean_probability"],
             "observed_up_rate": b["observed_up_rate"]}
            for b in dm5.reliability_bins(pooled_cal[m], pooled_outcomes)]
        for m in dm5.MODELS_5D_V2
    }
    new_verdicts = {m: comparison["models"][m]["bar_cleared"]
                    for m in dm5.NEW_MODELS_5D_V2}
    verdict = ("EDGE" if any(v == "coin_flip"
                             for v in new_verdicts.values())
               else "NO EDGE")
    out = {
        "protocol": "docs/round-13-protocol.md",
        "protocol_section": "13.1",
        "run_date": run_date,
        "fixture": str(fixture_path),
        "fixture_run_date": fixture.get("run_date"),
        "fixture_as_of": fixture.get("as_of"),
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
        "evaluated_entries": list(dm5.MODELS_5D_V2),
        "feature_sets": {"F5": list(dm5.FEATURE_NAMES_5D),
                         "F8": list(dm5.FEATURE_NAMES_5D_F8)},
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
                    "is_new": m["is_new"],
                    "calibrated_only": (
                        None if m["calibrated_only"] is None else {
                            "n_folds":
                                m["calibrated_only"]["n_folds"],
                            "mean_brier_calibrated":
                                m["calibrated_only"]
                                ["mean_brier_calibrated"],
                            "mean_brier_raw":
                                m["calibrated_only"]
                                ["mean_brier_raw"],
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
        "window_11_3_subset": {
            "window": [WINDOW_11_3_START, WINDOW_11_3_END],
            "note": "Comparability slice only: folds whose origin "
                    "date falls in the 11.3 window. They train on "
                    "the expanding 4y history, so they are NOT the "
                    "11.3 folds. The verdict is on the full "
                    "extended window.",
            "n_folds": window["n_folds"],
            "models": window["models"],
            "secondary_bar_12_3_gaussian_nb_calibrated":
                SECONDARY_BAR_12_3,
            "secondary_bar_beaten_by": [
                m for m in dm5.MODELS_5D_V2
                if window["models"][m]["mean_brier"]
                < SECONDARY_BAR_12_3],
        },
        "reliability_bins": reliability,
        "verdict": verdict,
        "new_model_bars": new_verdicts,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")

    print(f"Round 13.1 direction-models v2 (5-day) eval — {run_date}")
    print(f"fixture: {fixture_path} "
          f"(run date {fixture.get('run_date')}, "
          f"as_of {fixture.get('as_of')})")
    for row in per_symbol:
        print(f"\n[{row['symbol']}] {row['n_closes']} closes "
              f"{row['first_date']}..{row['last_date']}, "
              f"{row['n_test']} folds "
              f"({row['n_calibrated_folds']} calibrated), "
              f"5-day up-rate {row['up_rate_5d']:.4f}")
        for m in dm5.MODELS_5D_V2:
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
    print(f"\n[11.3-window subset {WINDOW_11_3_START}..{WINDOW_11_3_END}] "
          f"{window['n_folds']} folds")
    for model, m in window["models"].items():
        print(f"  {model}: Brier cal {m['mean_brier']:.4f} vs raw "
              f"{m['mean_brier_raw']:.4f}, per-symbol cal "
              f"{m['per_symbol_brier']}")
    print(f"  secondary bar (12.3 gaussian_nb cal 0.2407) beaten by: "
          f"{out['window_11_3_subset']['secondary_bar_beaten_by'] or 'none'}")
    print(f"\nVERDICT: {verdict} "
          f"(new models: "
          + ", ".join(f"{m}={new_verdicts[m]}"
                      for m in dm5.NEW_MODELS_5D_V2) + ")")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
