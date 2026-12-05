"""Generate docs/CAPABILITY-MATRIX.md from the repo table below.

Stdlib only. The table is the source of truth: one row per headline
capability of each of the 15 reference repos torn down on 2026-11-07
(see ~/workspace/github-repos/ops/teardown/*.md — the teardown files
are the evidence for the reference side; this repo's code is the
evidence for our side). The doc is GENERATED — edit this script, not
the doc. ``scripts/qa.py`` runs this script with ``--check`` and fails
if the doc is stale (regenerating produces a diff).

Status meanings (world-market side first; NEPSE-only items say so):
- implemented: a tested function in this repo does it. Every such row
  links the test file that proves it.
- partial: part of it exists here (or in a named satellite repo) and
  part does not. The evidence column says which part is which.
- not planned: deliberately out of scope. The evidence column gives
  the reason — usually a programme rule (research-only, no execution,
  no credentials, stdlib-only, model-light).

Real-data evaluated column: "yes" means the capability was evaluated
on real (non-synthetic) market data, with the run date and the model
card that evidences it (see REAL_DATA below). Everything else is
"no": synthetic-only evaluations and rows proven by unit tests alone.
"no (fixtures only)" is the explicit form for rows demonstrated on
fixture/synthetic data only (see the "fixtures" sentinel in
REAL_DATA): a fixture-driven prototype, not a real-data evaluation.

Counts in the doc are computed from this table, never typed.

Usage:
  python3 scripts/generate_capability_matrix.py [--root REPO_ROOT]
  python3 scripts/generate_capability_matrix.py --check [--root ...]
Exit 0 when the doc is written (or, with --check, when it is fresh);
exit 1 with --check when regenerating would change the doc.
"""

import argparse
import difflib
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs" / "CAPABILITY-MATRIX.md"

