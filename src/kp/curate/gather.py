"""Step 1, gather: read every decision and every record, and work out what is left of each decision today."""

from __future__ import annotations

import contextlib
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .adr import I, Adr, merged, order_of, read_adr, short_hash, without_block

FOLDERS = ("docs/adr", "docs/adrs", "docs/decisions", "doc/adr")
RECORDS = "docs/now"
BACKGROUND = r"\b(header|options?|alternatives?|considered|pros|references?|links?|more info\w*|title|context|problem|background|drivers?|history|notes?)\b"
DECIDES = r"^\W*(?:the )?(?:decision|chosen|selected)\b(?!.*(?:driver|context|history|maker))|\boutcome\b"


@dataclass
class Project:
    """The decisions in order, the records beside them, and what a person should look at."""

    root: Path
    folder: Path
    adrs: dict = field(default_factory=dict)                 # name -> Adr, oldest first
    records: dict = field(default_factory=dict)              # name -> what the model answered
    notes: list = field(default_factory=list)
    moved: dict = field(default_factory=dict)                # record -> its new name, or None when its decision is gone

    def fresh(self, name: str) -> bool:
        """Was this decision checked as it is worded now?"""
        return self.records.get(name, {}).get("key") == self.adrs[name].key

    def counts(self, name: str) -> bool:
        """Do its changes to others hold? Not while it is only proposed, after it was rejected, or once it was reworded."""
        return self.adrs[name].status in ("accepted", "ended") and self.fresh(name)

    def later(self, name: str) -> list[str]:
        """The names of the decisions that win over this one."""
        return [n for n in self.adrs if self.adrs[n].order > self.adrs[name].order]


def load(root: Path) -> Project:
    """Read every decision and every record. Files that git left in conflict over our block count as merged."""
    folder = next((root / f for f in FOLDERS if (root / f).is_dir()), None)
    if not folder:
        raise ValueError(f"no folder with decisions in {root}: looked for {', '.join(FOLDERS)}")
    project, adrs = Project(root, folder), []
    for file in sorted(folder.glob("*.md")):
        if re.fullmatch(r"(?:[\W_0]|adr|decision)*(?:template|readme|index)(?:[\W_]|adr|decision)*", file.stem, I):
            continue
        text = merged(file.read_bytes().decode("utf-8", "surrogateescape"))
        if text is None:
            raise ValueError(f"{file.name} has a merge conflict in its own words. Settle it first; nothing was changed")
        if not order_of(file.stem):
            project.notes.append(f"{file.name} was not read: its name has no number.")
            continue
        adrs.append(read_adr(file, without_block(text)))
    used = Counter(a.order[0] for a in adrs)
    for adr in sorted(adrs, key=lambda a: a.order):
        adr.label = adr.name if used[adr.order[0]] > 1 else f"{adr.order[0]:03d}"
        project.adrs[adr.name] = adr
        if adr.status == "unknown":
            project.notes.append(f"ADR-{adr.label} is not counted: its status \"{adr.says_status[:80]}\" was not understood.")
    for number in sorted(n for n, times in used.items() if times > 1):
        project.notes.append(f"{used[number]} files have the number {number:03d}. Until one gets another number, the last by name wins.")
    for file in sorted((root / RECORDS).glob("*.json")):
        with contextlib.suppress(ValueError, KeyError, TypeError, AttributeError):       # a damaged one counts as missing: the decision is checked again
            record = json.loads(file.read_text(encoding="utf-8"))
            for edit in [*record["changes"], *([record["after"]] if record.get("after") else [])]:
                edit["rest"], edit["open"], edit["line"], edit["was"]
            record["key"], record["line"], record["seen"].split(), [*record["answered"]]
            project.records[file.stem] = record
    taken = {f.stem for f in (root / RECORDS).glob("*.json")}
    for name in [n for n in project.records if n not in project.adrs]:       # its decision was deleted, or has another name now
        record = project.records.pop(name)
        heir = next((n for n, a in project.adrs.items() if a.key == record["key"] and n not in taken), None)
        project.moved[name] = heir
        if heir:
            project.records[heir] = record
            taken.add(heir)
    return project


def tidy(project: Project) -> None:
    """Rename the record of a decision that has another name now, and remove that of one that is gone."""
    folder = project.root / RECORDS
    for name, heir in project.moved.items():
        if heir:
            (folder / f"{name}.json").rename(folder / f"{heir}.json")
        else:
            (folder / f"{name}.json").unlink()
    project.moved = {}


