"""Create a project from a template, with its environment, a local Git repository and its first decisions.

    create PROJECT --type T       make the folder PROJECT. Without --type it asks for one
    --dry-run                     list the files. Writes nothing
    --guidance                    for a project that is there already: add the files for agents that it lacks, such as the skill.
                                  One that is there is left alone, and what a new project would have in it is shown
    --python 3.12                 the version of Python that the project runs on
    --no-install                  do not run uv sync
    --no-git                      no repository, no first commit and no check before a push

Nothing is pushed and no model is asked. The same command once more is safe: it finishes what is missing and
rewrites nothing. A folder that is anything else is left untouched.
Exit 0 when it worked, 1 when the project cannot be made like this, 2 when a step failed.
"""

from __future__ import annotations

import argparse
import difflib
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

from .. import NAME
from ..generate.render import Link, kinds, render

HOOKS = ".githooks"
GUIDANCE = ("AGENTS.md", "CLAUDE.md", ".claude/", ".agents/", ".github/", HOOKS)
ENVIRONMENT = "the environment"
AS_LOCKED = ("--frozen", "--inexact")                       # leave uv.lock as it is, and packages that a person added
ELSEWHERE = {"VIRTUAL_ENV", "PYTHONHOME", "PYTHONPATH", *(f"GIT_{k}" for k in ("DIR", "WORK_TREE", "INDEX_FILE", "OBJECT_DIRECTORY", "ALTERNATE_OBJECT_DIRECTORIES", "COMMON_DIR",
                                                                             "NAMESPACE", "PREFIX", "GRAFT_FILE", "SHALLOW_FILE"))}
SOURCES = tuple(f"UV_{k}" for k in ("CACHE_DIR", "NO_CACHE", "CONFIG_FILE", "NO_CONFIG", "INDEX", "DEFAULT_INDEX", "EXTRA_INDEX_URL", "FIND_LINKS", "NO_INDEX", "KEYRING", "CREDENTIALS", "GITHUB_TOKEN", "HTTP",
                                  "REQUEST", "NATIVE_TLS", "SYSTEM_CERTS", "INSECURE_HOST", "OFFLINE", "CONCURRENT", "LINK_MODE", "EXCLUDE_NEWER", "NO_PROGRESS",
                                  "PYTHON_INSTALL", "PYTHON_BIN", "PYTHON_CACHE", "PYTHON_DOWNLOADS", "PYTHON_PREFERENCE", "PYTHON_CPYTHON", "MANAGED_PYTHON", "NO_MANAGED_PYTHON"))


def main() -> int:
    """Read the command line and make the project."""
    prog = Path(sys.argv[0]).name                            # with the name of the system in front, when it was started that way
    parser = argparse.ArgumentParser(prog=prog, description=__doc__.replace("\n    create ", f"\n    {prog} "), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path)
    parser.add_argument("--type", dest="kind", metavar="T", help=", ".join(kinds()))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--guidance", action="store_true")
    parser.add_argument("--python", metavar="VERSION")
    parser.add_argument("--no-install", action="store_true")
    parser.add_argument("--no-git", action="store_true")
    how = parser.parse_args()
    try:
        return create(how)
    except ValueError as bad:
        print(bad, file=sys.stderr)
        return 1
    except OSError as bad:
        print(bad, file=sys.stderr)
        return 2


def create(how: argparse.Namespace) -> int:
    """Look first, then place the files whole, then the environment and the repository."""
    dest = Path(os.path.abspath(how.project.expanduser()))
    name = checked_name(dest.name)
    python = how.python or "3.12"
    if not re.fullmatch(r"3\.\d+", python):
        raise ValueError(f"{python} is no version of Python such as 3.12")
    if how.kind is not None and how.kind not in kinds():
        raise ValueError(f"there is no type {how.kind!r}. Choose from {', '.join(kinds())}")
    if how.guidance:
        return guided(dest, name, how)
    if dest.exists() or dest.is_symlink():
        return again(dest, name, how)
    kind = how.kind or chosen()
    files = render(name, kind, python)
    if re.search(rf'"{name}\b(?!-)[^"]*"', "".join(re.findall(r"= (\[.*?\])", files["pyproject.toml"]))):
        raise ValueError(f"{name!r} is the name of a package that the project itself uses. Choose another")
    if how.dry_run:
        print("\n".join([f"Would make {dest}, type {kind}:", *(f"  {path}" for path in sorted(files))]))
        after = [*([] if how.no_install else ["uv sync, which adds uv.lock and .venv"]), *([] if how.no_git else ["git init and a first commit"])]
        print(f"Then: {', '.join(after) or 'nothing'}. Nothing was written.")
        return 0
    place(dest, files)
    print(f"Made {dest}, type {kind}, with {len(files)} files.")
    unread = len([p for p in files if p.startswith("docs/adr/")]) - len([p for p in files if p.startswith("docs/now/")])
    if unread:
        print(f"{unread} first decisions are not checked: their template changed after it was reviewed. Run {NAME} curate in the project before a push.")
    return finish(dest, [*([] if how.no_install else [environment]), *([] if how.no_git else [repository])])


