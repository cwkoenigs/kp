"""Compare the rules for agents that a project carries with those that this program writes.

    guidance [PROJECT]            show what is missing or differs, line by line. Changes nothing
    guidance [PROJECT] --restore  write those parts anew. In AGENTS.md only the part of this program changes

They are a marked part of AGENTS.md, a pointer to it for Copilot, and the check before a push. An edit is never undone unless you
ask for it, and what was there is printed. Exit 0 when nothing differs or it was restored, 1 when something differs, 2 when it could not tell.
"""

from __future__ import annotations

import argparse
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
        if not ours(root):
            raise ValueError(f"{root} was not made by this program and carries no rules of it. Nothing was changed")
        found = restore(root) if how.restore else differs(root)
    except (ValueError, OSError) as bad:
        print(bad, file=sys.stderr)
        return 2
    if not found:
        print("The rules for agents are as this program writes them.")
        return 0
    print(shown(found))
    if how.restore:
        print("Restored. The lines with - are gone, and those with + are there. Commit it.")
        if "AGENTS.md" in found and not found["AGENTS.md"][0]:
            print("In AGENTS.md everything else was left as it is. If older lines there say the same in other words, take them out.")
        return 0
    print(*notice(root) if "newer" in "".join(notice(root)) else [f"Nothing was changed. - is what is there, + is what this program writes. To take it over: {prog} --restore"])
    return 1
