# Direction-models (5-day) forward model card — knn15_5d (Round 21, PR 21.3)

Research only. Never a buy/sell/hold recommendation. A past
out-of-sample Brier score is not a guarantee of future accuracy.

## Protocol

Pre-registered in `docs/round-21-protocol.md` §21.3 **before** any
21.3 implementation was written, and this card was written before
the first forward call exists: the rule, the training window, the
decision rule, the volumes gate and the win condition below were
fixed first. Nothing is tuned after seeing forward results. The
first forward call is logged by the next daily run after M3
merges — this PR logs NO live calls itself (code + tests + this
card only).

## The rule

- **Rule:** `rule_id` `"knn15_5d"`, `rule_version` `"1.1.0"`.
  Implementation: `toolkit/knn15_5d_call.py` (reusing
  `feature_rows_5d` / `direction_features_5d` / `fit_knn` /
  `knn_proba` from `toolkit/direction_models_5d.py` — the v2
  machinery, not a reimplementation). `rule_code_hash` is the
  git blob hash of the model module.
- **Model:** knn15 (k = 15, standardised Euclidean distance on
  the F8 features, probability = fraction of the 15 neighbours
  that are up; distance ties break by training-row order).
- **Features (F8, exactly):** mom5, mom20, dist200, rsi14,
  vol30, mom60, dist50, vol_ratio — the set as defined in
  `docs/direction-models-5d-v2-model-card.md`. All closes-only.
  No traded volume is a feature (vol30 / vol_ratio are return
  volatility, computed from closes). The feature set is never
  reduced: a symbol that cannot supply what the rule needs gets
  no model call.
- **Training:** point-in-time on the trailing 1008 bars up to
  and including the entry bar (the same length as the v2 4-year
  fixture). Training rows are the F8 rows inside that window
  whose 5-day-ahead label is known at the entry bar. Fewer than
  1008 bars visible → the model abstains.
- **Decision:** P(up) > 0.5 → up; P(up) < 0.5 → down; P(up) ==
  0.5 → abstain (the daily runner falls back to the price rule
  for that slot). With k = 15 (odd) P(up) is a multiple of 1/15,
  so 0.5 cannot occur in practice; the branch is kept because
  the protocol fixes it.
- **Probability — raw, not calibrated.** P(up) is the raw
  neighbour fraction. This is deliberate, not tuned after the
  fact: the v2 card defines knn15's probability that way, and
  shows the edge is in the RAW probabilities (calibration did
  not clear its own bar for knn15 — see below). The Platt layer
  would also need an expanding fold history the daily runner
  does not maintain. The forward test measures exactly this
  rule; if it fails, it fails as the raw rule.
- **Slot discipline (unchanged):** one call per ticker per 5
  trading days, non-overlapping. The model call takes the slot
  when it issues a direction, else the price rule does. Never
  log while a counting call for the ticker is open (Incident 2).
  Excluded calls (`docs/track-record-exclusions.json`) stay
  excluded. `horizon_days` 5.
- **Call row:** `confidence` = P(up), with `confidence_basis`
  stating it is a measured probability — never the 0.5 neutral
  prior. Thesis names the model, the features, P(up) and the
  training window.

## The v2 backtest numbers (what is being tested forward)

From `docs/direction-models-5d-v2-model-card.md` (Round 13, PR
13.1; run 2026-12-03 on the committed 4-year fixture
`examples/direction-5d-4y-2026-12-03.json` — 1001 closes per
symbol, 2022-12-05 to 2026-12-01; 744 out-of-sample folds per
symbol, 2232 pooled; expanding walk-forward from 252 closes,
5-day horizon, Brier primary). Only knn15 is carried forward —
adaboost_stumps also cleared the bar in v2 but the protocol
fixes knn15 as the forward rule, so adaboost's numbers are
context, not a second forward test.

| Model | Calibrated Brier | Raw Brier | Mean log (cal / raw) | Diff vs raw + 95% CI | vs coin flip |
| --- | --- | --- | --- | --- | --- |
| knn15 | 0.2336 | 0.2364 | 0.6609 / 0.7008 | −0.0028 [−0.0071, +0.0014] | −0.0164 [−0.0221, −0.0105] |
| adaboost_stumps (context only) | 0.2314 | 0.2297 | 0.6642 / 0.6642 | +0.0016 [−0.0017, +0.0048] | −0.0186 [−0.0248, −0.0123] |

