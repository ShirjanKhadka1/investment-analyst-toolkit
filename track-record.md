# Track record — public calls, scored after the fact

> Research only, not investment advice. Every call below was logged before its outcome was known and settled after its 5-trading-day horizon. Losses stay in the record.

- Calls settled (pooled): **13**
- Pooled hit rate: **withheld until 100 settled calls** (currently n=13). Wilson interval: [35.5%, 82.3%].
- Pooled naive baseline: n=13, 5 hits, 95% Wilson [17.7%, 64.5%]
- Pooled buy-and-hold baseline: n=13, 5 hits, 95% Wilson [17.7%, 64.5%]

**Tickers are correlated, so the pooled interval understates uncertainty:** seven tickers moving together are not seven independent trials. Read the pooled interval as a lower bound on the uncertainty, not as if the calls were independent.

## Per ticker

| Ticker | Model | Naive | Buy-and-hold |
|---|---|---|---|
| AAPL | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] | n=2, 0 hits, 95% Wilson [0.0%, 65.8%] | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] |
| BTC-USD | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] |
| EURUSD=X | n=4, 3 hits, 95% Wilson [30.1%, 95.4%] | n=4, 3 hits, 95% Wilson [30.1%, 95.4%] | n=4, 1 hits, 95% Wilson [4.6%, 69.9%] |
| ISF.L | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] |
| NIFTYBEES.NS | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] |
| SPY | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] | n=2, 0 hits, 95% Wilson [0.0%, 65.8%] | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] |
| VT | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] | n=2, 0 hits, 95% Wilson [0.0%, 65.8%] | n=2, 1 hits, 95% Wilson [9.5%, 90.5%] |

Per-ticker rates are reported with n and Wilson intervals; a point-estimate percentage appears only in the pooled headline, once the 100-call minimum is met.

## Per rule

Each rule is scored on its own settled calls only — the knn15_5d forward test is read on knn15_5d calls, never blended into the price rules'. A rule's point-estimate hit rate is shown only once that rule has 100 settled calls; below that the headline stays withheld for that rule, exactly as for the pooled headline.

| Rule | Model | Naive | Buy-and-hold |
|---|---|---|---|
| mom20_sign | n=5, 4 hits, 95% Wilson [37.6%, 96.4%] | n=5, 4 hits, 95% Wilson [37.6%, 96.4%] | n=5, 1 hits, 95% Wilson [3.6%, 62.4%] |
| sma50_trend | n=8, 4 hits, 95% Wilson [21.5%, 78.5%] | n=8, 1 hits, 95% Wilson [2.2%, 47.1%] | n=8, 4 hits, 95% Wilson [21.5%, 78.5%] |
- mom20_sign hit rate: **withheld until 100 settled calls for this rule** (currently n=5).
- sma50_trend hit rate: **withheld until 100 settled calls for this rule** (currently n=8).

Scored from the decision log on the data branch (`data/track-record`) — never edited by hand.
