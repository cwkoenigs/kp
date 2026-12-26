"""The menu. Every choice starts a command that a person could type too, and shows it."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

from .. import NAME, VERSION, model
from ..create.command import checked_name, surroundings, works
from ..curate.gather import HISTORY, PAGE
from ..generate.render import kinds
from .projects import above, every, git, kind, note, plain, short, stands
from .screen import Quit, Row, asked, choose, paint

PROGRAM = Path(__file__).resolve().parents[3] / "main"
EDITORS = {"code": "VS Code", "cursor": "Cursor", "zed": "Zed"}


def main() -> int:
    """Begin with the project that this folder is in, or without one."""
    try:
        here = Path.cwd()
        project = above(here)
        while True:
            project = in_project(project) if project else outside(here)
            if project is None:
                return 0
    except (Quit, KeyboardInterrupt):
        return 0
    except OSError as bad:
        print(bad, file=sys.stderr)
        return 2


def title(folder: Path, *more: tuple[str, str]) -> list[tuple[str, str]]:
    """The words above a list."""
    return [(f"{NAME} {VERSION}  ·  {folder.name}" + (f"  ·  {kind(folder)}" if kind(folder) else ""), "bold"), (short(folder), "dim"), *more]


def outside(here: Path) -> Path | None:
    """The menu in a folder that is no project. Gives the project to go on with, or None to leave."""
    while True:
        found = every(here)
        rows = [Row(f, f.name, short(f.parent), "Your projects") for f in found[:8]]
        rows += [Row("all", f"All {len(found)} projects", "", "Your projects")] if len(found) > 8 else []
        rows += [Row("new", "New project", f"start one in {short(here)}", "Start")]
        if works(here, "git", "rev-parse", "--git-dir"):
            rows += [Row("adopt", "Add this folder", f"{NAME} adopt: only adds files, commits nothing", "Start")]
        rows += tools()
        said = choose([(f"{NAME} {VERSION}", "bold"), (f"{short(here)} is not a project yet" if len(rows) else "", "dim")], rows, "leave")
        if said is None or isinstance(said, Path):
            return said
        if said == "new":
            done = new(here)
        elif said == "adopt":
            done = here if start(here, "adopt") == 0 and pause() else None
            done = done and above(done)
        elif said == "all":
            done = pick(here)
        else:
            done = other(said, here)
        if done:
            return done


def tools() -> list[Row]:
    """What is there in every folder."""
    return [Row("skills", "Skills", "what your agent can do, and when to use it", NAME), Row("help", "Commands", "what you can type instead of this menu", NAME),
            Row("version", "Version", f"{NAME} {VERSION}, and how to update it", NAME)]


def in_project(folder: Path) -> Path | None:
    """The menu of one project. Gives another project to go on with, or None to leave."""
    note(folder)
    while True:
        state, due = stands(folder)
        rows = [Row(("agent", name), f"Open in {model.PROGRAMS[name][0]}", "say what to build or change", "Work") for name in agents()]
        rows += [Row(("editor", name), f"Open in {EDITORS[name]}", "", "Work") for name in EDITORS if shutil.which(name)]
        rows += [Row("terminal", "Open a terminal here", "type exit to come back", "Work")]
        rows += [Row("now", "What holds now", "every decision that counts today, one line each", "Decisions")] if (folder / PAGE).is_file() else []
        rows += [Row("curate", "Check decisions", f"{due} to check. Says the cost and asks first" if due else "nothing to ask, only brings the pages up to date", "Decisions"),
                 Row("changes", "What changed", "since the last check that was committed", "Decisions")]
        rows += [Row("history", "History", "every decision so far, and what became of it", "Decisions")] if (folder / HISTORY).is_file() else []
        rows += [Row("settings", "Settings in use", "the names and values that small choices set", "Decisions")]
        rows += [Row("server", "Put it on GitLab or GitHub", "give the address of an empty repository, and push", "Projects")] if not git(folder, "remote") and git(folder, "rev-parse", "-q", "--verify", "HEAD") else []
        rows += [Row("other", "Another project", "", "Projects"), Row("new", "New project", f"beside this one, in {short(folder.parent)}", "Projects"), *tools()]
        said = choose(title(folder, *state), rows, "leave")
        if said is None:
            return None
        if said in ("other", "new"):
            to = pick(folder.parent, folder) if said == "other" else new(folder.parent)
            if to:
                return to
        elif isinstance(said, tuple):
            opened(folder, *said)
        elif said == "terminal":
            print(paint(f"A terminal in {short(folder)}. Type exit to come back to the menu.", "dim"), flush=True)
            subprocess.run([os.environ.get("SHELL") or "/bin/sh"], cwd=folder)
        elif said == "server":
            server(folder)
        elif said in ("now", "history"):
            read(folder / (PAGE if said == "now" else HISTORY))
        else:
            other(said, folder)


def other(command: str, folder: Path) -> None:
    """A command that only has to run."""
    start(folder, command)
    pause()


def agents() -> list[str]:
    """The agents on this machine, the one that is asked first in front."""
    return sorted((name for name in model.PROGRAMS if shutil.which(name)), key=lambda name: name != model.AGENT)


def pick(near: Path, but: Path | None = None) -> Path | None:
    """Choose one of all projects."""
    rows = [Row(f, f.name, "  ".join(filter(None, (kind(f), short(f.parent))))) for f in every(near) if f != but]
    if not rows:
        print("There is no other project yet. New project makes one.")
        pause()
        return None
    return choose([("Your projects", "bold"), ("The last one that you used is first", "dim")], rows)


def new(place: Path) -> Path | None:
    """Ask for the type, the name and the folder, and make the project."""
    said = choose([("New project", "bold"), ("What will it be?", "dim")], [Row(name, name, words) for name, words in kinds().items()])
    if said is None:
        return None
    print(paint(f"New project, type {said}", "accent"))
    while True:
        name = asked("Name:").lower().replace(" ", "-").replace("_", "-")
        if not name:
            return None
        try:
            checked_name(name)
            break
        except ValueError as bad:
            print(paint(f"{bad}.", "warn"))
    parent = asked("In the folder:", short(place))
    if not parent:
        return None
    folder = Path(os.path.abspath(place / Path(parent).expanduser())) / name
    code = start(place, "create", str(folder), "--type", said)
    if code == 0 and git(folder, "rev-parse", "-q", "--verify", "HEAD") and not git(folder, "remote"):
        server(folder, "To put it on GitLab or GitHub now, give the address of an empty repository. Enter leaves it for later.")
    else:
        pause()
    return folder if above(folder) == folder else None


def server(folder: Path, words: str = "Make an empty repository there, without a README, and give its address here.") -> None:
    """Connect a project to an empty repository, and push it. A push that fails takes the address away again."""
    print(f"\n{words}")
    address = asked("Address:")
    if not address:
        return
    if address.startswith("-") or " " in address:
        print(paint("That is no Git address. Nothing was changed.", "warn"))
    else:
        branch = git(folder, "symbolic-ref", "-q", "--short", "HEAD") or "main"
        steps = (("git", "remote", "add", "origin", address), ("git", "push", "-u", "origin", branch))
        for step in steps:
            print(paint(f"$ {shlex.join(step)}", "dim"), flush=True)
            if subprocess.run(step, cwd=folder, env=surroundings()).returncode:
                subprocess.run(["git", "remote", "remove", "origin"], cwd=folder, capture_output=True, env=surroundings())
                print(paint("It was not pushed, see above. The project is as it was, so you can try again.", "warn"))
                break
        else:
            print(paint("Pushed.", "good"))
    pause()


def opened(folder: Path, what: str, name: str) -> None:
    """Start an agent or an editor in the project. An agent keeps the terminal until the person leaves it."""
    print(paint(f"$ cd {shlex.quote(short(folder))} && {name}{' .' if what == 'editor' else ''}", "dim"), flush=True)
    if subprocess.run([name, *(["."] if what == "editor" else [])], cwd=folder).returncode:
        pause()


def start(folder: Path, command: str, *words: str) -> int:
    """Run one of the commands in this folder, and show what a person would type for it."""
    print(paint(f"$ {shlex.join([NAME, command, *words])}", "dim"), flush=True)
    return subprocess.run([sys.executable, str(PROGRAM), command, *words], cwd=folder).returncode


def pause() -> bool:
    """Leave what was said on the screen until the person has read it."""
    print()
    asked("Enter for the menu")
    return True


def read(page: Path) -> None:
    """Show a page, a screen at a time where that is possible."""
    size = min(shutil.get_terminal_size()[0] - 2, 100)
    lines = []
    for words, style in plain(page.read_text(encoding="utf-8")):
        indent = "  " if words.startswith("- ") else ""
        lines += [paint(line, style) if style else line for line in textwrap.wrap(words, max(size, 20), subsequent_indent=indent, break_long_words=False) or [""]]
    text = "\n".join(lines) + "\n"
    if shutil.which("less"):
        subprocess.run(["less", "-R", "-P", "Space for more, q for the menu"], input=text, text=True)
    else:
        print(text)
        pause()
