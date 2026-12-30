"""The pointers for agents that a project carries. They say what to run first, name the skill, and what not to edit.

The steps are in the skill, which the program keeps up to date, so one copy serves every project. What a project does carry has a number, REVISION, and guidance()
says how it differs from what this program would write. Only `guidance --restore` changes it.
"""

from __future__ import annotations

import difflib
import re
from pathlib import Path

from ... import NAME
from ...version import update

HERE = Path(__file__).resolve().parent
REVISION = 4                                                 # one more with every change to a file that a project carries: a test holds them together
AGENTS = "AGENTS.md"
START, END = f"<!-- {NAME} rules {REVISION}: start -->", f"<!-- {NAME} rules: end -->"
SECTION = rf"<!-- {NAME} rules (\d+): start -->\n.*?<!-- {NAME} rules: end -->"
STAMP = rf"(?:<!-- |# ){NAME} rules (\d+)\b"


def text(name: str) -> str:
    """One of the files beside this one, with its tokens filled in."""
    return re.sub(r"\{\{(\w+)\}\}", lambda m: {"command": NAME}.get(m[1], m[0]), (HERE / name).read_text(encoding="utf-8"))


def section() -> str:
    """The part of AGENTS.md that belongs to this program."""
    return f"{START}\n{text('agents.md')}{END}"


def files() -> dict[str, str]:
    """Every file for agents that a project carries whole."""
    return {".github/copilot-instructions.md": text("copilot.md") + f"\n<!-- {NAME} rules {REVISION} -->\n",
            ".githooks/pre-push": text("pre-push").replace("\n", f"\n# {NAME} rules {REVISION}\n", 1)}


def put(file: Path, words: str) -> None:
    """Write one file of a project."""
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(words, encoding="utf-8")
    file.chmod(0o755 if words.startswith("#!") else 0o644)


def carried(words: str) -> bool:
    """Is this text, or a part of it, from this program?"""
    return bool(re.search(STAMP, words))


def made(root: Path) -> bool:
    """Did this program make the project? One that only carries the rules has them without this note."""
    file = root / "pyproject.toml"
    return file.is_file() and f"\n[tool.{NAME}]\n" in file.read_text(encoding="utf-8", errors="replace")


def ours(root: Path) -> bool:
    """Did this program make the project, or does it carry the rules? Elsewhere nobody misses them."""
    agents = root / AGENTS
    return made(root) or agents.is_file() and carried(agents.read_text(encoding="utf-8", errors="replace"))


def differs(root: Path, take: bool = False) -> dict[str, tuple[str, str]]:
    """Path -> (what is there, what this program would write) for each part that is missing or differs. With take, also in a project that carries none yet."""
    if not (take or ours(root)):
        return {}
    out = {}
    for path, new in files().items():
        file = root / path
        is_now = file.read_text(encoding="utf-8", errors="replace") if file.is_file() else ""
        if is_now != new and (made(root) or not is_now or carried(is_now)):      # in a project it did not make it can be a file of somebody else
            out[path] = (is_now, new)
    agents = root / AGENTS
    found = re.search(SECTION, agents.read_text(encoding="utf-8", errors="replace"), re.S) if agents.is_file() else None
    if not found or found[0] != section():
        out[AGENTS] = (found[0] if found else "", section())
    return out


def newer(was: str) -> bool:
    """Was this part written by a newer program than this one?"""
    return any(int(k) > REVISION for k in re.findall(STAMP, was))


def notice(root: Path) -> list[str]:
    """One line when something differs, and none when all is well."""
    found = differs(root)
    if not found:
        return []
    if any(newer(was) for was, _ in found.values()):
        return [f"The rules for agents in this project are from a newer {NAME} than yours. To update yours, {update()}."]
    return [f"The rules for agents differ from what this {NAME} writes ({', '.join(found)}). {NAME} guidance shows how, and changes nothing."]


def shown(found: dict[str, tuple[str, str]]) -> str:
    """The differences, line by line."""
    out = []
    for path, (was, new) in found.items():
        out += [f"{path}: " + ("missing" if not was else "differs"),
                *(f"    {line}" for line in list(difflib.unified_diff(was.splitlines(), new.splitlines(), lineterm="", n=0))[2:])]
    return "\n".join(out)


def restore(root: Path, take: bool = False) -> dict[str, tuple[str, str]]:
    """Write those parts as this program would. In AGENTS.md only its own part changes. Gives what differed."""
    found = differs(root, take)
    if any(newer(was) for was, _ in found.values()):
        raise ValueError(f"nothing was changed: these rules are from a newer {NAME} than yours. To update yours, {update()}")
    for path, (was, new) in found.items():
        file = root / path
        if path == AGENTS:
            whole = file.read_text(encoding="utf-8") if file.is_file() else "# Agent guidance\n"
            file.write_text(whole.replace(was, new) if was else f"{whole.rstrip()}\n\n{new}\n", encoding="utf-8")
        else:
            put(file, new)
    return found
