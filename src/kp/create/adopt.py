"""Look after a project that exists already: add what it needs, and leave everything that is there.

    adopt [PROJECT]               add the pointers for agents, a place for decisions and the check before a push
    --dry-run                     say what would be added. Writes nothing

It only adds. In AGENTS.md and CLAUDE.md the new lines go at the end, and a hook or a file for Copilot of your own stays as it is.
Decisions that are there already are used where they are. Nothing is committed or pushed, and no model is asked. The same command
once more adds only what is missing, such as the check before a push in a new clone.
Exit 0 when it worked, 1 when the project cannot be looked after like this, 2 when a step failed.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

from .. import NAME
from ..curate.gather import FOLDERS, HISTORY, PAGE, RECORDS, load
from ..generate import rules
from ..generate.decide import FOLDER, decided
from .command import made, run, works

CLAUDE = "CLAUDE.md"
HOOK = ".githooks/pre-push"
MARK = f"# {NAME}: hands over to {HOOK}"
FORWARD = f"""#!/bin/sh
{MARK}, which is part of the project. A branch without that file is not checked.
[ ! -x {HOOK} ] || exec {HOOK} "$@"
"""
FIRST = f"""---
status: accepted
kind: choice
date: {{today}}
---

# {{{{number}}}}. Decisions are kept with {NAME}

## Decision

Each decision of this project is a file in `{FOLDER}/`. `{PAGE}` says what holds now, and `{NAME}` writes it.

## Why

