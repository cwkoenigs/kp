"""docs/history.md: every decision there ever was, with its date, its kind, what it changed and what became of it. The code writes it, and asks nobody.

A date is what the file says. When it says none, it is the day on which Git got the file, and from then on the page itself keeps it:
so the page is the same on every machine, also where Git knows less. A decision whose file was deleted keeps its line.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import date
from urllib.parse import quote, unquote

from .. import NAME
from .adr import DAY, M, Adr, order_of
from .gather import HISTORY, Project, View, names
from .lineage import found, unchecked
from .notice import to_check
from .past import ask, sides
from .seal import intact, sealed

UNKNOWN, GONE = "unknown", "deleted"
HEAD = ("| No. | Date | Decision | Kind | It changes | What became of it |", "|---|---|---|---|---|---|")
ROW = rf"^\| (\S+) \| ({DAY}|{UNKNOWN}) \| (?:\[(.*)\]\((\S+)\)|(.*) \(`(.+)\.md`\)) \| (\S+) \| ([^|]*) \| (.*) \|$"


@dataclass
class Row:
    """One line of the page as it was written before."""

    label: str
    day: str
    title: str
    kind: str
    became: str


def cell(text: str) -> str:
    """A text that breaks neither the table nor a link."""
    return re.sub(r"([\[\]|\\])", r"\\\1", " ".join(text.split()))


def rows_in(texts: list[str]) -> dict[str, Row]:
    """File name -> its line, from pages that are as this program wrote them. Of two dates the earlier one."""
    out: dict[str, Row] = {}
    for text in filter(intact, texts):
        for label, day, title, link, old_title, old_name, kind, _, became in re.findall(ROW, text, M):
            name = old_name or unquote(link).rpartition("/")[2][:-3]
            row = out.setdefault(name, Row(label, day, title or old_title, kind, became))
            row.day = min(row.day, day)                      # a day sorts before "unknown"
    return out


def known(project: Project) -> dict[str, Row]:
    """What the page said before. When somebody wrote in it or a merge tore it, what Git has of it."""
    file, path = project.root / HISTORY, HISTORY
    text = file.read_bytes().decode("utf-8", "surrogateescape") if file.is_file() else ""
    return rows_in([text] if intact(text) else sides(project.root, path))


def day_of(project: Project, adr: Adr, before: dict[str, Row]) -> str:
    """The date of a decision: from its file, the page as it was, or Git. Today when Git does not have it yet."""
    if adr.date:
        return adr.date
    row = before.get(adr.name) or next((r for n, r in before.items() if n not in project.adrs and r.title == cell(adr.title)), None)
    if row:
        return row.day
    days = (ask(project.root, "log", "--follow", "--format=%as", "--", adr.file.relative_to(project.root).as_posix()) or "").split()
    if days and (ask(project.root, "rev-parse", "--is-shallow-repository") or "").strip() == "true":
        return UNKNOWN                                       # this clone does not reach back to the beginning
    return days[-1] if days else date.today().isoformat()


def became(project: Project, seen: View, due: dict, name: str) -> str:
    """What became of a decision, in a few words."""
    adr = project.adrs[name]
    if adr.status in ("proposed", "rejected"):
        return adr.status
    if adr.status == "unknown":
        return f"not counted: status \"{adr.says_status[:80]}\""
    state = seen.now(name)
    if state.rest == "":
        return f"replaced by {names(project, state.by)}"
    if adr.status == "ended":
        return adr.says_status[:120] or "superseded"
    return (f"holds in part, changed by {names(project, state.by)}" if state.by else "holds") + (", not checked yet" if name in due else "")


def changes(project: Project, seen: View, due: dict, name: str) -> str:
    """What it changed itself. Until it is checked, what its author says."""
    some = found(project, seen, name)
    return names(project, some) if some else unchecked(project, name).removeprefix("changes ") if name in due or project.adrs[name].status == "proposed" else ""


def gone(project: Project, before: dict[str, Row]) -> dict[str, Row]:
    """The lines of decisions whose file was deleted. Not of one that was renamed, or that was never committed."""
    titles = {cell(a.title) for a in project.adrs.values()}
    lost = {n: r for n, r in before.items() if n not in project.adrs and order_of(n) and not project.moved.get(n)}
    new = {n for n, r in lost.items() if r.became != GONE}
    if new and ask(project.root, "rev-parse", "--git-dir") is not None:
        had = rows_in(sides(project.root, HISTORY))
        new = {n for n in new if n not in had}
    else:
        new = set()
    return {n: r for n, r in lost.items() if n not in new and (r.became == GONE or r.title not in titles)}


def history(project: Project, seen: View) -> str:
    """The whole page."""
    before, due, folder = known(project), to_check(project, seen), project.folder.relative_to(project.root).as_posix()
    way = os.path.relpath(folder, os.path.dirname(HISTORY))
    lines = {a.order: f"| {a.label} | {day_of(project, a, before)} | [{cell(a.title)}]({quote(f'{way}/{a.file.name}')}) | {a.kind or '-'} | {changes(project, seen, due, n) or '-'} | {cell(became(project, seen, due, n))} |" for n, a in project.adrs.items()}
    lines.update({order_of(n): f"| {r.label} | {r.day} | {r.title} (`{n}.md`) | {r.kind} | - | {GONE} |" for n, r in gone(project, before).items()})
    return sealed("\n".join(["# Every decision so far", "", f"What holds today is in now.md. Written by {NAME}, do not edit.", "", *HEAD, *(lines[k] for k in sorted(lines))]) + "\n")
