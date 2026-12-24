"""What Git still knows about the project, such as both sides of a merge. It only reads, and without Git there is no past."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

OTHERS = ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD")


def ask(root: Path, *words: str) -> str | None:
    """What Git answers in this folder, or None when it cannot."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        done = subprocess.run(["git", "-C", str(root), *words], capture_output=True, env=env, stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return None if done.returncode else done.stdout.decode("utf-8", "surrogateescape")


def sides(root: Path, path: str) -> list[str]:
    """A file as each side of a merge has it."""
    return [text for text in (ask(root, "show", f"{at}:./{path}") for at in (":2", ":3", "HEAD", *OTHERS)) if text is not None]


def commits(root: Path, *paths: str, many: int = 20) -> list[str]:
    """The last commits that touched these files, on both sides of a merge."""
    heads = [at for at in ("HEAD", *OTHERS) if ask(root, "rev-parse", "-q", "--verify", at)]
    return (ask(root, "log", f"-{many}", "--format=%H", "--full-history", *heads, "--", *paths) or "").split() if heads else []
