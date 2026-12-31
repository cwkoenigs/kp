"""Compare the rules for agents that a project carries with those that this program writes.

    guidance [PROJECT]            show what is missing or differs, line by line. Changes nothing
    guidance [PROJECT] --restore  write those parts anew. In AGENTS.md only the part of this program changes. In a Git
                                  repository that has none of them yet, it adds them and turns the check on: a project made
                                  some other way starts to use this program

They are a marked part of AGENTS.md, a pointer to it for Copilot, and the check before a push. An edit is never undone unless you
ask for it, and what was there is printed. Exit 0 when nothing differs or it was restored, 1 when something differs, 2 when it could not tell.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from ..generate.rules import differs, notice, ours, restore, shown


def main() -> int:
    """Read the command line and compare, or restore."""
    prog = Path(sys.argv[0]).name
    parser = argparse.ArgumentParser(prog=prog, description=__doc__.replace("\n    guidance ", f"\n    {prog} "), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="?", type=Path, default=Path("."))
    parser.add_argument("--restore", action="store_true")
    how = parser.parse_args()
    root = how.project.resolve()
    try:
        take = not ours(root)
        if take and not (how.restore and (root / ".git").exists()):
            raise ValueError(f"{root} carries no rules of this program. Nothing was changed. To use it there: {prog} --restore in its Git repository")
        found = restore(root, take) if how.restore else differs(root)
    except (ValueError, OSError) as bad:
        print(bad, file=sys.stderr)
        return 2
    if not found:
        print("The rules for agents are as this program writes them.")
        return 0
    if how.restore:
        print(told(root, found, take))
        return 0
    print(shown(found))
    print(*notice(root) if "newer" in "".join(notice(root)) else [f"Nothing was changed. - is what is there, + is what this program writes. To take it over: {prog} --restore"])
    return 1


WHAT = {"AGENTS.md": "rules for agents, at the end. The rest of the file is as it was",
        ".github/copilot-instructions.md": "a pointer to AGENTS.md, for Copilot",
        ".githooks/pre-push": "the check before a push, turned on"}


def told(root: Path, found: dict, take: bool) -> str:
    """A few plain lines: what was written, and the one next step."""
    width = max(map(len, found))
    lines = [f"{'Added kp to' if take else 'Updated kp in'} {root.name}:"]
    lines += [f"  {path:<{width}}  {WHAT.get(path, '')}" for path in sorted(found, key=lambda p: list(WHAT).index(p) if p in WHAT else len(WHAT))]
    hooks = switched(root)
    if hooks:
        lines += [f"  Git takes its hooks from {hooks} here, so the check before a push does not run."]
    page = (root / "docs/now.md").is_file()
    lines += ["", "Next: commit it and push." if page else 'Next: ask your agent to "set up this repo". Review the decisions and summary before committing.']
    return "\n".join(lines)


def switched(root: Path) -> str:
    """Turn the check before a push on, which Git keeps outside the files. Gives the other folder Git uses for hooks, if any."""
    def git(*words: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(root), *words], capture_output=True, text=True, check=False)
    hooks = git("config", "--local", "core.hooksPath").stdout.strip()
    if not (root / ".githooks/pre-push").is_file() or hooks == ".githooks":
        return ""
    if hooks:
        return hooks
    git("config", "core.hooksPath", ".githooks")
    return ""
