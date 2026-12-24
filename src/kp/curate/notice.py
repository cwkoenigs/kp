"""Step 2, notice: find the decisions that nobody compared yet, and ask the model once about each. The answer becomes its record."""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, replace

from .. import model
from .adr import I, Adr
from .gather import RECORDS, Project, State, View, names, record_text, still_open, view, write
from .seal import stamped

RULES = """A decision fails when someone could not follow it exactly as it is worded while the new decision holds:
- another answer: the new decision settles the same thing in another way.
- an exception: for some people, times, places, amounts or things the decision is now false. A decision that names no limit covers every case and the whole year, so an exception to it makes it fail.
- a knock-on: the decision uses or names something that the new decision takes away, moves, renames or makes impossible. Then ask the same about the decisions that rest on this one.
Compare what people or the system would really do under each, not the words: a decision and the decision that breaks it often share no word.
A decision does not fail when the new decision can simply be followed beside it: it adds something, speaks of another group, step or thing, sets a detail or a target inside what the decision allows, or says the same again.
Nor does it fail over what neither file speaks of: a delay or a rare case that you had to work out yourself, or a detail you would like to see settled."""

TASK = """# What to do

The new decision is agreed, and it wins over every older one. The file does not say what it changes. Go through every decision that stands, one by one, and name each that fails.
{rules}

For each one that fails:
- how: "whole" when nothing of the old file still holds, "part" when something does.
- rest: everything in the old file that still holds, in full sentences that say where each holds, with its numbers, names and conditions. It comes from the old file only: do not put the new answer in it. "" when nothing is left.
- line: the rest in one line, as described below. "" when nothing is left.
- open: when the old file settled something that now neither it nor the new one settles, the question somebody must answer. "" when there is none.
"answered": the open questions above that the new decision answers, such as "Q1".
"line": the new decision in one line of at most 25 words that says what is decided, with its main number or limit, so that somebody who looks for the subject finds it. When the title says which part of the project it is about, begin with that name. Add nothing.{late}
{form}"""
FORM = '{"changes": [{"old": 1, "how": "part", "rest": "", "line": "", "open": ""}], "answered": [], "line": ""}'
LATE = """
"after": the new decision came in late, and each decision under "Decided after the new one" wins over it. When one of them makes the new decision fail, by the same rules: "by" has the numbers of those that do, and how, rest, line and open say what they leave of the new decision. null when they leave all of it."""
LATE_FORM = FORM[:-1] + ', "after": {"by": [9], "how": "part", "rest": "", "line": "", "open": ""}}'


def covers(project: Project, seen: View, name: str, other: str) -> bool:
    """Was `other` in the question when `name` was checked?"""
    return project.fresh(name) and any(seen.knows(other, key) for key in project.records[name]["seen"].split())


def to_check(project: Project, seen: View) -> dict:
    """The decisions that need a request, with the reason. After these, every two that stand have been compared."""
    out = {n: project.doubt.get(n, "it is new or was reworded") for n, a in project.adrs.items() if a.status == "accepted" and not project.fresh(n)}
    for n, olds in seen.stale.items():
        if project.adrs[n].status == "accepted":
            out.setdefault(n, f"what it leaves of {names(project, olds)} was worked out before another change")
    stand = [n for n, a in project.adrs.items() if a.status == "accepted" and n not in out and seen.now(n).rest != ""]
    was = {n: {s.key for s in seen.chains[n]} for n in stand}
    met = {n: set(project.records[n]["seen"].split()) for n in stand}
    apart = {(a, b) for i, a in enumerate(stand) for b in stand[i + 1:] if met[b].isdisjoint(was[a]) and met[a].isdisjoint(was[b])}
    while apart:                                             # the one that settles the most pairs first, else the later one
        many = Counter(n for pair in apart for n in pair)
        best = max(many, key=lambda n: (many[n], project.adrs[n].order))
        others = [a if b == best else b for a, b in apart if best in (a, b)]
        out[best] = f"it was never compared with {names(project, others)}"
        apart = {pair for pair in apart if best not in pair}
    return dict(sorted(out.items(), key=lambda item: project.adrs[item[0]].order))


def shown(adr: Adr, state: State) -> str:
    """A decision as the model sees it: whole, or what is left of it."""
    return f"### {adr.label} {adr.title}\n" + (adr.body if state.rest is None else f"what is left of it: {state.rest}")


def question(project: Project, name: str, older: dict, newer: dict, asked: list, mine: State) -> str:
    """The decisions that stand, the open questions, the new decision, and what to do."""
    adr = project.adrs[name]
    new = f"### {adr.label} {adr.title}\n{adr.body}" + (f"\nIts status says: {adr.claims}" if adr.claims else "")
    if newer and mine.rest is not None:
        new += f"\nLater decisions left only this of it: {mine.rest}"
    return "\n\n".join(filter(None, [
        "# Every decision that stands", *(shown(project.adrs[n], state) for n, state in older.items()),
        "# Questions still open\n\n" + "\n".join(f"Q{i}: {q.text}" for i, q in enumerate(asked, 1)) if asked else "",
        "# The new decision", new,
        *(["# Decided after the new one", *(shown(project.adrs[n], state) for n, state in newer.items())] if newer else []),
        TASK.format(rules=RULES, late=LATE if newer else "", form=LATE_FORM if newer else FORM)]))