def guided(dest: Path, name: str, how: argparse.Namespace) -> int:
    """Give an older project the files for agents of a new one. Whatever is there stays: what differs is shown, for a person or an agent to take over."""
    was = made(dest)
    if was.get("name") != name:
        raise ValueError(f"{dest} is no project of that name that {NAME} made. Nothing was changed")
    for path, text in render(name, was["type"], was.get("python") or "3.12").items():
        file = dest / path
        if not path.startswith(GUIDANCE):
            continue
        if not file.exists() and not file.is_symlink():
            if not how.dry_run:
                put(file, text)
            print(f"{'Would add' if how.dry_run else 'Added'} {path}")
        elif not isinstance(text, Link) and (not file.is_file() or file.read_text(encoding="utf-8", errors="replace") != text):
            is_now = file.read_text(encoding="utf-8", errors="replace") if file.is_file() else ""
            print(f"Left alone: {path}. A new project would differ from it like this:")
            print("\n".join(f"    {line}" for line in difflib.unified_diff(is_now.splitlines(), text.splitlines(), "yours", "new", lineterm="", n=0)))
    print("Nothing that was there is changed. Take over from the lines with + what you want.")
    return 0


def finish(dest: Path, steps: list) -> int:
    """Do these steps, and say how each went."""
    failed = False
    for step in steps:                                       # each is tried, even when the one before it failed
        try:
            print(step(dest))
        except ValueError as bad:
            print(bad, file=sys.stderr)
            failed = True
    if failed:
        print("The files are in place. When that is solved, run the same command again: it does only what is missing.", file=sys.stderr)
    return 2 if failed else 0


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


def put(file: Path, text: str) -> None:
    """Write one file of a project, or the link that it is."""
    file.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, Link):
        file.symlink_to(text)
        return
    file.write_text(text, encoding="utf-8")
    file.chmod(0o755 if text.startswith("#!") else 0o644)


def place(dest: Path, files: dict[str, str]) -> None:
    """Build the project beside its place, then move it in whole."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    aside = Path(tempfile.mkdtemp(prefix=f".{dest.name}.", dir=dest.parent))
    try:
        for path, text in files.items():
            put(aside / path, text)
        aside.chmod(0o755)
        os.rename(aside, dest)
    except BaseException:
        shutil.rmtree(aside, ignore_errors=True)
        raise


def surroundings() -> dict[str, str]:
    """The environment, without what would send git or uv to another project or have uv install something else.
    Of uv's own variables only those stay that say where packages and Python come from and how to reach them."""
    return {k: v for k, v in os.environ.items() if k not in ELSEWHERE and (not k.startswith("UV_") or k.startswith(SOURCES))}


