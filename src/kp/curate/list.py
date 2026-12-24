"""Step 4, list: docs/now.md, one line for each decision that holds, by kind, and what is not decided."""

from __future__ import annotations

from .. import NAME
from .adr import KINDS
from .gather import Project, View, names, still_open
from .lineage import compare, unchecked
from .notice import to_check
from .seal import sealed


def page(project: Project, seen: View) -> str:
    """docs/now.md: what holds, what is not decided, what is only proposed, and what a person should look at."""
    adrs, folder = project.adrs, project.folder.relative_to(project.root)
    out = ["# What is decided now", "", f"One line for each decision that holds. The details and the reason are in the file with that number in {folder}. Written by {NAME}, do not edit: what is new goes in a file there."]
    holds = {n: a for n, a in adrs.items() if a.status == "accepted" and seen.now(n).rest != ""}
    without = sum(not a.kind for a in holds.values())
    for kind, head in {**KINDS, "": f"No kind given: {without}"}.items():
        lines = [f"- {a.label} {seen.now(n).line}" + (f" (in part; changed by {names(project, seen.now(n).by)})" if seen.now(n).by else "") for n, a in holds.items() if a.kind == kind]
        out += ["", f"## {head}", "", *lines] if lines else []
    asked = still_open(project, seen)
    out += ["", "## Not decided", "", *(f"- {q.text} (open since ADR-{adrs[q.by].label} changed ADR-{adrs[q.of].label})" for q in asked)] if asked else []
    proposed = [a for a in adrs.values() if a.status == "proposed"]
    out += ["", "## Only proposed, not agreed", "", *(f"- {a.label} {a.title}" + (f"; {unchecked(project, a.name)}" if unchecked(project, a.name) else "") for a in proposed)] if proposed else []
    due = to_check(project, seen)
    notes = [f"ADR-{adrs[n].label} has to be checked: {why}. Until then this page may be wrong about it." + (f" It {unchecked(project, n)}." if unchecked(project, n) else "") for n, why in due.items()]
    notes += compare(project, seen, due)
    notes += project.notes
    out += ["", "## To look at", "", *(f"- {x}" for x in notes)] if notes else []
    return sealed("\n".join(out) + "\n")
