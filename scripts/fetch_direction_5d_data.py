"""Fetch the 5-day direction evaluation data and commit it as a fixture.

Round 11, PR 11.3. Fetches, once, the Yahoo 2y daily closes for
SPY / AAPL / VT as of the Round 11 run date (2026-11-30) and writes
``examples/direction-5d-2026-11-30.json``. Tests read that
recording, never the network; the evaluation script
(``scripts/evaluate_direction_models_5d.py``) reads it too.

What is fetched (all public, no key): Yahoo daily closes via the
toolkit's own ``toolkit.data.fetch_yahoo_prices(symbol, range_="2y",
interval="1d")`` — the same source the 1-day evaluation (8.2) used.
Closes as returned by Yahoo; no adjustment, cleaning or filling.
Trailing bars whose session has not closed yet are dropped by the
track record's ``_bar_complete`` rule (a fetch run while the NYSE
session is still open must not log the partial bar — not even as
a label). A fetch failure aborts the run instead of inventing prices.

Usage:
  python3 scripts/fetch_direction_5d_data.py [--output PATH]
      [--range RANGE] [--run-date YYYY-MM-DD]
      [--symbols SYM1,SYM2,...]

Round 13, PR 13.1 reuses this fetcher for the 4-year fixture:
``--range 4y --run-date 2026-12-03`` writes
``examples/direction-5d-4y-2026-12-03.json``. The defaults
(range 2y, run date 2026-11-30) reproduce the 11.3 fixture
exactly; the fixture records ``as_of`` (the fetch date)
before any evaluation runs on it.

Round 14, PR 14.1 adds ``--symbols``: the fresh-symbol
fixture is fetched with ``--range 4y --run-date 2026-12-03
--symbols MSFT,NVDA,AMZN,QQQ,IWM,GLD`` into
``examples/direction-5d-fresh-2026-12-03.json``. The default
symbol list (SPY, AAPL, VT) reproduces the 13.1 fixture
exactly when run with the 13.1 range and run date.
"""
import argparse
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import data

ROOT = Path(__file__).resolve().parent.parent
SYMBOLS = ("SPY", "AAPL", "VT")
RANGE = "2y"
RUN_DATE = "2026-11-30"
DEFAULT_OUTPUT = ROOT / "examples" / "direction-5d-2026-11-30.json"


def _load_track_record_daily():
    """Load scripts/track_record_daily.py for its _bar_complete.

    The same importlib pattern tests/test_track_record_append_only.py
    and scripts/volatility_ledger_daily.py use. The module is read,
    never modified, and its bar-completeness rule is the fixture's
    rule — a copy here would drift.
    """
    path = ROOT / "scripts" / "track_record_daily.py"
    spec = importlib.util.spec_from_file_location(
        "track_record_daily", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _truncate_to_complete_bars(pairs, symbol):
    """Drop trailing bars whose session has not closed yet.

    A fetch run while the NYSE session is still open returns
    today's partial bar as the last bar; that bar must not enter
    the fixture — not even as a label. The track record's
    _bar_complete decides (equities: the exchange session for
    the bar's date must have closed). A session state of UNKNOWN
    refuses the fetch instead of guessing.
    """
    module = _load_track_record_daily()
    now = datetime.now(timezone.utc)
    kept = list(pairs)
    while kept:
        last_date = str(kept[-1][0])
        complete = module._bar_complete(symbol, "us", last_date, now)
        if complete is None:
            raise RuntimeError(
                "session state unknown — cannot tell whether bar "
                f"{last_date} is complete; refusing the fetch "
                "(install the optional tzdata extra and re-run)")
        if complete:
            break
        kept.pop()
    if not kept:
        raise RuntimeError(f"no complete bar for {symbol}")
    return kept


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    parser.add_argument("--range", default=RANGE,
                        help="Yahoo range (default: 2y)")
    parser.add_argument("--run-date", default=RUN_DATE,
                        help="run date YYYY-MM-DD (default: 2026-11-30)")
    parser.add_argument("--symbols", default=",".join(SYMBOLS),
                        help="comma-separated symbols "
                             "(default: SPY,AAPL,VT)")
    args = parser.parse_args(argv)
    run_date = args.run_date
    range_ = args.range
    symbols = tuple(s.strip().upper() for s in args.symbols.split(",")
                    if s.strip())
    if not symbols:
        raise SystemExit("--symbols must list at least one symbol")
    if len(set(symbols)) != len(symbols):
        raise SystemExit("--symbols lists a symbol twice: "
                         f"{args.symbols}")
    if args.output:
        output = Path(args.output)
    elif range_ == "2y" and run_date == RUN_DATE:
        output = DEFAULT_OUTPUT
    else:
        output = (ROOT / "examples"
                  / f"direction-5d-{range_}-{run_date}.json")

    series = {}
    for symbol in symbols:
        pairs = data.fetch_yahoo_prices(symbol, range_=range_,
                                        interval="1d")
        if not pairs:
            raise RuntimeError(f"no Yahoo closes for {symbol}")
        # Drop the trailing partial bar, if the fetch ran while
        # the session was still open (see _truncate_to_complete_bars).
        pairs = _truncate_to_complete_bars(pairs, symbol)
        closes = [float(close) for _date, close in pairs]
        if any(c <= 0 for c in closes):
            raise RuntimeError(f"non-positive close for {symbol}")
        series[symbol] = {
            "symbol": symbol,
            "source": "Yahoo Finance chart API",
            "range": range_,
            "pairs": [[str(d), float(c)] for d, c in pairs],
        }

    fixture = {
        "run_date": run_date,
        "as_of": run_date,
        "fetched_at": datetime.now(timezone.utc).isoformat(
            timespec="seconds"),
        "protocol": "docs/direction-models-5d-eval-protocol.md",
        "symbols": list(symbols),
        "range": range_,
        "series": series,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(fixture, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")

    print(f"direction 5-day data — run date {run_date}")
    for symbol, record in series.items():
        pairs = record["pairs"]
        print(f"  {symbol}: Yahoo {len(pairs)} bars, "
              f"first {pairs[0]}, last {pairs[-1]}")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
