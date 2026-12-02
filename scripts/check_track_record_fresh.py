"""Track-record freshness guard (Round 12.1).

Re-renders ``docs/track-record.md`` from the LIVE decision log
(the tip of the ``data/track-record`` branch, where the daily
runner publishes) and fails when the committed page — or the
README badge — disagrees with it. This is the check that stops
the Round 12 discrepancy from recurring: the published page went
stale in PR #67 because nothing re-rendered it, and the badge
kept saying n=0 while the log held 8 settled calls.

Stdlib only. Usage (from the repo root, or ``--root``):

  python3 scripts/check_track_record_fresh.py [--root REPO_ROOT]
  python3 scripts/check_track_record_fresh.py --calls PATH
      # render from a local calls file instead of fetching the
      # data branch (tests, and local re-rendering)

With no ``--calls`` the script fetches ``origin/data/track-record``
and reads ``calls-v2.jsonl`` from its tip — the same tip the
daily runner publishes to. It never writes to the data branch
and never touches the log: it only reads it, renders, and diffs.

Exit 0 only when the committed page is byte-identical to the
fresh render AND the README badge names the same settled count.
On a mismatch it prints a unified diff and fails — re-render the
page (same command, with ``--write``) and update the badge.

Local re-render (writes the page from the live tip):

  python3 scripts/check_track_record_fresh.py --write
"""

import argparse
import difflib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from toolkit.decision_log import load_calls, render_scoreboard_md, scoreboard

DATA_BRANCH = "data/track-record"
CALLS_FILE = "calls-v2.jsonl"
DOCS_PAGE = Path("docs/track-record.md")
README = Path("README.md")
BADGE_RE = re.compile(r"Track record: n=(\d+) settled")


def _run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          check=False)


def fetch_live_calls(repo_root, branch=DATA_BRANCH):
    """Fetch the data branch tip and return its calls file as a Path.

    The file lands in a temporary directory (never in the working
    tree — this script must not leave a stale copy of the live log
    lying around). Raises RuntimeError when the branch or the file
    cannot be read.
    """
    root = Path(repo_root)
    fetched = _run(["git", "fetch", "origin", branch], root)
    if fetched.returncode != 0:
        raise RuntimeError(
            f"could not fetch origin/{branch}:\n"
            f"{fetched.stderr.strip()[-500:]}")
    shown = _run(["git", "show", f"FETCH_HEAD:{CALLS_FILE}"], root)
    if shown.returncode != 0:
        raise RuntimeError(
            f"could not read {CALLS_FILE} at origin/{branch}:\n"
            f"{shown.stderr.strip()[-500:]}")
    tmpdir = Path(tempfile.mkdtemp(prefix="track-record-fresh-"))
    path = tmpdir / CALLS_FILE
    path.write_text(shown.stdout, encoding="utf-8", newline="\n")
    return path


def render_from_calls(calls_path):
    """Render the docs scoreboard from a calls file. Returns
    ``(rendered_md, n_settled)``."""
    calls = load_calls(calls_path)
    board = scoreboard(calls)
    return render_scoreboard_md(calls), board["n_settled"]


def check_fresh(calls_path, docs_path, readme_path):
    """Compare a fresh render against the committed page + badge.

    Returns a list of problems (empty means fresh). The page must
    be byte-identical to the fresh render; the README badge must
    name the same settled count as the live log.
    """
    problems = []
    rendered, n_settled = render_from_calls(calls_path)
    docs_path = Path(docs_path)
    if not docs_path.exists():
        problems.append(f"{docs_path} is missing — render it from "
                        "the live log (see --write)")
        return problems
    committed = docs_path.read_text(encoding="utf-8")
    if committed != rendered:
        diff = "\n".join(difflib.unified_diff(
            committed.splitlines(), rendered.splitlines(),
            fromfile=f"committed {docs_path}",
            tofile=f"fresh render (live log, n={n_settled})",
            lineterm=""))
        problems.append(
            f"{docs_path} is stale (live log: n={n_settled} settled):\n"
            f"{diff}")
    readme_path = Path(readme_path)
    if not readme_path.exists():
        problems.append(f"{readme_path} is missing")
        return problems
    match = BADGE_RE.search(readme_path.read_text(encoding="utf-8"))
    if match is None:
        problems.append("README has no 'Track record: n=N settled' "
                        "badge to check")
    elif int(match.group(1)) != n_settled:
        problems.append(
            f"README badge says n={match.group(1)} settled, live log "
            f"says n={n_settled} — update the badge")
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",
                        default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--calls", default=None,
                        help="local calls file to render from instead "
                             "of fetching the data branch")
    parser.add_argument("--data-branch", default=DATA_BRANCH)
    parser.add_argument("--write", action="store_true",
                        help="write the fresh render to docs/track-record.md "
                             "instead of diffing (does not touch the badge)")
    args = parser.parse_args(argv)
    root = Path(args.root)
    calls_path = Path(args.calls) if args.calls else None
    try:
        if calls_path is None:
            calls_path = fetch_live_calls(root, args.data_branch)
    except RuntimeError as exc:
        print(f"FAIL: {exc}")
        return 1
    rendered, n_settled = render_from_calls(calls_path)
    if args.write:
        page = root / DOCS_PAGE
        page.write_text(rendered, encoding="utf-8", newline="\n")
        print(f"wrote {page} from the live log (n={n_settled} settled); "
              "update the README badge to match if it differs")
        return 0
    problems = check_fresh(calls_path, root / DOCS_PAGE, root / README)
    if problems:
        print("FAIL: track-record page/badge is stale:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"PASS: docs/track-record.md and the README badge match "
          f"the live log (n={n_settled} settled)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