@dataclass
class State:
    """What is left of a decision after some later one."""

    key: str                                                 # stands for the words, so that a record can say what it was compared with
    rest: str | None                                         # None: all of it. "": nothing
    line: str
    by: tuple = ()                                           # the names of those that changed it so far
    order: tuple = (0, "")                                   # of the last one


@dataclass
class Question:
    """Something that is open since one decision changed another."""

    text: str
    by: str
    of: str

    @property
    def key(self) -> str:
        """What an answer refers to."""
        return short_hash(self.text)


@dataclass
class View:
    """Where the project stands. It follows from the files alone."""

    chains: dict = field(default_factory=dict)               # name -> its States, the first being the whole file
    questions: list = field(default_factory=list)
    stale: dict = field(default_factory=dict)                # name -> the names whose rest it worked out from words that are gone

    def now(self, name: str) -> State:
        """What is left of a decision today."""
        return self.chains[name][-1]

    def before(self, name: str, order: tuple) -> State:
        """What was left of a decision when a later one came."""
        states = self.chains[name]
        cut = next((i for i, s in enumerate(states) if s.order >= order), len(states))
        return states[cut - 1]

    def knows(self, name: str, key: str) -> bool:
        """Was this ever what the decision said, along the changes that count?"""
        return any(s.key == key for s in self.chains.get(name, ()))


def own_line(adr: Adr) -> str:
    """A line for a decision that no model has read yet: its title and first sentence."""
    decides = [s for part, s in adr.said if re.search(DECIDES, part)] or [s for part, s in adr.said if not re.search(BACKGROUND, part)]
    line = " ".join(f"{adr.title}: {decides[0]}".split()) if decides else adr.title
    return line if len(line) <= 220 else line[:220].rsplit(" ", 1)[0] + " …"


def view(project: Project) -> View:
    """Apply every change that counts, in order. A change finds its decision by the words it was compared with, so one that was reworded is whole again."""
    seen, found = View(), []
    for name, adr in reversed(project.adrs.items()):         # from the newest, because a late one was compared with newer ones
        if adr.status not in ("accepted", "ended"):
            continue
        record = project.records.get(name, {}) if project.fresh(name) else {}
        chain = seen.chains[name] = [State(adr.key, None, record.get("line") or own_line(adr))]
        later = [n for n in project.later(name) if n in seen.chains]
        after = record.get("after")

        def change(edit: dict, by: list, order: tuple) -> None:
            """Add what one change leaves."""
            rest = edit["rest"]
            chain.append(State(short_hash(f"{adr.title}\nleft: {rest}"), rest, edit["line"] or rest[:220], tuple(dict.fromkeys([*chain[-1].by, *by])), order))
            if edit["open"]:
                found.append(Question(edit["open"], by[-1], name))

        def came_late() -> None:
            """The newer decisions that a late one was compared with, all at once."""
            by = [next((n for n in later if seen.knows(n, key)), None) for key in after["by"]] if after else []
            if by and all(by) and after["was"] == chain[-1].key:
                change(after, by, adr.order)

        came_late()
        for n in later:
            for edit in project.records[n]["changes"] if project.counts(n) else []:
                if not seen.knows(name, edit["was"]) or chain[-1].rest == "":
                    continue
                if edit["was"] == chain[-1].key or not edit["rest"]:
                    change(edit, [n], project.adrs[n].order)
                    came_late()
                else:                                        # another change came in between, as when two branches meet
                    seen.stale.setdefault(n, []).append(name)
    seen.questions = [q for q in found if project.adrs[q.of].status == "accepted"][::-1]
    return seen


def still_open(project: Project, seen: View, without: str = "") -> list[Question]:
    """The questions that no decision has answered, leaving one decision's answers out."""
    answered = {key for n in project.adrs if n != without and project.counts(n) for key in project.records[n]["answered"]}
    return list({q.key: q for q in seen.questions if q.key not in answered}.values())


def names(project: Project, some: list) -> str:
    """ADR-003 and ADR-007."""
    labels = [f"ADR-{project.adrs[n].label}" for n in sorted(set(some), key=lambda n: project.adrs[n].order)]
    if len(labels) > 6:
        labels = [*labels[:5], f"{len(labels) - 5} more"]
    return " and ".join(filter(None, [", ".join(labels[:-1]), labels[-1]]))


def same(file: Path, text: str) -> bool:
    """Does the file say this already?"""
    return file.exists() and file.read_bytes() == text.encode("utf-8", "surrogateescape")


def write(file: Path, text: str) -> bool:
    """Write a file only when that changes it."""
    if same(file, text):
        return False
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(text.encode("utf-8", "surrogateescape"))
    return True
