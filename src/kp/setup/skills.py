"""Keep the skills of this program up to date. They have a repository of their own, and this machine has one copy that every agent is linked to.

    skills [PROJECT]       the skills for this type of project, each with its file and when to use it, and which version is here
    skills --now           compare now, and not only every 15 minutes
    skills --follow        the same, and take over a history that was rewritten, or another address
    skills --check FOLDER  is this folder of skills one that this program would take over? For the repository of the skills

`install` fetches the first copy. After that each command asks the repository for its latest commit, at most every 15 minutes and for at most
2 seconds, and takes over what is newer. A check before a push, --check and --help never do. When it does not work, the copy stays as it is, one
line says so, and the command goes on. Exit 0 when all is well, 1 when the newest was not taken over, 2 when the folder cannot be read.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import time
from contextlib import contextmanager
from pathlib import Path

from .. import NAME, SKILLS_FROM, VERSION
from ..generate.render import kinds
from ..version import HERE, update as update_program

SETTING = f"{NAME.upper()}_SKILLS_FROM"                      # in place of SKILLS_FROM, to try another address. Empty: no updates
EVERY, ASK, FETCH = 15 * 60, 2, 20                           # seconds: between two questions, for the question, and for getting what is new
AGENTS = {"claude": ".claude", "codex": ".codex", "cortex": ".snowflake/cortex"}       # each with its folder in the home folder
TYPES, NEEDS = "project-types", f"needs-{NAME}"              # the two fields that every skill has in its metadata
IGNORED = {".DS_Store", "__pycache__"}


class Refused(Exception):
    """Why the newest version was not taken over."""


def data() -> Path:
    """The folder for the copy: `current` leads to one of `versions`, and `kept` has what somebody edited."""
    return Path.home() / ".local/share" / NAME / "skills"


def source() -> tuple[str, str]:
    """(address, branch). One setting: ADDRESS, or ADDRESS#BRANCH."""
    address, _, branch = os.environ.get(SETTING, SKILLS_FROM).partition("#")
    return address, branch or "main"


def say(line: str) -> None:
    """One line beside what the command prints."""
    print(f"Skills: {line}", file=sys.stderr)


def here() -> str:
    """The commit of the copy that is in use, or nothing."""
    try:
        return Path(os.readlink(data() / "current")).name
    except OSError:
        return ""


def times() -> dict:
    """When the repository was last asked, and when it last answered."""
    try:
        got = json.loads((data() / "times.json").read_text())
        return {key: float(got.get(key, 0)) for key in ("asked", "answered")}
    except (OSError, ValueError, TypeError, AttributeError):
        return {"asked": 0.0, "answered": 0.0}


def note(**new: float) -> None:
    """Write those times down."""
    aside = data() / "times.new"
    aside.write_text(json.dumps({**times(), **new}))
    aside.replace(data() / "times.json")


def copy_in_use() -> str:
    """The copy in words: its commit and its age."""
    if not here():
        return "There is no copy yet"
    answered = times()["answered"]
    minutes = max(0, int((time.time() - answered) / 60))
    age = f"{minutes} minutes" if minutes < 120 else f"{minutes // 60} hours" if minutes < 2880 else f"{minutes // 1440} days"
    return f"Using {here()[:7]}, " + (f"compared {age} ago" if answered else "never compared")


# Git