knn15 per symbol (mean Brier, calibrated / raw): SPY 0.2298 /
0.2331, AAPL 0.2377 / 0.2388, VT 0.2335 / 0.2372. It beats the
coin flip (0.2500) pooled with the CI excluding zero AND on
every symbol. It does NOT beat its own raw probabilities on
Brier (the calibration CI straddles zero) — the edge is in the
raw kNN probabilities themselves. The 5-day up-rates in the
test folds are high (SPY 0.598, AAPL 0.558, VT 0.600 — the
window includes the 2023–2026 bull market); the pooled
base-rate baseline is 0.2438 and the direction-rule baseline
0.2935 — knn15 beats both pooled. Reliability bins for the
calibrated probabilities sit close to the diagonal where most
folds live (0.555 → 0.534, 0.648 → 0.648, 0.731 → 0.690);
kNN never issues an extreme probability (nothing below 0.2,
nothing above 0.94 in the eval).

Caveats carried from v2, unchanged: consecutive 5-day windows
overlap (4 of 5 days shared), so the bootstrap CIs are
optimistic; the per-symbol check is the guard, and knn15 passes
it on all three symbols. Rounds 11–13 evaluate overlapping
folds of the same symbols — a win here is still a win on
symbols the programme has already looked at three times, so
the edge is provisional until it survives a forward test (this
one) or a fresh symbol set.

## Volumes gate — first check (before any call logic was written)

Live probe 2026-12-09, `fetch_prices_with_volumes` on the
default chain, from this VM:

| Symbol | Serving source | Bars (1y) | Volumes | Model-eligible |
| --- | --- | --- | --- | --- |
| SPY | yahoo | 251 | 251, positive | yes |
| AAPL | yahoo | 251 | 251, positive | yes |
| VT | yahoo | 251 | 251, positive | yes |
| NIFTYBEES.NS | yahoo | 247 | 247, positive | yes |
| ISF.L | yahoo | 254 | 254, positive | yes |
| EURUSD=X | yahoo | 260 | 260, all exactly 0.0 | **no — never** |
| BTC-USD | yahoo (fallback) | 366 | 366, positive | yes, while Yahoo serves |

- **EURUSD=X: no model call, ever, under this gate.** Yahoo
  returns a volumes mapping, but all 1300 values over 5y are
  exactly 0.0 — FX has no traded volume to report. A zero
  volume is treated as "not supplied", never as a real zero.
  The price rule (`mom20_sign`) keeps the slot for EURUSD=X.
- **BTC-USD: eligible only while Yahoo serves.** CoinGecko
  deterministically 404s for `"BTC-USD"` (its id map has
  `"BTC"` → `"bitcoin"`, not `"BTC-USD"`), so the Yahoo
  fallback serves with volumes. If CoinGecko ever served, its
  series is volume-less (and only 90 bars) and the gate
  abstains — fail-closed, no code change needed.
- **Bar depth forced a runner change.** The default 1y fetch
  returns only ~247–366 bars per symbol — far below the
  1008-bar training window, so the model would abstain for
  every symbol, always. The runner therefore fetches 5y
  (`range="5y"`): 1235–1827 bars per symbol on the same probe
  (SPY 1254, AAPL 1254, VT 1254, NIFTYBEES.NS 1235, ISF.L
  1261, EURUSD=X 1300, BTC-USD 1827). That fetch change is
  part of 21.3 (`toolkit/connectors.py` `range_` threading;
  `scripts/track_record_daily.py` default fetch). The deployed
  daily workflow needs NO change: it calls `run_day`, which
  picks up the new rule from the registry. No new workflow file.
- The gate is: the fetched volumes mapping must carry a
  POSITIVE volume for the entry-bar date. A missing mapping, a
  missing entry date, or a non-positive volume all abstain, and
  the price rule takes the slot.

## Scoring forward

- `render_track_record_md` gains a per-rule breakdown
  (`toolkit/track_record.py` `score_settled` gains `per_rule`).
  Pooled numbers are unchanged. The per-rule section scores
  each rule's settled calls separately, against the same naive
  and buy-and-hold baselines on the same calls.
- **No edge is claimed forward until 100 settled knn15_5d
  calls.** The headline stays withheld below 100 settled
  calls, per rule AND pooled — a knn15_5d point-estimate hit
  rate appears only once knn15_5d itself has 100 settled
  calls. Below that the page shows n and the Wilson interval
  only.
- **Forward win condition (fixed here, before any forward call
  exists):** at 100 settled knn15_5d calls, the forward edge is
  claimed only if the knn15_5d hit rate's 95% Wilson interval
  lies entirely above 50% (the coin flip on the same calls).
  Anything less — including a point estimate above 50% with an
  interval touching or crossing it — is published as "no edge
  forward", not as a win. The naive and buy-and-hold baselines
  on the same 100 calls are reported alongside, never as a
  substitute bar.

## Round 22, PR 22.2 — the calibration history (§22.2)

P(up) stays raw v1.1.0. This PR builds the history and the
evaluation that would ever justify changing that — it does NOT
switch P(up).

### The fold-history store

