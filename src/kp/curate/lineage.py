"""What changes what: as the check found it, beside what the author of a decision says in its header.

The marks come from the check alone. What an author says is never a reason to skip it, and is not shown to the model.
"""

from __future__ import annotations

from . import settings
from .gather import Project, View, names
from .notice import covers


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
        if n in due and a.sets:
            for k in declared_by_value(project, seen, n):
                for name in settings.clash(seen.before(k, a.order).sets, a.sets):
                    out.append(f"ADR-{a.label} sets {name} to {a.sets[name]}, and ADR-{adrs[k].label} to {seen.before(k, a.order).sets[name]}. Nobody compared the two yet; the later one counts.")
        if a.status != "accepted" or n in due:
            continue
        for later, old, name in seen.odd:
            if later == n:
                if old in declared(project, n) and settings.clash({name: adrs[old].sets[name]}, a.sets):
                    continue                                 # its author says so too
                if not covers(project, seen, n, old):
                    out.append(f"ADR-{a.label} sets {name} to {a.sets[name]}, and ADR-{adrs[old].label} to {adrs[old].sets[name]}. They came from two branches, and the later one counts. When that is meant, name ADR-{adrs[old].label} in the line changes of ADR-{a.label}.")
                    continue
                holds = name in seen.now(old).sets or not settings.clash({name: adrs[old].sets[name]}, a.sets)
                out.append(f"ADR-{a.label} and ADR-{adrs[old].label} both set {name}, " + ("to the same value, but the check says that the older one no longer holds. It holds." if holds else "to different values, but the check did not say so. The later one counts."))
        did, says = found(project, seen, n), {*(a.changes or []), *a.over}
        hit = {adrs[k].order[0] for k in did}
        missed = [k for k in adrs if adrs[k].order[0] in says - hit and adrs[k].order < a.order and adrs[k].status == "accepted" and not gone_since(project, seen, k, n)]
        out += [f"ADR-{a.label} says that it changes {names(project, missed)}, but the check found no change."] if missed else []
        more = [k for k in did if a.changes is not None and adrs[k].order[0] not in says and adrs[k].order < a.order]
        out += [f"ADR-{a.label} also changes {names(project, more)}, as the check found. The line changes at its top does not say so."] if more else []
    return out


def declared_by_value(project: Project, seen: View, name: str) -> list[str]:
    """The older decisions that still hold and have settings when this one comes."""
    order = project.adrs[name].order
    return [k for k in seen.chains if project.adrs[k].order < order and seen.before(k, order).rest != "" and seen.before(k, order).sets]


def gone_since(project: Project, seen: View, old: str, name: str) -> bool:
    """Did a later decision than this one replace the old one? Then it no longer matters whether this one changed it."""
    return seen.now(old).rest == "" and seen.before(old, project.adrs[name].order).rest != ""