# (repo, licence, rows) — rows: (capability, status, evidence, test path)
# Test paths are relative to the repo root; "" means no test (only for
# "not planned" rows and for partial rows whose work lives outside this
# repo).
REPOS = [
    ("agency-agents",
     "msitarzewski/agency-agents", "MIT",
     [
         (("Specialist agent persona library (283 prompts; finance "
          "slice: DCF/comps, bear-case discipline)"),
          "partial",
          ("Finance agent prompts live in finance-research-agents, not "
          "this repo; this repo ships the deterministic rules-mode "
          "fallback those agents can run without an LLM."),
          "tests/test_rules_mode.py"),
         ("Runbooks + phase playbooks (multi-agent workflow)",
          "partial",
          ("Runbooks live in finance-research-agents; this repo has no "
          "runbook runner."),
          ""),
         (("Multi-tool converter/installer (one prompt set, many agent "
          "tools)"),
          "not planned",
          ("The toolkit is a Python package, not a prompt installer for "
          "other agent tools."),
          ""),
     ]),
    ("augur",
     "BruceLanLan/augur", "MIT",
     [
         (("Point-in-time evidence store (business / availability / "
          "fetch time per fact)"),
          "implemented",
          ("toolkit/pit_store.py: a query as of a date sees only "
          "records published by that date."),
          "tests/test_pit_store.py"),
         (("Tamper-evident run bundles + change ledger (what changed "
          "since the last run)"),
          "implemented",
          ("toolkit/decision_log.py logs every call before its outcome "
          "as a hash-chained append-only row (prev_hash per row); "
          "scripts/track_record_daily.py refuses to publish unless "
          "the remote rows are byte-identical and the diff has only "
          "additions; scripts/verify_track_record.py walks the "
          "branch history and fails if any commit changed an earlier "
          "row; toolkit/track_record.py settles it; reflections are "
          "append-only. The chain is tamper-evident: it makes a "
          "rewrite visible, it does not prevent one — the repo owner "
          "could still rewrite the branch, and the public git history "
          "plus the verifier is what exposes a changed earlier row."),
          "tests/test_decision_log.py"),
         (("Missing-data abstention (mark missing, never silent "
          "zero-fill)"),
          "implemented",
          ("toolkit/connectors.py and toolkit/free_data.py record every "
          "failed source in `tried`; a total failure lists every "
          "attempt."),
          "tests/test_connectors.py"),
         (("Multi-master persona consensus (18 investing masters, "
          "weighted)"),
          "not planned",
          ("Uncalibrated persona scores are not evidence; presenting a "
          "consensus score would break the no-fake-numbers rule."),
          ""),
     ]),
    ("day-trader-skill",
     "Jakeschincariol/day-trader-skill", "MIT",
     [
         ("Time Machine (seeded Monte-Carlo + historical replay)",
          "implemented",
          "toolkit/timemachine.py, daily bars, NEPSE-style CSVs.",
          "tests/test_timemachine.py"),
         ("Scanner rule table + named setups",
          "implemented",
          ("Multi-symbol universe scan in toolkit/screener.py reuses "
           "the five named setups in toolkit/terminal.py "
           "(evaluate_setups) over a caller-supplied universe."),
          "tests/test_screener.py"),
         ("Exit plan before entry + R arithmetic + risk gate",
          "implemented",
          "toolkit/position_plan.py.",
          "tests/test_position_plan.py"),
         ("Budget sizing (min-of-limits, one config)",
          "implemented",
          "toolkit/position_plan.py (DEFAULT_RESEARCH_CONFIG).",
          "tests/test_position_plan.py"),
         ("Broker order execution (Alpaca/IBKR)",
          "not planned",
          "Research only: no order execution, ever.",
          ""),
     ]),
    ("eigenledger",
     "santoshlite/EigenLedger", "Apache-2.0",
     [
         (("Portfolio optimisation (efficient frontier, HRP, "
          "Black-Litterman)"),
          "partial",
          ("Mean-variance, HRP and max-diversification are implemented "
          "(toolkit/quant.py, toolkit/portfolio.py); Black-Litterman "
          "is not."),
          "tests/test_quant.py"),
         ("Performance / risk tear sheets",
          "implemented",
          "toolkit/performance.py + toolkit/quant.py risk_summary.",
          "tests/test_phase4_engines.py"),
         ("PDF report generation",
          "partial",
          ("toolkit/report.py produces one-page HTML reports; no PDF "
          "output exists."),
          "tests/test_report.py"),
         ("Single friendly entry point over specialist libraries",
          "implemented",
          "toolkit/quant.py portfolio_analysis().",
          "tests/test_quant.py"),
     ]),
    ("finceptterminal",
     "Fincept-Corporation/FinceptTerminal", "AGPL-3.0 (ideas only)",
     [
         ("Indicator library + canonical defaults table",
          "implemented",
          ("toolkit/indicators.py (formulas reimplemented from the "
          "standard definitions; defaults follow Fincept's table)."),
          "tests/test_indicators.py"),
         ("DCF / valuation pipeline",
          "implemented",
          "toolkit/valuation.py + toolkit/quant.py DCF.",
          "tests/test_quant.py"),
         ("Risk sheet (Sharpe/Sortino/drawdown/MC VaR)",
          "implemented",
          "toolkit/performance.py, toolkit/montecarlo.py.",
          "tests/test_phase4_engines.py"),
         ("Parameterised screener criteria + audit log",
          "implemented",
          ("toolkit/screener.py: validated criteria spec (setups, "
           "min_price, lookback, min_volume, as_of) plus a JSONL "
           "audit log recording symbol, setup, criteria, as-of date "
           "and match for every scan; point-in-time clean."),
          "tests/test_screener.py"),
        ("User-defined rule expressions",
          "partial",
          ("The screener accepts caller-supplied criteria VALUES "
           "(setups, min_price, lookback, min_volume, as_of) but NOT "
           "new rule types or new setup names: unknown keys and "
           "unknown setups are refused loudly. No user-defined rule "
           "expression language exists."),
          "tests/test_screener.py"),
         ("Connector catalogue (201 connectors)",
          "partial",
          ("toolkit/connectors.py fallback chain + toolkit/free_data.py "
          "exist; Round 7.1 added Yahoo per-bar volume (BarsConnector, "
          "fetch_prices_with_volumes) and an opt-in Stooq source "
          "(include_stooq=True; probe staged, not deployed; live chain "
          "stays Yahoo-only until it passes). The catalogue JSON itself "
          "is still deferred (see README)."),
          "tests/test_connectors.py"),
         ("Live brokerage / algo-trading execution",
          "not planned",
          "Research only: no order execution, no auto-trading.",
          ""),
     ]),
    ("finquant",
     "fmilthaler/FinQuant", "MIT",
     [
         ("Portfolio container (prices + returns + optimisation)",
          "implemented",
          ("toolkit/portfolio.py + toolkit/quant.py "
          "portfolio_analysis()."),
          "tests/test_quant.py"),
         ("Efficient-frontier + Monte-Carlo optimisation",
          "implemented",
          ("toolkit/portfolio.py efficient_frontier; "
          "toolkit/montecarlo.py."),
          "tests/test_phase4_engines.py"),
         ("Moving-average bands / Bollinger Bands",
          "implemented",
          "toolkit/indicators.py.",
          "tests/test_indicators.py"),
         ("yfinance / Quandl fetch paths",
          "not planned",
          ("Fetch paths that depend on third-party APIs break (see the "
          "reference repo's own issue #136); this repo is CSV-first "
          "plus keyless sources."),
          ""),
     ]),
    ("maybe",
     "maybe-finance/maybe", "AGPL-3.0 (ideas only)",
     [
         ("Net-worth / balance-sheet model",
          "not planned",
          ("Personal-finance app scope: this toolkit is research-only "
          "and never holds bank or brokerage credentials."),
          ""),
         ("Budget + category model",
          "not planned",
          "Same reason as above.",
          ""),
         ("Bank / brokerage import pipeline",
          "not planned",
          ("Same reason as above; no credentials in the research "
          "programme."),
          ""),
     ]),
    ("multi-agent-market-research",
     "Intelica/multi-agent-market-research", "No licence (ideas only)",
     [
         (("Sequential specialist crew (research -> use cases -> "
          "resources)"),
          "partial",
          ("toolkit/rules_mode.py gives deterministic per-agent "
          "outputs; the crew itself lives in finance-research-agents."),
          "tests/test_rules_mode.py"),
         ("Structured JSON handoffs between agents",
          "partial",
          ("This repo: toolkit/llm_providers.py schema-validated JSON "
          "outputs (PR A). Agent-side handoff schemas live in "
          "finance-research-agents."),
          "tests/test_llm_providers.py"),
         ("Streamlit UI + PDF export",
          "not planned",
          ("No Streamlit UI and no PDF export in this repo. Round U "
           "added a different surface instead: a static self-contained "
           "HTML workspace UI rendered from events.jsonl "
           "(toolkit/workspace_ui.py, fixture-driven prototype, never a "
           "live agent run)."),
          ""),
     ]),
    ("openbb",
     "OpenBB/OpenBB", "Apache-2.0",
     [
         (("Provider contract (one standard model per endpoint; core "
          "never touches vendor APIs)"),
          "partial",
          ("toolkit/connectors.py returns standardised series through "
          "one chain; per-endpoint models are not yet defined and the "
          "catalogue JSON is deferred."),
          "tests/test_connectors.py"),
         ("Standardised output models",
          "partial",
          ("toolkit/free_data.py series carry source, retrieval time, "
          "last date and age."),
          "tests/test_free_data.py"),
         ("MCP server surface for AI agents",
          "implemented",
          "toolkit/mcp_server.py (8 tools, all four hints declared).",
          "tests/test_mcp_server.py"),
         ("Point-in-time fundamentals",
          "implemented",
          "toolkit/pit_store.py.",
          "tests/test_pit_store.py"),
         ("FRED / ECB / IMF / SEC provider implementations",
          "partial",
          ("SEC EDGAR is implemented (toolkit/edgar.py); ECB reference "
           "rates and World Bank macro are implemented "
           "(toolkit/connectors.py, toolkit/free_data.py); FRED and IMF "
           "are not."),
          "tests/test_edgar.py"),
     ]),
    ("qf-lib",
     "quarkfin/qf-lib", "Apache-2.0",
     [
         ("Data-provider abstraction (one interface, CSV first-class)",
          "implemented",
          ("toolkit/connectors.py + toolkit/data_layer.py; CSV loader "
          "toolkit/nepse_loader.py."),
          "tests/test_connectors.py"),
         (("NEPSE floorsheet CSV importer + broker-flow analytics"),
          "implemented",
          ("User-supplied floorsheet CSV only (no live feed exists or "
            "is claimed): schema-validated loader plus top buyers / "
            "sellers per symbol, net flow per broker and concentration "
            "(top-3 share, HHI) in toolkit/nepse_floorsheet.py; bundled "
            "SYNTHETIC demo CSV. Bring-your-own-data kit "
            "(toolkit/nepse_byod.py, docs/nepse-byod-kit.md) runs the "
            "harness, direction models, momentum-only ranking, event "
            "study and floorsheet analytics on user-supplied NEPSE "
            "price + floorsheet CSVs."),
          "tests/test_cross_sectional.py"),
         ("Event-driven backtester with look-ahead-bias guards",
          "partial",
          ("toolkit/backtest.py is signal-based with no-lookahead "
          "rules, not event-driven; look-ahead guards exist via "
          "toolkit/pit_store.py."),
          "tests/test_phase4_engines.py"),
         ("Templated PDF study summaries",
          "partial",
          "HTML reports in toolkit/report.py; no PDF output exists.",
          "tests/test_report.py"),
     ]),
    ("qlib",
     "microsoft/qlib", "MIT",
     [
         ("Expression-engine feature layer",
          "not planned",
          ("No expression engine: factors are plain functions in "
          "toolkit/quant.py by design (stdlib-only, model-light)."),
          ""),
         ("Point-in-time dataset discipline",
          "implemented",
          "toolkit/pit_store.py.",
          "tests/test_pit_store.py"),
         ("Alpha158 factor set (158 factors as canonical baseline)",
          "partial",
          ("toolkit/quant.py alpha158_baseline_factors() implements "
          "the baseline subset; the full 158-factor set is not "
          "implemented."),
          "tests/test_quant.py"),
         (("Cross-sectional ranking (momentum/value/quality proxies, "
           "decile tests net of costs)"),
          "implemented",
          ("Momentum (126-bar, skip 21), value (earnings yield, "
            "book-to-price) and quality (ROE, gross margin) proxies "
            "from EDGAR via toolkit/edgar.py, cross-sectional "
            "z-scores, deciles, top-minus-bottom spreads net of costs "
            "(NEPSE sourced schedule / explicit cost_fraction) with a "
            "seeded-bootstrap verdict in toolkit/cross_sectional.py; "
            "pre-registered protocol + model card (all four rules "
            "\"no edge\" on the synthetic evaluation; re-run on real "
            "data 2026-11-15 — 30 caps, 12 monthly rebalances, all "
            "four rules \"no edge\" again, see "
            "docs/cross-sectional-real-data-model-card.md)."),
          "tests/test_cross_sectional.py"),
         (("Experiment workflow / recorder (config + model + metrics "
          "per run)"),
          "implemented",
          ("toolkit/forecast_harness.py run_full_evaluation() + "
           "record_harness_experiment(): every run records its config "
           "(splits, seed, resamples, models, train_size, horizon, "
           "purge, embargo), the model count and the per-model "
           "metrics + verdicts as one append-only JSONL line; "
           "toolkit/predictive.py record_experiment() records "
           "walk-forward reports the same way."),
          "tests/test_forecast_harness.py"),
         (("Forecast evaluation harness (walk-forward + "
           "purged/embargoed splits, Brier/log score/QLIKE, "
           "calibration curves, bootstrap-CI comparison, count of "
           "models tried)"),
          "implemented",
          ("toolkit/forecast_harness.py: walk_forward_splits "
           "(purge 5 / embargo 5), log_score, calibration_curve "
           "(10 bins with counts), paired_bootstrap_ci (10,000 "
           "resamples, seed 20261114), evaluate_price_models / "
           "evaluate_volatility_models / run_full_evaluation (11 "
           "models tried, protocol "
           "docs/forecast-harness-eval-protocol.md)."),
          "tests/test_forecast_harness.py"),
         (("Append-only forecast ledger (forecast rows never change, "
           "scores appended, hash-chained, verified)"),
          "implemented",
          ("toolkit/forecast_ledger.py: forecast rows never change, "
           "scores are separate appended rows referencing the "
           "forecast id, hash chain reused from "
           "toolkit/decision_log.py (canonical_row_bytes/row_hash), "
           "verify_ledger catches edits, orphan scores and duplicate "
           "scores; migration of the 34 scored development-period "
           "forecasts in docs/forecast-ledger-migration.md."),
          "tests/test_forecast_ledger.py"),
         ("Model zoo (LightGBM / LSTM / Transformers / GATs)",
          "not planned",
          ("Model-light by design: baselines are naive, moving average, "
          "trend and exponential smoothing, selected walk-forward "
          "(toolkit/predictive.py)."),
          ""),
     ]),
    ("quantinveststrats",
     "ArturSepp/QuantInvestStrats", "MIT",
     [
         (("Drift-aware portfolio history (units held between "
          "rebalances, explicit costs)"),
          "partial",
          ("toolkit/backtest.py charges costs and reports against "
          "buy-and-hold; drift-aware unit accounting is not "
          "implemented."),
          "tests/test_phase4_engines.py"),
         ("Performance stats + multiple-testing correction",
          "implemented",
          ("toolkit/quant.py (Sharpe standard error / confidence "
          "interval, Bonferroni, Benjamini-Hochberg)."),
          "tests/test_quant.py"),
         ("Factsheet report archetypes",
          "partial",
          ("One-page HTML report in toolkit/report.py; no multi-page "
          "factsheet archetypes."),
          "tests/test_report.py"),
         ("Regime classifier + signal diagnostics",
          "implemented",
          ("Regime detection (volatility_regime window=20, CUSUM "
           "change-point alarms, HMM-lite two-state calm/volatile "
           "transition counts) plus a signal-diagnostics suite "
           "(Brier / log score vs coin-flip, base-rate and "
           "direction-rule baselines, reliability bins, expanding "
           "Platt calibration) in toolkit/direction_models.py, "
           "evaluated walk-forward per "
           "docs/direction-models-eval-protocol.md "
           "(docs/direction-models-model-card.md)."),
          "tests/test_direction_models.py"),
         (("Probabilistic direction models (calibrated probabilities, "
           "walk-forward scored vs coin-flip/base-rate/direction-rule "
           "baselines, ensembles)"),
          "implemented",
          ("Logistic gradient-descent, Gaussian naive Bayes and a "
           "fixed-weight score model (plus a regime-conditioned "
           "logistic variant and equal / performance-weighted "
           "ensembles) in toolkit/direction_models.py, each issuing "
           "P(up next day) with expanding Platt calibration, scored "
           "walk-forward by Brier (primary) and log score against "
           "the coin-flip, base-rate and pre-registered direction-"
           "rule baselines per "
           "docs/direction-models-eval-protocol.md "
           "(docs/direction-models-model-card.md). Stdlib only; no "
           "LightGBM / LSTM / Transformers / GATs / scikit-learn. "
           "5-day variant in toolkit/direction_models_5d.py "
           "(docs/direction-models-5d-model-card.md): the same four "
           "models on the 5-day target issue raw probabilities "
           "('no edge' vs the coin flip); the Round 12 calibrated "
           "variant adds expanding Platt calibration "
           "(docs/direction-models-5d-calibrated-model-card.md) — "
           "gaussian_nb and score_fixed beat raw out of sample, "
           "none beats the coin flip. The Round 13 v2 adds the F8 "
           "feature set (mom60, dist50, vol_ratio) plus knn15, "
           "adaboost_stumps and ensemble_mean on a 4-year fixture "
           "(docs/direction-models-5d-v2-model-card.md) — knn15 "
           "(Brier 0.2336) and adaboost_stumps (0.2314) beat the "
           "coin flip out of sample with the CI excluding zero and "
           "on every symbol: the first direction edge in the "
           "programme; ensemble_mean misses the coin-flip bar by "
           "0.000009 on the CI upper bound. The Round 14 "
           "fresh-symbol forward proof "
           "(docs/direction-models-5d-fresh-model-card.md) runs "
           "the same seven entries on six never-evaluated symbols "
           "(MSFT, NVDA, AMZN, QQQ, IWM, GLD, 4-year fixture, "
           "4470 folds): knn15 (Brier 0.2382) and adaboost_stumps "
           "(0.2323) beat the coin flip with the CI excluding zero "
           "on all six symbols — EDGE CONFIRMED under the "
           "pre-registered §14.1 win condition (at least 5 of 6); "
           "ensemble_mean (0.2455) clears the same bar separately "
           "this time. The direction-rule baseline falls back to "
           "the base rate on the fresh symbols (no pre-registered "
           "rule exists for them)."),
          "tests/test_direction_models.py"),
         (("Volatility forecasting (EWMA/GARCH-lite, walk-forward "
           "scored)"),
          "implemented",
          ("EWMA (lam 0.94) and GARCH-lite (alpha 0.08, beta 0.90, "
           "omega anchored to the training-sample variance) 1-day-ahead "
           "variance forecasts in toolkit/volatility.py, walk-forward "
           "scored (QLIKE primary) against a naive trailing-20-day "
           "realised-vol baseline per "
           "docs/volatility-forecast-eval-protocol.md; both beat the "
           "baseline out of sample on SPY/AAPL/VT "
           "(docs/volatility-forecast-model-card.md). Forward "
           "ledger (Round E, E.2): the same three models forecast "
           "daily for the exact 7-ticker watchlist into an "
           "append-only hash-chained ledger on its own data branch "
           "(toolkit/volatility_ledger.py, "
           "docs/volatility-ledger-protocol.md, "
           "docs/volatility-ledger.md) — no claim before 100 "
           "scored observations per symbol; ledger tests in "
           "tests/test_volatility_ledger.py. Ledger state checked "
           "2026-11-27: built and tested but never run — 0 forecast "
           "rows, 0 scores; the daily workflow is staged at "
           "ops/ready-for-browser/daily-volatility-ledger.yml in the "
           "ops repo, not deployed (no such file in .github/workflows "
           "on main)."),
          "tests/test_volatility.py"),
         (("Event studies (NEPSE corporate actions on user CSVs + "
           "global earnings)"),
          "implemented",
          ("Market-model (or mean-adjusted) abnormal returns, "
            "estimation [-250, -31], event [-5, +5], CAR/CAAR with "
            "t-test AND seeded-bootstrap p in toolkit/event_study.py; "
            "NEPSE dividend/bonus/right/book-closure events from "
            "user-supplied CSVs (CSV-only by design) plus global "
            "earnings on caller-supplied dates; bundled SYNTHETIC demo "
            "CSV; model card reports no significant abnormal return "
            "on the synthetic evaluation; re-run on real data "
            "2026-11-15 (10 10-Q filing-date events — CAAR +1.45%, "
            "not significant, see "
            "docs/event-study-real-data-model-card.md)."),
          "tests/test_cross_sectional.py"),
     ]),
    ("skfolio",
     "skfolio/skfolio", "BSD-3-Clause",
     [
         (("Optimiser taxonomy (mean-risk, risk-budgeting, "
          "max-diversification, hierarchical, robust)"),
          "partial",
          ("Mean-variance, HRP and max-diversification are implemented; "
          "risk-budgeting and distributionally-robust optimisation "
          "are not."),
          "tests/test_quant.py"),
         ("Risk-measure library (CVaR, EVaR, drawdown measures)",
          "implemented",
          ("toolkit/quant.py + toolkit/performance.py (CVaR, EVaR, max "
          "drawdown)."),
          "tests/test_quant.py"),
         ("Shrinkage covariance estimators",
          "implemented",
          ("toolkit/portfolio.py shrunk_covariance (simplified "
          "shrinkage, documented as not full Ledoit-Wolf)."),
          "tests/test_new_modules.py"),
         ("sklearn-compatible estimator interface",
          "not planned",
          "Stdlib-only by design; no scikit-learn dependency.",
          ""),
     ]),
    ("tradingagents",
     "TauricResearch/TradingAgents", "Apache-2.0",
     [
         (("Multi-agent debate (bull/bear researchers -> research "
          "manager)"),
          "implemented",
          ("toolkit/agent_team.py runs the bull/bear debate in "
           "schema-validated JSON, then a trader proposes a direction "
           "and a portfolio manager writes the memo; the 19-check "
           "deterministic risk gate stands in for the three-way "
           "risk debate, which this repo does not run as an LLM "
           "debate."),
          "tests/test_agent_team.py"),
         (("Analyst team roles (fundamentals / market / news / "
          "sentiment)"),
          "implemented",
          ("toolkit/rules_mode.py covers deterministic analyst "
           "outputs; Round 11.1 adds the news feed inside this "
           "repo: toolkit/headlines.py derives 8-K/6-K headlines "
           "from the EDGAR submissions index (30-day freshness) "
           "and scores them with the committed lexicon fixture, "
           "labelled LOW-CONFIDENCE, wired into the personas team "
           "run (docs/personas-team-model-card.md). The LLM "
           "news-sentiment agent still lives in "
           "finance-research-agents, and the executable team that "
           "would call them is unmerged PR #29 (see the debate "
           "row)."),
          "tests/test_headlines.py"),
         (("Risk-management debate (aggressive / neutral / "
          "conservative)"),
          "partial",
          ("The deterministic analogue is the risk gate in "
          "toolkit/position_plan.py. PR #29 runs the 19-check extended "
          "gate but no LLM risk debate; Round 9.1 keeps the gate as the "
          "veto and adds a risk-gate agreement check in the agent eval "
          "suite."),
          "tests/test_position_plan.py"),
         ("Memory log + reflection + settlement vs benchmark",
          "implemented",
          ("toolkit/decision_log.py (append-only log + reflections) and "
          "toolkit/track_record.py (settlement vs naive and "
          "buy-and-hold baselines). Settlement code is tested "
          "(tests/test_track_record.py); live state checked "
          "2026-12-02: calls-v2.jsonl on the data/track-record branch "
          "holds 23 rows (15 calls: 8 settled, 7 open) and the "
          "scoreboard reads 8 settled — the pooled hit rate is "
          "withheld below 100 settled, Wilson [40.9%, 92.9%]."),
          "tests/test_decision_log.py"),
         (("Agent run event log (events.jsonl, schema-validated, "
           "versioned, hash-chained)"),
          "implemented",
          ("toolkit/events.py: every agent-team run (rules-mode NEPSE / "
           "global teams and the autonomous runner) can record a "
           "schema-validated, versioned, hash-chained JSONL event log — "
           "run_started, plan, step_started, tool_call, tool_result, "
           "evidence_ref, gate_result, memo_section, run_finished and "
           "error — following the toolkit/decision_log.py chain "
           "(prev_hash per row, first row \"genesis\"). The recorder is "
           "opt-in: with no recorder the hooked functions return "
           "byte-identical output. A fake-provider fixture run "
           "(scripts/run_fake_agent_events.py) writes a real "
           "examples/agent-run-events.jsonl with no network and no LLM."),
          "tests/test_events.py"),
         (("Static agent workspace UI (single self-contained HTML "
           "rendered from events.jsonl)"),
          "implemented",
          ("toolkit/workspace_ui.py: a pure function of (events, "
           "reference_time) renders one self-contained HTML file — "
           "plan rail, agent lanes with status chips, live feed with "
           "collapsible tool calls, evidence panel, bull/bear debate "
           "columns, risk-gate card with an unmissable veto banner on "
           "BLOCK, memo with citations. Same log renders byte-identical "
           "HTML; a number with no matching evidence_ref renders as "
           "UNKNOWN. No JavaScript, no external reference, no build "
           "step; mobile-first, dark mode via prefers-color-scheme, "
           "native <details>/<summary>, no tabindex. Export: "
           "scripts/render_workspace.py; the committed example "
           "examples/agent-run-workspace.html is rendered from the U.1 "
           "fixture with a fixed reference time. Fixture-driven "
           "prototype: it renders fixture/synthetic runs only, never "
           "a live agent run."),
          "tests/test_workspace_ui.py"),
         (("Live mode + recorded-run replay (SSE server, replay page, "
           "run diff, cost/latency meter)"),
          "implemented",
          ("toolkit/live_server.py: a stdlib-only localhost server "
           "(http.server) serving the workspace UI at / and streaming "
           "a run's events as Server-Sent Events at /events — recorded "
           "mode streams an events.jsonl in order, tail mode follows "
           "appended lines until run_finished; a missing/empty file "
           "never crashes it. toolkit/live_replay.py: a static "
           "recorded-run replay page (docs/workspace-replay.html) "
           "reusing the U.2 renderer, labelled \"recorded demo\" with "
           "the run date and the fake provider; a deterministic run "
           "diff (added/removed/changed + per-step status changes) "
           "between the U.1 fixture and a second fixture "
           "(examples/agent-run-events-2.jsonl); a cost/latency meter "
           "from tool_call/tool_result timestamps — $0.00 for the fake "
           "provider, a per-token rate only when the caller supplies "
           "one. Fixture-driven prototype: the server streams "
           "fixture/recorded event files only, never a live agent "
           "run. Export: scripts/serve_workspace.py and "
           "scripts/render_replay.py; screenshots at 375px and 1280px "
           "in examples/."),
          "tests/test_live_replay.py"),
         ("Point-in-time / look-ahead discipline",
          "implemented",
          ("toolkit/pit_store.py; direction-rule code is pinned by git "
          "blob hash in every logged call."),
          "tests/test_pit_store.py"),
         ("Multi-provider LLM client factory",
          "partial",
          ("This repo: toolkit/llm_providers.py (Ollama, "
          "OpenAI-compatible, Anthropic, Gemini, fake) with caps and "
          "schema-validated JSON (PR A). No model catalogue: the "
          "caller names the model."),
          "tests/test_llm_providers.py"),
         ("Trade execution / portfolio manager's send-order step",
          "not planned",
          "Research only: no order execution, simulated or otherwise.",
          ""),
     ]),
    ("union",
     "unionlabs/union", "Apache-2.0 / MIT",
     [
         ("ZK bridging / cross-chain messaging",
          "not planned",
          ("No finance-research content; the programme never moves "
          "value between chains."),
          ""),
         ("Monorepo component table (docs pattern)",
          "partial",
          ("Used at programme level (portfolio-shape docs in the ops "
          "repo), not as a table in this repo."),
          ""),
     ]),
]

