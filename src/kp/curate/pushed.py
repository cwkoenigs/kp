"""What goes out with a push: the decisions of each commit, in a temporary folder of their own. The project itself is not looked at."""

from __future__ import annotations

import contextlib
import os
import subprocess
import tempfile
from pathlib import Path

from .gather import FOLDERS, HISTORY, PAGE, RECORDS


def git(*words: str, given: bytes = b"", at: Path | None = None) -> bytes:
    """Ask Git about the repository in a folder, or else the one that is being pushed. It only reads. The GIT_ variables that a hook gets say which one that is."""
    done = subprocess.run(["git", *(["-C", str(at)] if at else []), *words], input=given, capture_output=True, env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1"})
    if done.returncode:
        raise ValueError(f"git {words[0]} failed: {done.stderr.decode(errors='replace').strip()}")
    return done.stdout


def outgoing(lines: str) -> dict[str, list[str]]:
    """Commit -> the refs that it goes to, from the lines that Git gives a pre-push hook. A ref that is deleted sends nothing."""
    out: dict[str, list[str]] = {}
    for line in lines.splitlines():
        words = line.split()
        if len(words) != 4:
            raise ValueError(f"this is no line of a push: {line!r}")
        if set(words[1]) != {"0"}:
            out.setdefault(git("rev-parse", "--verify", f"{words[1]}^{{}}").decode().strip(), []).append(words[2])      # a tag stands for its commit
    return out


@contextlib.contextmanager
def tree(commit: str, at: Path | None = None):
    """The files about decisions as they are in a commit. None when it has none."""
    listed = git("ls-tree", "-r", "-z", "--full-tree", commit, at=at) if git("cat-file", "-t", commit, at=at).strip() in (b"commit", b"tree") else b""
    found = []
    for entry in filter(None, listed.split(b"\0")):
        about, _, name = entry.partition(b"\t")
        mode, _, key = about.decode().split()
        path = os.fsdecode(name)
        if any(path == f or path.startswith(f"{f}/") or mode == "120000" and f.startswith(f"{path}/") for f in (*FOLDERS, RECORDS, PAGE, HISTORY)):
            if mode not in ("100644", "100755"):
                raise ValueError(f"{path} is a link to somewhere else, so it cannot be checked")
            found.append((path, key))
    if not found:
        yield None
        return
    data = git("cat-file", "--batch", given="".join(f"{key}\n" for _, key in found).encode(), at=at)
    with tempfile.TemporaryDirectory(prefix="pushed.") as hold:
        root, at = Path(hold).resolve(), 0
        for path, key in found:
            end = data.index(b"\n", at)
            size = int(data[at:end].split()[2])
            file = root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data[end + 1:end + 1 + size])
            at = end + size + 2
        if not any((root / f).is_dir() for f in FOLDERS):    # every decision was deleted
            (root / FOLDERS[0]).mkdir(parents=True)
        yield root
