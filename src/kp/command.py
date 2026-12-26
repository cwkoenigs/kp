"""The command with the name of the system: it looks whether the skills and the rules for agents are up to date, then hands over to one part."""

from __future__ import annotations

import sys
from pathlib import Path

from . import NAME, version
from .create import adopt
from .create import command as create
from .curate import changed, settings
from .curate import command as curate
from .generate import rules
from .menu import command as menu
from .menu import projects, screen
from .setup import guidance, install, skills

HELP = f"""{NAME} creates a project from a template, and keeps what it says about its decisions true.

  {NAME}                       in a terminal: a menu of all this, and of your projects
  {NAME} create PROJECT        make a project. It asks for the type, or give --type. Once more: finish what is missing
  {NAME} adopt [PROJECT]       look after a project that exists already. It only adds files. --dry-run says which
  {NAME} curate [PROJECT]      mark and list the decisions. Asks before it sends a new one to the model; --yes says yes
  {' ' * len(NAME)}                       PROJECT is this folder when left out
  {NAME} curate --check        say what is unchecked. Asks no model
  {NAME} changes [PROJECT]     what changed since the last curate that was committed. Asks no model
  {NAME} settings [PROJECT]    the names that small choices set, their values and the decision behind each. Asks no model
  {NAME} guidance [PROJECT]    show where the rules for agents in a project differ from this {NAME}. --restore writes them anew
  {NAME} skills [PROJECT]      the skills for this type of project, and when to use each. Every command brings them up to date
  {NAME} setup                 put {NAME} and its skills on this machine, or mend the links. --uninstall takes them away
  {NAME} version               which version this is, and how to update it

  Each has --help."""


OFFLINE = {"--check", "--pushed", "-h", "--help"}              # these never use the network


def begin(words: list[str]) -> None:
    """What every part needs first, in this one place: newer skills, and a word when the project's rules for agents differ. Neither stops a command."""
    if words[0] in ("create", "adopt", "curate", "changes", "settings", "guidance") and not OFFLINE & set(words):
        skills.update()
    if words[0] in ("curate", "changes", "settings", "skills") and not {"--pushed", "-h", "--help"} & set(words):
        root = next((Path(word) for word in words[1:] if not word.startswith("-") and Path(word).is_dir()), Path("."))
        try:
            print(*rules.notice(root.resolve()), sep="\n", end="\n" if rules.notice(root.resolve()) else "", file=sys.stderr)
        except OSError:                                      # the part itself says what cannot be read
            pass


def main() -> int:
    """Hand the other words to the part that was named."""
    parts, words = {"create": create, "adopt": adopt, "curate": curate, "changes": changed, "settings": settings, "guidance": guidance, "version": version, "skills": skills, "setup": install}, sys.argv[1:]
    if not words and screen.able():
        return menu.main()
    if not words or words[0] in ("-h", "--help", "help"):
        print(HELP)
        return 0
    if words[0] not in parts:
        print(f"{NAME} has no command {words[0]!r}.\n\n{HELP}", file=sys.stderr)
        return 2
    sys.argv = [f"{NAME} {words[0]}", *words[1:]]
    begin(words)
    code = parts[words[0]].main()
    if words[0] in ("create", "adopt", "curate") and sys.stdout.isatty():      # a person used it, so the menu offers it again
        folder = next((Path(word).expanduser() for word in words[1:] if not word.startswith("-") and Path(word).expanduser().is_dir()), Path("."))
        projects.note(folder)
    return code
