"""What changed in a project since its decisions were last curated. Git knows it, so no model is needed to find it."""

from __future__ import annotations

from pathlib import Path

from .gather import PAGE, RECORDS
from .past import ask

QUIET = (f":(exclude){PAGE}", f":(exclude){RECORDS}", ":(exclude)uv.lock")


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
