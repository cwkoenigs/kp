"""What changes what: as the check found it, beside what the author of a decision says in its header.

The marks come from the check alone. What an author says is never a reason to skip it, and is not shown to the model.
"""

from __future__ import annotations

from .gather import Project, View, names


def found(project: Project, seen: View, name: str) -> list[str]:
    """The decisions that this one changed, as the check found it."""
    return [k for k, chain in seen.chains.items() if any(name in state.by for state in chain)][::-1]


def declared(project: Project, name: str) -> list[str]:
    """The older decisions that its header names under "changes"."""
    adr = project.adrs[name]
    return [k for k, a in project.adrs.items() if a.order[0] in (adr.changes or []) and a.order < adr.order]


def unchecked(project: Project, name: str) -> str:
    """What it says that it changes, while nobody has checked it."""
    some = declared(project, name)
    return f"changes {names(project, some)} (declared, not checked)" if some else ""


def compare(project: Project, seen: View, due: dict) -> list[str]:
    """One line for each thing on which an author and the check differ, and for each number that cannot be right."""
    adrs, out = project.adrs, []
    for n, a in adrs.items():
        older = {k.order[0] for k in adrs.values() if k.order < a.order}
        for number in a.changes or []:
            if number not in older:
                why = "it is no older decision" if any(k.order[0] == number for k in adrs.values()) else "there is no decision with that number"
                out.append(f"ADR-{a.label} says that it changes ADR-{number:03d}, but {why}. Correct the line changes at its top.")
        if a.status != "accepted" or n in due:
            continue
        did, says = found(project, seen, n), {*(a.changes or []), *a.over}
        hit = {adrs[k].order[0] for k in did}
        missed = [k for k in adrs if adrs[k].order[0] in says - hit and adrs[k].order < a.order and adrs[k].status == "accepted" and not gone_since(project, seen, k, n)]
        out += [f"ADR-{a.label} says that it changes {names(project, missed)}, but the check found no change."] if missed else []
        more = [k for k in did if a.changes is not None and adrs[k].order[0] not in says and adrs[k].order < a.order]
        out += [f"ADR-{a.label} also changes {names(project, more)}, as the check found. The line changes at its top does not say so."] if more else []
    return out


def gone_since(project: Project, seen: View, old: str, name: str) -> bool:
    """Did a later decision than this one replace the old one? Then it no longer matters whether this one changed it."""
    return seen.now(old).rest == "" and seen.before(old, project.adrs[name].order).rest != ""