- **File:** `fold-history.jsonl` on the data branch
  (`data/track-record`), next to `calls-v2.jsonl` — data, never
  a main-branch file. Append-only, hash-chained with the same
  `prev_hash` discipline as the calls log
  (`toolkit/fold_history.py`); `verify_fold_chain` fails loudly
  on a broken link or a duplicate row.
- **One row per settled knn15_5d prediction**, appended by the
  daily runner when it SETTLES a knn15_5d call (the realised
  outcome is known only at settlement) — reusing the existing
  settlement path, not a new workflow. Fields:
  `prediction_date`, `symbol`, `rule_id`, `rule_version`,
  `p_up_raw` (the raw P(up) the call logged as `confidence`),
  `realised_direction` (`"up"` iff the realised close is above
  the entry close, else `"down"` — a zero realised return counts
  as `"down"`, the same rule `settle_call` uses for its
  `outcome_up`, so the fold outcome and the track-record Brier
  agree on every settled call), `horizon_days` (5), `source`
  (`forward` | `backtest`), `training_window_bars` (1008 for
  knn15_5d v1.1.0, recorded on the call row at log time).
  Price-rule settlements append nothing (their 0.5 is a neutral
  prior, not a measured P(up)). This PR appends NO live rows
  itself.
- **Backfill: NOT retained — the store starts empty.** The
  protocol allowed seeding from the v2 walk-forward's per-fold
  (P(up), realised direction) pairs ONLY if the eval harness
  verifiably retained them as out-of-fold, point-in-time
  records. It did not. Verified 2026-12-10 from the harness
  and its committed outputs:
  - `scripts/evaluate_direction_models_5d_v2.py` writes only
    aggregate stats to its output JSON (per-symbol, pooled,
    reliability bins, 11.3-window subset) — no per-fold records
    anywhere in the written `out` dict.
  - The committed `docs/direction-models-5d-v2-eval-results.json`
    has top-level keys `calibration`, `evaluated_entries`,
    `feature_sets`, `fixture`, `fixture_as_of`,
    `fixture_run_date`, `horizon_days`, `new_model_bars`,
    `per_symbol`, `pooled`, `protocol`, `protocol_section`,
    `range`, `reliability_bins`, `run_date`, `symbols`,
    `train_size`, `verdict`, `window_11_3_subset` — no
    per-fold list; the single occurrence of "origin" in the
    file is inside a note string, not a record.
  - The fixture `examples/direction-5d-4y-2026-12-03.json`
    holds only (date, close) pairs per symbol — no fold pairs.
  - The folds existed only in memory during the v2 run
    (`walk_forward_direction_5d` returns them; nothing
    persists them).
  - So: no reconstruction, no re-tuning. The store starts
    empty and holds forward rows only.

### The evaluation

- **Module:** `toolkit/calibration_eval.py` (stdlib only),
  CLI `scripts/evaluate_fold_history.py`. Same method as v2:
  expanding Platt (logistic on raw P(up), fitted only on past
  fold-history rows, once ≥ 30 past rows exist — the evaluated
  row's outcome is never in its own fit), Brier (calibrated vs
  raw) on all rows in the evaluated set, 95% CI from a paired
  bootstrap on the per-row Brier differences (2000 resamples,
  seed 20261130, `toolkit.forecast_harness.paired_bootstrap_ci`).
  The calibrated-only slice is reported alongside, as in v2.
- **The bar (pre-registered in `docs/round-22-protocol.md`
  §22.2, unchanged):** the switch to calibrated P(up) (rule
  v1.2.0) requires ≥ 100 settled FORWARD rows in the store AND
  the calibrated-vs-raw Brier difference 95% CI entirely below
  zero. Until then P(up) stays raw v1.1.0. The switch itself is
  a later PR, not this one. CI scope (clarification recorded as
  a dated amendment in the protocol, 2026-12-10 — the bar
  itself is unchanged): the bar's CI is the store-wide
  evaluation CI, and the forward-only slice is reported
  alongside it; the two coincide while the store holds forward
  rows only, which is the case by construction today.

### Current verdict at build time (2026-12-10)

- **Verdict: insufficient history.** The store holds **0 rows
  (0 forward, 0 backtest)** — no backfill was retained (above),
  and no knn15_5d call has settled yet (the first forward call
  is logged by the next daily run after M3, and settles 5
  trading days after that). `scripts/evaluate_fold_history.py`
  on the empty store: "only 0 settled forward rows in the
  store; the switch bar needs >=100". No Brier numbers exist to
  report — nothing is scored, nothing is claimed.
- **P(up) stays raw v1.1.0.** At one call per ticker per 5
  trading days across at most 6 eligible tickers, 100 settled
  forward rows is months away — the verdict cannot be rushed,
  and the bar cannot be met on backtest rows (they do not count
  toward the 100).

## Round 27, PR 27.3 — forward-clock diagnostics (§27.3)

