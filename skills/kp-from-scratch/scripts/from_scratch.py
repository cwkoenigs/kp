#!/usr/bin/env python3
"""Install kp in an empty space, make a project of each type and add a decision, do it all again, and say what changed. See ../SKILL.md.

    from_scratch.py               every type. A stand-in answers for the model, and the space is deleted at the end
    --cold                        begin without saved packages or a Python: uv downloads everything, as on a new Mac
    --space DIR                   work in this new folder and keep it, to look at
    --kp DIR                    another checkout of kp, taken at its last commit (the usual one is this one)
    --types a,b                   only these types

Exit 0 repeatable, 1 it is not or kp did something wrong, 2 a step failed, so nothing was proven."""

import argparse
import hashlib
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KP = Path(__file__).resolve().parents[3]
README = "\nA line that a person wrote.\n"
DECISION = """# ADR-090: Tests use unittest

## Status

accepted

Supersedes: ADR-004

## Date

2026-12-31

## Context

The test runner changes while the test folder stays the same.

## Options considered

1. Keep pytest.
2. Choose unittest from the standard library.

## Decision

Run the tests in `tests/` with unittest.

## Consequences

The test folder from ADR-004 still applies.

## Validation

Check the runner and folder in the summary.

## Review date

None set.
"""
# A stand-in for the model, which kp should never call: each call is counted.
STANDIN = """#!/usr/bin/env python3
import json, re, sys
asked = sys.stdin.read()
open({calls!r}, "a").write("claude\\n")
old = re.search(r"### (\\d+) Tests use pytest", asked)[1]
said = {{"changes": [{{"old": old, "how": "part", "rest": "Tests are in `tests/`.", "line": "Tests are in `tests/`.", "open": ""}}], "answered": [], "line": "Tests run with unittest."}}
print(json.dumps({{"result": json.dumps(said), "usage": {{"input_tokens": 1, "output_tokens": 1}}, "total_cost_usd": 0}}))
"""


class Failed(Exception):
    """A step did not work, so nothing is proven."""


class Space:
    """The empty place, with a home folder of its own and only the programs that kp needs."""

    def __init__(self, top: Path, cold: bool) -> None:
        self.top, self.home, self.work, self.far, self.calls = top, top / "home", top / "work", top / "far", top / "model-calls"
        self.source, tools, self.wrong = top / "kp", top / "tools", []
        for folder in (self.home, self.work, self.far, tools, top / "tmp"):
            folder.mkdir()
        uv = shutil.which("uv")
        if not uv:
            raise Failed("uv is not installed")
        (tools / "uv").symlink_to(Path(uv).resolve())
        (tools / "claude").write_text(STANDIN.format(calls=str(self.calls)))
        for agent in ("codex", "cortex"):
            (tools / agent).write_text(f"#!/bin/sh\necho {agent} >> {shlex.quote(str(self.calls))}\nexit 1\n")
        for agent in ("claude", "codex", "cortex"):
            (tools / agent).chmod(0o755)
        (self.home / ".gitconfig").write_text("[user]\nname = Nobody\nemail = nobody@example.invalid\n")
        self.env = {"KP_SKILLS_FROM": "", "HOME": str(self.home), "TMPDIR": str(top / "tmp"), "LANG": "en_US.UTF-8", "PATH": f"{self.home}/.local/bin:{tools}:/usr/bin:/bin:/usr/sbin:/sbin",
                    "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0", "GIT_ALLOW_PROTOCOL": "file", "UV_CACHE_DIR": str(top / "cache"), "UV_NO_CONFIG": "1"}
        if not cold:                                         # a copy of the packages the tests saved, and this Mac's Python. Neither is written to
            saved = KP / ".cache/uv"
            if saved.is_dir():
                subprocess.run(["cp", "-Rc", saved, top / "cache"], check=False, capture_output=True)
            python = subprocess.run([uv, "python", "find", "--no-project", "3.12"], cwd=top, capture_output=True, text=True).stdout.strip()
            if python:
                (tools / "python3.12").symlink_to(python)

    def run(self, *command, at: Path = None, code: int = 0) -> str:
        """Run one step and log it. Any other exit code than the expected one ends the test."""
        done = self.attempt(*command, at=at)
        if done.returncode != code:
            raise Failed(f"{shlex.join(map(str, command))}\nended with {done.returncode}, not {code}:\n{(done.stdout + done.stderr)[-1500:]}")
        return done.stdout + done.stderr

    def attempt(self, *command, at: Path = None) -> subprocess.CompletedProcess:
        try:
            done = subprocess.run([str(c) for c in command], cwd=at or self.top, env=self.env, text=True, stdin=subprocess.DEVNULL, capture_output=True, timeout=600)
        except (OSError, subprocess.TimeoutExpired) as bad:
            raise Failed(str(bad))
        with (self.top / "log.txt").open("a", encoding="utf-8") as log:
            log.write(f"$ {shlex.join(map(str, command))}\n{done.stdout}{done.stderr}-> {done.returncode}\n\n")
        return done

    def asked(self) -> int:
        """How many times any model was started."""
        return len(self.calls.read_text().split()) if self.calls.exists() else 0

    def must(self, true: bool, words: str) -> None:
        """Something that kp has to do. When it does not, that is the answer, not a failed step."""
        if not true:
            self.wrong.append(words)


