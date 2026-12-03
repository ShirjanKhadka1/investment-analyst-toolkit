"""Record the in-window EDGAR headlines for the Toyota personas team run.

Round 13, PR 13.2. Derives the headline recording from the
committed 13.2 Toyota fixture (``examples/real-toyota-2026-12-01.json``)
and writes ``examples/headlines-toyota-2026-12-01.json``. The
underlying data was fetched once by
``scripts/fetch_real_toyota_dossier.py`` (EDGAR ``fetch_submissions``
with a declared User-Agent); the submissions index for dates <=
as_of is append-only, so deriving from the committed recording
gives the identical in-window set a live re-fetch would — with no
network, no contact email, and a byte-identical re-run. Tests read
the recording, never the network.

What is recorded: the filer's 6-K filings (8-K for US filers)
dated within 30 days before as_of 2026-12-01, as headline text +
filed date + source, via ``toolkit.headlines.filings_to_headlines``.
No summary is written by the builder: the text is the filed form
and its standard SEC item titles.

What the recording shows: Toyota's most recent filing before as_of
is the 2026-11-27 6-K — 4 days before as_of, inside the 30-day
window — so the in-window set is NOT empty: three 6-Ks
(2026-11-04, 2026-11-05, 2026-11-27), the first foreign filer in
this programme with in-window headlines. All three carry no
items in the submissions index, so each headline reads the
generic "Form 6-K - Report of foreign private issuer" text;
the sentiment lexicon matches no words on that text, so the
sentiment stays a labelled zero on this run — recorded here,
not a missing fetch.

Usage:
  python3 scripts/fetch_headlines_toyota.py [--output PATH]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import headlines as headlines_mod

ROOT = Path(__file__).resolve().parent.parent
AS_OF = "2026-12-01"
TOYOTA_FIXTURE = ROOT / "examples" / "real-toyota-2026-12-01.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path")
    parser.add_argument("--as-of", default=None,
                        help="as-of date YYYY-MM-DD "
                        f"(default: {AS_OF})")
    parser.add_argument("--input", default=None,
                        help="Toyota dossier recording path "
                        f"(default: {TOYOTA_FIXTURE})")
    args = parser.parse_args(argv)
    as_of = args.as_of or AS_OF
    input_path = Path(args.input) if args.input else TOYOTA_FIXTURE
    output = (Path(args.output) if args.output else
              ROOT / "examples" / f"headlines-toyota-{as_of}.json")

    toyota = json.loads(input_path.read_text(encoding="utf-8"))
    if toyota["as_of"] != as_of:
        raise RuntimeError(
            f"Toyota fixture as_of {toyota['as_of']} != {as_of}")
    found = headlines_mod.filings_to_headlines(
        toyota["submissions"], as_of)

    fixture = {
        "as_of": as_of,
        "cik": toyota["cik"],
        "company_name": toyota["company_name"],
        "ticker": toyota["ticker"],
        "derived_from": (
            "examples/real-toyota-2026-12-01.json (13.2 EDGAR "
            "submissions recording, fetched by "
            "scripts/fetch_real_toyota_dossier.py; the submissions "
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
    if not found:
        print("  (none in-window)")
    for head in found:
        print(f"  {head['date']} {head['text']} "
              f"[{head['source']}]")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