People and agents find what was decided in one place.
"""
ALONE = {"by": NAME, "on": "when the project was adopted", "how": "it was the only decision, so there was none that it could change"}
PAST = (f"Read this project. Write down the main decisions that it already made, one file each in {{folder}}, in the form that the skill {NAME}-changes shows. "
        "Mark them proposed. Do not invent reasons.")


def main() -> int:
    """Read the command line and adopt the project."""
    prog = Path(sys.argv[0]).name
    parser = argparse.ArgumentParser(prog=prog, description=__doc__.replace("\n    adopt ", f"\n    {prog} "), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="?", type=Path, default=Path("."))
    parser.add_argument("--dry-run", action="store_true")
    how = parser.parse_args()
    try:
        return adopt(how.project.expanduser().resolve(), how.dry_run)
    except ValueError as bad:
        print(f"{bad}. Nothing was changed", file=sys.stderr)
        return 1
    except OSError as bad:
        print(f"{bad}\nWhen that is solved, run the same command again: it adds only what is missing.", file=sys.stderr)
        return 2


def adopt(root: Path, dry: bool) -> int:
    """Work out every file first, then write them, then see to the check before a push."""
    if not root.is_dir():
        raise ValueError(f"there is no folder {root}")
    if made(root):
        raise ValueError(f"{root} was made by {NAME}, so it has all this. {NAME} create finishes what is missing, and {NAME} guidance shows older rules")
    if not works(root, "git", "rev-parse", "--git-dir"):
        raise ValueError(f"{root} is not the top folder of a Git repository. Go to that folder, or run git init first")
    folder = next((f for f in FOLDERS if (root / f).is_dir()), None)
    known = load(root) if folder else None
    files = {**pointers(root, folder or FOLDER), **first(root, folder, known)}
    for path in files:
        if root not in (root / path).resolve().parents:
            raise ValueError(f"{path} leads out of the project")
    hook, words = push_check(root)
    if dry:
        print("\n".join(["Would add:", *(f"  {told(root, path)}" for path in sorted(files))] if files else ["No file is missing."]))
        print(f"{'Would turn on the check before a push' if hook else words}. Nothing was written.")
        return 0
    listed = ["Added:", *(f"  {told(root, path)}" for path in sorted(files))] if files else ["No file was missing."]
    for path, text in files.items():
        write(root / path, text)
    print("\n".join(listed))
    if hook:
        rules.put(hook, FORWARD)
    print(f"{words}.")
    unseen = run(root, "git", "check-ignore", "--no-index", *sorted(files)).split() if files and works(root, "git", "check-ignore", "--no-index", *sorted(files)) else []
    if unseen:
        print(f"Git ignores {', '.join(unseen)}, so a commit leaves that out. See .gitignore.")
    if files:
        after(folder, known, files)
    return 0


def after(folder: str | None, known, files: dict[str, str]) -> None:
    """What the person does next."""
    print("\nNext:")
    if known and known.adrs:
        print(f"- {len(known.adrs)} decisions are in {folder} already. Run {NAME} curate: it says what checking them costs, and asks first.")
    else:
        print(f'- To write down what was decided before, ask your agent: "{PAST.format(folder=folder or FOLDER)}"')
        print(f"  Set those that you agree with to accepted, then run {NAME} curate.")
    print(f"- Look at it with git status and git diff, and commit it. After each piece of work, ask your agent for {NAME}-changes.")


def told(root: Path, path: str) -> str:
    """A file for the list."""
    return f"{path} (lines at the end)" if (root / path).exists() else path


def there(root: Path, path: str) -> str:
    """The text of a file, with its own line ends. Empty when it is not there."""
    file = root / path
    try:
        return file.read_bytes().decode("utf-8") if file.exists() else ""
    except UnicodeDecodeError:
        raise ValueError(f"{path} is not in UTF-8")


def added(old: str, new: str) -> str:
    """The new lines after the old ones, with the line ends that the file has."""
    text = f"{old.rstrip()}\n\n{new}\n" if old.strip() else f"{new}\n"
    return text.replace("\r\n", "\n").replace("\n", "\r\n") if "\r\n" in old else text


def pointers(root: Path, folder: str) -> dict[str, str]:
    """The files that tell each agent where to look. One that somebody else wrote is only added to, or left alone."""
    out, agents, claude = {}, there(root, rules.AGENTS), there(root, CLAUDE)
    if not rules.carried(agents):
        where = f"The decisions of this project are in `{folder}/`, also where the rules below say `{FOLDER}/`.\n\n" if folder != FOLDER else ""
        out[rules.AGENTS] = added(agents or "# Agent guidance\n", where + rules.section())
    if (root / CLAUDE).resolve() != (root / rules.AGENTS).resolve() and f"@{rules.AGENTS}" not in claude:
        out[CLAUDE] = added(claude, f"@{rules.AGENTS}")
    return {**out, **{path: text for path, text in rules.files().items() if not (root / path).exists()}}


def first(root: Path, folder: str | None, known) -> dict[str, str]:
    """The first decision with its page, when there is none yet. It is alone, so no model has anything to compare."""
    if folder and (folder != FOLDER or known.adrs or known.unread):
        return {}
    taken = [path for path in (PAGE, HISTORY, RECORDS) if (root / path).exists()]
    if taken:
        raise ValueError(f"{', '.join(taken)} is there already, and {NAME} would write its own there. Give yours another name")
    return decided([(f"decisions-are-kept-with-{NAME}", FIRST.replace("{today}", date.today().isoformat()))], [ALONE])


def push_check(root: Path) -> tuple[Path | None, str]:
    """(the hook to write, or None; what to say). Other hooks go on running: this one gets a file of its own beside them, or none."""
    hooks, inside = ((root / run(root, "git", "rev-parse", *words).strip()).resolve() for words in (("--git-path", "hooks"), ("--git-common-dir",)))
    hook, own = hooks / "pre-push", (root / HOOK)
    foreign = own.exists() and not rules.carried(own.read_text(encoding="utf-8", errors="replace"))
    if hook == own.resolve() and not own.exists():           # Git looks there already, and the file is one of those that are added
        return None, "The check before a push is on in this clone"
    is_now = hook.read_text(encoding="utf-8", errors="replace") if hook.is_file() else ""
    if not foreign and (is_now == FORWARD or hook == own.resolve() and is_now) and os.access(hook, os.X_OK):
        return None, "The check before a push is on"
    if foreign or hook.exists() or hook.is_symlink() or inside not in hooks.parents:
        return None, (f"The check before a push is not on: this project has its own hooks, in {own if foreign else hooks}, and they were left alone{'' if foreign else f', so nothing runs {HOOK}'}. "
                      f"To have it, put this line in the hook that runs before a push: {NAME} curate --check || exit 1")
    return hook, "The check before a push is on in this clone. In another clone, run this command once"


def write(file: Path, text: str) -> None:
    """Write a file. One that was there keeps its rights."""
    if file.exists():
        file.write_bytes(text.encode("utf-8"))
    else:
        rules.put(file, text)
