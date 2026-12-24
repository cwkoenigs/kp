"""Step 1, gather: read every decision and every record, and work out what is left of each decision today."""

from __future__ import annotations

import contextlib
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .. import NAME
from .adr import CONFLICT, I, M, S, Adr, half_marked, merged, order_of, read_adr, short_hash, without_block
from .past import sides
from ..version import update
from . import settings
from .seal import FIELDS, newer, said, saw, stamped

FOLDERS = ("docs/adr", "docs/adrs", "docs/decisions", "doc/adr")
RECORDS = "docs/now"
PAGE = "docs/now.md"
HISTORY = "docs/history.md"
TEXTS = (".md", ".markdown", ".mdx", ".txt", ".rst")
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
    unread: dict = field(default_factory=dict)               # file -> why nobody can say what it decides
    doubt: dict = field(default_factory=dict)                # name -> why its record does not show that the model saw these words
    damaged: dict = field(default_factory=dict)              # name -> the text of a record that cannot be read
    dropped: dict = field(default_factory=dict)              # name -> a record that can be read and does not count
    corrected: set = field(default_factory=set)              # the names whose answer somebody edited
    settled: dict = field(default_factory=dict)              # name -> the record that its file should have
    told: list = field(default_factory=list)                 # what was settled without asking anybody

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
    if (root / PAGE).is_file() and newer((root / PAGE).read_text(encoding="utf-8", errors="replace")):
        raise ValueError(f"this project was last curated with a newer {NAME} than yours, so nothing was changed. To update yours, {update()}. Then run this again")
    for file in sorted(folder.glob("*.md")):
        if no_decision(file):
            continue
        text = merged(file.read_bytes().decode("utf-8", "surrogateescape"))
        if text is None:
            raise ValueError(f"{file.name} has a merge conflict in its own words. Settle it first; nothing was changed")
        if not order_of(file.stem):
            project.notes.append(f"{file.name} was not read: its name has no number.")
            project.unread[file] = "its name has no number"
            continue
        if half_marked(text):
            raise ValueError(f"{file.relative_to(root)} has only one end of the block that {NAME} writes under a title, from <!-- now: ... --> to <!-- /now -->, so nothing was changed. "
                             f"Delete that line and the lines of the block that are left: {NAME} writes them again")
        adrs.append(read_adr(file, without_block(text)))
    used = Counter(a.order[0] for a in adrs)
    for adr in sorted(adrs, key=lambda a: a.order):
        adr.label = adr.name if used[adr.order[0]] > 1 else f"{adr.order[0]:03d}"
        project.adrs[adr.name] = adr
        project.notes += [f"ADR-{adr.label}: {what}." for what in adr.odd]
        if adr.status == "unknown":
            project.notes.append(f"ADR-{adr.label} is not counted: its status \"{adr.says_status[:80]}\" was not understood.")
            project.unread[adr.file] = f"its status \"{adr.says_status[:80]}\" is not accepted, proposed, rejected or superseded"
    for file in elsewhere(root, folder):
        project.unread[file] = f"only files such as {folder.relative_to(root)}/{file.stem.replace(' ', '-').lower()}.md are read"
    for number in sorted(n for n, times in used.items() if times > 1):
        project.notes.append(f"{used[number]} files have the number {number:03d}. Until one gets another number, the last by name wins. Rename one to the next free number.")
    read_records(project)
    taken = {f.stem for f in (root / RECORDS).glob("*.json")}
    for name in [n for n in project.records if n not in project.adrs]:       # its decision was deleted, or has another name now
        record = project.records.pop(name)
        heir = next((n for n, a in project.adrs.items() if a.key == record["key"] and n not in taken), None)
        project.moved[name] = heir
        if heir:
            project.records[heir] = record
            taken.add(heir)
    return project


def next_number(project: Project) -> int:
    """The next free number for a decision."""
    return max((a.order[0] for a in project.adrs.values() if a.order[0] < 10000), default=0) + 1


