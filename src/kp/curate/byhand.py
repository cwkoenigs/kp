"""What somebody wrote by hand in a file that this program makes. It is shown and kept, never dropped without a word."""

from __future__ import annotations

import contextlib
import json
import re
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

from .. import NAME
from .adr import blocks
from .gather import HISTORY, PAGE, RECORDS, Project, as_record, load, next_number, view, write, written_in
from .history import history
from .list import page
from .mark import marked
from .notice import to_check
from .past import commits, sides
from .pushed import tree
from .seal import FIELDS, SEAL, intact, seal

ASIDE = "docs/set-aside.md"
HEAD = f"""# Set aside

Somebody wrote this by hand in files that {NAME} makes again and again. Nothing reads it here. Move what is true to a decision in the folder of the ADRs, then delete this file.
"""
OURS = rf"{SEAL}|<{{7}}.*|\|{{7}}.*|={{7}}|>{{7}}.*|# What is decided now|# Every decision so far|What holds today is in now\.md\. .*|\| No\. \|.*|## (?:Architecture|Choices|No kind given: \d+|Not decided|Only proposed, not agreed|To look at)|One line for each decision that holds\. .*"


def should(project: Project) -> dict[Path, str]:
    """Every file that follows from the decisions and the records, as it should be."""
    seen = view(project)
    return {**marked(project, seen), project.root / PAGE: page(project, seen), project.root / HISTORY: history(project, seen)}


def could_be(project: Project) -> list[dict[Path, str]]:
    """The files as they should be, and as an older version of this program would have them, which counts records without a seal."""
    return [should(project)] + ([should(replace(project, records={**project.records, **project.dropped}))] if project.dropped else [])


def lines_in(texts: list[str]) -> list[str]:
    """The lines with words, without those that are the same in every project."""
    return [line.strip() for text in texts for line in text.splitlines() if re.search(r"\w", line) and not re.fullmatch(OURS, line.strip())]


def ours_in(file: Path, text: str) -> list[str]:
    """What this program wrote in a file, line by line."""
    return lines_in([text] if file.suffix == ".md" and file.parent.name == "docs" else ["\n".join(b) for b in blocks(text)])


def strange(file: Path, text: str) -> list[str]:
    """The same for what does not fit its seal."""
    if file.parent.name == "docs":
        return [] if intact(text) else lines_in([text])
    return [line for block in blocks(text) if not block or block[-1] != seal("\n".join(block[:-1])) for line in lines_in(["\n".join(block)])]


def once_written(project: Project, files: list[Path]) -> dict[Path, set]:
    """The lines that this program wrote in these files before, as far as Git knows."""
    root, known = project.root, defaultdict(set)
    for file in files:                                       # each side of a merge that is going on
        for text in sides(root, file.relative_to(root).as_posix()):
            if not strange(file, text):
                known[file] |= set(ours_in(file, text))
    for commit in commits(root, "docs", "doc"):
        with contextlib.suppress(ValueError, OSError), tree(commit, root) as old:
            if not old:
                continue
            then = could_be(load(old))
            for file in files:
                was = old / file.relative_to(root)
                text = was.read_bytes().decode("utf-8", "surrogateescape") if was.is_file() else ""
                known[file] |= {line for one in then for line in ours_in(file, one.get(was, ""))} | (set() if strange(file, text) else set(ours_in(file, text)))
    return known


def added(record: dict) -> list[str]:
    """What somebody put in a record, or else the answer that they changed."""
    return [f"{k}: {json.dumps(record[k], ensure_ascii=False)}" for k in ([k for k in record if k not in FIELDS] or ("line", "changes", "after", "answered"))]


def by_hand(project: Project) -> dict[Path, list[str]]:
    """File -> the lines that a person or an agent wrote in it, and that would be gone when it is made again."""
    out, ways = {}, could_be(project)
    for file in ways[0]:
        if file.is_file():
            is_now = file.read_bytes().decode("utf-8", "surrogateescape")
            new = {line for one in ways for line in ours_in(file, one[file])}
            out[file] = [line for line in dict.fromkeys(strange(file, is_now)) if line not in new]
    out = {file: lines for file, lines in out.items() if lines}
    known = once_written(project, list(out)) if out else {}
    out = {file: [line for line in lines if line not in known[file]] for file, lines in out.items()}
    due, folder = to_check(project, view(project)), project.root / RECORDS
    for name, text in project.damaged.items():               # one that belongs to no decision is nobody's business here
        if name not in project.adrs:
            continue
        file = folder / f"{name}.json"
        before = {line for old in sides(project.root, f"{RECORDS}/{file.name}") for line in lines_in([old])}
        out[file] = [line for line in lines_in([text]) if line not in before]
    for name, record in {**project.records, **project.dropped}.items():       # it is about to be replaced by a new answer
        if name in due and name in project.adrs and (written_in(record) or name in project.corrected):
            out[folder / f"{name}.json"] = added(record) if (folder / f"{name}.json").is_file() else []
    for name, heir in project.moved.items():                 # or its decision is gone
        file = folder / f"{name}.json"
        if not heir:
            text = file.read_text(encoding="utf-8", errors="replace")
            with contextlib.suppress(ValueError):
                record = as_record(text)
                if written_in(record) or name in project.corrected:
                    out[file] = added(record)
    return {file: lines for file, lines in out.items() if lines}


def told(project: Project, found: dict[Path, list[str]]) -> str:
    """What would be lost, where it belongs, and how to go on."""
    number, folder = next_number(project), project.folder.relative_to(project.root)
    return "\n".join([
        f"Nothing was changed. Somebody wrote by hand in a file that {NAME} makes, and this would be lost:",
        *(line for file, lines in found.items() for line in (f"  {file.relative_to(project.root)}", *(f"    {one}" for one in lines))),
        f"If it is a decision, write it in {folder}/{number:03d}-a-short-title.md. If it says that an older decision changed, that is a new decision too.",
        f"Then run {NAME} curate --set-aside: it moves these lines to {ASIDE}, where nothing is lost, and goes on."])


def set_aside(project: Project, found: dict[Path, list[str]]) -> None:
    """Keep the lines in a file of their own. A record that somebody wrote in goes with them, so its decision is checked again."""
    file = project.root / ASIDE
    text = file.read_text(encoding="utf-8") if file.is_file() else HEAD
    for source, lines in found.items():
        part = f"\n## {source.relative_to(project.root)}\n\n" + "\n".join(f"    {line}" for line in lines) + "\n"
        text += "" if part in text else part
    write(file, text)
    for source in found:
        if source.suffix == ".json":
            source.unlink()
