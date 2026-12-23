"""Put the command on this machine, as one link in ~/.local/bin to this folder. Run it again whenever you like.

    ./install                 make the link
    ./install --uninstall     take it away. Projects and this folder stay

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


def main() -> int:
    """Make or remove the link."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--uninstall", action="store_true")
    link = Path.home() / ".local/bin" / NAME
    try:
        return uninstall(link) if parser.parse_args().uninstall else install(link)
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
        print(f"Nothing was changed: {link} is there already and is not from this folder" + (f". It leads to {os.readlink(link)}" if link.is_symlink() else ""), file=sys.stderr)
        return 1
    else:
        other = shutil.which(NAME)
        if other:
            print(f"Nothing was changed: this machine has another command {NAME}: {other}", file=sys.stderr)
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
