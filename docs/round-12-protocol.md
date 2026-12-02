# Round 12 protocol — pre-registered 2026-12-02, before any implementation

Round 12 closes the three largest Round 11 gaps. Max 3 PRs. No new core
dependencies. No release/tag. Never force-push main. Branches + PRs only.
PR #29 stays open, untouched. Do not break the dossier-refresh weekly
workflow or the volatility-ledger workflow. Every report ends with a blunt
"What still keeps this from being the most advanced, and why." section.

## 12.1 Track-record truth — resolve the settled-calls discrepancy

### Audit findings (verified 2026-12-02 from live data, before this protocol)

- Live log, data/track-record tip `2abf215` (2026-12-01): 23 rows = 15
  `record_type: "call"` rows + 8 `record_type: "settlement"` rows.
- `toolkit/decision_log.py::load_calls` folds settlements into their calls
  and sets status "settled". Verified live: 15 calls, **8 settled, 7 open**.
  `scoreboard()`: n=8, 6/8 hits (75%), average alpha -0.0151, Brier 0.25.
  First series (14 Nov, 7 calls): **5/7 hits** — the programme memory was
  right all along. The reader/scorer is CORRECT. The log is CORRECT.
  **No log edit is needed or permitted in this round.**
- Published `docs/track-record.md` on main is STALE since PR #67 (Round 9.3):
  rendered when the log was empty (0 settled, 0 open). Nothing re-renders
  it. The daily runner renders a DIFFERENT scoreboard (root
  `track-record.md` on the data/track-record branch — current: 8 settled,
  pooled hit rate withheld below 100 with Wilson [40.9%, 92.9%]).
  README badge + prose still say n=0 — now false.
- 3 calls (20 Nov SPY/AAPL/VT) are past their horizon and unsettled.
  Settlement date computed as 26 Nov 2026 — Thanksgiving, no US bar —
  because `data/holidays/` has no US file (only india, nepse), so unknown
  holiday status is treated as open. The "never settle against the next
  bar's close" rule (`scripts/track_record_daily.py::_settle_due_calls`)
  then stalls them permanently (missed days logged 30 Nov and 1 Dec).
- `render_scoreboard_md` prints a point-estimate hit rate — violates the
  headline rule (withhold below 100 settled). Its "Average alpha vs NEPSE
  index" label is wrong: settlements use per-symbol benchmarks (^GSPC,
  ^NSEI, ^FTSE, no-index) — the label must describe the real mix.

### Fixes (code + docs + holiday data only; NO track-record file touched)

1. `data/holidays/us.json` — NYSE holidays 2026–2027. Entries ONLY from the
   official NYSE calendar (nyse.com hours-calendars), each entry with
   `source_url` + `as_of`; `covered_ranges` declared. A secondary calendar
   alone never seeds an entry (`toolkit/holidays.py` rule).
2. Settlement roll-forward: when the settlement-date bar is missing
   BECAUSE the date is a non-trading day per the calendar, roll the
   settlement date forward to the next trading day and settle against that
   bar; the settlement record labels the roll (computed settlement date vs
   realised bar date). A genuinely missing bar on a trading day (fetch
   failure) still logs a missed day and waits — that refusal stands.
3. `render_scoreboard_md`: withhold the point-estimate hit rate below 100
   settled calls (Wilson interval instead, same as the data-branch
   scoreboard); fix the alpha label to the real benchmark mix.
4. Re-render `docs/track-record.md` from the live log tip; update the
   README badge + prose (n=0 → n=8 settled).
5. CI guard so `docs/track-record.md` can never go stale again: re-render
   from the data-branch tip in CI and diff (natural home:
   check-numbers.yml — builder designs the mechanism; it must run green
   on the PR).

### Expected outcome and win condition

- After the fix ships, the next daily run settles the 3 stuck 20 Nov calls
  against the 27 Nov bar → 11 settled. The PR itself does NOT settle them.
- The 19 Nov excluded calls stay excluded, stay open, still block
  replacements (open user decision — unchanged).
- Win condition: all 14 qa gates green; new tests pass (Thanksgiving 2026
  is a non-trading day; settlement date for a 19 Nov entry bar is 27 Nov,
  not 26 Nov; holiday roll-forward is labelled; a missing bar on a trading
  day still waits; the scoreboard withholds the hit rate below 100);
  the docs scoreboard + README match the live log exactly; no
  track-record file is modified (verify: the data branch is untouched by
  this PR).

## 12.2 Third real filer — SAP SE, the IFRS path

- Filer: SAP SE, CIK 0001000184, 20-F, IFRS, EUR. Verified live 2026-12-02:
  companyfacts taxonomies are dei, ffd, ifrs-full ONLY (368 ifrs-full
  tags, zero us-gaap). Key tags present: Revenue, ProfitLoss, Assets,
  Equity, CashAndCashEquivalents, ProfitLossFromContinuingOperations,
  Liabilities, GrossProfit.
- Work: add ifrs-full candidate tags to `DOSSIER_EDGAR_CONCEPTS` — ONLY
  tags verified live in SAP's companyfacts. The freshest-value lookup must
  fall through to ifrs-full when us-gaap is absent, never fail the dossier
  on a missing taxonomy. Real SAP dossier + personas team eval; `as_of`
  fixed BEFORE fetching (builder records it in the PR; same no-look-ahead
  discipline as 11.2: price as-of, FY values only from filings available
  by as_of). DCF + comps in EUR. Headlines from SAP 6-Ks. Fixture +
  model cards. Eval WIN conditions as 11.2 (dossier grounded, team
  sourced; publish any miss honestly).
- Win condition: dossier fully grounded, or every miss labelled UNKNOWN
  with a reason; team eval runs; if fewer than 4/5 personas are sourced,
  the failure is published, not hidden.

## 12.3 Calibrated 5-day direction variant

- Gap: the 11.3 5-day models issue RAW probabilities and over-forecast up
  moves. The 1-day models already have expanding Platt calibration
  (`toolkit/direction_models.py`); the 5-day models
  (`toolkit/direction_models_5d.py`) do not.
- Protocol: Platt (logistic) calibration fitted ONLY on past walk-forward
  folds (expanding, never on the evaluated fold). Same fixture/window as
  11.3 (499 closes/symbol, 2024-12-02..2026-11-27, 242 folds/symbol,
  SPY/AAPL/VT). Metrics: Brier (primary) + log score, calibrated vs raw,
  out-of-sample; comparison via `forecast_harness.paired_bootstrap_ci`.
- Win condition: calibrated Brier beats raw Brier out-of-sample with the
  bootstrap CI excluding zero. Otherwise label "no edge" and publish.
  Nothing tuned after seeing results. Model card
  `docs/direction-models-5d-calibrated-model-card.md`.
- Note: beating raw calibration is NOT beating the coin flip. The 11.3
  verdict (no edge vs coin flip) stands unless the calibrated variant also
  beats coin_flip 0.2500 out-of-sample with CI excluding zero. The report
  must say exactly which bar it clears.