def run(dest: Path, *command: str) -> str:
    """Run a program in the project. When it fails, say what it said."""
    env = {**surroundings(), "GIT_CEILING_DIRECTORIES": os.pathsep.join({str(dest.parent), str(dest.parent.resolve())})}      # never a repository above it
    try:
        done = subprocess.run(command, cwd=dest, env={**env, "GIT_TERMINAL_PROMPT": "0"}, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        raise ValueError(f"{command[0]} is not installed, so this did not run: {shlex.join(command)}")
    if done.returncode:
        raise ValueError(f"{shlex.join(command)} failed: " + " | ".join((done.stderr or done.stdout).strip().splitlines()[-6:]))
    return done.stdout


def works(dest: Path, *command: str) -> bool:
    """Does a question that changes nothing get a yes?"""
    try:
        run(dest, *command)
        return True
    except ValueError:
        return False


def environment(dest: Path) -> str:
    """The packages, in .venv. Ready means that its own Python starts and finds the package. A lock that is there is not rewritten."""
    for above in dest.parents:
        file = above / "pyproject.toml"
        if file.is_file() and re.search(r"^\s*\[tool\.uv\.workspace\]", file.read_text(encoding="utf-8", errors="replace"), re.M):
            raise ValueError(f"uv sync did not run: {above} is a uv workspace, and its environment could change. Make the project outside it, or run uv sync yourself")
    run(dest, "uv", "sync", *(AS_LOCKED if (dest / "uv.lock").exists() else ()))
    python = dest / ".venv/bin/python"
    if not python.exists():
        raise ValueError(f"uv sync ended without an error, but there is no {python}")
    prefix = run(dest, str(python), "-I", "-c", "import sys; print(sys.prefix)").strip()
    if Path(prefix).resolve() != (dest / ".venv").resolve():
        raise ValueError(f"the environment is not the one of this project: Python is in {prefix}")
    if not finds_package(dest):
        raise ValueError(f"the environment is not the one of this project: its Python does not find the package in {dest / 'src'}")
    return "Environment ready in .venv."


def finds_package(dest: Path) -> bool:
    """Does the project's Python find the package in src? It does not run the package: a person may be in the middle of changing it."""
    package = dest.name.replace("-", "_")
    if not (dest / "src" / package).is_dir():                # a person renamed it
        return True
    try:
        place = run(dest, str(dest / ".venv/bin/python"), "-I", "-c", f"import importlib.util as u; s = u.find_spec({package!r}); print(s and (s.origin or list(s.submodule_search_locations)[0]))").strip()
    except ValueError:
        return False
    return (dest / "src").resolve() in Path(place).resolve().parents


def repository(dest: Path) -> str:
    """A repository that checks the decisions before a push, and a first commit when Git knows who you are. Only what is missing."""
    lacks, said = lacking(dest), []
    if "a Git repository" in lacks:
        run(dest, "git", "init", "-q", "-b", "main")
    if "the check before a push" in lacks:
        run(dest, "git", "config", "core.hooksPath", HOOKS)
        said.append("The check before a push is on.")
    if "a first commit" not in lacks:
        return " ".join(said)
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
    return " ".join([*said, "First commit made. Nothing was pushed."])


# --------------------------------------------------------------------------- the same command once more


def made(dest: Path) -> dict[str, str]:
    """What a project says about how it was made: its name, type and Python. Empty when this program did not make it."""
    try:
        text = (dest / "pyproject.toml").read_text(encoding="utf-8")
    except (OSError, ValueError):
        return {}
    name, mine = (dict(re.findall(r'^(\w+) = "([^"]*)"', part[0], re.M)) if part else {} for part in
                  (re.findall(rf"^\[{re.escape(table)}\]\n((?:(?!\[).*\n?)*)", text, re.M) for table in ("project", f"tool.{NAME}")))
    return {"name": name.get("name", ""), **mine} if "type" in mine else {}


def lacking(dest: Path) -> list[str]:
    """What the first run did not get to. Asks uv and Git, and changes nothing."""
    out = []
    whole = (dest / ".venv/bin/python").exists() and (dest / "uv.lock").exists() and finds_package(dest)
    if not whole or not works(dest, "uv", "sync", *AS_LOCKED, "--no-install-project", "--check"):      # uv would call every edit of pyproject.toml a reason to install the project again
        out.append(ENVIRONMENT)
    if not works(dest, "git", "rev-parse", "--git-dir"):
        return [*out, "a Git repository", "the check before a push", "a first commit"]
    if not works(dest, "git", "config", "--local", "core.hooksPath"):
        out.append("the check before a push")
    if not run(dest, "git", "rev-list", "--all", "--max-count=1"):
        out.append("a first commit")
    return out


def again(dest: Path, name: str, how: argparse.Namespace) -> int:
    """The folder is there already. When it is this very project, finish what is missing and touch nothing else."""
    was = made(dest) if not dest.is_symlink() else {}
    other = (f"was not made by {NAME}, or by a version that did not note it" if not was else f"holds the project {was['name']}" if was["name"] != name else
             f"is of type {was['type']}, not {how.kind}" if how.kind not in (None, was["type"]) else
             f"is for Python {was.get('python')}, not {how.python}" if how.python not in (None, was.get("python")) else "")
    if other:
        raise ValueError(f"{dest} already exists, {other}, and was left untouched")
    here = f"{dest} is already there, type {was['type']}."
    lacks = [what for what in lacking(dest) if not (how.no_install if what == ENVIRONMENT else how.no_git)]
    if how.dry_run:
        print(f"{here} " + (f"Missing: {', '.join(lacks)}." if lacks else "Nothing is missing.") + " Nothing was written.")
        return 0
    hooks = "" if how.no_git or "a Git repository" in lacks or "the check before a push" in lacks else run(dest, "git", "config", "--local", "core.hooksPath").strip()
    if hooks not in ("", HOOKS):
        print(f"Git takes its hooks from {hooks} here, so {HOOKS}/pre-push does not run.")
    print(here + (f" Finishing: {', '.join(lacks)}." if lacks else " Nothing was changed."))
    return finish(dest, [*([environment] if ENVIRONMENT in lacks else []), *([repository] if set(lacks) - {ENVIRONMENT} else [])])
