"""Every file of a new project as text. A preview and the real thing come from this one place.

A template is a folder in templates/ with a template.json: its description, the template it extends, and a command to try.
Its other files are copied: a "dot-x" part of a path becomes ".x", "__pkg__" becomes the package, and each {{token}} is filled in.
A file of a later layer replaces that of an earlier one, but AGENTS.md goes on below it. decisions/ holds what the template chose.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .decide import decided
from .guide import guidance

TEMPLATES = Path(__file__).resolve().parent / "templates"
PROGRAM = Path(__file__).resolve().parents[3]                # the folder with the commands
VERSION = "0.1.0"                                            # of a new project


def kinds() -> dict[str, str]:
    """Every type of project, with its description. The plain one comes first."""
    names = sorted((p.parent.name for p in TEMPLATES.glob("*/template.json")), key=lambda n: (n != "base", n))
    return {n: about(n)["description"] for n in names}


def about(kind: str) -> dict:
    """What a template says of itself."""
    return json.loads((TEMPLATES / kind / "template.json").read_text(encoding="utf-8"))


def layers(kind: str) -> list[str]:
    """The templates that a type is built from, the plainest first."""
    chain = [kind]
    while about(chain[0]).get("extends"):
        chain.insert(0, about(chain[0])["extends"])
        if chain[0] in chain[1:]:
            raise ValueError(f"the templates extend each other in a circle: {' -> '.join(chain)}")
    return chain


def fill(text: str, tokens: dict[str, str]) -> str:
    """The text with each {{token}} replaced."""
    return re.sub(r"\{\{(\w+)\}\}", lambda m: tokens.get(m[1], m[0]), text)


def home(path: Path) -> str:
    """A path that a shell on another machine can read too, when it is in the home folder."""
    return f"$HOME/{path.relative_to(Path.home())}" if Path.home() in path.parents else str(path)


def render(name: str, kind: str, python: str) -> dict[str, str]:
    """Path -> text for every file of the project."""
    major, minor = (int(k) for k in python.split("."))
    package, mine = name.replace("-", "_"), about(kind)
    tokens = {"name": name, "pkg": package, "tag": VERSION, "description": mine["description"], "program": home(PROGRAM),
              "python_minor": python, "requires_python": f">={major}.{minor},<{major}.{minor + 1}"}
    tokens.update(example=fill(mine["example"], tokens), expected=fill(mine["expected"], tokens))
    files, decisions = {}, []
    for layer in layers(kind):
        base = TEMPLATES / layer
        for source in sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name not in ("template.json", ".DS_Store")):
            parts = source.relative_to(base).parts
            text = fill(source.read_text(encoding="utf-8"), tokens)
            if parts[0] == "decisions":
                decisions.append((source.stem.partition("-")[2], text))
                continue
            path = "/".join("." + part[4:] if part.startswith("dot-") else part for part in parts).replace("__pkg__", package)
            files[path] = files.get(path, "") + text if path == "AGENTS.md" else text
    return {**files, **guidance(name, kind), **decided(decisions)}
