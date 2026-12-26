"""Put the command and its skills on this machine. The command is a link to this folder. Run it again whenever you like.

    ./install                 one link in ~/.local/bin, the first copy of the skills, and a link to them for Claude Code, Codex and Cortex Code
    ./install --uninstall     take them away. Projects and this folder stay

It never replaces a file or link that is not its own, and it edits no shell files.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from .. import NAME
from . import skills

TARGET = Path(__file__).resolve().parents[3] / "main"
SKILLS = TARGET.parent / "skills"                            # only the one that tests this program


def main() -> int:
    """Make or remove the link."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--uninstall", action="store_true")
    link = Path.home() / ".local/bin" / NAME
    try:
        if parser.parse_args().uninstall:
            return uninstall(link) or remove_skills()
        return install(link) or add_skills()
    except OSError as bad:
        print(f"{link} was not changed: {bad}", file=sys.stderr)
        return 2


def ours(link: Path) -> bool:
    """Is this the link that install makes?"""
    return link.is_symlink() and link.resolve() == TARGET


def install(link: Path) -> int:
    """Make the link, unless the name is taken."""
    if ours(link):
        print(f"{NAME} is installed already: {link}")
    elif link.is_symlink() or link.exists():
        print(f"Nothing was changed: {link} is there already and is not from this folder" + (f". It leads to {os.readlink(link)}" if link.is_symlink() else "")
              + ".\nIf you do not need it, delete it yourself and run this again. If you do, this program needs another name: see HANDOFF.md", file=sys.stderr)
        return 1
    else:
        other = shutil.which(NAME)
        if other:
            print(f"Nothing was changed: this machine has another command {NAME}: {other}\nIf you do not need it, uninstall it and run this again. If you do, this program needs another name: see HANDOFF.md", file=sys.stderr)
            return 1
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(TARGET)
        print(f"Installed: {link} leads to {TARGET}. Keep that folder where it is.")
    found = shutil.which(NAME)
    if found and Path(found).resolve() != TARGET:
        print(f"But {NAME} starts another command, which comes first on your PATH: {found}", file=sys.stderr)
        return 1
    if not found:
        print(f'{link.parent} is not on your PATH, so {NAME} is not found yet. Add this line to ~/.zshrc and open a new terminal:\n  export PATH="$HOME/.local/bin:$PATH"')
    else:
        print(f"Try: {NAME}")
    return 0


def add_skills() -> int:
    """Let the agents that are here find the skills. Without an answer from their repository, the next command tries again."""
    taken = skills.add(sorted(p.parent for p in SKILLS.glob("*/SKILL.md")), SKILLS)
    if not skills.source()[0]:
        print(f"The skills of {NAME} have no address yet, so none were fetched.")
    skills.update(now=True, first=True)
    if skills.source()[0] and not skills.here():
        print(f"{NAME} works without them. For the skills, sign in to where they are kept, on GitHub with: gh auth login. Then run: {NAME} setup")
    if not skills.agents():
        print("No agent was found, so no skill was linked. After you install Claude Code, Codex or Cortex Code, run this again.")
    return max(taken, skills.link())


def remove_skills() -> int:
    """Remove the links that are ours, the copy, and the list of projects."""
    skills.unlink(SKILLS)
    skills.remove()
    (skills.data().parent / "projects").unlink(missing_ok=True)      # where the menu notes them. The projects stay
    if skills.data().parent.is_dir() and not any(skills.data().parent.iterdir()):
        skills.data().parent.rmdir()
    return 0


def uninstall(link: Path) -> int:
    """Remove the link when it is ours."""
    if ours(link):
        link.unlink()
        print(f"Removed {link}.")
    elif link.is_symlink() or link.exists():
        print(f"Nothing was changed: {link} is not from this folder", file=sys.stderr)
        return 1
    else:
        print(f"{NAME} is not installed.")
    return 0
