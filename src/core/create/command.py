"""Create a project from a template, with its environment, a local Git repository and its first decisions.

    create PROJECT --type T       make the folder PROJECT. Without --type it asks for one
    --dry-run                     list the files. Writes nothing
    --python 3.12                 the version of Python that the project runs on
    --no-install                  do not run uv sync
    --no-git                      no repository, no first commit and no check before a push

Nothing is pushed and no model is asked. A folder that exists is left untouched.
Exit 0 when it worked, 1 when a step failed or the project could not be made.
"""

from __future__ import annotations

import argparse
import importlib.util
import keyword
import os
import re
import shlex
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path

from ..generate.render import kinds, render

HOOKS = ".githooks"


def main() -> int:
    """Read the command line and make the project."""
    parser = argparse.ArgumentParser(prog="create", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path)
    parser.add_argument("--type", dest="kind", metavar="T", help=", ".join(kinds()))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--python", default="3.12", metavar="VERSION")
    parser.add_argument("--no-install", action="store_true")
    parser.add_argument("--no-git", action="store_true")
    how = parser.parse_args()
    try:
        return create(how)
    except (ValueError, OSError) as bad:
        print(bad, file=sys.stderr)
        return 1


def create(how: argparse.Namespace) -> int:
    """Look first, then place the files whole, then the environment and the repository."""
    dest = Path(os.path.abspath(how.project.expanduser()))
    name = checked_name(dest.name)
    if dest.exists() or dest.is_symlink():
        raise ValueError(f"{dest} already exists and was left untouched")
    if not re.fullmatch(r"3\.\d+", how.python):
        raise ValueError(f"{how.python} is no version of Python such as 3.12")
    if how.kind is not None and how.kind not in kinds():
        raise ValueError(f"there is no type {how.kind!r}. Choose from {', '.join(kinds())}")
    kind = how.kind or chosen()
    files = render(name, kind, how.python)
    if re.search(rf'"{name}\b(?!-)[^"]*"', "".join(re.findall(r"= (\[.*?\])", files["pyproject.toml"]))):
        raise ValueError(f"{name!r} is the name of a package that the project itself uses. Choose another")
    if how.dry_run:
        print("\n".join([f"Would make {dest}, type {kind}:", *(f"  {path}" for path in sorted(files))]))
        after = [*([] if how.no_install else ["uv sync, which adds uv.lock and .venv"]), *([] if how.no_git else ["git init and a first commit"])]
        print(f"Then: {', '.join(after) or 'nothing'}. Nothing was written.")
        return 0
    place(dest, files)
    print(f"Made {dest}, type {kind}, with {len(files)} files.")
    steps = [*([] if how.no_install else [environment]), *([] if how.no_git else [repository])]
    failed = False
    for step in steps:                                       # each is tried, even when the one before it failed
        try:
            print(step(dest))
        except ValueError as bad:
            print(bad, file=sys.stderr)
            failed = True
    if failed:
        print(f"The files are in place. Do not run create again: go to {dest} and finish that step there.", file=sys.stderr)
    return int(failed)


def checked_name(name: str) -> str:
    """A name that can be a package, a command and a folder."""
    if not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", name) or len(name) > 64 or keyword.iskeyword(name) or taken(name):
        raise ValueError(f"{name!r} cannot be the name of a project: use small letters, digits and single hyphens, begin with a letter, and take no word that Python uses")
    return name


def taken(name: str) -> bool:
    """Does Python itself have a module of this name? A project "json" would hide it."""
    found = importlib.util.find_spec(name.replace("-", "_"))
    place = str(found.origin or "") if found else ""
    return place in ("built-in", "frozen") or place.startswith(sysconfig.get_path("stdlib")) and "site-packages" not in place


def chosen() -> str:
    """Ask for the type with a numbered list."""
    names = list(kinds())
    if not sys.stdin.isatty():
        raise ValueError(f"say which type with --type: {', '.join(names)}")
    for i, (name, words) in enumerate(kinds().items(), 1):
        print(f"{i}  {name:15} {words}")
    print(f"Type of project [1-{len(names)}]: ", end="", flush=True)
    said = sys.stdin.readline().strip()
    if said in names:
        return said
    if not said.isdigit() or not 0 < int(said) <= len(names):
        raise ValueError("No type was chosen. Nothing was written")
    return names[int(said) - 1]


def place(dest: Path, files: dict[str, str]) -> None:
    """Build the project beside its place, then move it in whole."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    aside = Path(tempfile.mkdtemp(prefix=f".{dest.name}.", dir=dest.parent))
    try:
        for path, text in files.items():
            file = aside / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, encoding="utf-8")
            file.chmod(0o755 if text.startswith("#!") else 0o644)
        aside.chmod(0o755)
        os.rename(aside, dest)
    except BaseException:
        shutil.rmtree(aside, ignore_errors=True)
        raise


def run(dest: Path, *command: str) -> str:
    """Run a program in the project. When it fails, say what it said."""
    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    try:
        done = subprocess.run(command, cwd=dest, env={**env, "GIT_TERMINAL_PROMPT": "0"}, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        raise ValueError(f"{command[0]} is not installed, so this did not run: {shlex.join(command)}")
    if done.returncode:
        raise ValueError(f"{shlex.join(command)} failed: " + " | ".join((done.stderr or done.stdout).strip().splitlines()[-6:]))
    return done.stdout


def environment(dest: Path) -> str:
    """The packages, in .venv."""
    run(dest, "uv", "sync")
    return "Environment ready in .venv."


def repository(dest: Path) -> str:
    """A repository that checks the decisions before a push, and a first commit when Git knows who you are."""
    run(dest, "git", "init", "-q", "-b", "main")
    run(dest, "git", "config", "core.hooksPath", HOOKS)
    commit = ("git", "commit", "-q", "-m", f"Initial commit: {dest.name}")
    try:
        for who in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
            run(dest, "git", "var", who)
    except ValueError:
        raise ValueError("No first commit: Git does not know who you are, and nothing was staged. In the project, run\n"
                         '  git config user.name "Your Name"\n  git config user.email "you@example.com"\n'
                         f"  git add -A && {shlex.join(commit)}")
    run(dest, "git", "add", "-A")
    run(dest, *commit)
    return "First commit made. Nothing was pushed."
