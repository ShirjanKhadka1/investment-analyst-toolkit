"""Record the in-window EDGAR headlines for the personas team run.

Round 11, PR 11.1. Derives the headline recording from the
committed 10.2 AAPL fixture (``examples/real-aapl-2026-11-27.json``)
and writes ``examples/headlines-aapl-2026-11-27.json``. The
underlying data was fetched once by
``scripts/fetch_real_aapl_dossier.py`` (2026-11-28, EDGAR
``fetch_submissions`` with a declared User-Agent); the
submissions index for dates <= as_of is append-only, so deriving
from the committed recording gives the identical in-window set
a live re-fetch would — with no network, no contact email, and
a byte-identical re-run. Tests read the recording, never the
network.

What is recorded: the filer's 8-K filings (6-K for foreign
filers) dated within 30 days before as_of 2026-11-27, as
headline text + filed date + source, via
``toolkit.headlines.filings_to_headlines``. No summary is
written by the builder: the text is the filed form and its
standard SEC item titles.

Usage:
  python3 scripts/fetch_headlines.py [--output PATH]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import headlines as headlines_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-11-27"
AAPL_FIXTURE = ROOT / "examples" / "real-aapl-2026-11-27.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    # Round 11, PR 11.3: --as-of / --input derive the headlines
    # from a different recording (the dossier-refresh runner passes
    # its freshly fetched AAPL recording). Defaults reproduce the
    # committed 11.1 recording.
    parser.add_argument("--as-of", default=None,
                        help="as-of date YYYY-MM-DD "
                        f"(default: {AS_OF})")
    parser.add_argument("--input", default=None,
                        help="AAPL dossier recording path "
                        f"(default: {AAPL_FIXTURE})")
    args = parser.parse_args(argv)
    as_of = args.as_of or AS_OF
    input_path = Path(args.input) if args.input else AAPL_FIXTURE
    output = (Path(args.output) if args.output else
              ROOT / "examples" / f"headlines-aapl-{as_of}.json")

    aapl = json.loads(input_path.read_text(encoding="utf-8"))
    if aapl["as_of"] != as_of:
        raise RuntimeError(
            f"AAPL fixture as_of {aapl['as_of']} != {as_of}")
    found = headlines_mod.filings_to_headlines(
        aapl["submissions"], as_of)

    fixture = {
        "as_of": as_of,
        "cik": aapl["cik"],
        "company_name": aapl["company_name"],
        "ticker": aapl["ticker"],
        "derived_from": (
            "examples/real-aapl-2026-11-27.json (10.2 EDGAR "
            "submissions recording, fetched 2026-11-28 by "
            "scripts/fetch_real_aapl_dossier.py; the submissions "
            "index for dates <= as_of is append-only, so this "
            "recording holds the identical in-window set a live "
            "re-fetch would)"),
        "freshness_days": headlines_mod.FRESHNESS_DAYS,
        "forms": list(headlines_mod.HEADLINE_FORMS),
        "source": headlines_mod.SOURCE_EDGAR,
        "headlines": found,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(fixture, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")

    print(f"headlines — as_of {as_of}, "
          f"in-window {headlines_mod.FRESHNESS_DAYS} days")
    for head in found:
        print(f"  {head['date']} {head['text']} "
              f"[{head['source']}]")
    if not found:
        print("  WARNING: no in-window 8-K/6-K headline found")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
