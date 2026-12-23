"""The first decisions of a new project: what its templates chose, as accepted ADRs that count as checked.

The decisions of one type of project were written together and do not change one another, so no model has to compare them.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from ..curate.command import rebuild
from ..curate.gather import FOLDERS, load, view, write
from ..curate.notice import keep

FOLDER = FOLDERS[0]


def decided(texts: list[tuple[str, str]]) -> dict[str, str]:
    """The decision files with their numbers, their records and the page, from (name, text) in order. Curate itself makes them."""
    with tempfile.TemporaryDirectory() as hold:
        root = Path(hold).resolve()
        (root / FOLDER).mkdir(parents=True)
        for number, (name, text) in enumerate(texts, 1):
            write(root / FOLDER / f"{number:03d}-{name}.md", text.replace("{{number}}", str(number)))
        project = load(root)
        keys = {name: view(project).now(name).key for name in project.adrs}
        for name, adr in project.adrs.items():
            line = next(s for part, s in adr.said if part == "decision")
            older = sorted(keys[n] for n, a in project.adrs.items() if a.order < adr.order)
            keep(project, name, {"key": adr.key, "line": line, "changes": [], "after": None, "answered": [], "seen": " ".join(older), "by": "template"})
        rebuild(root)
        return {str(f.relative_to(root)): f.read_text(encoding="utf-8") for f in sorted(root.rglob("*")) if f.is_file()}
