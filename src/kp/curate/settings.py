"""Small choices as data: "sets:" in the header of a decision, with one name and value on each line.

A later decision that gives a name another value takes over that name alone. That is decided here, and not by the model,
which only sees the settings as sentences and still looks for clashes that no name shows.

    settings [PROJECT]            every name that is set now, its value and the decision that set it. Asks no model and changes nothing
    --json                        the same, as one line of JSON
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from .. import NAME

HOW = "Write one on each line below sets:, as in \"  tables: pandas\", with a flat name in lower case (a-z, 0-9 and -) and a plain value"
WHY = r"\b(why|reasons?|rationale|header|options?|alternatives?|considered|pros|references?|links?|more info\w*|context|problem|background|drivers?|history|notes?)\b"


def read(front: str, file: object) -> dict[str, str]:
    """The settings in a header. ValueError when one is no flat name with a plain value."""
    found = re.search(r"^sets[ \t]*:([^\r\n]*)((?:\r?\n(?:[ \t][^\r\n]*|[ \t]*))*)", front, re.M)
    if not found:
        return {}
    wrong = lambda what: ValueError(f"{file}: {what}. {HOW}. Nothing was changed")
    if re.sub(r"(?:^|\s)#.*", "", found[1]).strip():
        raise wrong(f"its sets are on one line, \"{found[1].strip()[:60]}\"")
    out: dict[str, str] = {}
    lines = [line for line in found[2].splitlines() if line.strip() and not line.lstrip().startswith("#")]
    for line in lines:
        parts = re.fullmatch(r"([ \t]+)([^:]*?)[ \t]*:(?:[ \t]+(.*?))?[ \t]*", line)
        if not parts or parts[1] != re.match(r"[ \t]+", lines[0]).group() or not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", parts[2]):
            raise wrong(f"\"{line.strip()[:60]}\" is no setting")
        value = parts[3] or ""
        quoted = re.fullmatch(r"([\"'])(.*)\1(?:\s+#.*)?", value)
        value = " ".join((quoted[2] if quoted else re.sub(r"(?:^|\s)#.*", "", value)).split())
        if not re.search(r"\w", value) or "<!--" in value or not quoted and (re.match(r"[\[{|>&*!%@`\"']", value) or ": " in value):
            raise wrong(f"the value of {parts[2]} is empty or not plain")
        if parts[2] in out:
            raise wrong(f"it sets {parts[2]} twice")
        out[parts[2]] = value
    return out


def sentence(name: str, value: str) -> str:
    """One setting as the model reads it."""
    return f"The setting {name} is {value}."


def spoken(sets: dict) -> str:
    """All of them as sentences."""
    return " ".join(sentence(k, v) for k, v in sets.items())


def line(sets: dict) -> str:
    """All of them as docs/now.md has them."""
    return ", ".join(f"{k} = {v}" for k, v in sets.items())


def alike(one: str, other: str) -> bool:
    """Is it the same value?"""
    return one.casefold() == other.casefold()


def words(adr) -> list[str]:
    """What a decision with settings decides besides them."""
    spoken_ones = {sentence(k, v) for k, v in adr.sets.items()}
    return [s for part, s in adr.said if s not in spoken_ones and not re.search(WHY, part)]


def clash(sets: dict, other: dict) -> list[str]:
    """The names to which the other one gives another value."""
    return [k for k in sets if k in other and not alike(sets[k], other[k])]


def in_text(value: str, text: str) -> bool:
    """Does a text name this value?"""
    return bool(re.search(rf"(?<!\w){re.escape(value)}(?!\w)", text, re.I))


def left(adr, state, edit: dict | None, other) -> tuple[str | None, str, dict, list[str]]:
    """What a later decision leaves of one with settings: the text, its line, the settings, and the names on which the model saw it otherwise.

    On a name that both set, the values decide. On everything else the model does, when it was asked."""
    theirs = other.sets if other else {}
    said = [k for k in state.sets if edit is None or in_text(state.sets[k], edit["rest"])]
    sets = {k: v for k, v in state.sets.items() if (alike(v, theirs[k]) if k in theirs else k in said)}
    odd = [k for k in state.sets if k in theirs and (k in sets) != (k in said)]
    both_data = not words(adr) and state.rest in (None, spoken(state.sets)) and bool(set(theirs) & set(state.sets)) and not words(other)
    if edit and not odd and not both_data:
        return edit["rest"], edit["line"], sets, odd
    if not words(adr) and state.rest in (None, spoken(state.sets)):
        return spoken(sets), line(sets), sets, odd
    text = [edit["rest"]] if edit else [state.rest] if state.rest is not None else words(adr)
    base = [s for one in text for s in re.split(r"(?<=[.!?])\s+(?=[A-Z`\"'])", one) if s]         # also after "3.12.", so that no more goes than has to
    gone = [v for k, v in state.sets.items() if k not in sets]
    rest = [s for s in base if not any(in_text(v, s) for v in gone)]
    missing = {k: v for k, v in sets.items() if not any(in_text(v, s) and in_text(k.split("-")[0], s) for s in rest)}
    others = [s for s in rest if s not in {sentence(k, v) for k, v in sets.items()}]
    return " ".join([*([spoken(missing)] if missing else []), *rest]), "; ".join(filter(None, [line(sets), others[0][:200] if others else ""])), sets, odd


def in_use(project, seen) -> list[dict]:
    """Every name that is set now, by name."""
    return sorted(({"name": k, "value": v, "decision": a.file.name, "label": a.label} for n, a in project.adrs.items() if a.status == "accepted" and seen.now(n).rest != "" for k, v in seen.now(n).sets.items()),
                  key=lambda s: (s["name"], s["label"]))


def new_names(project, due: dict) -> list[str]:
    """One line for each name that a decision uses first, while it is new."""
    out, used = [], set()
    for n, a in project.adrs.items():
        if a.status in ("accepted", "ended"):
            out += [f"New name in ADR-{a.label}: {k}. The names in use: {NAME} settings" for k in a.sets if n in due and k not in used]
            used |= set(a.sets)
    return out


def main() -> int:
    """Read the command line and list the settings."""
    from .gather import load, view
    prog = Path(sys.argv[0]).name
    parser = argparse.ArgumentParser(prog=prog, description=__doc__.replace("\n    settings ", f"\n    {prog} "), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="?", type=Path, default=Path("."))
    parser.add_argument("--json", action="store_true")
    how = parser.parse_args()
    try:
        project = load(how.project.resolve())
    except (ValueError, OSError) as bad:
        print(bad, file=sys.stderr)
        return 2
    some = in_use(project, view(project))
    if how.json:
        print(json.dumps(some, ensure_ascii=False))
    else:
        wide = max((len(s["name"]) for s in some), default=0)
        print("\n".join(f"{s['name']:{wide}}  {s['value']}  (ADR-{s['label']})" for s in some) or "No decision sets a name.")
    return 0