def no_decision(file: Path) -> bool:
    """Is it a template, a readme or an index?"""
    return bool(re.fullmatch(r"(?:[\W_0]|adr|decision)*(?:template|readme|index)(?:[\W_]|adr|decision)*", file.stem, I))


def elsewhere(root: Path, folder: Path) -> list[Path]:
    """Files that look like a decision and are not where, or not what, this program reads."""
    others = {f.resolve() for f in (root / name for name in FOLDERS) if f.is_dir()}
    return [file for place in sorted({folder.resolve(), *others}) for file in sorted(place.rglob("*"))
            if file.is_file() and file.suffix.lower() in TEXTS and re.match(r"(?:ADR)?[-_ #]*\d", file.stem, I) and not no_decision(file) and not (file.parent == folder.resolve() and file.suffix == ".md")]


def as_record(text: str) -> dict:
    """The record in a text. ValueError when it is none."""
    try:
        record = json.loads(text)
        for edit in [*record["changes"], *([record["after"]] if record.get("after") else [])]:
            edit["rest"], edit["open"], edit["line"], edit["was"]
        record["key"], record["line"], record["seen"].split(), [*record["answered"]]
    except (KeyError, TypeError, AttributeError, ValueError):
        raise ValueError("no record")
    return record


def read_records(project: Project) -> None:
    """Every record that shows what the model saw. The others are kept aside with the reason, and their decision counts as unchecked."""
    found, torn = {}, {}
    for file in sorted((project.root / RECORDS).glob("*.json")):
        text = file.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^<{7}", text, M):
            torn[file.stem] = [*(re.sub(CONFLICT, lambda m: m[side], text, flags=S | M) for side in (1, 2)), *sides(project.root, f"{RECORDS}/{file.name}")]
            continue
        try:
            found[file.stem] = as_record(text)
        except ValueError:
            project.damaged[file.stem] = text
            project.doubt[file.stem] = "its record cannot be read"
    page = project.root / PAGE
    first = not any("saw" in r for r in found.values()) and not any('"saw"' in t for texts in torn.values() for t in texts) and not (page.is_file() and "<!-- seal " in page.read_text(encoding="utf-8", errors="replace"))
    for name, texts in torn.items():
        record = one_of(project, name, texts, first)
        if record:
            found[name] = project.settled[name] = record
            project.told.append(f"{RECORDS}/{name}.json: both branches had an answer about these same words. One was kept, and nobody was asked.")
        else:
            project.doubt[name] = "its record has a merge conflict, and neither side is about these words"
    for name, record in found.items():
        if "saw" not in record and first:                    # a project from before there were seals: what it says is taken over once
            record = project.settled[name] = stamped(record)
        if record.get("saw") != saw(record):
            project.dropped[name] = record
            project.doubt[name] = "somebody edited in its record what was compared" if "saw" in record else f"its record has no seal: it was made by hand, or by an older {NAME}"
            continue
        if record.get("said") != said(record):
            project.corrected.add(name)
            if name in project.adrs and record["key"] == project.adrs[name].key:
                project.notes.append(f"The answer about ADR-{project.adrs[name].label} was edited by hand, in {RECORDS}/{name}.json.")
        project.records[name] = record


def one_of(project: Project, name: str, texts: list[str], first: bool) -> dict | None:
    """The record that counts when two branches each have one. The same one on both sides of a merge, whoever merges."""
    good = {}
    for text in texts:
        with contextlib.suppress(ValueError):
            record = as_record(text)
            record = stamped(record) if first and "saw" not in record else record
            if name in project.adrs and record["key"] == project.adrs[name].key and record.get("saw") == saw(record):
                good[json.dumps(record, sort_keys=True)] = record
    edited = [r for r in good.values() if r.get("said") != said(r)]
    if len(edited) > 1:
        raise ValueError(f"{RECORDS}/{name}.json was corrected by hand in both branches, in two ways. Keep one of them in that file; nothing was changed")
    # What a person corrected comes first, then the one that met the most decisions, then the one that found the most.
    return max([edited[0]] if edited else good.values(), key=lambda r: (len(r["seen"].split()), len(r["changes"]) + bool(r.get("after")), json.dumps(r, sort_keys=True)), default=None)