The code path is live; no model call has been logged yet. Those
are separate facts, and until now the run summary could not tell
"the model has not called yet" apart from "the model cannot
call": it lost why a slot did not produce a `knn15_5d` call.
This PR adds observability only.

- **What changed:** the daily runner's run summary gains an
  additive `forward_clock_diagnostics` mapping, one structured
  entry per watchlist symbol (SPY, AAPL, VT, NIFTYBEES.NS, ISF.L,
  EURUSD=X, BTC-USD), derived from the runner's own state at
  decision time. Each entry records `reason`, `outcome`
  (`model_call_made` | `price_rule_fallback` | `no_call`),
  `model_abstention_reason`, `fallback_rule_id`, and a `detail`
  mapping (entry-bar date, bars visible, entry volume, blocking
  call, or next-due date, as applicable). Reasons:
  `model_call_made`, `open_counting_call_blocking`,
  `cooldown_not_yet_due`, `already_logged_that_day`,
  `stale_bars`, `fetch_failure`, `missing_volumes`,
  `missing_entry_bar_volume`, `zero_entry_bar_volume`,
  `fewer_than_1008_bars`, `model_abstention_other`,
  `price_rule_fallback` (the outcome when a model abstention
  reason is recorded and the price rule takes the slot, with the
  rule named in `fallback_rule_id`), and
  `price_rule_abstained` (the model abstention reason is
  preserved in its own field). Gate precedence mirrors the
  model's own order — volumes mapping, entry-bar volume, then
  the 1008-bar window — and an already-logged same-day call is
  named before the open-call block it also causes, because that
  is why a same-day re-run logs nothing. A refused run
  (incomplete bar / unknown session state) still raises before
  any summary exists.
- **What did not change:** no call-log schema or content change,
  no rule definition change, no slot-discipline change, no
  settlement change, no fold-history schema change, no workflow
  change, no live data change. This PR logs no live call.
  `toolkit/knn15_5d_call.py` is **not modified** — the abstention
  classifier is runner-side — so `model_code_hash()` does not
  move while the rule version stays 1.1.0.
- **EURUSD=X** is now diagnosable from the summary alone: its
  entry-bar volume is zero, so every due slot records
  `zero_entry_bar_volume` with a `mom20_sign` price-rule
  fallback, instead of silently never receiving a model call.

### Dated live state (2026-12-11, from script output)

Read from the `data/track-record` branch via the GitHub API and
counted by script on 2026-12-11 (branch tip
`8f95f9357fcfb71a95c79bab40ed555fb2439446`, last commit
2026-12-10T10:11:52Z; main
`59d819fa0dd93bcb29897a531e6abb84c495eb34`):

- **20 calls logged: 13 settled, 7 open.** Rule counts:
  13 `sma50_trend`, 7 `mom20_sign`, **0 `knn15_5d`**.
- **Fold-history store: 0 rows** (0/100 toward the calibration
  switch bar).
- **P(up) is still raw** (v1.1.0); no calibration switch has
  been made or justified.
- **No model call has been logged, and no forward edge is
  claimed.** The headline remains withheld below 100 settled
  calls. The forward model-call clock has not started; what has
  started is the ability to see, per symbol and per run, exactly
  which gate is keeping it from starting.

## Round 28, PR 28.2 — persisted run summaries (§28.2)

The 27.3 diagnostics live in the run summary, which until now
survived only in Actions job logs. PR 28.2 makes every
completed run's summary a durable, append-only repository
record: `run_day` appends the summary dict as one JSON line to
`run-summaries.jsonl` beside the calls file (exactly once per
completed run; a refused run appends nothing), and `publish()`
carries it to the data branch under the same append-only
invariant as every other `*.jsonl` output — a missing local
summaries file publishes as empty only at genesis, and remote
rows with a missing or non-extending local file refuse the
publish loudly. `scripts/forward_clock_rollup.py` (read-only,
local path, no network) turns the persisted summaries into a
per-symbol blocker census: runs observed, counts by diagnostic
reason and outcome, first/last run dates, and the `knn15_5d`
model-call count. Logging behaviour is otherwise unchanged: no
call-log schema change, no slot-discipline change, no
settlement change, no fold-history schema change, and
`toolkit/knn15_5d_call.py` is **not modified**, so
`model_code_hash()` does not move. This PR logs no live call.

### Dated live state (2026-12-12, from script output)

Read from the `data/track-record` branch via the GitHub API
(contents endpoint, `ref=data/track-record`) and counted by
script on 2026-12-12 (branch tip
`12ceb757d0a2bcb5f4876d2f5d039e580b7e4a35`, last commit
2026-12-11T11:25:24Z; 39 rows: 23 calls, 16 settlements):

