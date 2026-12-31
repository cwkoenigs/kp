"""The projects that the menu offers: those that were used in a terminal, and those in the folders beside them. And how one of them stands."""

from __future__ import annotations

import contextlib
import os
import re
from pathlib import Path

from .. import NAME
from ..create.command import made, run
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


def stands(folder: Path) -> list[tuple[str, str]]:
    """How a project stands, in a few words each with its color."""
    out = []
    with contextlib.suppress(OSError):
        many = len(list((folder / "docs/adr").glob("[0-9]*.md")))
        out.append((f"{many} decision{'' if many == 1 else 's'} in docs/adr", "good"))
    changed = len(git(folder, "status", "--porcelain").splitlines())
    branch, ahead = git(folder, "symbolic-ref", "-q", "--short", "HEAD"), git(folder, "rev-list", "--count", "@{u}..HEAD")
    where = f"Branch {branch}: " if branch else ""
    parts = [f"{changed} changed file{'' if changed == 1 else 's'}" if changed else "nothing to commit"]
    parts += [f"{ahead} commit{'' if ahead == '1' else 's'} to push"] if ahead not in ("", "0") else ["no server yet"] if not git(folder, "remote") else []
    out.append((where + ", ".join(parts), "dim"))
    return out


def suggested(folder: Path) -> list[tuple[str, str, str]]:
    """What a person can ask the agent for in this project as it is now, the most useful first: (label, why, the words for the agent)."""
    where = {"else": ("What else can I do?", "suggestions for this project, also from your other skills", NAME), "are": ("Where are we?", "what is decided and what is open", "where are we")}
    page = "docs/now.md"
    if not (folder / page).is_file():
        return [("Set up this project", "find the decisions that nobody wrote down, and write them down", f"set up this repo with {NAME}"), where["else"]]
    out = []
    changed = [line.split(None, 1)[1] for line in git(folder, "status", "--porcelain", "-uall").splitlines()]
    last = git(folder, "log", "-1", "--format=%H", "--", page)
    since = int(git(folder, "rev-list", "--count", f"{last}..HEAD") or 0) if last else 0
    if any(path.startswith(("docs/adr/", "docs/log.md", page)) for path in changed):
        out.append(("Commit this work", f"{counted(len(changed), 'file')} with their write-up, not committed yet", "commit this work, and write up first what is not written up yet"))
    elif changed or since:
        what = " and ".join(counted(n, name) for n, name in ((since, "commit"), (len(changed), "changed file")) if n)
        out.append(("Write up my changes", f"{what} since the last write-up", "write up my changes"))
    open_ones = sum(bool(re.search(r"^## Status\s+proposed\s*$", file.read_text(encoding="utf-8", errors="replace"), re.M)) for file in (folder / "docs/adr").glob("[0-9]*.md"))
    if open_ones:
        out.append(("Confirm decisions", f"{open_ones} wait{'s' if open_ones == 1 else ''} for your yes or no", "which decisions are not confirmed? Show me each in one line, so that I can say yes or no"))
    return [*out, where["are"], where["else"]]


def counted(many: int, what: str) -> str:
    """1 file, 2 files."""
    return f"{many} {what}{'' if many == 1 else 's'}"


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


def others(here: Path) -> list[Path]:
    """Git repositories in this folder and beside the projects that do not use this program yet, by name."""
    found = []
    for parent in dict.fromkeys([here, here.parent, *(f.parent for f in noted())]):
        with contextlib.suppress(OSError):
            if parent not in (Path.home(), Path.home().parent, Path("/")):
                found += [f for f in parent.iterdir() if not f.name.startswith(".") and f.is_dir() and (f / ".git").is_dir() and not ours(f)]                    # a worktree of another one is left out
    return sorted(dict.fromkeys(found), key=lambda f: f.name.lower())
