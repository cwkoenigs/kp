"""The projects that the menu offers: those that were used in a terminal, and those in the folders beside them. And how one of them stands."""

from __future__ import annotations

import contextlib
import os
import re
from pathlib import Path

from .. import NAME
from ..create.command import made, run
from ..curate.gather import load, view
from ..curate.notice import to_check
from ..generate import rules

MANY = 50


def store() -> Path:
    """The list of folders, the last one that was used first."""
    return Path.home() / ".local/share" / NAME / "projects"


def ours(folder: Path) -> bool:
    """Is this the top folder of a project that is looked after here?"""
    try:
        return rules.ours(folder)
    except OSError:
        return False


def above(folder: Path) -> Path | None:
    """The project that this folder is in."""
    return next((f for f in (folder, *folder.parents) if ours(f)), None)


def noted() -> list[Path]:
    """The folders in the list that are still there."""
    try:
        return [Path(line) for line in store().read_text(encoding="utf-8").splitlines() if line.startswith("/") and ours(Path(line))]
    except (OSError, ValueError):
        return []


def note(folder: Path) -> None:
    """Put a project at the top of the list. A list that cannot be written stops nothing."""
    folder = folder.resolve()
    was = noted()
    if not ours(folder) or was[:1] == [folder] or "\n" in str(folder):
        return
    with contextlib.suppress(OSError):
        store().parent.mkdir(parents=True, exist_ok=True)
        new = store().with_suffix(f".{os.getpid()}")
        new.write_text("".join(f"{f}\n" for f in [folder, *(f for f in was if f != folder)][:MANY]), encoding="utf-8")
        os.replace(new, store())


def every(here: Path) -> list[Path]:
    """The noted ones first, then the others in this folder and beside those, by name."""
    known = noted()
    beside = []
    for parent in dict.fromkeys([here, here.parent, *(f.parent for f in known)]):
        with contextlib.suppress(OSError):
            if parent not in (Path.home(), Path.home().parent, Path("/")):      # a look into every folder of a home makes a Mac ask for permission
                beside += [f for f in parent.iterdir() if not f.name.startswith(".") and f.is_dir() and ours(f)]
    return list(dict.fromkeys([*known, *sorted(beside, key=lambda f: f.name.lower())]))


def kind(folder: Path) -> str:
    """The type of a project, when this program made it."""
    return made(folder).get("type", "")


def git(folder: Path, *words: str) -> str:
    """What Git says, or nothing."""
    try:
        return run(folder, "git", *words).strip()
    except ValueError:
        return ""


def stands(folder: Path) -> tuple[list[tuple[str, str]], int]:
    """How a project stands, in a few words each with its color, and how many decisions are unchecked. Asks no model."""
    out, due = [], 0
    try:
        project = load(folder)
        seen = view(project)
        due = len(to_check(project, seen))
        holds = sum(a.status == "accepted" for a in project.adrs.values())
        out.append((f"{holds} accepted decision{'' if holds == 1 else 's'}, " + (f"{due} not checked yet" if due else "all checked"), "warn" if due else "good"))
        waiting = sum(a.status == "proposed" for a in project.adrs.values())
        if waiting:
            out.append((f"{waiting} proposed, waiting for you to accept or reject", "warn"))
    except (ValueError, OSError) as bad:
        out.append((str(bad).splitlines()[0] if str(bad) else "Its decisions cannot be read", "warn"))
    changed = len(git(folder, "status", "--porcelain").splitlines())
    branch, ahead = git(folder, "symbolic-ref", "-q", "--short", "HEAD"), git(folder, "rev-list", "--count", "@{u}..HEAD")
    where = f"Branch {branch}: " if branch else ""
    parts = [f"{changed} changed file{'' if changed == 1 else 's'}" if changed else "nothing to commit"]
    parts += [f"{ahead} commit{'' if ahead == '1' else 's'} to push"] if ahead not in ("", "0") else ["no server yet"] if not git(folder, "remote") else []
    out.append((where + ", ".join(parts), "dim"))
    return out, due


def short(folder: Path) -> str:
    """The folder as a person writes it."""
    home = Path.home()
    return str(Path("~") / folder.relative_to(home)) if home in folder.parents else str(folder)


def plain(page: str) -> list[tuple[str, str]]:
    """A page as lines for a terminal: (words, style)."""
    out = []
    for line in page.splitlines():
        words = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", line).replace("**", "").replace("`", "")
        head = re.match(r"#+ ", words)
        out.append((words[head.end():], "accent" if head else "") if head else (words, ""))
    return out