def one_line(text: object) -> str:
    """An answer's text on one line; "-" and "none" are empty."""
    if text is not None and not isinstance(text, str):
        raise ValueError(f"a text was expected, not {text!r}")
    text = " ".join((text or "").replace("<!--", "").replace("-->", "").split())
    return "" if re.fullmatch(r"[\W_]*(none|nothing|n/?a|null)?[\W_]*", text, I) else text


def understood(project: Project, text: str, older: dict, newer: dict, asked: list, mine: State) -> dict:
    """The answer as a record. Anything that cannot be read, or that names what was not shown, is an error: then nothing is kept."""
    got = json.loads(text[text.index("{"):text.rindex("}") + 1])

    def find(said: object, among: dict) -> str:
        """The decision that the model means with 1, "001", "ADR-001" or a whole name."""
        words = re.sub(r"^ADR[-_ ]*", "", str(said).strip(), flags=I)
        found = [n for n in among if words == project.adrs[n].label or words.isdigit() and project.adrs[n].label.isdigit() and int(words) == int(project.adrs[n].label)]
        if not found:
            raise ValueError(f"it names a decision that was not shown: {said!r}")
        return found[0]

    def left(edit: dict, was: State) -> dict:
        """What one change leaves."""
        if edit.get("how") not in ("whole", "part"):
            raise ValueError(f"it does not say whether all or part is changed: {edit!r}")
        rest = one_line(edit["rest"])                        # what holds is never thrown away, whatever "how" says
        return {"was": was.key, "rest": rest, "line": one_line(edit.get("line")) if rest else "", "open": one_line(edit.get("open"))}

    changes = {}
    for edit in got["changes"]:
        old = find(edit["old"], older)
        if old in changes:
            raise ValueError(f"it names ADR-{project.adrs[old].label} twice")
        changes[old] = {"old": project.adrs[old].label, **left(edit, older[old])}
    after = got.get("after") if newer else None
    if after and after["by"]:
        after = {"by": [newer[find(by, newer)].key for by in after["by"]], **left(after, mine)}
    answered = [int(re.sub(r"\D", "", str(q)) or 0) for q in got.get("answered") or []]
    return {"line": one_line(got["line"]), "changes": list(changes.values()), "after": after or None,
            "answered": [asked[i - 1].key for i in answered if 0 < i <= len(asked)], "seen": " ".join(sorted({s.key for s in [*older.values(), *newer.values()]}))}


@dataclass
class Request:
    """What the model is shown about one decision. It is worked out before anything is sent."""

    prompt: str
    older: dict                                              # name -> the State that was shown
    newer: dict
    asked: list                                              # the open questions
    mine: State


def prepare(project: Project, name: str) -> Request:
    """The one request about a decision: everything that stands, and what it could change or answer."""
    adr = project.adrs[name]
    if project.fresh(name):                                  # asked anew
        project = replace(project, records={**project.records, name: {**project.records[name], "after": None}})
    seen = view(project)
    mine = seen.now(name)
    stand = [n for n, a in project.adrs.items() if a.status == "accepted" and n != name]
    older = {n: seen.before(n, adr.order) for n in stand if project.adrs[n].order < adr.order}
    older = {n: s for n, s in older.items() if s.rest != ""}
    # A newer one that was not checked itself will meet this one then.
    newer = {n: seen.now(n) for n in stand if project.adrs[n].order > adr.order and mine.rest != "" and seen.now(n).rest != ""
             and project.fresh(n) and not covers(project, seen, n, name)}
    asked = [q for q in still_open(project, seen, without=name) if q.by != name]
    return Request(question(project, name, older, newer, asked, mine), older, newer, asked, mine)


class Unchecked(ValueError):
    """A decision could not be checked. What was sent may have cost something all the same."""

    def __init__(self, words: str, costs: list, refused: bool = False) -> None:
        super().__init__(words)
        self.costs, self.refused = costs, refused            # refused: no other request would be answered either


def check(project: Project, name: str) -> tuple[dict, list]:
    """Ask about one decision, and once more when the answer cannot be used. Gives its record and what each request cost."""
    adr, request, costs = project.adrs[name], prepare(project, name), []
    failed = f"ADR-{adr.label} was not checked, and nothing was marked. "
    while True:
        costs.append({})
        try:
            text, costs[-1] = model.ask(request.prompt)
            return {"key": adr.key, **understood(project, text, request.older, request.newer, request.asked, request.mine)}, costs
        except model.Refused as bad:                         # no answer now, and none for the others
            raise Unchecked(f"{failed}{bad}", costs[:-1], refused=True)
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as bad:
            if len(costs) == 2:
                raise Unchecked(f"{failed}The answer could not be used, twice: {bad}", costs)


def keep(project: Project, name: str, record: dict) -> None:
    """Write the record of one decision."""
    write(project.root / RECORDS / f"{name}.json", record_text(stamped(record)))
