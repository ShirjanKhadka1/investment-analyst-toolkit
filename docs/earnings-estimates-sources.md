# Earnings-estimates sources — research, Round 11 PR 11.1

Checked 2026-11-30, in the order the protocol fixes, for Apple
Inc. (AAPL). A source qualifies only if it is keyless or
opt-in, ToS-clean, machine-readable, and stable from a GitHub
runner. **No source qualifies.** No source is claimed usable
without a live check from a GitHub runner (not just this VM) —
and since nothing below qualifies, nothing is claimed usable
at all. The fallback therefore applies: the earnings persona
compares reported EPS and revenue against the prior-year
same-quarter reported values, labelled PRIOR-YEAR, never
called a consensus surprise. The model card states plainly
that no consensus source exists in the programme.

Live checks below were run from this VM (plain fetches, no
browser session, no key). A fail on any criterion ends the
check for that source; the source is dropped, not scraped
around.

## Verdicts

### 1. Yahoo quoteSummary `earningsTrend` — FAILS (auth-gated)

Live check 2026-11-30: `GET
query1.finance.yahoo.com/v10/finance/quoteSummary/AAPL?modules=earningsTrend`
→ **401**, body
`{"finance":{"result":null,"error":{"code":"Unauthorized","description":"Invalid Crumb"}}}`.
The endpoint requires a crumb + cookie session handshake; it
is not keyless machine-readable from a plain fetch. (The
programme's Yahoo chart connector is unaffected — the chart
endpoint is a different endpoint and still works.)

### 2. Zacks — FAILS (bot-protected, JS-rendered)

Live check 2026-11-30: `GET
www.zacks.com/stock/quote/AAPL/earnings-estimates` → **404**,
serving an Incapsula bot-management page (`ROBOTS
NOINDEX, NOFOLLOW`, `_Incapsula_Resource` script). The
estimates page is JavaScript-rendered behind bot protection;
there is no keyless machine-readable endpoint.

### 3. Nasdaq.com — FAILS (API endpoint unavailable)

Live check 2026-11-30: `GET
api.nasdaq.com/api/quote/AAPL/earnings`, with and without
`?assetclass=stocks`, with browser headers (Accept,
Accept-Language, Origin, Referer) → **404**, empty body. The
earnings page HTML itself loads (200) but its data is fetched
by JavaScript from that same API, so the estimates are not
machine-readable keylessly.

### 4. MarketBeat — FAILS (blocked)

Live check 2026-11-30: `GET
www.marketbeat.com/stocks/NASDAQ/AAPL/earnings/` → **403**.

### 5. TipRanks — FAILS (no public keyless endpoint)

Live check 2026-11-30: `GET
www.tipranks.com/api/stocks/getStockInfo/?ticker=AAPL` →
**404**, JSON. No public keyless estimates endpoint was found;
the site is JavaScript-rendered and its data API is key-gated.

### 6. FMP (Financial Modeling Prep) — FAILS (key-gated, no opt-in key on file)

FMP's API requires a registered API key on every call. The
programme holds no FMP key and does not register keys on the
user's behalf. Not usable without a fresh user opt-in
supplying a key. No live call was made — there is no key to
call with.

### 7. Alpha Vantage — FAILS (key-gated, no opt-in key on file)

Alpha Vantage requires an `apikey` parameter on every call.
Same position as FMP: no key on file, no registration on the
user's behalf, not usable without a fresh user opt-in
supplying a key. No live call was made.

### 8. SEC filing guidance — NOT A CONSENSUS SOURCE (fails by definition)

Company guidance is management's own outlook, not the analyst
consensus; it cannot supply `expected_eps` /
`expected_revenue`, so it cannot produce a consensus surprise
by definition. Separately, Apple's 10-K / companyfacts record
as parsed by this programme carries no guidance figure, and
the earnings press release is an 8-K exhibit, which this
programme does not parse — so guidance stays UNKNOWN in the
earnings event. If a filing ever carries management guidance,
the dossier's Earnings section records it as GUIDANCE
(informational, not a surprise).

## Conclusion

No consensus-estimates source qualifies. The earnings persona
therefore uses the pre-registered PRIOR-YEAR fallback on every
filer until a source qualifies: reported EPS and revenue vs
the prior-year same-quarter reported values (constructive on a
beat on both, cautious on a miss on both, neutral on a mixed
read, UNKNOWN when the prior-year values cannot be derived
from the filings), labelled PRIOR-YEAR in every output.

Runner note: because no source qualifies, no runner check was
needed to qualify anything. The EDGAR headline feed's own
runner stability is likewise not yet demonstrated by a
workflow — no workflow in this repo fetches `data.sec.gov`
from a runner — and the 11.1 run reads the committed 10.2
recording, so no live runner fetch is required for this
verdict. A runner probe of the EDGAR route belongs to the
11.3 live loop.