- **23 calls logged: 16 settled, 7 open.** Rule counts:
  13 `sma50_trend`, 7 `mom20_sign`, **3 `knn15_5d`**.
- **The model-call clock started on 2026-12-11.** The three
  `knn15_5d` calls (SPY, AAPL, VT) were logged 2026-12-11 by
  scheduled run 48772886398 on pre-27.3 code (`59d819f`), so
  they carry no diagnostics and why those slots produced model
  calls is not retrospectively diagnosable. All three are open.
- **Fold-history store: 0 rows** (0/100 toward the calibration
  switch bar) — no `knn15_5d` call has settled yet.
- **P(up) is still raw** (v1.1.0); no calibration switch has
  been made or justified.
- **No diagnosed run exists yet.** PR #119 (27.3 diagnostics)
  merged 2026-12-12 07:57 UTC; the most recent Daily track
  record run (workflow 417173393) at this reading is
  48772886398, 2026-12-11 — pre-diagnostics. The first
  diagnosed runs will be the first entries in
  `run-summaries.jsonl` once this PR and the workflow seed
  step land.
- **No forward edge is claimed.** Three open model calls are
  not evidence. The headline remains withheld below 100
  settled calls; the only honest statement remains "backtest
  edge, forward test running" — now with the clock running and
  every future run's gate outcomes on the record.

## Round 29, PR 29.2 — first blocker census (§29.2)

PR 28.2 made every run summary durable; this PR produces the
first blocker census from those records and fixes the top
observed code-side blocker only if the evidence names one. It
changes no logging behaviour in advance of evidence.

