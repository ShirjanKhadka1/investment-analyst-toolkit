# Round 11 evaluation protocol — PRE-REGISTERED
Written 2026-11-30, before any Round 11 implementation exists. This protocol fixes what will be tested, the baselines, what counts as a win versus "no edge", the fixtures, and what each model card will contain — in advance, for 11.1, 11.2 and 11.3. No parameter, threshold or verdict below is tuned after seeing results; if the results are bad, the bad result is published, not re-tuned away. Model rules (MASTER-ROADMAP.md): a model must beat its baseline out of sample or be labelled "no edge". LLM output never counts as a validated prediction. A memo, a debate verdict or a dossier is text until its calls settle against a baseline — and no headline is published before 100 settled calls in the series being scored.
Foundation branch: `round-11-foundation`, based on main at the PR #70 merge (`d4ddc5b`, 2026-11-30). This protocol, the headline feed, the earnings-estimates source work, and the regenerated capability matrix are the foundation; no 11.2/11.3 implementation is in this branch.

## Amendment rule
If an implementation needs a different test, threshold, fixture or verdict rule, this protocol is amended in its own commit first — the protocol is never silently changed to fit the code. An amendment names the date, the reason, and exactly which sections change, in the style of the 2026-11-14 amendment note in `docs/volatility-forecast-eval-protocol.md`.

## Programme rules that bind all three items
- No new core dependencies: stdlib only. Optional extras only, and only if a builder justifies one in the PR.
- No network in tests. Every evaluation runs on the fake provider (`toolkit/llm_providers.py`, `FakeProvider`) or on fixture files, or on a recorded live response committed as a fixture. A live fetch is run by a script (`scripts/`) and its output is committed as a fixture before any test reads it — tests never call the network.
- No fake numbers: every number in a result comes from a rerunnable script, never typed. Every number in a memo or dossier must trace to a tool output or an input row, or the memo is blocked (9.2).
- No track-record file is touched: not the daily-track-record workflow YAML, not `scripts/track_record_daily.py`, not `toolkit/direction_rules.py`, not `docs/direction-rules.md`, not any `calls*.jsonl`, not the `data/track-record` branch, not `reports/daily/*`. The `llm-team` series is a separate labelled series in the decision log, never mixed into the pre-registered rules' series.
- PR #29 is not modified by the foundation and is not merged by any Round 11 PR unless the user writes "merge #N" naming it.
- Maximum 3 PRs per round in this repo.
- No release, no tag, no workflow deployment. Any workflow YAML is staged under `ops/ready-for-browser/` with a CI test running its exact commands locally, including a SECOND-RUN and multi-run test. The user deploys it.
- The settled-calls discrepancy is carried over, unresolved: the live track record shows 0 settled calls; programme memory claims 5/7. The 5/7 figure is never cited anywhere in Round 11 work. Investigating it is out of scope for this round unless it blocks an 11.1/11.2/11.3 deliverable, in which case it is reported, not fixed silently.
- Every PR keeps all `scripts/qa.py` gates green (counts, matrix, evidence-ratchet, fresh-clone, readme-claim and the rest). The "everything on track" bar for this round is the gates staying green plus the volatility ledger and the daily refresh staying live — reported in the final report, not assumed.

## 11.1 — Foundation: protocol + headline feed + earnings-estimates source
(See the task text above for the full 11.1 scope, win conditions, fixtures, and model-card contents.)

## 11.2 — Second real filer: ASML dossier + personas team
Scope: Fix the live-fetch wrapper's IFRS handling if needed, wire the 11.1 inputs (headlines + estimates/fallback) into the ASML run, and build + validate a REAL ASML dossier and personas team run through the groundedness checker. Second filer (FIXED, before any run): ASML Holding N.V. (ticker ASML), CIK 0000937966, SIC 3559 Special Industry Machinery, NEC. Foreign private issuer: files Form 20-F (annual report based on IFRS), reports in EUR. Latest 20-F filed 2026-02-25 (period end 2025-12-31). as_of 2026-11-27. If the live fetch for ASML fails for a reason that cannot be fixed inside this round, the protocol is amended (own commit, naming the replacement filer and the reason) — the filer is never swapped silently. (Full 11.2 scope, win conditions, fixtures, and model-card contents are in the parent's task; the 11.2 builder will receive them.)

## 11.3 — Live loop + prediction edge
Scope: (a) A dossier-refresh workflow that re-runs the dossier + personas team on fresh data on a schedule (weekly, Sundays 22:30 UTC), staged under `ops/ready-for-browser/` with a CI test running its exact commands locally including a SECOND-RUN test (the user deploys it). (b) A 5-day-ahead direction evaluation, pre-registered, that must beat all three baselines out of sample or be labelled "no edge". (Full 11.3 scope is in the parent's task; built separately afterwards.)

## PR plan (max 3 in this repo)
1. 11.1 — Foundation: this protocol + headline feed + earnings-estimates source (research + wire-in or fallback) + regenerated capability matrix.
2. 11.2 — Second real filer: ASML dossier + personas team (20-F, EUR, SIC 3559), using the 11.1 inputs.
3. 11.3 — Live loop + prediction edge: dossier-refresh workflow (staged, CI test incl. SECOND-RUN) + 5-day direction evaluation.
Each PR updates `docs/CAPABILITY-MATRIX.md` through `scripts/generate_capability_matrix.py` for exactly the rows it converts (partial → implemented only with a linked test, per the matrix contract), and ships its model card. The foundation branch converts at most one row (Analyst team roles, via the headline feed + sentiment, only with a linked test); the round as a whole may convert none — that is stated here in advance, not discovered afterwards.
