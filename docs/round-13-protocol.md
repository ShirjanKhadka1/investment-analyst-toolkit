# Round 13 protocol — pre-registered 2026-12-03, before any implementation

Round 13 attacks the direction-edge gap first, then breadth and the two
persistent UNKNOWNs (earnings guidance, sentiment). Max 3 PRs. No new core
dependencies. No release/tag. Never force-push main. Branches + PRs only.
PR #29 stays open, untouched. Do not break any deployed workflow
(dossier-refresh weekly, volatility ledger daily, track-record daily,
track-record freshness guard, nightly slow tests, failure alert). Never
touch track-record files. Every report ends with a blunt "What still keeps
this from being the most advanced, and why." section.

User instruction 2026-12-03 ~07:00 NPT: "then make it advance, stronest
and the most strongest" — Round 13 starts on that instruction.

## Honest prior (from Rounds 11–12)

Direction is "no edge" on both horizons, raw and calibrated. Calibration
(12.3) sharpened probabilities but created no edge: gaussian_nb calibrated
0.2407 pooled sits below 0.25 yet cannot beat the coin flip (CI straddles
zero, VT fails per-symbol). The prior for any new direction work is that
it fails too. Any claim of edge must clear the coin-flip bar below, on
every symbol, with the CI excluding zero — a sub-0.25 pooled Brier alone
is not an edge.

Adaptive-overfitting caveat: Rounds 11–13 evaluate on overlapping folds
of the same symbols. The 13.1 protocol therefore extends the fixture to
4 years (most folds never evaluated in 11.3/12.3) and reports the
11.3-window subset separately, so the old-window numbers stay comparable
without being the verdict. The verdict is on the full extended window.

## 13.1 Direction edge, third attempt — new features, new model families

### Fixture (fixed before fetching)

- Symbols: SPY, AAPL, VT (same three as 11.3, for comparability).
- Source: Yahoo Finance chart API, daily closes, range 4y ending at the
  fetch date. `as_of` = the fetch date, recorded in the fixture file
  BEFORE the evaluation runs. Minimum 950 closes per symbol; if fewer,
  the builder reports the shortfall and stops (no padding, no
  substitution).
- No look-ahead: features use closes up to index `i` only; the label is
  the close at `i + 5` (strictly above = up, flat counts as down — the
  11.3 tie rule, unchanged).

### Feature sets (fixed now, not tuned after seeing results)

- F5 (old, unchanged): mom5, mom20, dist200, rsi14, vol30 — the 11.3
  set, same definitions as `toolkit/direction_models_5d.py`.
- F8 (new): F5 plus mom60 (price / close 60 bars ago − 1), dist50
  (price / 50-day mean − 1), vol_ratio (30-day return std / 90-day
  return std). All closes-only, no look-ahead by construction.
- score_fixed keeps the F5 weights from 11.3 (0.3, 0.5, 0.4, 0.2, −0.2)
  and runs on F5 only — no new fixed weights are invented for F8.

### Models (stdlib only)

Existing (re-run on the new fixture, raw + calibrated, for the
comparability baseline): logistic_gd, gaussian_nb, score_fixed (F5),
logistic_regime (F5). Same hyperparameters as 11.3/12.3; expanding
Platt calibration with CALIBRATION_MIN_FOLDS_5D = 30, as in 12.3.

New entries (all on F8, raw + calibrated unless noted):
- knn15: k-nearest neighbours, k = 15, standardized Euclidean distance
  on the F8 features (standardisation from the training window only),
  probability = fraction of the 15 neighbours that are up.
- adaboost_stumps: AdaBoost-lite on decision stumps, 50 stumps, fixed
  before the eval runs. Each stump is a single-feature threshold split;
  stump weights from the AdaBoost update. Probability from the weighted
  vote via the logistic map, as in the 1-day ensemble pattern if one
  exists in the codebase — otherwise the builder documents the exact
  mapping in the model card before the eval runs.
- ensemble_mean: simple mean of the calibrated probabilities of
  gaussian_nb (F8) and logistic_gd (F8). No fitted weights.

### Evaluation

- Walk-forward from 252 closes, 5-day horizon, same as 11.3.
- Metrics: Brier (primary) + log score; comparison via the forecast
  harness's `paired_bootstrap_ci` (2000 resamples, seed 20261130 — the
  11.3/12.3 settings).
- Baselines: coin_flip (0.2500), base_rate, direction_rule (same as 11.3).
- Report: pooled + per-symbol Brier for every model; the 11.3-window
  subset (2024-12-02..2026-11-27) as a comparability slice; reliability
  bins for any model clearing a bar.