- **What changed:** `scripts/blocker_census.py` (read-only,
  local path, no network) reproduces the
  `forward_clock_rollup.py` census over exactly the persisted
  rows it is pointed at and classifies every observed
  diagnostic reason under the §29.2 rules — **code-side
  blocker** (runner logic prevents a slot outcome the design
  intends, observed in at least one persisted run whose
  session is a US trading day under the repo's US calendar),
  **by-design abstention** (an intended gate, explicitly
  including `zero_entry_bar_volume` for EURUSD=X and
  `open_counting_call_blocking` while model calls are open),
  **market-calendar** (weekend/holiday/stale-bar shapes
  explained by the session calendar), and **insufficient
  evidence** (observed only in non-trading-day runs, or too
  few rows to classify). `model_call_made` is recorded as the
  achieved slot outcome, not force-fitted into a blocker
  class. The classification is mechanical where the
  diagnostic fields prove the runner at fault (a staleness
  gate whose own fields are inconsistent or whose expected
  date cannot be a completed trading bar; the 1008-bar
  fetch-range shape) and conservative everywhere else: a
  reason whose fields cannot separate runner logic from data
  supply (missing entry-bar volume, missing volumes on
  equities, fetch failures) is insufficient evidence, never a
  guessed blocker. The census artifact is committed at
  `docs/blocker-census-29-2.json`, generated by the script
  from the API-fetched rows, with its fetch provenance
  recorded in the artifact.
- **Fix rule (pre-registered):** at most one blocker is
  fixed — the most frequent code-side blocker reason by
  trading-day observations across symbols — runner-side only,
  with synthetic tests first. No change to
  `toolkit/knn15_5d_call.py` rules, slot discipline,
  settlement, or any schema; a blocker inside
  `knn15_5d_call.py` would be recorded for a future
  pre-registered item, never fixed mid-clock, because
  changing model rules under open calls would move
  `model_code_hash()`. The hash does not move in this round.
- **What did not change:** no call-log schema or content
  change, no slot-discipline change, no settlement change,
  no fold-history schema change, no workflow change, no live
  data change. This PR logs no live call and settles none.

### Census at build time (2026-12-13, from script output)

Fetched from the `data/track-record` branch via the GitHub
API (contents endpoint, `ref=data/track-record`) at build
time and again before finalising; the final fetch governs.
Script output quoted, never reconstructed:

- `run-summaries.jsonl`: **1 row**, run date **2026-12-13**
  (blob `2a55d2bb27a56a764e9a9f46da5f4b08ee6052d2`; branch
  tip `305f071b47407280b2854dc43abc145a0ee766e1`, last commit
  2026-12-13T09:28:41Z). At the build's first fetch
  (2026-12-13 ~06:05Z) the file did not exist yet (API 404;
  most recent run 48970127378, 2026-12-12T11:43Z, pre-28.2
  code). The first post-28.2 daily run — 49092811789,
  2026-12-13T09:28Z, head `f5a178c` — landed during the
  build and wrote the first persisted summary: as_of
  2026-12-13, run started 2026-12-13T09:28:38Z, 0 calls
  logged, 0 settled, 0 missed days, n_settled 16. Its
  session is a Sunday — not a US trading day.
- `forward_clock_rollup.py` over exactly that row:
  `runs observed: 1`, run dates 2026-12-13 .. 2026-12-13;
  every symbol (SPY, AAPL, VT, NIFTYBEES.NS, ISF.L,
  EURUSD=X, BTC-USD) observed once with reason
  `open_counting_call_blocking=1`, outcome `no_call`, and
  `knn15_5d` model calls 0. Per-symbol top reason for every
  symbol is therefore `open_counting_call_blocking`.
- **Classification table** (script output,
  `docs/blocker-census-29-2.json`): the single observed
  reason, classified per symbol —

  | Symbol | Reason | Class | Evidence |
  | --- | --- | --- | --- |
  | SPY | `open_counting_call_blocking` | by-design abstention | protocol-named: blocking rule `knn15_5d` (call 2026-12-11, bar 2026-12-10) — slot discipline while model calls are open |
  | AAPL | `open_counting_call_blocking` | by-design abstention | protocol-named: blocking rule `knn15_5d` (call 2026-12-11, bar 2026-12-10) |
  | VT | `open_counting_call_blocking` | by-design abstention | protocol-named: blocking rule `knn15_5d` (call 2026-12-11, bar 2026-12-10) |
  | NIFTYBEES.NS | `open_counting_call_blocking` | by-design abstention | slot discipline (incident 2): blocking rule `sma50_trend` (call 2026-11-19, bar 2026-11-17) |
  | ISF.L | `open_counting_call_blocking` | by-design abstention | slot discipline (incident 2): blocking rule `sma50_trend` (call 2026-11-19, bar 2026-11-17) |
  | EURUSD=X | `open_counting_call_blocking` | by-design abstention | slot discipline (incident 2): blocking rule `mom20_sign` (call 2026-12-09, bar 2026-12-08) |
  | BTC-USD | `open_counting_call_blocking` | by-design abstention | slot discipline (incident 2): blocking rule `mom20_sign` (call 2026-11-19, bar 2026-11-17) |

  Every slot was already occupied by an open counting call,
  so no slot reached the model gate: EURUSD=X's
  protocol-named `zero_entry_bar_volume` shape was not
  observed this run (the slot block precedes the volumes
  gate), and no other diagnostic reason appears in the
  census. No reason classifies as code-side blocker,
  market-calendar, or insufficient evidence on this row —
  the one observed reason is by-design on every symbol, and
  the run's Sunday session could not have evidenced a
  code-side blocker in any case (§29.2 requires a persisted
  trading-day run).
- **Fix decision: no code fix.** No reason classifies as a
  code-side blocker, so under the pre-registered fix rule
  no runner fix is made: the item's substance is the
  published census and classification, and that is the
  valid outcome here. Fixing a blocker not observed in a
  persisted trading-day run would fail the item. What the
  first persisted row does prove is the 28.2 durability
  chain end to end — the run's diagnostics survived as a
  repository record and the census reproduced from that
  record alone. The first trading-day evidence arrives
  with the next daily runs (2026-12-14 onward); the census
  script and artifact regenerate from those rows alone,
  and only then can a code-side blocker be named.

### Dated live state (2026-12-13, from script output)

Read from the `data/track-record` branch via the GitHub API
and counted by script on 2026-12-13 (branch tip
`305f071b47407280b2854dc43abc145a0ee766e1`, last commit
2026-12-13T09:28:41Z; 39 rows: 23 calls, 16 settlements —
the 2026-12-13 run logged and settled nothing):

- **23 calls logged: 16 settled, 7 open.** Rule counts:
  13 `sma50_trend`, 7 `mom20_sign`, **3 `knn15_5d`**.
- **The three model calls are still open.** SPY, AAPL and VT,
  logged 2026-12-11 (bar date 2026-12-10, all "up": P(up)
  0.600, 0.533, 0.667), have not settled; their 5-day horizon
  puts the earliest settlements around 2026-12-16–18. No
  outcome is reported for them because none exists yet —
  settlement logic is not touched by this PR.
- **Fold-history store: 0 rows** (0/100 toward the
  calibration switch bar) — no `knn15_5d` call has settled
  yet.
- **P(up) is still raw** (v1.1.0); no calibration switch has
  been made or justified.
- **No forward edge is claimed.** Three open model calls are
  not evidence. The headline remains withheld below 100
  settled calls; the only honest statement remains "backtest
  edge, forward test running" — with the blocker census now
  able to say, from persisted records alone, exactly which
  gate is keeping the clock from advancing, once the first
  persisted rows land.

## Round 30, PR 30.2 — first trading-day blocker census (§30.2)

PR 29.2's census covered one Sunday row. This PR produces the
first trading-day census from the persisted rows with run
dates from 2026-12-14 onward, reports the first `knn15_5d`
settlements if they have landed, and fixes the top observed
code-side blocker only if the evidence names one. It changes
no logging behaviour in advance of evidence.

- **What changed:** `scripts/blocker_census.py` gains only
  census bookkeeping — a `--protocol` label, a `--since-date`
  step-1 count block (rows on or after the date, and how
  many of those are US trading days), and trading-day run
  fields derived from the per-run calendar flags. The
  §29.2 classification rules are reused unchanged, and the
  census artifact is committed at
  `docs/blocker-census-30-2.json`, generated by the script
  from the API-fetched rows with fetch provenance recorded.
- **Fix rule (pre-registered, §30.2):** at most one blocker
  is fixed — the most frequent code-side blocker in the
  trading-day census — runner-side only, synthetic tests
  first. No change to `toolkit/knn15_5d_call.py` rules, slot
  discipline, settlement, or any schema; a blocker inside
  `knn15_5d_call.py` would stop the item at the census and
  be recorded for a future pre-registered item, because
  changing model rules mid-clock would move
  `model_code_hash()` under open calls. The hash does not
  move in this round (`toolkit/knn15_5d_call.py` is not
  modified).
- **What did not change:** no call-log schema or content
  change, no slot-discipline change, no settlement change,
  no fold-history schema change, no workflow change, no
  live data change. This PR logs no live call and settles
  none.

### Trading-day census at build time (2026-12-14, from script output)

Fetched from the `data/track-record` branch via the GitHub
API (contents endpoint, `ref=data/track-record`) at build
time; script output quoted, never reconstructed:

- `run-summaries.jsonl`: **2 rows** in total (blob
  `d18d77d6ccd3c8b514466d8d0ab9775d0ab31f4c`; branch tip
  `2321365e32a50f2e26028ca1e517a7f0697f9611`, last commit
  2026-12-14T09:52:38Z; fetched 2026-12-14T09:59:44Z). Rows
  with run dates on or after 2026-12-14: **1** — run date
  2026-12-14, a Monday and a US trading day under the
  repo's US calendar (weekday minus listed NYSE holidays).
  Trading-day rows in the full fetched set: **1 of 2** (the
  other row is the 2026-12-13 Sunday row PR 29.2 censused).
  The 2026-12-14 row: run started
  2026-12-14T09:52:33Z, 0 calls logged, 0 settled, 0
  missed days, n_settled 16; last bar dates 2026-12-11 for
  SPY/AAPL/VT and 2026-12-14 for BTC-USD/EURUSD=X/ISF.L/
  NIFTYBEES.NS.
- `forward_clock_rollup.py` over exactly the 2 fetched
  rows: `runs observed: 2`, run dates 2026-12-13 ..
  2026-12-14; every symbol (SPY, AAPL, VT, NIFTYBEES.NS,
  ISF.L, EURUSD=X, BTC-USD) observed twice with reason
  `open_counting_call_blocking=2`, outcome `no_call`, and
  `knn15_5d` model calls 0. Per-symbol top reason for
  every symbol, on the trading-day row as on the Sunday
  row, is `open_counting_call_blocking`.
- **Classification table** (script output,
  `docs/blocker-census-30-2.json`): the single observed
  reason, classified per symbol over both rows, with the
  2026-12-14 trading-day run recorded on every entry —

  | Symbol | Reason | Class | Trading-day evidence (2026-12-14) |
  | --- | --- | --- | --- |
  | SPY | `open_counting_call_blocking` | by-design abstention | protocol-named: blocking rule `knn15_5d` (call 2026-12-11, bar 2026-12-10) — slot discipline while model calls are open |
  | AAPL | `open_counting_call_blocking` | by-design abstention | protocol-named: blocking rule `knn15_5d` (call 2026-12-11, bar 2026-12-10) |
  | VT | `open_counting_call_blocking` | by-design abstention | protocol-named: blocking rule `knn15_5d` (call 2026-12-11, bar 2026-12-10) |
  | NIFTYBEES.NS | `open_counting_call_blocking` | by-design abstention | slot discipline (incident 2): blocking rule `sma50_trend` (call 2026-11-19, bar 2026-11-17) |
  | ISF.L | `open_counting_call_blocking` | by-design abstention | slot discipline (incident 2): blocking rule `sma50_trend` (call 2026-11-19, bar 2026-11-17) |
  | EURUSD=X | `open_counting_call_blocking` | by-design abstention | slot discipline (incident 2): blocking rule `mom20_sign` (call 2026-12-09, bar 2026-12-08) |
  | BTC-USD | `open_counting_call_blocking` | by-design abstention | slot discipline (incident 2): blocking rule `mom20_sign` (call 2026-11-19, bar 2026-11-17) |

  Every slot was already occupied by an open counting
  call on the trading-day run too, so no slot reached the
  model gate: EURUSD=X's protocol-named
  `zero_entry_bar_volume` shape was again not observed
  (the slot block precedes the volumes gate), and no other
  diagnostic reason appears in the census. No reason
  classifies as code-side blocker, market-calendar, or
  insufficient evidence — on a persisted US-trading-day
  run, the only observed reason is by-design slot
  discipline on all seven symbols. That is the first
  trading-day evidence the census machinery has produced,
  and it evidences no runner fault: the runner logged
  nothing because the design says it must not.
- **Fix decision: no code fix.** No reason classifies as a
  code-side blocker, so under the pre-registered fix rule
  no runner fix is made: the item's substance is the
  published trading-day census and classification, and
  that is the valid no-fix outcome. The synthetic tests
  include the negative control — a field-provable
  fetch-range shape on a trading-day row would name a fix
  candidate through the same machinery — so the no-fix
  outcome is evidence, not a blind spot. Fixing a blocker
  not observed in a persisted trading-day run would fail
  the item. What the trading-day row does prove is that
  the clock's current stall is slot discipline, not
  runner logic: the three model slots stay occupied until
  their calls settle, and the four price-rule slots stay
  occupied by their own open calls.

### Dated live state (2026-12-14, from script output)

Read from the `data/track-record` branch via the GitHub
API and counted by script on 2026-12-14 (branch tip
`2321365e32a50f2e26028ca1e517a7f0697f9611`, last commit
2026-12-14T09:52:38Z; 39 rows: 23 calls, 16 settlements —
the 2026-12-14 run logged and settled nothing):

- **23 calls logged: 16 settled, 7 open.** Rule counts:
  13 `sma50_trend`, 7 `mom20_sign`, **3 `knn15_5d`**.
  Settled by rule: 11 `sma50_trend`, 5 `mom20_sign`,
  0 `knn15_5d`.
- **None of the three model calls has settled.** SPY,
  AAPL and VT, logged 2026-12-11 (bar date 2026-12-10,
  all "up": P(up) 0.600, 0.533, 0.667), are still open in
  the log; their 5-day horizon puts the earliest
  settlements around 2026-12-16–18, after this build.
  No outcome is reported for them because none exists
  yet — settlement logic is not touched by this PR, and
  the log is read-only.
- **Fold-history store: 0 rows** (0/100 toward the
  calibration switch bar) — no `knn15_5d` call has settled
  yet, so no fold row has been appended.
- **P(up) is still raw** (v1.1.0); no calibration switch
  has been made or justified.
- **Freshness guard: PASS** against the API-fetched log
  (n=16 settled) — the committed track-record page and
  README badge already match the live log, so no
  re-render was required and the log was not touched.
- **No forward edge is claimed.** Three open model calls
  are not evidence. The headline remains withheld below
  100 settled calls; the only honest statement remains
  "backtest edge, forward test running" — now with the
  first trading-day census able to say, from persisted
  records alone, that the clock is waiting on slot
  discipline and the first settlements, not on a runner
  fault.

## What this does NOT claim

- No edge is claimed forward from the v2 backtest alone. The
  backtest numbers above are the hypothesis; the forward log is
  the test. Until 100 knn15_5d calls have settled, the only
  honest statement is "backtest edge, forward test running".
- The 1-day direction verdict ("no edge") is untouched, and
  adaboost_stumps is not forward-tested by this PR — its v2
  numbers are context only.
- The old price rules (`sma50_trend`, `mom20_sign` v1.0.0)
  are untouched. Their calls keep logging (including for
  EURUSD=X, which never gets a model call) and keep scoring
  under their own per-rule rows.

## What still keeps this from being the most advanced, and why

- The forward clock started on 2026-12-11 (three knn15_5d
  calls, all open, pre-diagnostics — see the 2026-12-14 dated
  live state above), but at one call per ticker per 5 trading
  days across at most 6 eligible tickers, 100 settled knn15_5d
  calls is months away — the verdict cannot be rushed. What
  PR 28.2 adds is that every future run's gate outcomes are
  persisted, what PR 29.2 adds is the census that
  classifies them, and what PR 30.2 adds is the first
  trading-day census: the 2026-12-14 row shows every slot
  blocked by design by an open counting call, the three
  model slots included, with no code-side blocker named
  and therefore no fix made. The clock now waits on the
  first settlements (~2026-12-16–18); only once slots free
  up can the census observe the model gate itself on a
  trading day, and until a persisted trading-day run names
  a code-side blocker, none can be fixed, and none is.
- EURUSD=X can never contribute a model call (no traded
  volume), and BTC-USD contributes only while Yahoo serves, so
  the forward test is effectively 5–6 tickers, not 7.
- The backtest edge was found on the same three symbols the
  programme has evaluated three times; the forward test runs on
  the same watchlist. A fresh symbol set is still the cleaner
  out-of-sample check, and it is not part of this round.
