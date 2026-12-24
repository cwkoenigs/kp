"""The first decisions of a new project: what its templates chose, as accepted ADRs.

They count as checked only when somebody read that exact set together and wrote so in review.json. Then no model has to compare
them. After any change to one of them the review no longer fits, and they are left for curate.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

from ..curate.command import rebuild
from ..curate.gather import FOLDERS, load, own_line, view, write
from ..curate.notice import keep

FOLDER = FOLDERS[0]


def digest(decisions: list[tuple[str, str, str]]) -> str:
    """Stands for a whole set of decisions: their layers, names, words and order."""
    return hashlib.sha256(json.dumps(decisions, ensure_ascii=False).encode()).hexdigest()


def decided(texts: list[tuple[str, str]], reviews: list[dict]) -> dict[str, str]:
    """The decision files with their numbers, their records and the page, from (name, text) in order. Curate itself makes them."""
    with tempfile.TemporaryDirectory() as hold:
        root = Path(hold).resolve()
        (root / FOLDER).mkdir(parents=True)
        for number, (name, text) in enumerate(texts, 1):
            write(root / FOLDER / f"{number:03d}-{name}.md", text.replace("{{number}}", str(number)))
        project = load(root)
        keys = {name: view(project).now(name).key for name in project.adrs}
        for (name, adr), review in zip(project.adrs.items(), reviews):
            if not review:
                continue
            line = own_line(adr) if adr.sets else next(s for part, s in adr.said if part == "decision")
            older = sorted(keys[n] for n, a in project.adrs.items() if a.order < adr.order)
            keep(project, name, {"key": adr.key, "line": line, "changes": [], "after": None, "answered": [], "seen": " ".join(older), "by": "template",
                                 "review": f"{review['by']}, {review['on']}: {review['how']}"})
        rebuild(root)
        return {str(f.relative_to(root)): f.read_text(encoding="utf-8") for f in sorted(root.rglob("*")) if f.is_file()}