# Real-data evaluation evidence: capability -> (run date, model card),
# or the "fixtures" sentinel for rows demonstrated on fixture /
# synthetic data only (they render "no (fixtures only)", not "yes").
# Only the seven (date, card) rows below were evaluated on real
# (non-synthetic) market data, each with a dated model card.
# Everything else is "no": the floorsheet row was evaluated on bundled
# SYNTHETIC fixtures only; the forecast ledger was verified by unit
# tests (the 34 migrated development-period forecasts are real rows,
# but no scored evaluation ran through the ledger); the track-record
# rows have real calls logged and settled (checked 2026-12-02: 23
# rows in calls-v2.jsonl on data/track-record, 8 settled, scoreboard
# n=8, pooled hit rate withheld below 100 with Wilson [40.9%,
# 92.9%]); all other rows are proven by unit tests alone. Keys must
# match a capability string in REPOS exactly;
# _validate_real_data() raises on an orphan key so a rename cannot
# silently flip a row to "no". A plain string entry would break
# _real_data_cell (it unpacks each entry as a (date, card) tuple),
# which is why fixture-only rows use the "fixtures" sentinel.
REAL_DATA = {
    ("Volatility forecasting (EWMA/GARCH-lite, walk-forward "
     "scored)"):
        ("2026-11-14", "docs/volatility-forecast-model-card.md"),
    ("Probabilistic direction models (calibrated probabilities, "
     "walk-forward scored vs coin-flip/base-rate/direction-rule "
     "baselines, ensembles)"):
        ("2026-11-15",
         "docs/direction-models-real-data-model-card.md"),
    "Regime classifier + signal diagnostics":
        ("2026-11-15",
         "docs/direction-models-real-data-model-card.md"),
    ("Forecast evaluation harness (walk-forward + "
     "purged/embargoed splits, Brier/log score/QLIKE, "
     "calibration curves, bootstrap-CI comparison, count of "
     "models tried)"):
        ("2026-11-15",
         "docs/forecast-harness-real-data-model-card.md"),
    "Experiment workflow / recorder (config + model + metrics per run)":
        ("2026-11-15",
         "docs/forecast-harness-real-data-model-card.md"),
    ("Cross-sectional ranking (momentum/value/quality proxies, "
     "decile tests net of costs)"):
        ("2026-11-15",
         "docs/cross-sectional-real-data-model-card.md"),
    ("Event studies (NEPSE corporate actions on user CSVs + "
     "global earnings)"):
        ("2026-11-15",
         "docs/event-study-real-data-model-card.md"),
    ("Agent run event log (events.jsonl, schema-validated, "
     "versioned, hash-chained)"): "fixtures",
    ("Multi-agent debate (bull/bear researchers -> research "
     "manager)"): "fixtures",
    ("Static agent workspace UI (single self-contained HTML "
     "rendered from events.jsonl)"): "fixtures",
    ("Live mode + recorded-run replay (SSE server, replay page, "
     "run diff, cost/latency meter)"): "fixtures",
}