### Win condition (primary)

A NEW model (knn15, adaboost_stumps, or ensemble_mean) beats the coin
flip (0.2500) out-of-sample on the full extended window with the
paired-bootstrap CI excluding zero AND beats the coin flip on every
symbol. Both conditions, or the verdict is "no edge" and it is
published as such.

### Secondary bar (report only, not required)

Beat 12.3's best calibrated entry on the overlapping window
(gaussian_nb calibrated 0.2407 on the 11.3 window). Reported, never
presented as the win.

### Deliverables

- New fixture `examples/direction-5d-4y-<as_of>.json` + eval script +
  model card `docs/direction-models-5d-v2-model-card.md` (protocol,
  features, models, full results table, reliability bins, the
  adaptive-overfitting caveat).
- Regenerate `docs/CAPABILITY-MATRIX.md` from the real code (roadmap
  rule: source of truth) and record which rows this PR converts.
- Nothing tuned after seeing results. Every model tried is published,
  including failures.

## 13.2 Fourth real filer — Toyota Motor, the JPY / IFRS path

- Filer: Toyota Motor Corporation (TM), CIK 0001094517, Form 20-F,
  IFRS, JPY. New axes vs AAPL/ASML/SAP: a third reporting currency
  (JPY), the auto sector, and ifrs-full tags in a third currency.
- Live-verification gate (BEFORE any implementation commit): the builder
  verifies in Toyota's companyfacts that the taxonomies and the core
  dossier concepts are present, and records the finding (taxonomy list,
  concept coverage) in the build report. If the core concepts are
  absent, fall back to JPMorgan Chase (JPM, CIK 0000019617, 10-K, USD,
  SIC 6021 — the bank-sector path) and record the switch + the live
  evidence. The choice is fixed by this rule, not cherry-picked.
- Work: add ONLY tags verified live in the filer's companyfacts to the
  dossier concept map; the freshest-value lookup falls through to
  ifrs-full when us-gaap is absent. Real dossier + personas team eval;
  `as_of` fixed BEFORE fetching (same no-look-ahead discipline as
  11.2/12.2: price as-of, FY values only from filings available by
  as_of). DCF + comps in the filer's currency. Headlines from the
  filer's 20-F/6-K filings. Fixture + model cards.
- Win condition: dossier fully grounded, or every miss labelled UNKNOWN
  with a reason; team eval runs; if fewer than 4/5 personas are sourced,
  the failure is published, not hidden.

## 13.3 Fill the two UNKNOWNs — guidance from exhibits + real sentiment

### (a) Company guidance, grounded in the exhibit

- The earnings persona currently stays UNKNOWN on guidance: the earnings
  press release is an 8-K exhibit (US filers, exhibit 99.1) or a 6-K
  press-release attachment (foreign filers), and neither is parsed.
- Work: fetch the most recent earnings press-release attachment for
  AAPL (8-K exhibit 99.1) and for ASML and SAP (6-K attachments) where
  one exists; parse forward guidance figures (revenue and/or EPS ranges
  + horizon) WITH source spans (exhibit text offsets); wire the result
  into the personas team earnings persona as `guidance` — company
  guidance, labelled as such, never called consensus. Every guidance
  number traces to an exhibit span or the field stays UNKNOWN with a
  reason. Re-run the team evals for all three filers.
- Win condition: guidance is grounded (with spans) for at least one
  filer, or the failure is published with the reason (no exhibit found,
  no guidance language in the exhibit, parse failed).

### (b) Sentiment that actually reads

- The 11.1 lexicon matched 0 words on the AAPL headlines, so sentiment
  is a labelled zero, not a signal.
- Work: expand `examples/headline-sentiment-lexicon.json` with finance
  terms drawn from a FIXED, pre-registered source: SEC 8-K item titles
  and the filers' own filing language. The builder documents the source
  and every added word; no word is added or removed after seeing the
  eval outcome. Re-run sentiment on the AAPL/ASML/SAP headline sets.
- Win condition: the sentiment score is non-None on the in-window
  headlines for at least 2 of the 3 filers, with the matched words
  listed in the result. The score is reported as a labelled reading,
  never as a prediction. If it stays zero, publish the failure.

### Deliverables (one PR)

- Guidance parser + tests (grounded spans), lexicon expansion +
  tests, re-run team evals, model-card updates for the affected
  evals. Both halves publish their outcome honestly.
