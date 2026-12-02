# Track-record audit — 2026-12-02 (Round 12.1)

The settled-calls discrepancy is closed. The log was right, the
reader was right, and the published page was stale. No
track-record file was modified in this round.

## Verified numbers (live log, data/track-record tip 2abf215, 2026-12-01)

- Log: 23 rows = 15 `record_type: "call"` rows + 8
  `record_type: "settlement"` rows.
- `toolkit/decision_log.py::load_calls` merges settlements
  correctly: **15 calls, 8 settled, 7 open**.
- `scoreboard()`: n=8, **6/8 hits (75%)**, average alpha
  **-0.0151**, Brier **0.25**. 95% Wilson interval on the hit rate:
  **[40.9%, 92.9%]** — identical to the data-branch scoreboard's
  interval.
- First series (14 Nov, 7 calls): **5/7 hits**. The programme
  memory was right all along; the earlier "0 settled" reading came
  from the stale published page, not the log.

## Root causes

1. **Stale published page.** `docs/track-record.md` on main was
   rendered when the log was empty (0 settled, 0 open, in PR #67,
   Round 9.3) and nothing ever re-rendered it. The daily runner
   renders a *different* scoreboard (root `track-record.md` on the
   data/track-record branch, via `toolkit/track_record.py`), so the
   two pages drifted apart silently. The README badge and prose
   said n=0 — false since the first settlements landed.
2. **Missing US holiday calendar.** `data/holidays/` held only
   `india.json` and `nepse.json`. With no US file, unknown holiday
   status is treated as open, so the settlement date for the
   20 Nov SPY/AAPL/VT calls (entry bar 19 Nov) computed as
   **26 Nov 2026 — Thanksgiving, a day with no US bar**.
3. **Settlement stall.** `scripts/track_record_daily.py::
   _settle_due_calls` refused to settle against the next bar's
   close, so with no 26 Nov bar the calls stayed open and logged a
   missed day on every run from 26 Nov to 1 Dec. The daily
   workflow itself was healthy (runs succeeded 27 Nov–1 Dec) —
   the stall was in the code, not the schedule.
4. **Renderer violations.** `render_scoreboard_md` printed a
   point-estimate hit rate (against the headline rule: withhold
   below 100 settled calls) and labelled average alpha "vs NEPSE
   index" while settlements use per-symbol benchmarks (^GSPC,
   ^NSEI, ^FTSE, no-index).

## Fixes (Round 12.1)

- `data/holidays/us.json`: NYSE holidays 2026–2027, 20 entries,
  each from the official NYSE calendar
  (nyse.com/markets/hours-calendars, verified 2026-12-02), with
  `source_url` + `as_of` and declared `covered_ranges`. Early
  closes (27 Nov 2026, 24 Dec 2026, 26 Nov 2027) are trading days
  and are NOT listed. Settlement date for a 19 Nov entry bar is
  now **27 Nov**, not 26 Nov.
- Settlement roll-forward (`scripts/track_record_daily.py::
  resolve_settlement_bar`, `toolkit/trading_calendar.py::
  next_trading_day`): when the settlement-date bar is missing
  BECAUSE the date is a non-trading day per the calendar, the
  settlement rolls to the next trading day and settles against
  that bar, labelled on the settlement row (`settlement_roll`:
  computed vs realised date). A missing bar on a day the calendar
  says traded still logs a missed day and waits — that refusal
  stands. The calendar fix is what unblocks the three stuck calls
  (their settlement date recomputes to 27 Nov on the next run);
  the roll-forward is defence-in-depth for a settlement date
  that turns out to be a non-trading day anyway.
- `render_scoreboard_md`: withholds the point-estimate hit rate
  below 100 settled calls (Wilson interval instead, matching the
  data-branch scoreboard); alpha label now reads "vs per-symbol
  benchmarks" and the index sources are derived per symbol from
  the settled calls themselves.
- `docs/track-record.md` re-rendered from the live log tip
  (n=8 settled); README badge + prose updated to n=8.
- CI guard: `scripts/check_track_record_fresh.py` re-renders from
  the data-branch tip and diffs the page, and checks the README
  badge names the same settled count. Wired as
  `.github/workflows/track-record-freshness.yml`, path-filtered to
  PRs touching the track-record surface (the log moves daily, so
  an every-push check would go red on unrelated work the moment a
  call settles).

## What this PR does NOT do

- It does **not** settle the three stuck 20 Nov calls. The next
  daily run settles them against the 27 Nov bar; expected state
  after that run: **11 settled**.
- It does **not** touch any track-record file (`calls-v2.jsonl`,
  `calls.jsonl`, `missed_days.jsonl`, anything on the
  data/track-record branch). Verified by `git status` +
  `git diff --stat` on this branch.
- It does **not** change the open user decision on the excluded
  19 Nov calls: they stay excluded, stay open, and still block
  replacement calls for BTC-USD, NIFTYBEES.NS and ISF.L.
- It does **not** add a UK holiday calendar. ISF.L uses the `uk`
  profile and there is still no `data/holidays/uk.json` — the
  same stall can happen on an LSE holiday (e.g. Boxing Day). That
  is the known remaining gap; the roll-forward would NOT save it
  either, because unknown holiday status is treated as open and a
  missing bar on an "open" day is a missed day by design.