# Evidence ratchet: the real-data "yes" count (the number of
# (date, card) tuple entries in REAL_DATA — the "fixtures" sentinel
# string entries do NOT count) may not fall below REAL_DATA_MIN_YES
# without an explicit, dated waiver in REAL_DATA_WAIVER. A waiver is
# a (date, reason, new_min) tuple, e.g. ("2026-11-16", "XOM delisted,
# re-eval pending", 6): date must be a real YYYY-MM-DD date, reason a
# non-empty string, new_min an int. Dropping a REAL_DATA entry
# silently (as the E.3 merge did to the E.1 entries — PR #50) must
# fail the qa run instead.
REAL_DATA_MIN_YES = 7
REAL_DATA_WAIVER = None


def check_evidence_ratchet(real_data=None, min_yes=None, waiver=None):
    """Fail unless the real-data 'yes' count meets the minimum.

    Counts the (date, card) tuple entries in ``real_data``; the
    "fixtures" sentinel string entries do not count as yes. With no
    waiver the count must be >= ``min_yes``; with a waiver the waiver
    must be a well-formed (date, reason, new_min) tuple and the count
    must be >= ``new_min``. Returns the count on success; raises
    ValueError otherwise. Defaults read the module constants.
    """
    if real_data is None:
        real_data = REAL_DATA
    if min_yes is None:
        min_yes = REAL_DATA_MIN_YES
    if waiver is None:
        waiver = REAL_DATA_WAIVER
    count = sum(1 for v in real_data.values() if isinstance(v, tuple))
    if waiver is None:
        if count < min_yes:
            raise ValueError(
                f"real-data 'yes' count fell to {count}, below the "
                f"minimum {min_yes}; do not drop a REAL_DATA entry "
                "without an explicit, dated waiver (REAL_DATA_WAIVER)")
        return count
    if not isinstance(waiver, (tuple, list)) or len(waiver) != 3:
        raise ValueError(
            f"malformed REAL_DATA_WAIVER {waiver!r}: expected a "
            "(date, reason, new_min) tuple")
    date, reason, new_min = waiver
    if (not isinstance(date, str)
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date)):
        raise ValueError(
            f"malformed REAL_DATA_WAIVER date {date!r}: expected "
            "YYYY-MM-DD")
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ValueError(
            f"malformed REAL_DATA_WAIVER date {date!r}: not a real "
            "calendar date")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError(
            "malformed REAL_DATA_WAIVER: reason must be a non-empty "
            "string")
    if not isinstance(new_min, int) or isinstance(new_min, bool):
        raise ValueError(  # noqa: TRY004 — the ratchet contract raises
            # ValueError for every malformed waiver (bad date, empty
            # reason, non-int new_min) so callers catch one type.
            f"malformed REAL_DATA_WAIVER new_min {new_min!r}: expected "
            "an int")
    if count < new_min:
        raise ValueError(
            f"real-data 'yes' count is {count}, below the waived "
            f"minimum {new_min} (waiver {date}: {reason})")
    return count


