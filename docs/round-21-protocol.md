# Round 21 protocol — PRE-REGISTERED before any 21.x implementation is tuned

> Committed 2026-12-09 on branch `round-21-protocol`. Git-work go-ahead
> given by the user in plain words, 9 Dec 2026 ~15:35 NPT, after a routine
> fetch was flagged by an execution-risk check (SHA verified against the
> expected main tip before proceeding). Nothing in this file may be tuned
> after the first 21.x implementation commit without a dated, written
> amendment recorded here.

Base: main at `4f2d93f` (PR #100 merge, Round 20 complete).
Final Round 20 state (verified via API, `status.json` on main, 2026-12-09):
**1866 collected, 1857 fast passed, 1 skipped, 8 slow, 92% coverage.**

Live track-record state (verified via API, `calls-v2.jsonl` on
`data/track-record`, 2026-12-09): **20 calls, 13 settled, 7 open**
(13 sma50_trend, 7 mom20_sign). The page on main says 19/12 — one
settlement behind the live log; the next daily render closes it. No
21.x PR fixes the page by hand.

Binding rules (Round 20 runbook, unchanged): max 3 PRs, PRs only,
pre-register first, never touch track-record files or logged calls
(21.3 ADDS new rows only, through the deployed daily runner — it does
not edit any existing row), never force-push main, never touch PR #29,
no new core dependencies, no network in tests, numbers from scripts
never typed, publish failures, never claim an edge before it is proven
forward, research only, no live trading or order execution.

Merge order: 21.1, then 21.2, then 21.3. All three branches contain
this protocol commit as their first commit (21.2 is created from M2,
which already contains it via the 21.1 merge).

## §21.1 — Annual-filing outlook survey, wave 2

The 20.1 survey (4 filers) was negative: no 10-K/20-F MD&A carries a
forecast table. Wave 2 asks whether that holds across eight more
large caps. If one filer has a forecast table, guidance stops being
Toyota-only. If none does, the negative stands across 12 filers and
the earnings-call pivot becomes the only remaining source.

- Filers (fixed order, all 10-K, most recent filing each): NVDA, AMZN,
  GOOGL, META, JPM, JNJ, XOM, PG. Fetched live from EDGAR, MD&A
  frozen exactly as in 20.1.
- Detector: the 18.3 detector, imported not rewritten. Same survey
  table as 20.1 (Forecast tokens, outlook tokens, outlook-header
  tables, historical tables, prose guidance figures, finding).
- Additional recorded field per filer: **revision-table presence** —
  does the MD&A contain a table comparing a prior forecast with the
  current forecast (yes/no + evidence offsets)? This is a survey
  field only; no revision is parsed.
- Win condition: ≥1 filer with a "Forecast"-header table → second
  filer found. Else NEGATIVE, published with evidence.
- No shape-rules or parse commit, per the fixed selection rule.
  Protocol defects found at build time are documented in code,
  fixtures, eval and model card (as in 20.1), never silently fixed.
- Expected: +~15 tests (survey fixtures + detector-reuse tests).

## §21.2 — Sentiment figure rule on the wave-2 MD&A passages + EDGAR item-title diagnostic

The 20.3 win left the passage read at 4 frozen exhibits and the title
read at 9/30. This PR measures the UNCHANGED figure rule on real
passages and tests whether the headline feed can ever feed the title
read. The rule is frozen for this round.

- Primary: run the unchanged 17.1 figure rule (+20.3 spelled-out
  rule) over the 8 frozen wave-2 MD&A passages from 21.1 (the 21.2
  branch is built on M2, so the passages exist). Report per passage:
  figure, combined, reason — alongside the 4-exhibit baseline.
  Passage read goes 4 → 12 exhibits.
- Secondary (diagnostic, pre-registered): freeze 60 EDGAR item titles
  via `toolkit/headlines.py` `filings_to_headlines` (8-K/6-K, 30-day
  freshness window per 11.1), run the same unchanged rule, report the
  read rate (figure non-None / combined). No pass/fail on the
  diagnostic; it answers whether the 11.1 feed can ever feed the
  title read. (The feed's titles are filed-form item titles, not
  news headlines — the measurement may come back near zero, and that
  is a published finding, not a failure.)
- The rule is FROZEN: no widening, no new alternation, no lexicon
  change, no threshold change. Any rule change found necessary is a
  Round 22 protocol item, not a 21.2 edit.
- Expected: +~12 tests (passage fixtures + diagnostic fixtures).

## §21.3 — Direction-edge forward logging (rule v1.1.0, "knn15_5d")

The direction edge (knn15 + adaboost_stumps, Rounds 13–14) has never
logged a call and never been scored forward in time. This PR starts
that clock, using the ALREADY-DEPLOYED daily track-record workflow —
no new workflow is deployed.

- New call rule: `rule_id` "knn15_5d", `rule_version` "1.1.0".
  Model: knn15 on the 5-day target, F8 feature set as defined in
  `docs/direction-models-5d-v2-model-card.md`, trained point-in-time
  on trailing bars up to and including the entry bar. Training
  window: trailing 1008 bars (the same length as the v2 4-year
  fixture). Fewer bars than the window → the model abstains.
- Decision: P(up) > 0.5 → up; P(up) < 0.5 → down; P(up) == 0.5 →
  abstain (fall back to the existing price rule for that slot).
- Inputs: closes + per-bar volumes via the existing BarsConnector
  path (Round 7.1 `fetch_prices_with_volumes`). The builder's FIRST
  check, reported before any call logic is written: confirm the daily
  runner can supply closes + volumes for all 7 watchlist symbols. If
  volumes cannot be supplied for a symbol, that symbol's model call
  is skipped — never a silent fallback to a reduced feature set; the
  feature set stays F8 exactly.
- Slot discipline (unchanged): one call per ticker per 5 trading
  days, non-overlapping. The model call takes the slot when it issues
  a direction, else the price rule does. Never log while a counting
  call for the ticker is open (Incident 2). Excluded calls
  (`docs/track-record-exclusions.json`) stay excluded.
- Call row: `rule_id` "knn15_5d", `rule_version` "1.1.0",
  `rule_code_hash` from the model module, `confidence` = P(up) (a
  measured probability — `confidence_basis` must say so, never the
  0.5 neutral prior), thesis naming model + features + P(up) +
  training window. `horizon_days` 5 (unchanged).
- Scoreboard: `render_track_record_md` gains a per-rule breakdown.
  Pooled numbers unchanged; the headline stays withheld below 100
  settled calls, per rule AND pooled.
- Verifier: the chain verifier must accept `rule_id` knn15_5d on NEW
  rows; old rows stay byte-identical (the verifier proves it). Old
  rules (sma50_trend, mom20_sign v1.0.0) are untouched.
- Model card: `docs/direction-models-5d-forward-model-card.md` — the
  v2 backtest numbers, the forward protocol, and the explicit
  statement that no edge is claimed forward until 100 settled
  knn15_5d calls (the same threshold discipline as the volatility
  ledger).
- The deployed daily workflow needs NO change: it calls `run_day`,
  which picks up the new rule from the registry. The first forward
  call is logged by the next daily run after M3 merges. (If the
  runner needs a code change to fetch volumes, that change is part
  of 21.3, tested, with no new workflow file.)
- This PR logs NO live calls itself — code + tests + model card only.
  Calls are logged by the deployed daily runner after merge. The
  protocol is committed before any forward call exists.
- Expected: +~20 tests (model-call unit tests on synthetic bars,
  no-overlap tests, scoreboard per-rule tests, verifier acceptance
  tests). No network in tests; no live prices in tests.

## What this round does NOT do (carried, not dropped)

- No consensus-earnings source exists anywhere in the programme; none
  is built here (there is no free one, and a fake one would break the
  no-fake-numbers rule).
- The README 40-test hole before PR #67 is uncloseable; untouched.
- The volatility-ledger workflow stays undeployed (browser step — see
  the runbook's parent actions). Its 0/100 state is the blunt
  section's top carryover.
- PR #29 stays open and untouched. The agents-repo description
  ("36 agents, 12 runbooks" vs the real 18/10) is a browser/profile
  fix, not a code PR. The 10 original agents' missing
  Inputs/Outputs + Success metrics sections are a separate-repo
  retrofit, queued for Round 22.
