# Round 22 protocol — PRE-REGISTERED before any 22.x implementation is tuned

> DRAFT — written 2026-12-10 by the Round 22 coordinator. To be committed
> as `docs/round-22-protocol.md` on branch `round-22-protocol`. Nothing in
> this file may be tuned after the first 22.x implementation commit without
> a dated, written amendment recorded here.

Base: main at `eca8929` (PR #103 merge, Round 21 complete).
Final Round 21 state (verified via API, `status.json` on main, 2026-12-10):
**1929 collected, 1920 fast passed, 1 skipped, 8 slow, 92% coverage.**

Live track-record state (verified via API, `calls-v2.jsonl` on
`data/track-record`, 2026-12-10): **20 calls, 13 settled, 7 open**
(13 sma50_trend, 7 mom20_sign). **0 knn15_5d rows** — the forward clock
starts at M3 (`eca8929`); the first forward call is logged by the next
daily run after merge, and had not landed as of 2026-12-10 ~03:25 NPT.
No 22.x PR touches the log or fixes the page by hand.

Volatility-ledger state, CORRECTED (verified via API, 2026-12-10 — the
Round 21 audit's "0 rows / never deployed" claim was wrong; the deployed
file's stale "STAGED, NOT DEPLOYED" header comment misled it):
- The `daily-volatility-ledger` workflow IS deployed and ACTIVE on main
  (workflow id 433593695). 12 runs total; the last 5 scheduled runs all
  completed with conclusion "success" (most recent 9 Dec 2026 06:58 UTC).
  Do NOT re-deploy it.
- The ledger on branch `data/volatility-ledger`
  (`volatility-ledger.jsonl`) holds **126 rows: 66 forecasts + 60 scores**,
  forecast dates 2026-11-28 → 2026-12-09, models naive/ewma/garch_lite
  22 each. Forecasts by symbol: BTC-USD 27, EURUSD=X 24, ISF.L 15 —
  only 3 of 7 watchlist symbols supply data. SPY, AAPL, VT and
  NIFTYBEES.NS have **0 rows each**. Scores link to forecasts by
  `forecast_id` and carry no symbol field.
- Honest position: the volatility forward test EXISTS and is ticking
  (66 forecasts, 60 scored over 12 days), but it is far from 100 scored
  per symbol and 4 of 7 symbols supply nothing.

Agents-repo state, CORRECTED (verified via API, 2026-12-10 — the Round 21
audit's "18 agents, 10 runbooks" claim was also wrong):
- `agents.json` lists 42 entries including 1 guide file; the README
  agrees: **41 agents + 1 guide, 12 runbooks**. The repo description
  ("36 agents, 12 runbooks") is wrong on the agent count only — the
  runbook count (12) is correct.
- True split: NEPSE 18 (9-agent team + 8 sector agents + Nepal Market
  Researcher) — that half of the description is right. World 23, not 18
  (the 18 market-agnostic agents plus 5 newer ones:
  us-large-cap-fundamentals, etf-index, fx-macro, crypto, earnings).
  Correct description for the parent browser action: "41 agents,
  12 runbooks. NEPSE: 18 agents (9-agent team + 8 sector agents +
  Nepal Market Researcher). World: 23 market-agnostic agents + a global
  rules team in the companion toolkit." The description fix stays a
  parent action, not a code PR.

Binding rules (Round 20/21 runbooks, unchanged): max 3 PRs, PRs only,
pre-register first, never touch track-record files or logged calls
(22.2 ADDS fold-history rows only through the deployed daily runner's
settlement path — it does not edit any existing row), never force-push
main, never touch PR #29, no new core dependencies, no network in tests,
numbers from scripts never typed, publish failures, never claim an edge
before it is proven forward, research only, no live trading or order
execution.

Merge order: 22.1, then 22.2, then 22.3. All three branches contain this
protocol commit as their first commit. The three PRs are independent
(different files, different areas); they are built in parallel in
separate worktrees and rebased onto the moving main in merge order.

## §22.1 — Volatility-ledger symbol gap: diagnose + restore the missing symbols

The forward volatility test runs but is blind on 4 of 7 symbols. The
runner (`scripts/volatility_ledger_daily.py`) iterates all of
`vl.WATCHLIST` (7 symbols) and records every missed day with a reason
in `data/volatility-ledger/missed_days.jsonl` on the data branch — so
the evidence for the gap already exists; the cause must be read from it,
not assumed.

- Step 1 — diagnosis, reported BEFORE any fix is written: read the
  missed-days file on the `data/volatility-ledger` branch and the recent
  workflow runs' conclusions; reproduce the missing-symbol behaviour
  locally with frozen data (no network). Report the per-symbol reason
  (fetch failure, entry-bar incomplete, window too short, or other).
- Step 2 — fix the cause in-repo, whatever the evidence says: fetch
  path, bar-completeness logic, window logic, or workflow schedule.
  The workflow file is already deployed, so a schedule edit inside the
  existing file (only if the diagnosis says the schedule is the cause)
  takes effect on merge. No new workflow is deployed.
- Guardrails: no change to the forecast models (naive/ewma/garch_lite),
  no change to the ledger schema, no touching existing ledger rows, no
  re-deploy of the workflow.
- Win condition: at least one previously-missing symbol's forecasts are
  restored (proven on frozen data; live confirmation comes from the
  deployed workflow's subsequent runs), OR a documented per-symbol reason
  it cannot supply, with the fix applied to the ones that can. This PR
  logs NO live forecasts — only the deployed workflow does.
- Expected: +~15 tests (missed-day reproduction fixtures + fix tests).

## §22.2 — Calibrated forward probabilities: fold-history store + calibration evaluation + protocol amendment

The 21.3 judgment call recorded P(up) as the RAW knn15 neighbour
fraction. The v2 card
(`docs/direction-models-5d-forward-model-card.md`) shows why: on the
v2 walk-forward (744 out-of-sample folds per symbol, 2232 pooled),
knn15 calibrated Brier 0.2336 vs raw 0.2364, diff −0.0028 with 95% CI
[−0.0071, +0.0014] — the CI straddles zero, so calibration did NOT
clear its own bar. The Platt layer also needs an expanding fold history
the runner does not maintain. This PR builds that history and the
evaluation — it does NOT switch P(up).

- Store: append-only, hash-chained (same `prev_hash` discipline as
  `calls-v2.jsonl`), one row per settled knn15_5d prediction:
  `prediction_date`, `symbol`, `rule_id`, `rule_version`, `p_up_raw`,
  `realised_direction`, `horizon_days`, `source` (`forward` |
  `backtest`), `training_window_bars`. The daily runner appends a row
  when it SETTLES a knn15_5d call (the realised outcome is known only
  at settlement) — reusing the existing settlement path, not a new
  workflow. This PR appends NO live rows itself.
- Backfill: the v2 walk-forward's per-fold (P(up), realised direction)
  pairs may seed the store with `source=backtest` ONLY if the eval
  harness verifiably retained them as out-of-fold, point-in-time
  records. If it did not retain them, the store starts empty — no
  reconstruction, no re-tuning. The builder verifies this from the
  harness and records the answer either way.
- Evaluation: a stdlib-only module that reads the store, fits Platt
  (logistic on raw P(up)), and reports Brier (calibrated vs raw) with
  a bootstrap 95% CI on the difference, same method as v2.
- The bar (pre-registered, this protocol): the switch to calibrated
  P(up) (rule v1.2.0) requires ≥100 settled FORWARD rows in the store
  AND the calibrated-vs-raw Brier difference 95% CI entirely below
  zero. Until then P(up) stays raw v1.1.0. The switch itself is a later
  PR, not this one.
- Current verdict at build time: the evaluation runs on whatever the
  store holds (backfill if retained, else empty) and the verdict —
  including "insufficient history" — is published in the model card,
  whatever it is.
- Amendment 2026-12-10 (22.2 build — clarification, the bar is
  UNCHANGED): (a) Backfill finding — the v2 harness did NOT retain
  per-fold records (verified from the harness and its committed
  outputs: `scripts/evaluate_direction_models_5d_v2.py` writes only
  aggregate stats; `docs/direction-models-5d-v2-eval-results.json`
  holds no per-fold list; the fixture holds only (date, close)
  pairs; folds existed only in memory during the run). The store
  therefore starts empty, with forward rows only — no
  reconstruction, no re-tuning. (b) CI scope — the bar's CI is the
  store-wide expanding-Platt evaluation CI, and the forward-only
  slice is reported alongside it; the two coincide while the store
  holds forward rows only, which is the case by construction. The
  bar itself (≥100 settled FORWARD rows AND the CI entirely below
  zero) is unchanged.
- Expected: +~20 tests (store append/chain tests, evaluation on
  synthetic data, runner-hook tests).

## §22.3 — MD&A body read: measure the unchanged figure rule over the MD&A body

The 21.2 passage read scored only the first 600 characters of each
frozen MD&A section (heading + boilerplate "read in conjunction with"
preamble). The MD&A body behind the heading was never read. This PR
reads it — with the rule frozen.

- Scope: the 8 surveyed frozen MD&A exhibits (4 from 20.1 — AAPL,
  MSFT, SAP, ASML — and 4 from 21.1 — NVDA, AMZN, GOOGL, META),
  stored in `examples/annual-mda-*.json`. The 4 UNKNOWN wave-2 filers
  have no frozen MD&A and are not covered. If a 20.1 exhibit lacks the
  `mda_text` field in the same format, it is UNKNOWN with reason.
- Body read (fixed, mechanical): after the 600-char preamble, fixed
  2,000-character chunks — chunks 1–5 per exhibit (chars 600–10,600),
  40 chunk reads total. Chunking is required, not a whole-section scan:
  the figure rule's channel (a) returns the FIRST percentage-plus-
  direction-word in the text, so a whole-section scan would report
  whichever mention comes first in document order (documented in the
  21.2 module).
- Scorers frozen: the SAME live scorers as 19.3/21.2 — negation-aware
  lexicon (16.2) and unified figure rule (17.1 + 20.3 spelled-out rule),
  channel (a) only, combined via the SAME 18.1 `combine_scores`. No
  widening, no lexicon change, no threshold change. Body scores are
  reported ALONGSIDE the passage read, never merged into it.
- Win condition: the body read is published per chunk
  (figure/combined/reason) with the read rate; no pass/fail on the rate
  — it is a measurement. If body chunks carry figures, the passage read
  gains real signal; if not, that is published too.
- Expected: +~15 tests (chunking + fixtures + eval).

## What this round does NOT do (carried, not dropped)

- No consensus-earnings source exists anywhere in the programme; none
  is built here (there is no free one, and a fake one would break the
  no-fake-numbers rule).
- The README 40-test hole before PR #67 is uncloseable; untouched.
- The volatility-ledger workflow stays as deployed (it IS deployed —
  do NOT re-deploy; §22.1 may edit its schedule only if the diagnosis
  says the schedule is the cause).
- PR #29 stays open and untouched. The agents-repo description fix is a
  parent browser action (correct string verified in this protocol's
  header — 41 agents, 12 runbooks, NEPSE 18 / World 23).
- The 10 original agents' missing Inputs/Outputs + Success metrics
  retrofit (finance-research-agents repo) is deferred to Round 23 as a
  cross-repo round, not folded in here: it lives in a different repo
  with its own test suite and base, and folding it in would split this
  round across two repos, two bases and two CI systems; it is also
  docs-only, while Round 22's three PRs are all live-system /
  measurement advances in the flagship. The description fix should land
  first so the retrofit's README numbers are consistent.
- The PG/JPM punctuated-heading classifier fix (which would convert two
  of the four 21.1 UNKNOWNs to surveyed) is a Round 23 candidate, not a
  22.x edit — the survey outcome would almost certainly stay negative
  either way.
