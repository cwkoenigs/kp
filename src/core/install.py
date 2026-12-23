"""Put the command and its skills on this machine, as links to this folder. Run it again whenever you like.

    ./install                 one link in ~/.local/bin, and the skills for each agent that is here: Claude Code, Codex, Cortex Code
    ./install --uninstall     take them away. Projects and this folder stay

It never replaces a file or link that is not its own, and it edits no shell files.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from . import NAME

TARGET = Path(__file__).resolve().parents[2] / "main"
SKILLS = TARGET.parent / "skills"
AGENTS = {"claude": ".claude", "codex": ".codex", "cortex": ".snowflake/cortex"}       # each with its folder in the home folder


def main() -> int:
    """Make or remove the link."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--uninstall", action="store_true")
    link = Path.home() / ".local/bin" / NAME
    try:
        if parser.parse_args().uninstall:
            return max(uninstall(link), remove_skills())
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


def skill_links(agents: list) -> list:
    """(link, skill) for every skill and each of these agents."""
    return [(Path.home() / AGENTS[agent] / "skills" / skill.name, skill) for agent in agents for skill in sorted(p.parent for p in SKILLS.glob("*/SKILL.md"))]


def add_skills() -> int:
    """Let the agents that are here find the skills."""
    here = [agent for agent, folder in AGENTS.items() if shutil.which(agent) or (Path.home() / folder).is_dir()]
    if "claude" in here and "cortex" in here:                # Cortex Code reads the skills of Claude Code too
        here.remove("cortex")
    taken = 0
    for link, skill in skill_links(here):
        if link.is_symlink() and link.resolve() == skill:
            continue
        if link.is_symlink() or link.exists():
            print(f"The skill {skill.name} was not added: {link} is there already and is not from this folder. Delete it yourself and run this again", file=sys.stderr)
            taken = 1
            continue
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(skill)
        print(f"Skill added: {link}")
    if not here:
        print("No agent was found, so no skill was added. After you install Claude Code, Codex or Cortex Code, run this again.")
    return taken


def remove_skills() -> int:
    """Remove the links that are ours, for every agent."""
    for link, skill in skill_links(list(AGENTS)):
        if link.is_symlink() and link.resolve() == skill:
            link.unlink()
            print(f"Removed {link}.")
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