def _real_data_cell(capability):
    """Render the 'Real-data evaluated' cell for one capability."""
    entry = REAL_DATA.get(capability)
    if entry is None:
        return "no"
    if entry == "fixtures":
        return "no (fixtures only)"
    date, card = entry
    return f"yes — {date}, [{card}](../{card})"


def _validate_real_data():
    """Every REAL_DATA key must be a capability in REPOS."""
    known = {capability for _n, _r, _l, rows in REPOS
             for capability, _s, _e, _t in rows}
    orphans = sorted(set(REAL_DATA) - known)
    if orphans:
        raise ValueError(
            "REAL_DATA keys with no matching capability row: "
            + ", ".join(orphans))


# Ranked build plan: impact for a world-market user (1-5) divided by
# effort (1-5). Rank is the tie-break (dependency order) when ratios
# are equal. Three of the eight items are done since the plan was
# written (universe screener, volatility forecasting, second price
# source opt-in); they stay listed until the plan itself is revised.
# These eight items are the plan, not the work.
BUILD_PLAN = [
    ("Universe screener",
     5, 2,
     ("DONE in Round 7.3: multi-symbol universe scan in "
      "toolkit/screener.py reusing the five named setups in "
      "toolkit/terminal.py (tests/test_screener.py). Kept on the plan "
      "until the plan is revised.")),
    ("Second price source",
     4, 2,
     ("PARTLY DONE in Round 7.1: Stooq is an opt-in second source "
      "(include_stooq=True) with a staged probe at "
      "ops/ready-for-browser/stooq-ci-probe.yml; the live chain stays "
      "Yahoo-only until the probe passes.")),
    ("Volatility forecasting",
     3, 2,
     ("DONE in Round 7.2 and Round E: EWMA/GARCH-lite 1-day-ahead "
      "variance forecasts, walk-forward scored against a naive baseline "
      "(docs/volatility-forecast-model-card.md); forward ledger built, "
      "0 rows, workflow not deployed. Kept on the plan until the plan "
      "is revised."),
     ),
    ("Opt-in macro providers (FRED/ECB/IMF)",
     3, 2,
     ("PLANNED, not implemented: the FRED / ECB / IMF / SEC row stays "
     "partial (SEC EDGAR, ECB reference rates and World Bank macro are implemented; FRED and IMF are not). "
     "An env-key FRED provider was built in Round 7.1 and then "
     "dropped by a binding constraint update, so FRED stays on the "
     "plan; keyed providers stay out of the no-key chain.")),
    ("News and macro feed",
     4, 3,
     ("Feeds the analyst agents: the EDGAR + free-data patterns exist, "
     "but a feed needs source selection, freshness rules and a "
     "sentiment-evaluation step."),
     ),
    ("Derivatives and fixed income",
     4, 4,
     ("Extends toolkit/options.py (Black-Scholes, Greeks) to futures "
     "and bonds (duration/convexity, yield curve); a larger, "
     "self-contained build."),
     ),
    ("Local dashboard",
     3, 3,
     ("A local HTML view over the terminal output; new surface, no new "
     "maths — behind derivatives because the maths matters more than "
     "the surface."),
     ),
    ("Pages demo with real global data",
     3, 4,
     ("Last on purpose: it depends on the second price source and on "
     "the freshness discipline being proven, or it would publish "
     "stale data as if it were live."),
     ),
]

