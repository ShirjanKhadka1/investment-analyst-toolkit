# Track record — public calls, scored after the fact

> Research only, not investment advice. Every call below was logged before its outcome was known and settled after its 5-trading-day horizon. Losses stay in the record.

- Calls settled (pooled): **20**
- Pooled hit rate: **withheld until 100 settled calls** (currently n=20). Wilson interval: [43.3%, 81.9%].
- Pooled naive baseline: n=20, 8 hits, 95% Wilson [21.9%, 61.3%]
- Pooled buy-and-hold baseline: n=20, 7 hits, 95% Wilson [18.1%, 56.7%]

**Tickers are correlated, so the pooled interval understates uncertainty:** seven tickers moving together are not seven independent trials. Read the pooled interval as a lower bound on the uncertainty, not as if the calls were independent.

## Per ticker

| Ticker | Model | Naive | Buy-and-hold |
|---|---|---|---|
| AAPL | n=4, 1 hits, 95% Wilson [4.6%, 69.9%] | n=4, 2 hits, 95% Wilson [15.0%, 85.0%] | n=4, 1 hits, 95% Wilson [4.6%, 69.9%] |
| BTC-USD | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] |
| EURUSD=X | n=5, 4 hits, 95% Wilson [37.6%, 96.4%] | n=5, 4 hits, 95% Wilson [37.6%, 96.4%] | n=5, 1 hits, 95% Wilson [3.6%, 62.4%] |
| ISF.L | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] | n=1, 0 hits, 95% Wilson [0.0%, 79.3%] |
| NIFTYBEES.NS | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] | n=1, 1 hits, 95% Wilson [20.7%, 100.0%] |
| SPY | n=4, 3 hits, 95% Wilson [30.1%, 95.4%] | n=4, 0 hits, 95% Wilson [0.0%, 49.0%] | n=4, 2 hits, 95% Wilson [15.0%, 85.0%] |
| VT | n=4, 3 hits, 95% Wilson [30.1%, 95.4%] | n=4, 0 hits, 95% Wilson [0.0%, 49.0%] | n=4, 2 hits, 95% Wilson [15.0%, 85.0%] |

Per-ticker rates are reported with n and Wilson intervals; a point-estimate percentage appears only in the pooled headline, once the 100-call minimum is met.

## Per rule

Each rule is scored on its own settled calls only — the knn15_5d forward test is read on knn15_5d calls, never blended into the price rules'. A rule's point-estimate hit rate is shown only once that rule has 100 settled calls; below that the headline stays withheld for that rule, exactly as for the pooled headline.

| Rule | Model | Naive | Buy-and-hold |
|---|---|---|---|
| knn15_5d | n=3, 2 hits, 95% Wilson [20.8%, 93.9%] | n=3, 1 hits, 95% Wilson [6.1%, 79.2%] | n=3, 2 hits, 95% Wilson [20.8%, 93.9%] |
| mom20_sign | n=6, 5 hits, 95% Wilson [43.6%, 97.0%] | n=6, 5 hits, 95% Wilson [43.6%, 97.0%] | n=6, 1 hits, 95% Wilson [3.0%, 56.4%] |
| sma50_trend | n=11, 6 hits, 95% Wilson [28.0%, 78.7%] | n=11, 2 hits, 95% Wilson [5.1%, 47.7%] | n=11, 4 hits, 95% Wilson [15.2%, 64.6%] |
- knn15_5d hit rate: **withheld until 100 settled calls for this rule** (currently n=3).
- mom20_sign hit rate: **withheld until 100 settled calls for this rule** (currently n=6).
- sma50_trend hit rate: **withheld until 100 settled calls for this rule** (currently n=11).

Scored from the decision log on the data branch (`data/track-record`) — never edited by hand.
