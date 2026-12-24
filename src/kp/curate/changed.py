"""Say what changed in a project since its decisions were last curated, for whoever writes down what was decided.

    changes [PROJECT]             the commits and files since then, and the next free number. Asks no model and changes nothing
    --json                        the same, as one line of JSON

Exit 0 when it could look, 2 when it could not.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .gather import HISTORY, PAGE, RECORDS, load, next_number
from .past import ask

QUIET = (f":(exclude){PAGE}", f":(exclude){HISTORY}", f":(exclude){RECORDS}", ":(exclude)uv.lock")


def since(root: Path) -> dict:
    """The commit that last touched the page or a record, the commits after it, and every file that differs from it now."""
    if ask(root, "rev-parse", "--git-dir") is None:
        raise ValueError(f"{root} is no Git repository, so nobody can tell what changed")
    base = (ask(root, "log", "-1", "--format=%H", "--", PAGE, RECORDS) or "").strip()
    if not base:
        raise ValueError("no commit has docs/now.md yet, so there is nothing to compare with. Commit first")
    lines = lambda *words: [line for line in (ask(root, *words) or "").splitlines() if line]
    return {"since": base[:12], "on": (ask(root, "log", "-1", "--format=%cs %s", base) or "").strip(),
            "commits": lines("log", "--format=%h %cs %s", f"{base}..HEAD"),
            "files": [line.replace("\t", " ") for line in lines("diff", "--name-status", "--relative", base, "--", ".", *QUIET)],
            "new": lines("ls-files", "--others", "--exclude-standard", "--", ".", *QUIET)}


def in_words(got: dict) -> str:
    """The same for a person or an agent."""
    if not got["commits"] and not got["files"] and not got["new"]:
        return f"Nothing changed since the last curate that was committed ({got['since']}, {got['on']})."
    part = lambda head, some: [head, *(f"  {line}" for line in some)] if some else []
    return "\n".join([f"Since the last curate that was committed ({got['since']}, {got['on']}):", *part("Commits:", got["commits"]), *part("Files that differ, committed or not:", got["files"]),
                      *part("Files that Git does not have yet:", got["new"]), f"To see the lines: git diff {got['since']}"])


def main() -> int:
    """Read the command line and print what changed."""
    prog = Path(sys.argv[0]).name
    parser = argparse.ArgumentParser(prog=prog, description=__doc__.replace("\n    changes ", f"\n    {prog} "), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="?", type=Path, default=Path("."))
    parser.add_argument("--json", action="store_true")
    how = parser.parse_args()
    root = how.project.resolve()
    try:
        number, got = next_number(load(root)), since(root)
    except (ValueError, OSError) as bad:
        print(bad, file=sys.stderr)
        return 2
    print(json.dumps({**got, "next": number}, ensure_ascii=False) if how.json else
          "\n".join([in_words(got), f"The next decision has the number {number:03d}."]))
    return 0