BANNED_WORDS = (
    "revolutionary", "cutting-edge", "world-class", "best-in-class",
    "unmatched", "game-changing", "state-of-the-art", "industry-leading",
)


def _counts():
    total = sum(len(rows) for _name, _repo, _lic, rows in REPOS)
    implemented = sum(1 for _n, _r, _l, rows in REPOS
                      for _c, s, _e, _t in rows if s == "implemented")
    partial = sum(1 for _n, _r, _l, rows in REPOS
                  for _c, s, _e, _t in rows if s == "partial")
    not_planned = total - implemented - partial
    return total, implemented, partial, not_planned


def _per_repo_counts():
    """(repo, implemented, partial, not_planned, total) per repo."""
    out = []
    for _name, repo, _lic, rows in REPOS:
        implemented = sum(1 for _c, s, _e, _t in rows
                          if s == "implemented")
        partial = sum(1 for _c, s, _e, _t in rows if s == "partial")
        not_planned = len(rows) - implemented - partial
        out.append((repo, implemented, partial, not_planned, len(rows)))
    return out


README_START = "<!-- BEGIN GENERATED COVERAGE TABLE -->"
README_END = "<!-- END GENERATED COVERAGE TABLE -->"


def render_coverage_table():
    """Per-reference-repo coverage table, generated — never
    hand-written. Plain integers only: no "tests" or "%" forms, so
    scripts/check_numbers.py has nothing to match here."""
    total, implemented, partial, not_planned = _counts()
    lines = []
    lines.append("### Coverage by reference repo")
    lines.append("")
    lines.append("Generated by scripts/generate_capability_matrix.py "
                 "from the same data as docs/CAPABILITY-MATRIX.md.")
    lines.append("")
    lines.append("| Repo | Implemented | Partial | Not planned | Total |")
    lines.append("|---|---|---|---|---|")
    for repo, impl, part, notp, tot in _per_repo_counts():
        lines.append(f"| {repo} | {impl} | {part} | {notp} | {tot} |")
    lines.append(f"| **Total** | **{implemented}** | **{partial}** | "
                 f"**{not_planned}** | **{total}** |")
    return "\n".join(lines)


