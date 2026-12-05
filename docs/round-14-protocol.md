# Round 14 protocol — pre-registered 2026-12-03, before any implementation

Round 14 proves the 13.1 direction edge forward, then attacks the two
remaining measurement gaps from Round 13: sentiment that still reads
nothing, and guidance that stops at three filers. Max 3 PRs. No new core
dependencies. No release/tag. Never force-push main. Branches + PRs only.
PR #29 stays open, untouched. Do not break any deployed workflow
(dossier-refresh weekly, volatility ledger daily, track-record daily,
track-record freshness guard, nightly slow tests, failure alert). Never
touch track-record files. Every report ends with a blunt "What still keeps
this from being the most advanced, and why." section.

User instruction 2026-12-03 22:24 NPT: "then make it, fix it and bring
me just pure the strongest, most advanced, and the most powerful" —
Round 14 starts on that instruction (same go-ahead pattern as
Rounds 11–13).

## Honest prior (from Round 13)

The 13.1 edge is provisional: knn15 (Brier 0.2336) and adaboost_stumps
(0.2314) beat the coin flip (0.2500) pooled with the CI excluding zero
AND on every symbol — but on three symbols, one horizon, overlapping
folds evaluated three times, never run live, never logged a call, never
scored forward. The prior for any forward-proof attempt is that the edge
does not survive contact with fresh data. A time-forward window is NOT
available yet: the 4y fixture ends 2026-12-01 and only two trading days
of post-fixture data exist as of 2026-12-03, so no 5-day forward window
can be scored — fresh symbols are the out-of-sample proof available now,
and a time-forward re-test is a future-round item once a full quarter of
post-fixture data exists. Sentiment is still a labelled zero on all three
filers (13.3, structural). Guidance is grounded for ASML + SAP, UNKNOWN
for AAPL, and untested on Toyota.

## 14.1 Direction edge, forward proof on fresh symbols

### Fixture (fixed before fetching)

- Symbols: MSFT, NVDA, AMZN, QQQ, IWM, GLD — six symbols never
  evaluated in Rounds 11–13. Three mega-cap tech names, two index ETFs
  (Nasdaq-100, Russell 2000 small-cap), one commodity (gold). No symbol
  is substituted after seeing results; if a symbol cannot be fetched,
  the builder reports the shortfall and stops.
- Source: Yahoo Finance chart API, daily closes, range 4y ending at the
  fetch date, via `scripts/fetch_direction_5d_data.py` generalised with
  a `--symbols` option (defaults reproduce the 13.1 fixture exactly).
  `as_of` = the fetch date, recorded in the fixture file BEFORE the
  evaluation runs. Minimum 950 closes per symbol; if fewer, the builder
  reports the shortfall and stops (no padding, no substitution).
- New fixture `examples/direction-5d-fresh-<as_of>.json`, same schema as
  the 13.1 fixture (series of [date, close] pairs per symbol).
- No look-ahead: features use closes up to index `i` only; the label is
  the close at `i + 5` (strictly above = up, flat counts as down — the
  11.3 tie rule, unchanged).

### Models and evaluation (fixed now, nothing tuned after seeing results)

- Feature sets F5 and F8, exactly as defined in the 13.1 protocol and
  `toolkit/direction_models_5d.py` — unchanged.
- Models: knn15 (k=15, standardised Euclidean on F8, training-window
  standardisation) and adaboost_stumps (50 stumps, exact best-split
  search, P(up) = sigmoid of the alpha-weighted vote) — the two edge
  holders, same hyperparameters as 13.1. ensemble_mean (mean of the
  calibrated F8 gaussian_nb + logistic_gd probabilities) as a control.
  The four 11.3 models are re-run on the fresh fixture as the
  comparability baseline (raw + calibrated, same settings as 12.3).
- Eval: `scripts/evaluate_direction_models_5d_v2.py` generalised to read
  symbols from the fixture (it currently hardcodes SPY/AAPL/VT);
  walk-forward from 252 closes, 5-day horizon, same as 11.3/13.1.
- Metrics: Brier (primary) + log score; comparison via the forecast
  harness's `paired_bootstrap_ci` (2000 resamples, seed 20261130 — the
  11.3/12.3/13.1 settings).
- Baselines: coin_flip (0.2500), base_rate, direction_rule (same as 11.3).

### Win condition (primary)

EDGE CONFIRMED iff knn15 AND adaboost_stumps each beat the coin flip
(0.2500) out-of-sample on the fresh-symbol fixture with the
paired-bootstrap CI excluding zero AND beat the coin flip on at least 5
of the 6 symbols. Both models, both conditions, or the verdict is "edge
NOT confirmed on fresh symbols" and it is published as such, with the
full per-symbol table so the reader can see exactly where it failed.
ensemble_mean is reported under the same bar separately and never
folded into the verdict.

### Deliverables

- New fixture + generalised fetcher/eval script + model card
  `docs/direction-models-5d-fresh-model-card.md` (protocol, symbols,
  models, full results table pooled + per-symbol, reliability bins for
  any model clearing a bar, the adaptive-overfitting caveat).
- Regenerate `docs/CAPABILITY-MATRIX.md` from the real code (roadmap
  rule: source of truth) and record which rows this PR converts.
- Nothing tuned after seeing results. Every model tried is published,
  including failures.

