"""Extract exhibit press-release titles — Round 14, PR 14.2.

Reads the FROZEN 13.3 fixture
``examples/earnings-guidance-2026-11-27.json`` (never re-fetched,
never re-normalised) and writes
``examples/exhibit-titles-2026-11-27.json`` by the mechanical
rule in ``docs/round-14-protocol.md`` §14.2, via
``toolkit.exhibit_titles``. A title the rule cannot extract is
recorded as UNKNOWN with the reason, never hand-filled.

Usage:
  python3 scripts/extract_exhibit_titles.py [--output PATH]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit import exhibit_titles as titles_mod

ROOT = Path(__file__).resolve().parent.parent
GUIDANCE_FIXTURE = ROOT / "examples" / "earnings-guidance-2026-11-27.json"
DEFAULT_OUTPUT = ROOT / "examples" / "exhibit-titles-2026-11-27.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=None,
                        help="output JSON path "
                        f"(default: {DEFAULT_OUTPUT})")
    args = parser.parse_args(argv)
    output = Path(args.output) if args.output else DEFAULT_OUTPUT
    guidance = json.loads(
        GUIDANCE_FIXTURE.read_text(encoding="utf-8"))
    records = titles_mod.extract_titles_from_guidance_fixture(guidance)
    payload = {
        "as_of": guidance.get("as_of"),
        "source": "examples/earnings-guidance-2026-11-27.json "
                  "(frozen 13.3 fixture; exhibit_text unchanged, "
                  "not re-fetched, not re-normalised)",
        "rule": "protocol §14.2: strip the EDGAR header (drop "
                "everything up to and including the last '99.1' "
                "within the first 250 characters); the title runs "
                "to the first ' - ' within the next 600 characters, "
                "or the first 600 characters when no ' - ' occurs; "
                "leading/trailing whitespace stripped, span "
                "narrowed to the stripped title",
        "filers": records,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n": text mode translates "\n" to CRLF on Windows,
    # so the fixture would regenerate byte-different there (the
    # repo's LF rule — see toolkit/live_replay.py). The fixture
    # must be LF on every OS.
    output.write_text(json.dumps(payload, indent=2, sort_keys=True)
                      + "\n", encoding="utf-8", newline="\n")
    for record in records:
        if record["status"] == "extracted":
            print(f"{record['ticker']}: [{record['span_start']}:"
                  f"{record['span_end']}] {record['title']!r}")
        else:
            print(f"{record['ticker']}: UNKNOWN — {record['reason']}")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