def render_readme_block():
    """The full marker-delimited block inserted into README.md."""
    return f"{README_START}\n{render_coverage_table()}\n{README_END}"


def readme_block_fresh(root=ROOT):
    """True when README.md carries the current generated block."""
    readme = Path(root) / "README.md"
    if not readme.exists():
        return False
    text = readme.read_text(encoding="utf-8")
    return render_readme_block() in text


def write_readme_block(root=ROOT):
    """Insert or replace the generated block in README.md.

    First write: the block goes after the comparison table in the
    "How it compares" section (just before "## Architecture").
    Later writes replace the text between the markers.
    """
    readme = Path(root) / "README.md"
    text = readme.read_text(encoding="utf-8")
    block = render_readme_block()
    if README_START in text and README_END in text:
        start = text.index(README_START)
        end = text.index(README_END) + len(README_END)
        text = text[:start] + block + text[end:]
    else:
        anchor = "\n## Architecture\n"
        if anchor not in text:
            raise RuntimeError(
                "README.md has no '## Architecture' anchor for the "
                "generated coverage table")
        text = text.replace(anchor, f"\n{block}\n{anchor}", 1)
    readme.write_text(text, encoding="utf-8")
    return readme


def render():
    """Render the matrix doc from REPOS + BUILD_PLAN. Pure function."""
    _validate_real_data()
    total, implemented, partial, not_planned = _counts()
    lines = []
    lines.append("# Capability Matrix — 15 reference repos vs this toolkit")
    lines.append("")
    lines.append("<!-- GENERATED by scripts/generate_capability_matrix.py — "
                 "do not edit by hand. -->")
    lines.append("")
    lines.append("Generated by scripts/generate_capability_matrix.py. "
                 "Source: the teardown files in "
                 "`~/workspace/github-repos/ops/teardown/` (2026-11-07) "
                 "for the reference side; this repo's code for our side. "
                 "No date is printed here on purpose: the qa gate fails "
                 "if the doc drifts from the script, and a date line "
                 "would drift every day.")
    lines.append("")
    lines.append("## How to read")
    lines.append("")
    lines.append("- World-market capabilities first. NEPSE-only items say "
                 "so in the evidence column.")
    lines.append("- **implemented** — a tested function in this repo does "
                 "it. Every such row links the test file that proves it.")
    lines.append("- **partial** — part exists here (or in a named "
                 "satellite repo) and part does not. The evidence column "
                 "says which part is which.")
    lines.append("- **not planned** — deliberately out of scope. The "
                 "evidence column gives the reason, usually a programme "
                 "rule: research-only, no execution, no credentials, "
                 "stdlib-only, model-light.")
    lines.append("- **Real-data evaluated** — \"yes\" means the "
                 "capability was evaluated on real (non-synthetic) "
                 "market data, with the run date and the model card "
                 "that evidences it. \"no\" means the only evidence "
                 "is unit tests or a synthetic-data evaluation. "
                 "\"no (fixtures only)\" means the capability was "
                 "demonstrated on fixture/synthetic data only — a "
                 "fixture-driven prototype, not a real-data "
                 "evaluation.")
    lines.append("- AGPL and unlicensed repos are ideas only: nothing was "
                 "copied from them. Apache-2.0/MIT code is never pasted "
                 "without attribution plus a LICENSES.md entry.")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"{total} headline capabilities across 15 reference repos: "
                 f"**{implemented} implemented**, **{partial} partial**, "
                 f"**{not_planned} not planned**.")
    lines.append("")
    lines.append("The implemented share is concentrated where the toolkit "
                 "already lives — indicators, portfolio maths, risk "
                 "measures, point-in-time discipline, decision logging — "
                 "and thin where the programme deliberately stops: "
                 "execution and personal finance. App UIs are no longer "
                 "a stop: a fixture-driven prototype exists (Round U — a "
                 "prototype, not a live surface). Model zoos stay out "
                 "unless an extra passes the evaluation harness. Rounds "
                 "7, 8, U and E are complete on main (1142 tests passing "
                 "on a fresh clone of main 94a6db6, 2026-11-28); Round 9 "
                 "(agents) is pre-registered in "
                 "docs/round-9-protocol.md and not yet built — no Round 9 "
                 "row changes status in this regeneration.")
    lines.append("")
    for _name, repo, licence, rows in REPOS:
        lines.append(f"## {repo} ({licence})")
        lines.append("")
        lines.append("| Capability | Status | Evidence / reason | Test | "
                     "Real-data evaluated |")
        lines.append("|---|---|---|---|---|")
        for capability, status, evidence, test in rows:
            test_cell = (f"[{test}](../{test})" if test else "—")
            lines.append(f"| {capability} | {status} | {evidence} | "
                         f"{test_cell} | "
                         f"{_real_data_cell(capability)} |")
        lines.append("")
    lines.append("## Ranked build plan")
    lines.append("")
    lines.append("Impact for a world-market user (1–5) divided by effort "
                 "(1–5). Rank is the tie-break when ratios are equal. "
                 "Three items on this plan are done since it was written "
                 "(universe screener, volatility forecasting, second "
                 "price source opt-in); they stay listed until the plan "
                 "itself is revised — this table is the plan, not the "
                 "work.")
    lines.append("")
    lines.append("| Rank | Item | Impact | Effort | Impact/effort | Why here |")
    lines.append("|---|---|---|---|---|---|")
    ranked = sorted(
        enumerate(BUILD_PLAN, start=1),
        key=lambda pair: (-(pair[1][1] / pair[1][2]), pair[0]))
    for display_rank, (_original_rank, (item, impact, effort, why)) \
            in enumerate(ranked, start=1):
        ratio = impact / effort
        lines.append(f"| {display_rank} | {item} | {impact} | {effort} | "
                     f"{ratio:.2f} | {why} |")
    lines.append("")
    lines.append("## Notes")
    lines.append("")
    lines.append("- The scanner row (day-trader-skill) and the runbook "
                 "rows (agency-agents, tradingagents) point at "
                 "finance-research-agents and "
                 "nepali-capital-market-research, the satellite repos "
                 "where that work lives. This matrix covers this repo; "
                 "the satellites have their own counts.")
    lines.append("- The LLM provider layer (toolkit/llm_providers.py) "
                 "moves two rows from 'not planned' to 'partial': "
                 "structured JSON handoffs (multi-agent-market-research) "
                 "and the multi-provider LLM factory (tradingagents). "
                 "The executable agent team (toolkit/agent_team.py, "
                 "PR #29 / Round 6 PR B, branch llm-agent-team) is "
                 "implemented on main via Round 9.1 "
                 "(docs/round-9-protocol.md): it moves the bull/bear "
                 "debate row from 'partial' to 'implemented'; the "
                 "three-way risk debate stays 'partial' — the "
                 "deterministic risk gate stands in for it. Its known "
                 "volume gap is closed on main by Round 7.1 (Yahoo "
                 "per-bar volume in toolkit/connectors.py).")
    lines.append("")
    return "\n".join(lines)