def clone(space: Space, source: Path) -> str:
    """The last commit of the checkout, which nothing can be pushed from."""
    space.run("git", "clone", "-q", "--no-local", source, space.source)
    space.run("git", "remote", "set-url", "--push", "origin", "no-push-from-a-test", at=space.source)
    here, there = (space.run("git", "--no-optional-locks", "-c", "safe.directory=*", "rev-parse", "HEAD", at=at).strip() for at in (space.source, source))
    if here != there:
        raise Failed(f"the clone is at {here}, the checkout at {there}")
    return here


def install(space: Space) -> None:
    """./install, and `kp` is this copy, also from another folder."""
    space.run(space.source / "install")
    found = shutil.which("kp", path=space.env["PATH"])
    space.must(bool(found) and Path(found).resolve() == space.source / "main", f"install: kp on the PATH is {found}, not the copy that was installed")
    for link in (space.home / agent / "skills" / name for agent in (".claude", ".codex") for name in ("kp-from-scratch",)):
        space.must(link.resolve() == space.source / "skills" / link.name, f"install: the skill {link} is not the copy that was installed")
    space.run("kp", at=space.work)


def project(space: Space, kind: str, again: bool) -> None:
    """Every step for one type: create, commit, push, decide, a push that is refused, docs/now.md written again, and a push that goes through."""
    name = f"try-{kind}"
    at, far = space.work / name, space.far / f"{name}.git"

    def git(*words: str) -> str:
        return space.run("git", *words, at=at).strip()

    def commit(words: str) -> None:
        git("add", "-A")
        if git("status", "--porcelain"):
            git("commit", "-qm", words)

    def push(good: bool, when: str, reason: str = "") -> None:
        done = space.attempt("git", "push", "-q", "origin", "main", at=at)
        has, head = space.run("git", "for-each-ref", "--format=%(objectname)", "refs/heads/main", at=far).strip(), git("rev-parse", "HEAD")
        if good:
            space.must(done.returncode == 0 and has == head, f"{name}: the push {when} did not arrive: {done.stderr.strip()[-300:]}")
        else:
            space.must(done.returncode != 0 and has != head, f"{name}: the push {when} went through")
            space.must(reason and reason in done.stderr, f"{name}: the push {when} was not refused because of docs/now.md: {done.stderr.strip()[-300:]}")

    made = space.attempt("kp", "create", at, "--type", kind, at=space.home)
    if again:
        space.must(made.returncode == 0 and "Nothing was changed" in made.stdout, f"{name}: a second create did not leave the project as it was: {(made.stdout + made.stderr).strip()[-300:]}")
    else:
        if made.returncode:
            raise Failed(f"kp create {name}\n{made.stdout}{made.stderr}")
        space.run("git", "init", "-q", "--bare", "-b", "main", far)
        git("remote", "add", "origin", str(far))
        (at / "README.md").write_text((at / "README.md").read_text(encoding="utf-8") + README, encoding="utf-8")
    commit("A line in the README")
    push(True, "of a new project")
    if not again:
        (at / "docs/adr/090-tests-use-unittest.md").write_text(DECISION, encoding="utf-8")
        commit("Decide")
        push(False, "of a decision that docs/now.md does not have yet", "docs/adr has 090")
        page = at / "docs/now.md"                           # what the agent does, as far as the check can tell
        page.write_text(re.sub(r"up to ADR \d+", "up to ADR 090", page.read_text(encoding="utf-8")), encoding="utf-8")
        commit("Change only the number")
        push(False, "with just a new number", "line citing ADR 090")
        page.write_text(page.read_text(encoding="utf-8").replace(
            "- Tests use pytest. (004)", "- Run the tests in `tests/` with unittest. (090, partly 004)"
        ), encoding="utf-8")
        commit("Summarize the new decision and the part that still holds")
    push(True, "after docs/now.md was written again")

def one_pass(space: Space, kinds: list, again: bool) -> None:
    """Install, then all types side by side."""
    install(space)
    with ThreadPoolExecutor(len(kinds)) as pool:
        list(pool.map(lambda kind: project(space, kind, again), kinds))


