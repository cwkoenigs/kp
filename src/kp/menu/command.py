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
from ..generate.render import kinds
from .projects import above, every, git, kind, note, others, plain, short, stands
from .screen import Quit, Row, asked, choose, paint

PROGRAM = Path(__file__).resolve().parents[3] / "main"
PAGE = "docs/now.md"
ASK = [("what changed?", "writes a new decision in docs/adr for each choice in your changes"),
       ("what's decided now?", "rewrites docs/now.md from every decision in docs/adr"),
       ("log what shipped", "adds a line to docs/log.md"),
       ("draft an announcement", "for the people who need to know"),
       ("cut a release", "the next version"),
       ("keep a note", "a fact or a lesson that the code does not show")]
EDITORS = {"code": ("VS Code", "Visual Studio Code"), "cursor": ("Cursor", "Cursor"), "zed": ("Zed", "Zed")}
APPS = (Path("/Applications"), Path.home() / "Applications")


def launch(name: str) -> list[str]:
    """How to open this folder in an editor: its command, or its Mac app when the command is not installed."""
    if shutil.which(name):
        return [name, "."]
    app = EDITORS[name][1]
    if any((top / f"{app}.app").exists() for top in APPS):
        return ["open", "-a", app, "."]
    return []


def inside(folder: Path) -> bool:
    """Whether this menu runs in an editor's own terminal, with the editor open on this project already."""
    return os.environ.get("TERM_PROGRAM") in ("vscode", "zed") and above(Path.cwd()) == folder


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
        rows += [Row("take", "Use kp here", "add its rules for agents and the check before a push to this repository", "Start")] if (here / ".git").exists() else []
        rows += [Row("new", "New project", f"start one in {short(here)}", "Start")]
        rows += tools()
        said = choose([(f"{NAME} {VERSION}", "bold"), (f"{short(here)} is not a project yet" if len(rows) else "", "dim")], rows, "leave")
        if said is None or isinstance(said, Path):
            return said
        if said == "take":
            start(here, "guidance", "--restore")
            pause()
            done = here if above(here) == here else None
        elif said == "new":
            done = new(here)
        elif said == "all":
            done = pick(here)
        else:
            done = other(said, here)
        if done:
            return done


def tools() -> list[Row]:
    """What is there in every folder."""
    return [Row("ask", "What to ask your agent", "what is decided now, what changed, and more", NAME), Row("help", "Commands", "what you can type instead of this menu", NAME),
            Row("version", "Version", f"{NAME} {VERSION}, and how to update it", NAME)]


def in_project(folder: Path) -> Path | None:
    """The menu of one project. Gives another project to go on with, or None to leave."""
    note(folder)
    while True:
        state = stands(folder)
        rows = [Row(("agent", name), f"Open in {model.PROGRAMS[name][0]}", "say what to build or change", "Work") for name in agents()]
        rows += [Row(("editor", name), f"Open in {EDITORS[name][0]}", "", "Work") for name in EDITORS if launch(name) and not inside(folder)]
        rows += [Row("terminal", "Open a terminal here", "type exit to come back", "Work")] if above(Path.cwd()) != folder else []
        rows += [Row("now", "What holds now", "as your agent last wrote it from docs/adr", "Decisions")] if (folder / PAGE).is_file() else []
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
        elif said == "now":
            read(folder / PAGE)
        else:
            other(said, folder)


def other(command: str, folder: Path) -> None:
    """A command that only has to run, or what to ask the agent."""
    if command == "ask":
        print("Ask your agent, in Claude Code, Codex or Cortex Code:\n")
        print("\n".join(f"  {said:24}{what}" for said, what in ASK))
    else:
        start(folder, command)
    pause()


def agents() -> list[str]:
    """The agents on this machine, the one that is asked first in front."""
    return sorted((name for name in model.PROGRAMS if shutil.which(name)), key=lambda name: name != model.AGENT)


def pick(near: Path, but: Path | None = None) -> Path | None:
    """Choose one of all projects, or a repository that does not use this program yet, which then does."""
    rows = [Row(f, f.name, "this one, where you are" if f == but else "  ".join(filter(None, (kind(f), short(f.parent)))), "Your projects") for f in every(near)]
    rows += [Row(("take", f), f.name, f"{short(f.parent)}  ·  Enter adds kp to it", "Not using kp yet") for f in others(near)]
    if not [row for row in rows if row.value != but]:
        print("There is no other project yet. New project makes one.")
        pause()
        return None
    said = choose([("Another project", "bold"), ("The last one that you used is first", "dim")], rows)
    if isinstance(said, tuple):
        start(said[1], "guidance", "--restore")
        pause()
        return said[1] if above(said[1]) == said[1] else None
    return said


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
    words = launch(name) if what == "editor" else [name]
    print(paint(f"$ cd {shlex.quote(short(folder))} && {shlex.join(words)}", "dim"), flush=True)
    if subprocess.run(words, cwd=folder).returncode:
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