def is_fresh(root=ROOT):
    """True when the generated doc on disk matches a fresh render."""
    target = Path(root) / "docs" / "CAPABILITY-MATRIX.md"
    if not target.exists():
        return False
    return target.read_text(encoding="utf-8") == render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if the doc is stale")
    args = parser.parse_args()
    root = Path(args.root)
    target = root / "docs" / "CAPABILITY-MATRIX.md"
    if args.check:
        problems = []
        if not is_fresh(root):
            problems.append("capability-matrix: STALE — regenerate "
                            "with scripts/generate_capability_matrix.py")
        if not readme_block_fresh(root):
            problems.append("capability-matrix: README coverage table "
                            "STALE — regenerate with "
                            "scripts/generate_capability_matrix.py")
        if problems:
            print("\n".join(problems))
            if not is_fresh(root):
                rendered = render()
                existing = (target.read_text(encoding="utf-8")
                            if target.exists() else "")
                diff = "\n".join(difflib.unified_diff(
                    existing.splitlines(), rendered.splitlines(),
                    fromfile=str(target), tofile="(regenerated)",
                    lineterm=""))
                print(diff[:3000])
            return 1
        print("capability-matrix: fresh")
        return 0
    target.write_text(render(), encoding="utf-8")
    write_readme_block(root)
    total, implemented, partial, not_planned = _counts()
    print(f"wrote {target}: {total} rows "
          f"({implemented} implemented, {partial} partial, "
          f"{not_planned} not planned)")
    print(f"wrote README coverage table ({total} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
