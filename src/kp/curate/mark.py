"""Step 3, mark: say in an older decision that a later one replaced it, or changed it in part and what still holds."""

from __future__ import annotations

from .adr import with_block
from .gather import Project, View, names, still_open
from .seal import seal


def marked(project: Project, seen: View) -> dict:
    """Every decision file as it should be: the words of its author, with our block when it needs one."""
    return {adr.file: with_block(adr.text, block(project, seen, name)) for name, adr in project.adrs.items()}


def block(project: Project, seen: View, name: str) -> list[str]:
    """The lines that an older decision gets under its title. None when it stands as it is."""
    if project.adrs[name].status != "accepted" or not seen.now(name).by:
        return []
    state, asked = seen.now(name), [q.text for q in still_open(project, seen) if q.of == name]
    first = [f"**Changed in part by {names(project, state.by)}.**", f"This still holds: {state.rest}"] if state.rest else [f"**Replaced by {names(project, state.by)}.**"]
    lines = first + [f"Not decided: {text}" for text in asked]
    return [*lines, seal("\n".join(lines))]
