"""Keep what a project says about its decisions (ADRs) true.

    curate [PROJECT]              mark and list. When a decision is new or reworded, say what asking the model takes, and ask for a yes
    curate [PROJECT] --yes        the same without asking first: one request for each, and a second when an answer cannot be used
    curate [PROJECT] --dry-run    say how many requests that takes and about what they cost. Sends and changes nothing
    curate [PROJECT] --check      name what is unchecked or out of date. Asks and changes nothing. Exit 1 when there is something
    curate --pushed               the same check for every commit of a push, read from the lines that Git gives a pre-push hook
    curate [PROJECT] --rebuild    mark and list again from what is known, such as after a merge. Asks nothing
    curate [PROJECT] --only docs/adr/008-pay-later.md     ask about this decision alone
    --json                        print the result as one line of JSON

docs/now/008-pay-later.json   what the model answered about ADR-008: the only thing that is kept
docs/adr/001-pay.md           gets a marked block under its title when a later decision replaced or changed it
docs/now.md                   one line for each decision that holds, and a list of what is not decided

The model only answers questions. The marks and the page follow from the ADR files and docs/now/, so they can
always be made again, and a change that no longer counts takes its marks with it. To correct a wrong mark,
edit or delete its entry in docs/now/ and rebuild.

Exit 0 when everything is checked, 1 when something is not, 2 when it could not tell: a request failed or a file needs a person first.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import sys
from collections import Counter
from pathlib import Path

from .. import model
from .gather import RECORDS, Project, load, same, tidy, view, write
from .list import PAGE, page
from .mark import marked
from .notice import Unchecked, check, keep, prepare, to_check
from .pushed import outgoing, tree

# About what a request takes with claude and opus: measured on 564 requests, dollars as claude reported them in December 2026.
BASE_TOKENS, CHARS_PER_TOKEN, ANSWER_TOKENS = 844, 3.12, 296
DOLLARS_IN, DOLLARS_OUT = 8 / 1e6, 20 / 1e6


# --------------------------------------------------------------------------- the four steps


@contextlib.contextmanager
def alone(root: Path):
    """Two runs at once write one after the other."""
    handle = os.open(root, os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        os.close(handle)


def rebuild(root: Path) -> Project:
    """Gather, mark and list, without noticing anything new. No request."""
    with alone(root):
        project = load(root)
        tidy(project)
        for file, text in due_files(project).items():
            write(file, text)
    return project


def due_files(project: Project) -> dict:
    """The files that do not say what they should, with what they should say."""
    seen = view(project)
    should = {**marked(project, seen), project.root / PAGE: page(project, seen)}
    return {file: text for file, text in should.items() if not same(file, text)}


def notice(root: Path, project: Project, name: str) -> tuple[Project, list]:
    """Have one decision checked, keep the answer, and rebuild. Gives the project as it is then, and what each request cost."""
    record, costs = check(project, name)
    with alone(root):
        keep(project, name, record)
    return rebuild(root), costs


# --------------------------------------------------------------------------- before and after


def estimate(project: Project, due: dict) -> dict:
    """How many requests are due, and about what they take. Counted from the very text that would be sent."""
    tokens = sum(BASE_TOKENS + len(prepare(project, n).prompt) / CHARS_PER_TOKEN for n in due)
    known = model.AGENT == "claude" and model.MODEL == "opus"
    return {"requests": len(due), "tokens": round(tokens), "dollars": round(tokens * DOLLARS_IN + len(due) * ANSWER_TOKENS * DOLLARS_OUT, 2) if known else None}


def in_words(about: dict) -> str:
    """12 requests, about 30,000 tokens, about $0.31."""
    many = f"{about['requests']} request" + ("" if about["requests"] == 1 else "s")
    return f"{many}, about {about['tokens']:,} tokens" + (f", about ${about['dollars']:.2f}" if about["dollars"] is not None else f" (no price known for {model.AGENT} {model.MODEL}".rstrip() + ")")


def total(costs: list[dict]) -> dict:
    """What all requests of a run took together. A sum of what is known; "incomplete" when an answer did not say, and None when none did."""
    out: dict = {"requests": len(costs)}
    for what in ("in", "out", "dollars"):
        known = [c[what] for c in costs if c.get(what) is not None]
        out[what] = round(sum(known), 6) if known or not costs else None
    out["incomplete"] = any(c.get(what) is None for c in costs for what in ("in", "out", "dollars"))
    return out


def spent(cost: dict) -> str:
    """Used 2 requests, 204 tokens, $0.10."""
    many = f"Used {cost['requests']} request" + ("" if cost["requests"] == 1 else "s")
    parts = [f"{(cost['in'] or 0) + (cost['out'] or 0):,} tokens"] if cost["in"] is not None or cost["out"] is not None else []
    parts += [f"${cost['dollars']:.2f}"] if cost["dollars"] is not None else []
    if not parts:
        return f"{many}. What they took is not known."
    return ", ".join([many, *parts]) + (", and more: not every answer said what it took." if cost["incomplete"] else ".")


def result(project: Project, name: str) -> list[dict]:
    """What one decision changed, for the person or program that ran this."""
    seen, out = view(project), []
    for k, chain in seen.chains.items():
        for was, state in zip(chain, chain[1:]):
            if project.adrs[k].status == "accepted" and name in state.by and name not in was.by:
                out.append({"old": project.adrs[k].order[0], "file": project.adrs[k].file.name, "whole": state.rest == "", "now": state.rest, "again": bool(was.by)})
    return sorted(out, key=lambda c: c["old"])


def agreed(about: dict) -> bool:
    """Ask the person before anything is sent. Nobody there is a no."""
    print(f"This takes {in_words(about)}.", file=sys.stderr)
    if not sys.stdin.isatty():
        print("Nothing was asked. Run it again with --yes to go on.", file=sys.stderr)
        return False
    print("Go on? [y/N] ", end="", file=sys.stderr, flush=True)
    return sys.stdin.readline().strip().lower() in ("y", "yes")


# --------------------------------------------------------------------------- the command


def main() -> int:
    """Read the command line and do what it asks."""
    prog = Path(sys.argv[0]).name                            # with the name of the system in front, when it was started that way
    parser = argparse.ArgumentParser(prog=prog, description=__doc__.replace("\n    curate ", f"\n    {prog} "), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="?", type=Path, default=Path("."))
    way = parser.add_mutually_exclusive_group()
    way.add_argument("--dry-run", action="store_true")
    way.add_argument("--check", action="store_true")
    way.add_argument("--pushed", action="store_true")
    way.add_argument("--rebuild", action="store_true")
    way.add_argument("--only", metavar="ADR")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--json", action="store_true")
    how = parser.parse_args()
    try:
        if how.pushed:
            return pushed()
        root = how.project.resolve()
        if not root.is_dir():
            raise ValueError(f"no such folder: {root}")
        return look(root, how) if how.check or how.dry_run else curate(root, how)
    except (ValueError, OSError) as bad:
        print(bad, file=sys.stderr)
        return 2


def pushed() -> int:
    """--pushed: check what each commit holds that goes out, wherever it comes from. Says only what is wrong."""
    wrong = 0
    for commit, refs in outgoing(sys.stdin.read()).items():
        said = []
        try:
            with tree(commit) as root:
                if root:
                    project = load(root)
                    said = found(project)
        except (ValueError, OSError) as bad:
            said, wrong = [str(bad)], 2
        if said:
            wrong = max(wrong, 1)
            print("\n".join([f"{' and '.join(refs)} at {commit[:8]}:", *(f"  {line}" for line in said)]), file=sys.stderr)
    return wrong


def found(project: Project) -> list[str]:
    """Everything that is unchecked or out of date, one line each."""
    old = [f.relative_to(project.root) for f in due_files(project)] + [f"{RECORDS}/{name}.json" for name in project.moved]
    return [*told_due(project, to_check(project, view(project))), *(f"Out of date: {f}" for f in old)]


def look(root: Path, how: argparse.Namespace) -> int:
    """--check and --dry-run: say what would happen. Writes nothing."""
    project = load(root)
    due = to_check(project, view(project))
    if how.dry_run:
        about = estimate(project, due)
        print(json.dumps({**about, "to_check": [project.adrs[n].file.name for n in due]}) if how.json else "\n".join([*told_due(project, due), f"{in_words(about)}. Nothing was sent."]))
        return 0
    said = found(project)
    if how.json:
        print(json.dumps({"to_check": [project.adrs[n].file.name for n in due], "out_of_date": [line.partition(": ")[2] for line in said[len(due):]]}))
    else:
        print("\n".join(said) or "Every decision is checked, and every file is up to date.")
    return int(bool(said))


def told_due(project: Project, due: dict) -> list[str]:
    """One line for each decision that nobody compared yet."""
    return [f"To check: {project.adrs[n].file.relative_to(project.root)} ({why})" for n, why in due.items()]


def curate(root: Path, how: argparse.Namespace) -> int:
    """Ask about what is due, one request for each, and bring every file in line."""
    project, failed, costs, told = rebuild(root), [], [], []
    due = to_check(project, view(project))
    stopped = False
    if how.only:
        name = decision(root, project, how.only)
        stopped = name in due and not how.yes and not agreed(estimate(project, {name: due[name]}))
        if name in due and not stopped:
            try:
                project, cost = notice(root, project, name)
                costs += cost
            except Unchecked as bad:
                failed.append(str(bad))
                costs += bad.costs
        elif name not in due and project.adrs[name].status != "accepted":
            print(f"ADR-{project.adrs[name].label} is {project.adrs[name].status}, so it changes nothing now and was not compared.", file=sys.stderr)
        told = result(project, name)
    elif not how.rebuild:
        stopped = bool(due) and not how.yes and not agreed(estimate(project, due))
        left = 0 if stopped else float("inf") if how.yes else len(due)         # never more than was agreed to
        tried: Counter = Counter()
        bad_ones = set()
        while left > 0:                                      # one check can make another due, but never without end
            name = next((n for n in due if tried[n] < 2 and n not in bad_ones), None)
            if not name:
                break
            tried[name] += 1
            left -= 1
            try:
                project, cost = notice(root, project, name)
                costs += cost
            except Unchecked as bad:
                failed.append(str(bad))
                costs += bad.costs
                bad_ones.add(name)
                if bad.refused:
                    break
                continue
            due = to_check(project, view(project))
            told += [c for c in result(project, name) if c not in told]
    due = to_check(project, view(project))
    wrong = 2 if failed else int(bool(stopped or due and not (how.rebuild or how.only)))
    for line in failed:
        print(line, file=sys.stderr)
    if how.json:
        print(json.dumps({"changes": told, "to_check": [project.adrs[n].file.name for n in due], "cost": total(costs)}, ensure_ascii=False))
        return wrong
    for c in told:
        print(f"{c['file']}: " + ("replaced" if c["whole"] else f"changed in part. Still holds: {c['now']}"))
    if not (told or wrong or how.rebuild):
        print("No older decision is changed.")
    if costs:
        print(spent(total(costs)))
    print("\n".join([*told_due(project, due), f"{PAGE} is written" + (f", but {len(due)} still to check." if due else ".")]))
    return wrong


def decision(root: Path, project: Project, said: str) -> str:
    """The name of the decision in this file."""
    file = next((f for f in ((root / said).resolve(), Path(said).resolve()) if f.exists()), None)
    name = next((n for n, a in project.adrs.items() if file and a.file.resolve() == file), None)
    if not name:
        raise ValueError(f"{said} is no decision in {project.folder}")
    return name
