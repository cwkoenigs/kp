"""The command with the name of the system: it hands over to create or curate."""

from __future__ import annotations

import sys

from . import NAME
from .create import command as create
from .curate import command as curate

HELP = f"""{NAME} creates a project from a template, and keeps what it says about its decisions true.

  {NAME} create PROJECT        make a project. It asks for the type, or give --type. Once more: finish what is missing
  {NAME} curate [PROJECT]      mark and list the decisions. Asks before it sends a new one to the model; --yes says yes
  {' ' * len(NAME)}                       PROJECT is this folder when left out
  {NAME} curate --check        say what is unchecked. Asks no model

  {NAME} create --help and {NAME} curate --help tell the rest."""


def main() -> int:
    """Hand the other words to the part that was named."""
    parts, words = {"create": create, "curate": curate}, sys.argv[1:]
    if not words or words[0] in ("-h", "--help", "help"):
        print(HELP)
        return 0
    if words[0] not in parts:
        print(f"{NAME} has no command {words[0]!r}.\n\n{HELP}", file=sys.stderr)
        return 2
    sys.argv = [f"{NAME} {words[0]}", *words[1:]]
    return parts[words[0]].main()