def fingerprint(space: Space, kinds: list) -> dict:
    """Every file, folder and link: what it holds, its mode, and when and as which file it was written. And what Git holds."""
    seen = {}
    for top in (space.home, space.source, space.work, space.far):
        for folder, folders, files in os.walk(top):
            folders[:] = [f for f in folders if Path(folder, f) != space.home / "Library" and not (f == ".git" and top != space.far)]      # macOS's own, and compared below
            for path in (Path(folder, f) for f in [*files, *folders]):
                info = path.lstat()
                held = os.readlink(path) if stat.S_ISLNK(info.st_mode) else "folder" if stat.S_ISDIR(info.st_mode) else hashlib.sha256(path.read_bytes()).hexdigest()
                seen[str(path.relative_to(space.top))] = (held, info.st_mode, info.st_ino, info.st_mtime_ns)
    for repo in (space.source, *(space.work / f"try-{kind}" for kind in kinds)):
        for what, words in {"commits": ("log", "--all", "--format=%H"), "refs": ("for-each-ref",), "HEAD": ("symbolic-ref", "HEAD"), "history of HEAD": ("reflog", "--format=%H %gs"),
                            "staged files": ("ls-files", "-s"), "status": ("status", "--porcelain", "--ignored"), "settings": ("config", "--local", "--list")}.items():
            seen[f"{repo.relative_to(space.top)}: Git {what}"] = space.run("git", "--no-optional-locks", *words, at=repo)
    return seen


def own(source: Path) -> list:
    """This Mac's own kp and the checkout, which the test may not touch."""
    link = Path.home() / ".local/bin/kp"
    state = subprocess.run(["git", "--no-optional-locks", "status", "--porcelain", "--branch"], cwd=source, capture_output=True, text=True).stdout
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=source, capture_output=True, text=True).stdout
    return [(os.readlink(link), link.lstat().st_mtime_ns) if link.is_symlink() else link.exists(), state, head]


def rehearse(space: Space, source: Path, only: str) -> int:
    """Both passes and the comparison."""
    mine = own(source)
    print(f"kp at    {clone(space, source)[:7]}" + (" (what is not committed is not in the test)" if len(mine[1].splitlines()) > 1 else ""))
    every = sorted(f.parent.name for f in (space.source / "src/kp/generate/templates").glob("*/template.json"))
    kinds = only.split(",") if only else every
    if not kinds or set(kinds) - set(every):
        raise Failed(f"there are these types: {', '.join(every)}")
    one_pass(space, kinds, again=False)
    first = space.asked()
    print(f"1st pass   {len(kinds)} types: installed, created, pushed, decided, refused, pushed. {first} requests to the stand-in", flush=True)
    space.must(first == 0, f"the first pass made {first} requests to a model, and kp asks none")
    before = {} if space.wrong else fingerprint(space, kinds)
    if before:                                               # a kp that is wrong the first time has nothing to repeat
        one_pass(space, kinds, again=True)
        again, after = space.asked() - first, fingerprint(space, kinds)
        print(f"2nd pass   the same steps. {again} requests", flush=True)
        space.must(again == 0, f"the second pass made {again} requests, though nothing had changed")
        for key in sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k)):
            old, new = before.get(key), after.get(key)
            space.wrong.append(f"changed: {key}" + (" (new)" if old is None else " (gone)" if new is None else " (written again, with the same words)" if old[:2] == new[:2] and isinstance(old, tuple) else ""))
    space.must(own(source) == mine, "this Mac's own kp or the checkout changed during the test")
    if space.wrong:
        print(f"\n{'NOT REPEATABLE' if before else 'WRONG ON THE FIRST PASS'}\n  " + "\n  ".join(space.wrong))
        return 1
    print(f"\nREPEATABLE: the second pass changed none of {len(before)} things and made no request ({len(kinds)} of {len(every)} types, a stand-in for the model).")
    return 0


def main() -> int:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--cold", action="store_true")
    ask.add_argument("--space", type=Path)
    ask.add_argument("--kp", type=Path, default=KP)
    ask.add_argument("--types", default="")
    said = ask.parse_args()
    try:
        if said.space:
            top = said.space.expanduser().resolve()
            if top.exists() and (not top.is_dir() or any(top.iterdir())):
                raise Failed(f"{top} is in use. Name a new folder")
            top.mkdir(parents=True, exist_ok=True)
            code = rehearse(Space(top, said.cold), said.kp.expanduser().resolve(), said.types)
            print(f"Kept: {top}. Every step is in log.txt there.")
            return code
        with tempfile.TemporaryDirectory(prefix="kp from scratch ") as hold:
            code = rehearse(Space(Path(hold).resolve(), said.cold), said.kp.expanduser().resolve(), said.types)
        if code:
            print("To look at it, run it again with --space DIR.")
        return code
    except (Failed, OSError, subprocess.SubprocessError) as bad:
        print(f"\nNOTHING PROVEN, a step failed: {bad}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