def record_text(record: dict) -> str:
    """A record as its file has it."""
    return json.dumps(record, indent=1, ensure_ascii=False) + "\n"


def written_in(record: dict) -> bool:
    """Did somebody write more into it than an answer?"""
    return bool(set(record) - FIELDS)


def tidy(project: Project) -> None:
    """Rename the record of a decision that has another name now, remove that of one that is gone, and write what was settled."""
    folder = project.root / RECORDS
    for name, heir in project.moved.items():
        if heir:
            (folder / f"{name}.json").rename(folder / f"{heir}.json")
        else:
            (folder / f"{name}.json").unlink()
    for name, record in project.settled.items():
        name = project.moved.get(name, name)
        if name:
            write(folder / f"{name}.json", record_text(record))
    project.moved = {}


@dataclass
class State:
    """What is left of a decision after some later one."""

    key: str                                                 # stands for the words, so that a record can say what it was compared with
    rest: str | None                                         # None: all of it. "": nothing
    line: str
    by: tuple = ()                                           # the names of those that changed it so far
    order: tuple = (0, "")                                   # of the last one
    sets: dict = field(default_factory=dict)                 # its settings that hold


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
    odd: list = field(default_factory=list)                  # (later, older, setting): where the values say one thing and the model another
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
    if adr.sets:
        line = "; ".join([settings.line(adr.sets), *settings.words(adr)[:1]])
    return line if len(line) <= 220 else line[:220].rsplit(" ", 1)[0] + " …"


def view(project: Project) -> View:
    """Apply every change that counts, in order. A change finds its decision by the words it was compared with, so one that was reworded is whole again."""
    seen, found = View(), []
    for name, adr in reversed(project.adrs.items()):         # from the newest, because a late one was compared with newer ones
        if adr.status not in ("accepted", "ended"):
            continue
        record = project.records.get(name, {}) if project.fresh(name) else {}
        chain = seen.chains[name] = [State(adr.key, None, own_line(adr) if adr.sets and not settings.words(adr) else record.get("line") or own_line(adr), sets=adr.sets)]
        later = [n for n in project.later(name) if n in seen.chains]
        after = record.get("after")

        def change(edit: dict | None, by: list, order: tuple, other: Adr | None = None) -> None:
            """Add what one change leaves. No edit: the model found none or was not asked, and the settings differ all the same."""
            rest, line, sets = (edit["rest"], edit["line"], {}) if edit else (None, "", {})
            if chain[-1].sets:
                was = chain[-1]
                rest, line, sets, odd = settings.left(adr, was, edit, other)
                seen.odd += [(by[-1], name, k) for k in odd]
                if sets == was.sets and rest == (settings.spoken(was.sets) if was.rest is None and not settings.words(adr) else was.rest):
                    return                                   # the same values again
            chain.append(State(short_hash(f"{adr.title}\nleft: {rest}"), rest, line or rest[:220], tuple(dict.fromkeys([*chain[-1].by, *by])), order, sets))
            if edit and edit["open"]:
                found.append(Question(edit["open"], by[-1], name))

        def came_late() -> None:
            """The newer decisions that a late one was compared with, all at once."""
            by = [next((n for n in later if seen.knows(n, key)), None) for key in after["by"]] if after else []
            if by and all(by) and after["was"] == chain[-1].key:
                change(after, by, adr.order)

        came_late()
        for n in later:
            other, done = project.adrs[n], False
            for edit in project.records[n]["changes"] if project.counts(n) else []:
                if not seen.knows(name, edit["was"]) or chain[-1].rest == "":
                    continue
                if edit["was"] == chain[-1].key or not edit["rest"]:
                    change(edit, [n], other.order, other)
                    done = True
                    came_late()
                else:                                        # another change came in between, as when two branches meet
                    seen.stale.setdefault(n, []).append(name)
            if not done and settings.clash(chain[-1].sets, other.sets):
                change(None, [n], other.order, other)
                came_late()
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
