"""Every file of a new project as text. A preview and the real thing come from this one place.

A template is a folder in templates/ with a template.json: its description, the template it extends, and a command to try.
Its other files are copied: a "dot-x" part of a path becomes ".x", "__pkg__" becomes the package, and each {{token}} is filled in.
The rules for agents come from rules/, so that this program can tell when a project's own differ.
A file of a later layer replaces that of an earlier one, but AGENTS.md goes on below it. decisions/ holds what the template chose:
they become docs/adr/001-..., numbered in order.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from .. import NAME
from . import rules
from .guide import guidance

TEMPLATES = Path(__file__).resolve().parent / "templates"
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


def decisions(kind: str) -> list[tuple[str, str, str]]:
    """(layer, name, text) for what each layer chose, in the order of their numbers. The texts still have their {{tokens}}."""
    return [(layer, file.stem.partition("-")[2], file.read_text(encoding="utf-8")) for layer in layers(kind) for file in sorted((TEMPLATES / layer / "decisions").glob("*.md"))]


def numbered(texts: list[tuple[str, str]]) -> dict[str, str]:
    """docs/adr/NNN-name.md for each (name, text), in order, and a first docs/now.md that lists them by title."""
    files = {f"docs/adr/{n:03d}-{name}.md": text.replace("{{number}}", f"{n:03d}") for n, (name, text) in enumerate(texts, 1)}
    titles = [re.search(r"^# (?:ADR-\d+:\s*)?(.+)$", text, re.M) for text in files.values()]
    lines = [f"- {t[1].strip() if t else name}. ({n:03d})" for n, (t, (name, _)) in enumerate(zip(titles, texts), 1)]
    return {**files, "docs/now.md": f"# What is decided now\n\nRewritten whole from docs/adr up to ADR {len(texts):03d} on {date.today().isoformat()}. "
                                     "The files there are the record; this page is only a summary of them.\n\n## First choices\n\n" + "\n".join(lines) + "\n"}



def render(name: str, kind: str, python: str) -> dict[str, str]:
    """Path -> text for every file of the project."""
    major, minor = (int(k) for k in python.split("."))
    package, mine = name.replace("-", "_"), about(kind)
    tokens = {"name": name, "pkg": package, "tag": VERSION, "description": mine["description"], "command": NAME, "today": date.today().isoformat(), "rules": rules.section(),
              "python_minor": python, "requires_python": f">={major}.{minor},<{major}.{minor + 1}"}
    tokens.update(example=fill(mine["example"], tokens), expected=fill(mine["expected"], tokens))
    files = {}
    for layer in layers(kind):
        base = TEMPLATES / layer
        for source in sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name not in ("template.json", "review.json", ".DS_Store")):
            parts = source.relative_to(base).parts
            if parts[0] == "decisions":
                continue
            text = fill(source.read_text(encoding="utf-8"), tokens)
            path = "/".join("." + part[4:] if part.startswith("dot-") else part for part in parts).replace("__pkg__", package)
            files[path] = files.get(path, "") + text if path == "AGENTS.md" else text
    files["pyproject.toml"] += f'\n[tool.{NAME}]\ntype = "{kind}"\npython = "{python}"\n'     # so that create knows its own project again
    first = [(title, fill(text, tokens)) for _, title, text in decisions(kind)]
    return {**files, **rules.files(), **guidance(name, kind), **numbered(first)}