def git(*words: str, limit: float = 10, ok: tuple = (0,)) -> subprocess.CompletedProcess:
    """Run Git where nobody can answer a question, and end it and all that it started when the time is over."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") or k in ("GIT_SSH", "GIT_SSH_COMMAND")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="true", SSH_ASKPASS_REQUIRE="never", GCM_INTERACTIVE="never", LC_ALL="C")
    if "GIT_SSH" not in env:
        own = env.get("GIT_SSH_COMMAND") or subprocess.run(["git", "config", "--global", "core.sshCommand"], capture_output=True, text=True, env=env).stdout.strip() or "ssh"
        env["GIT_SSH_COMMAND"] = f"{own} -o BatchMode=yes -o ConnectTimeout={int(limit)}"
    run = subprocess.Popen(["git", *words], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, start_new_session=True)
    try:
        out, err = run.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        os.killpg(run.pid, signal.SIGKILL)
        run.communicate()
        raise Refused(f"no answer in {limit:g} seconds") from None
    if run.returncode not in ok:
        lines = [line for line in err.decode(errors="replace").splitlines() if line.strip()]
        why = next((line for line in lines if line.startswith(("fatal:", "ERROR:", "error:"))), lines[-1] if lines else "Git failed")
        raise Refused(re.sub(r"://[^/@\s]*@", "://", why)[:200])
    return subprocess.CompletedProcess(words, run.returncode, out, err)


# what a skill says of itself, in its header

def header(skill: Path) -> dict[str, str]:
    """The fields of the header, those of its metadata block with the others. Empty when there is none, or no text below it."""
    file = skill / "SKILL.md"
    head = re.match(r"---\n(.*?)\n---\n.*\S", file.read_text(encoding="utf-8", errors="replace") if file.is_file() else "", re.S)
    return {key: value.strip().strip("\"'") for key, value in re.findall(r"^ *([\w-]+): *(\S.*)$", head[1], re.M)} if head else {}


def types(skill: Path) -> set[str]:
    """The project types that it is for."""
    return set(re.findall(r"[\w-]+", header(skill).get(TYPES, "")))


def unknown(skill: Path) -> str:
    """What is wrong with its project types, in words. A type can be mistyped, or newer than this program."""
    wrong = types(skill) - {"all", *kinds()}
    return f"{skill.name} is for {', '.join(sorted(wrong)) or 'no type of project'}, which is not a type that this {NAME} knows ({', '.join(['all', *kinds()])})" if wrong or not types(skill) else ""


def every(folder: Path) -> list[Path]:
    """The skills in a folder."""
    return sorted(p for p in folder.glob("*") if p.name not in IGNORED)


def problems(folder: Path) -> list[str]:
    """Why this folder of skills cannot be taken over. Nothing when it can."""
    out = [] if every(folder) else ["there is no skill in it"]
    for skill in every(folder):
        fields = header(skill)
        if not re.fullmatch(rf"{NAME}(-[a-z0-9]+)*", skill.name):
            out.append(f"{skill.name} is not a name for a skill of {NAME}")
        elif fields.get("name") != skill.name or not fields.get("description"):
            out.append(f"{skill.name}/SKILL.md has no header with its name and a description, or no text")
        elif not fields.get(NEEDS, "").isdigit():
            out.append(f"{skill.name}/SKILL.md does not say in {NEEDS} which {NAME} it needs")
    return out


def needs(folder: Path) -> int:
    """The oldest version of this program that all of these skills work with."""
    return max((int(header(skill)[NEEDS]) for skill in every(folder) if header(skill).get(NEEDS, "").isdigit()), default=0)


def fitting(root: Path) -> tuple[list[Path], list[str]]:
    """(the skills for this project, what was left out and why). A project says its type in pyproject.toml, and one without a type gets those for all."""
    file, good, left = root / "pyproject.toml", [], []
    own = re.search(rf'^\[tool\.{NAME}\]\n(?:(?!\[).*\n)*?type = "([\w-]+)"', file.read_text(encoding="utf-8", errors="replace"), re.M) if file.is_file() else None
    folder = data() / "current/skills"
    for skill in every(folder):
        if unknown(skill):
            left.append(f"Left out: {unknown(skill)}.")
        elif int(header(skill).get(NEEDS, "0")) > VERSION:
            left.append(f"Left out: {skill.name} needs {NAME} {header(skill)[NEEDS]}, and yours is {VERSION}. To update {NAME}, {update_program()}")
        elif types(skill) & {"all", own[1] if own else "all"}:
            good.append(skill)
    return good, left


# one version of the skills

def prints(folder: Path) -> dict[str, str]:
    """Path -> fingerprint of every file, to see an edit."""
    return {p.relative_to(folder).as_posix(): os.readlink(p) if p.is_symlink() else hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if (p.is_file() or p.is_symlink()) and not IGNORED & set(p.relative_to(folder).parts)}


def edited(version: Path) -> bool:
    """Did somebody change this copy after it was unpacked?"""
    try:
        return prints(version) != json.loads(version.with_suffix(".json").read_text())
    except (OSError, ValueError):
        return True


def unpack(commit: str, to: Path) -> None:
    """Write the skills of one commit into a new folder: plain files only, none outside it."""
    with tarfile.open(fileobj=io.BytesIO(git("-C", str(data() / "repo.git"), "archive", "--format=tar", commit, "skills").stdout)) as tar:
        for item in tar:
            if item.isdir():
                continue
            if not item.isfile() or item.name.startswith("/") or ".." in item.name.split("/"):
                raise Refused(f"{item.name} is not a plain file")
            file = to / item.name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(tar.extractfile(item).read())
            file.chmod(0o755 if item.mode & 0o100 else 0o644)


def retire(version: Path) -> None:
    """Remove a copy that is not in use. One that somebody edited is kept, and said."""
    if edited(version):
        kept = data() / "kept" / f"{time.strftime('%Y-%m-%d-%H%M%S')}-{version.name[:7]}"
        kept.parent.mkdir(exist_ok=True)
        version.rename(kept)
        say(f"somebody had edited the copy {version.name[:7]}. It is kept in {kept}")
    else:
        shutil.rmtree(version)
    version.with_suffix(".json").unlink(missing_ok=True)


# taking over a newer one

@contextmanager
def alone(wait: bool):
    """Only one at a time changes the copy. Gives False when another one is at it. The system lets go when this program ends, however it ends."""
    with open(data() / "lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except BlockingIOError:
            yield False
            return
        yield True


def take_over(follow: bool) -> str:
    """Ask for the latest commit and switch to it when it is newer. Gives the commit that is in use then."""
    base, (address, branch), was = data(), source(), here()
    repo, ref = base / "repo.git", f"refs/heads/{branch}"
    answer = git("ls-remote", "--", address, ref, limit=ASK).stdout.decode().split()
    note(answered=time.time())
    if not answer:
        raise Refused(f"there is no branch {branch} at {address}")
    if answer[0] == was:
        return was
    if not (repo / "HEAD").is_file():
        git("init", "-q", "--bare", "--template=", str(repo))
    git("-C", str(repo), "-c", "fetch.fsckObjects=true", "fetch", "-q", "--no-tags", "--", address, f"+{ref}:refs/{NAME}/latest", limit=FETCH)
    new = git("-C", str(repo), "rev-parse", f"refs/{NAME}/latest^{{commit}}").stdout.decode().strip()
    if was and not follow and git("-C", str(repo), "merge-base", "--is-ancestor", was, new, ok=(0, 1, 128)).returncode:
        raise Refused(f"the history at {address} was rewritten and does not lead from your copy to {new[:7]}, so it is not followed. "
                      f"If your team did that on purpose, run {NAME} skills --follow")
    for left in base.glob("new-*"):                          # of a run that was cut short
        shutil.rmtree(left)
    aside = base / f"new-{os.getpid()}"
    try:
        unpack(new, aside)
        wrong, least = problems(aside / "skills"), needs(aside / "skills")
        if least > VERSION:
            raise Refused(f"the newest ({new[:7]}) needs {NAME} {least}, and yours is {VERSION}. Update {NAME}: {update_program()}")
        if wrong:
            raise Refused(f"the newest ({new[:7]}) is broken: {'; '.join(wrong)}")
        version = base / "versions" / new
        version.parent.mkdir(exist_ok=True)
        if version.exists():
            retire(version)
        version.with_suffix(".json").write_text(json.dumps(prints(aside)))
        aside.rename(version)
    finally:
        shutil.rmtree(aside, ignore_errors=True)
    switch = base / "current.new"
    switch.unlink(missing_ok=True)
    switch.symlink_to(Path("versions") / new)
    switch.replace(base / "current")                         # from here on every agent reads the new one, whole
    git("-C", str(repo), "update-ref", f"refs/{NAME}/current", new)
    told(was, new)
    for version in sorted((base / "versions").iterdir()):    # the one before stays for whoever is reading it, unless it was edited
        if version.is_dir() and version.name != new and (version.name != was or edited(version)):
            retire(version)
    link()
    return new


def told(was: str, new: str) -> None:
    """Say what changed, also to an agent that has read a skill already."""
    if not was:
        say(f"the first copy is here, {new[:7]}")
        return
    old, now = prints(data() / "versions" / was / "skills"), prints(data() / "versions" / new / "skills")
    changed = sorted({path.split("/")[0] for path in old.keys() | now.keys() if old.get(path) != now.get(path)})
    say(f"updated from {was[:7]} to {new[:7]}." + (f" Changed: {', '.join(changed)}. If you have read one of these before, read it again now: {data() / 'current/skills'}" if changed else " No skill changed"))


def update(now: bool = False, first: bool = False, follow: bool = False) -> int:
    """Compare with the repository when it is time, and take over what is newer. Never raises: 0 when all is well, 1 when it was not taken over."""
    try:
        if not source()[0] or not (first or data().is_dir()):    # nobody chose an address, or `install` was never run
            return 0
        if not now and 0 <= time.time() - times()["asked"] < EVERY:
            return 0
        data().mkdir(parents=True, exist_ok=True)
        with alone(wait=now) as mine:
            if mine:
                note(asked=time.time())
                take_over(follow)
        return 0
    except (Refused, OSError, tarfile.TarError, ValueError) as bad:
        say(f"not updated: {bad}. {copy_in_use()}.")
        return 1


# the links of the agents

def agents() -> list[str]:
    """The agents on this machine that need a link of their own."""
    found = [agent for agent, folder in AGENTS.items() if shutil.which(agent) or (Path.home() / folder).is_dir()]
    return [agent for agent in found if not (agent == "cortex" and "claude" in found)]      # Cortex Code reads the skills of Claude Code too


def add(skills: list[Path], ours: Path) -> int:
    """Link these skills for every agent, and remove links into `ours` that lead nowhere. What is not ours stays, and that is said."""
    taken = 0
    unlink(ours, dead=True)
    for folder in (Path.home() / AGENTS[agent] / "skills" for agent in agents()):
        for skill in skills:
            place = folder / skill.name
            if place.is_symlink() and os.readlink(place) == str(skill):
                continue
            if place.is_symlink() or place.exists():
                print(f"The skill {skill.name} was not added: {place} is there already and is not from {NAME}. Delete it yourself and run install again", file=sys.stderr)
                taken = 1
                continue
            folder.mkdir(parents=True, exist_ok=True)
            place.symlink_to(skill)
            print(f"Skill added: {place}", file=sys.stderr)
    return taken


def unlink(ours: Path, dead: bool = False) -> None:
    """Remove the links that lead into this folder of ours, or only those that lead nowhere any more."""
    for folder in AGENTS.values():
        for place in sorted((Path.home() / folder / "skills").glob("*")):
            if place.is_symlink() and Path(os.readlink(place)).parent == ours and not (dead and (place / "SKILL.md").exists()):
                place.unlink()
                print(f"Removed {place}.", file=sys.stderr)


def link() -> int:
    """Link the skills of the copy in use. The links lead through `current`, so an update needs no new ones."""
    folder = data() / "current/skills"
    return add(sorted(p.parent for p in folder.glob("*/SKILL.md")), folder)


def remove() -> None:
    """Take the links and the copy away. What somebody edited stays."""
    unlink(data() / "current/skills")
    if not data().is_dir():
        return
    with alone(wait=True):
        for version in sorted(p for p in (data() / "versions").glob("*") if p.is_dir()):
            retire(version)
        for path in data().iterdir():
            if path.name != "kept":
                shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
    if not any(data().iterdir()):
        data().rmdir()


def main() -> int:
    """Read the command line and say how it stands, or update."""
    prog = Path(sys.argv[0]).name
    parser = argparse.ArgumentParser(prog=prog, description=__doc__.replace("\n    skills ", f"\n    {prog} "), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="?", type=Path, default=Path("."))
    way = parser.add_mutually_exclusive_group()
    way.add_argument("--now", action="store_true")
    way.add_argument("--follow", action="store_true")
    way.add_argument("--check", type=Path, metavar="FOLDER")
    how = parser.parse_args()
    if how.check:
        if not how.check.is_dir():
            print(f"{how.check} is not a folder", file=sys.stderr)
            return 2
        wrong = problems(how.check) + [unknown(skill) for skill in every(how.check) if header(skill) and unknown(skill)]
        if needs(how.check) > VERSION:
            wrong.append(f"they need {NAME} {needs(how.check)}, and this is {VERSION}. Update {NAME}: {update_program()}")
        print("\n".join(wrong) or f"{NAME} would take these skills over.")
        return bool(wrong)
    code = update(now=bool(how.now or how.follow), follow=how.follow)
    good, left = fitting(how.project.resolve())
    for skill in good:
        what = header(skill)["description"]
        print(f"{skill.name}: {what.split(' Use when ')[0]}")
    print(*left or [], sep="\n", end="\n" if left else "")
    if not here():
        print(f"There are no skills on this machine yet. Run {HERE / 'install'}." if source()[0] else "There are no skills: they have no address yet.")
        return 1
    print(f"{copy_in_use()}. " + (f"From {source()[0]}, branch {source()[1]}." if source()[0] else "No address is set, so it is not updated.")
          + (" Somebody edited it: the next update keeps that aside." if edited(data() / "versions" / here()) else ""))
    return code