## 14.2 Sentiment from exhibit press-release titles

### The gap

The 13.3 failure was structural: filing-item headline text
(8-K item titles) is sentiment-free by construction, and the expanded
lexicon still scored None on all three filers. The earnings
press-release exhibits already recorded in 13.3 carry real headlines —
the release titles — which the sentiment step has never read.

### Title-extraction rule (fixed now, mechanical, no outcome tuning)

Applied to the FROZEN 13.3 fixture
`examples/earnings-guidance-2026-11-27.json` (unchanged — the exhibit
texts are not re-fetched and not re-normalised):

1. Take `exhibit_text` per filer (AAPL, ASML, SAP).
2. Strip the EDGAR header: drop everything up to and including the last
   occurrence of "99.1" within the first 250 characters of the text.
3. The title is the text from that point up to the first " - "
   (space-dash-space, the dateline separator) occurring within the next
   600 characters; if no " - " occurs within those 600 characters, the
   title is the first 600 characters after the header.
4. Record the title plus its span offsets (start/end into
   `exhibit_text`) in a new fixture
   `examples/exhibit-titles-2026-11-27.json`. A title that cannot be
   extracted by this rule is recorded as UNKNOWN with the reason, never
   hand-filled.

### Scoring (fixed now)

- Score each extracted title with the 13.3 lexicon UNCHANGED
  (`examples/headline-sentiment-lexicon.json` — no word added, removed
  or changed) via `toolkit/headlines.py` sentiment scoring, reporting
  the score and the matched words (`pos_words` / `neg_words`) per filer.
- The score is a labelled reading, never a prediction.
- The eval script reports the 14.2 verdict in a new `round_14_2`
  section of `docs/personas-team-eval-results.json`. The exit-code rule
  is unchanged: neither the 13.3 nor the 14.2 verdict changes it.

### Win condition

The sentiment score is non-None on the exhibit titles for at least 2
of the 3 filers, with the matched words listed in the result. If it
stays zero, publish the failure with the exact reason (no title
extracted, no lexicon word in the title, or another cause).

### Deliverables

- Title extractor (stdlib only) + tests (exact titles + spans on the
  frozen fixture, header-strip and dateline-cut edge cases) + sentiment
  re-run + model-card/eval-results update. No lexicon change.

## 14.3 Guidance for Toyota, the fourth filer

### The gap

Guidance is grounded for ASML + SAP, UNKNOWN for AAPL, and untested on
Toyota — the only filer whose earnings persona has no guidance at all.
Toyota files 6-K earnings press releases like ASML and SAP, so the
13.3 parser should reach it — but the parser only knows € and $; Toyota
reports in yen.

### Live-verification gate (BEFORE any implementation commit)

The builder verifies in Toyota's committed submissions recording
(`examples/real-toyota-2026-12-01.json`) that a 6-K with a
press-release exhibit exists filed on or before as_of 2026-12-01, and
records the finding (filing date, accession, exhibit document). If no
such 6-K exists, the PR publishes that finding (guidance UNKNOWN — no
exhibit) and stops; there is no fallback filer and no cherry-picking.

### Work (fixed now)

- Extend `scripts/fetch_earnings_guidance.py` with a Toyota entry
  (ticker TM, CIK 1094517, form 6-K, submissions fixture
  `examples/real-toyota-2026-12-01.json`, as_of 2026-12-01 — the same
  as_of as the Toyota dossier). Selection: the most recent 6-K filed on
  or before as_of, from the committed submissions recording, never a
  fresh list. Exhibit discovery from the filing itself (named exhibits;
  accession-index lookup where the 6-K carries no links, as for ASML).
  New fixture `examples/earnings-guidance-toyota-2026-12-01.json` —
  the 13.3 fixture stays frozen.
- Currency extension, specified generically BEFORE the Toyota exhibit
  is parsed: add ¥ and JPY to the parser's currency handling in
  `toolkit/guidance.py`, in exactly the same pattern as the existing €
  and $ handling (currency tokens in the range regexes, "¥" -> "JPY" in
  the currency map, unit strings "JPY billion/trillion" where stated).
  No other parser change: no new metric keywords, no new horizon
  phrases, no window changes. Tests on synthetic ¥/JPY strings first,
  then the Toyota fixture.
- Wire the result into the Toyota personas team eval as a guidance-only
  event (the 6-K press release itself, dated by its filing — the same
  pattern as ASML/SAP, which have no quarterly XBRL). The scoring rule
  is unchanged: only computed comparisons source the earnings section,
  so guidance alone never flips a section to sourced and never sets a
  stance. Report the 14.3 verdict in a new `round_14_3` section of
  `docs/personas-team-eval-results.json`; the exit-code rule is
  unchanged.
- Press/investor contact emails in the exhibit are redacted at record
  time (`[email redacted]`) — the secrets gate forbids email addresses
  in the tree.

### Win condition

Guidance is grounded (at least one figure with spans) for Toyota, or
the failure is published with the exact reason (no exhibit, no guidance
language in the exhibit, no parseable figure, or another cause).

### Deliverables

- Extended fetcher + ¥/JPY parser extension + tests (synthetic
  currency strings, exact Toyota fixture figures, span containment,
  redaction) + Toyota eval re-run + model-card update. The 13.3
  guidance results for AAPL/ASML/SAP are unchanged.
