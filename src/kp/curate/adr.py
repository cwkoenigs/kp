"""One decision file: read it whatever its style, and put a block of lines under its title without touching the rest."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import settings

I, M, S = re.IGNORECASE, re.MULTILINE, re.DOTALL
STATES = {"ended": r"super[sc]eded|replaced|obsolete|deprecated|retired",                       # held once: what it changed stays changed
          "rejected": r"rejected|withdrawn|abandoned|declined|cancell?ed|dropped",
          "proposed": r"proposed|proposal|draft|pending|rfc|(?:under|in) (?:review|discussion)",
          "accepted": r"accepted|approved|active|decided|adopted|implemented|done|agreed|ratified|final"}
ANY = "|".join(STATES.values())
DAY = r"\d{4}-\d\d-\d\d"
KINDS = {"architecture": "Architecture", "choice": "Choices"}   # as a file says it, and as the page heads it
PAD = r"(?:[^\w\r\n]|_)*"                                    # marks around a word, on the same line
FILE = r"(?:\[(?![ x]\])|ADR|#\d|\d+\b(?!-\d))"
CLAIM = rf"\b(?:super[sc]edes|replaces|amends)\b[^\n]*(?:\n\s*(?:[-*+]\s+)?{FILE}[^\n]*)*"
FENCE = r"^[ \t]*(```|~~~).*?^[ \t]*\1"
FRONT = r"\A---[ \t]*\r?\n.*?^---[ \t]*\r?$"
OPEN, CLOSE = "<!-- now: made from docs/now, do not edit -->", "<!-- /now -->"
BLOCK = rf"\r?\n{re.escape(OPEN)}.*?{re.escape(CLOSE)}\r?\n"
CONFLICT = r"^<{7}[^\n]*\n(.*?)(?:^\|{7}[^\n]*\n.*?)?^={7}[^\n]*\n(.*?)^>{7}[^\n]*(?:\n|\Z)"


@dataclass
class Adr:
    """One decision file, without the block that this program writes into it."""

    file: Path
    text: str                                                # the file as its author wrote it
    order: tuple                                             # (number, name): a later one wins
    title: str
    said: list                                               # (section, sentence), without the title and the status
    status: str                                              # accepted, proposed, rejected, ended or unknown
    says_status: str                                         # the words of its status
    claims: str                                              # "Supersedes ADR-001", when the author wrote so
    over: list                                               # the numbers in it
    label: str = ""                                          # "008", or its whole name when two files have that number
    kind: str = ""                                           # architecture or choice, when its header says so
    date: str = ""                                           # when the file says it
    odd: list = field(default_factory=list)                  # what its header says and nobody understands
    sets: dict = field(default_factory=dict)                 # the settings in its header: part of its words, unlike kind, date and changes
    changes: list | None = None                              # the numbers of the older ones that its author says it changes. None: does not say

    @property
    def name(self) -> str:
        """The file name without .md: the name of its record too."""
        return self.file.stem

    @property
    def body(self) -> str:
        """What it says, one sentence on each line."""
        return "\n".join(f"{part}: {s}" for part, s in self.said)

    @property
    def key(self) -> str:
        """Changes when its words do, not when its status, number or marks do."""
        return short_hash(f"{self.title}\n{self.body}")


def short_hash(text: str) -> str:
    """Eight characters that stand for a text."""
    return hashlib.sha256(text.encode("utf-8", "surrogateescape")).hexdigest()[:8]


def blank(pattern: str, text: str) -> str:
    """The same text with spaces where the pattern was, so that every place stays what it is."""
    return re.sub(pattern, lambda m: re.sub(r"[^\r\n]", " ", m.group()), text, flags=I | M | S)


def order_of(name: str) -> tuple | None:
    """Where a file stands: its number, or its date when the name begins with one."""
    found = re.search(rf"{DAY}|\d+", name)
    return (int(found.group().replace("-", "")), name) if found else None


def sentences(text: str) -> list[str]:
    """Sentences, list items, table rows and blocks of code, each on its own."""
    out, code = [], None
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            if code is None:
                code = []
            else:
                out += ["\n".join(code), ""]
                code = None
        elif code is not None:
            code.append(line)
        elif not line.strip():
            out.append("")
        elif re.match(r"\s*([-*+]|\d+[.)]|\||#+)\s", line) or not out or not out[-1]:
            out.append(line.strip())
        else:
            out[-1] += " " + line.strip()
    found = []
    for piece in out + (code or []):
        found += [piece] if "\n" in piece or piece.startswith("|") else re.split(r"(?<=[^\d\W][.!?])\s+(?=[\"'`(*\[]*[^\Wa-z_])", piece)
    return [s.strip() for s in found if re.search(r"\w", s)]


def status_place(text: str) -> tuple[int, int, int] | None:
    """Where the status stands: the start of its heading or line, and from where to where its words go."""
    text = blank(rf"<!--.*?-->|{FENCE}", text)
    front = re.match(FRONT, text, S | M)
    found = front and re.search(r"^status[ \t]*:([^\r\n]*\w[^\r\n]*)", front.group(), I | M)
    if found:
        return (found.start(), *found.span(1))
    label = rf"^(?:\*\*|__)(?!Status|Date|Super|Replace|Amend|Relate|Decider|Author|{ANY})[^*_\r\n]+(?::(?:\*\*|__)|(?:\*\*|__)(?::|[ \t]*\r?$))"
    for head, end in ((rf"^#+{PAD}(?:\d+[.)]?)?{PAD}Status[ \t*_]*(?::|(?=#*[ \t]*\r?$))", rf"^#|{label}"),
                      (r"^Status[ \t]*\r?\n[-=]{3,}[ \t]*\r?$", r"^#|^[^\s|][^\r\n]*\r?\n(?:={3,}|-{3,})[ \t]*\r?$"),
                      (r"^(?:\*\*|__)Status:?(?:\*\*|__):?[ \t]*\r?$", rf"^#|{label}")):
        found = re.search(head, text, I | M)
        if found:
            stop = re.compile(end, I | M).search(text, found.end())
            return found.start(), found.end(), stop.start() if stop else len(text)
    top = re.search(r"^##\s+(?!meta)", text, I | M)          # a line of its own only counts above the first section
    for line in (r"^[ \t>*_+-]*(?:Status[ \t*_]*:|(?:\*\*|__)Status(?:\*\*|__))([^|\r\n]*)", r"^\|[ \t*_]*Status[ \t*_:]*\|([^|\r\n]*)"):
        found = re.compile(line, I | M).search(text, 0, top.start() if top else len(text))
        if found:
            return (found.start(), *found.span(1))
    return None


def state_in(status: str) -> str:
    """The state that the words of a status name. "Superseded by" wins, then the newest dated line, then the first line that begins with a state."""
    if not re.search(r"\w", status):
        return "accepted"                                    # many projects write no status at all
    said = blank(rf"{CLAIM}|~~.*?~~|^[ \t]*[-*][ \t]*\[ \][^\n]*", status)
    if re.search(r"\bsuper[sc]eded\b|\breplaced\s+by\b", said, I):
        return "ended"
    lines = [(re.search(DAY, m.group()), m[1]) for m in re.finditer(rf"^{PAD}(?:{DAY}{PAD})?({ANY})(?![^\W_])[^\r\n]*", said, I | M)]
    if not lines:                                            # "We accepted this in May", but not "Not accepted"
        found = set() if re.search(r"\b(not|never|to be|until)\b", said, I) else {m.lower() for m in re.findall(rf"\b({ANY})\b", said, I)}
        if len(found) != 1:
            return "unknown"
        lines = [(None, found.pop())]
    best = lines[0]
    for line in lines[1:]:
        if line[0] and line[0].group() >= (best[0].group() if best[0] else ""):
            best = line
    return next(state for state, words in STATES.items() if re.fullmatch(words, best[1], I))


def named(front: str) -> tuple[list[int] | None, list[str]]:
    """The numbers in "changes: [6, ADR-008]" or in a list below it, and what is wrong with them."""
    found = re.search(r"^changes[ \t]*:([^\r\n]*(?:\r?\n[ \t]*-[ \t][^\r\n]*)*)", front, I | M)
    if not found:
        return None, []
    given = re.sub(r"(?:^|\s)#.*|^[ \t]*-[ \t]", " ", found[1], flags=M).strip()
    inside = given[1:-1] if re.fullmatch(r"\[[^\[\]]*\]", given) else given
    words = [w for w in re.split(r"[\s,\"']+", inside) if w and w.lower() not in ("none", "null", "~")]
    good = [order_of(w)[0] for w in words if re.fullmatch(rf"(?:ADR[-_]?)?(?:{DAY}|\d+)(?:-[a-z]\S*)?", w, I)]
    return list(dict.fromkeys(good)), [] if len(good) == len(words) else [f"its changes \"{' '.join(given.split())[:60]}\" are no list of numbers such as [6, 8]"]


def facts(text: str) -> tuple[str, str, list[int] | None, list[str]]:
    """The kind, the date and the changes that a file gives, and what is wrong with them. None is part of its words, so adding them asks nobody anything."""
    front, said = re.match(FRONT, text, S | M), {}
    changes, odd = named(front.group()) if front else (None, [])
    for name in ("kind", "date"):
        found = front and re.search(rf"^{name}[ \t]*:([^\r\n]*)", front.group(), I | M)
        said[name] = re.sub(r"(?:^|\s)#.*", "", found[1]).strip(" \t\"'") if found else ""
    kind, day = said["kind"].lower(), said["date"][:10]
    if kind and kind not in KINDS:
        odd.append(f"its kind \"{kind[:40]}\" is neither {' nor '.join(KINDS)}, so it is not sorted")
    if not day:                                              # older styles have a section or a line for it
        found = re.search(rf"^[^\w\n]*Date\b\W*({DAY})\b", blank(rf"<!--.*?-->|{FENCE}|{FRONT}", text), I | M)
        day = found[1] if found else ""
    try:
        day = day and date.fromisoformat(day).isoformat()
    except ValueError:
        odd.append(f"its date \"{day}\" is no day such as 2026-01-31")
        day = ""
    return kind if kind in KINDS else "", day, changes, odd


def numbers_in(claim: str) -> list[int]:
    """The numbers of the files in "Supersedes [ADR-3: Use MySQL 8](003-x.md) and ADR-5 (2026-01-02)"."""
    claim = re.sub(r"\[([^\]]*)\]\(([^)]*)\)", lambda m: f" ADR-{re.search(r'[0-9]+', m[2]).group()} " if re.search(r"\d", m[2]) else m[1], re.sub(DAY, "", claim))
    return [int(k) for run in re.findall(r"(?:ADR[-_ ]*|#)(\d+(?:\s*(?:,|and|&)\s*\d+\b)*)", claim, I) for k in re.findall(r"\d+", run)]


def read_adr(file: Path, text: str) -> Adr:
    """Take a decision file apart: its title, its status and its sentences by section."""
    order = order_of(file.stem)
    place, status, rest = status_place(text), "", text
    front = re.match(FRONT, text, S | M)
    if place and front and place[0] < front.end():           # it is in the header. Does a section say it again?
        other = status_place(blank(FRONT, text))
        words = [re.sub(r"<!--.*?-->", "", text[p[1]:p[2]], flags=S) for p in (place, other) if p]
        if other and state_in(words[0]) != state_in(words[1]):
            raise ValueError(f"{file} has two states: \"{' '.join(words[0].split())[:60]}\" in its header and \"{' '.join(words[1].split())[:60]}\" below. "
                             "Nothing was changed. Keep the one that is right, best in the header, and run this again")
    if place:
        start, a, b = place
        status, rest = re.sub(r"<!--.*?-->", "", text[a:b], flags=S).replace("\r", ""), text[:start] + "\n" + text[b:]
    front = re.match(FRONT, rest, S | M)
    rest = re.sub(r"<!--.*?-->", "", rest[front.end():] if front else rest, flags=S).replace("\r\n", "\n")
    rest = re.sub(FENCE, lambda m: re.sub(r"^(\s*)#", "\\1\0#", m.group(), flags=M), rest, flags=S | M)       # a # in code is no heading
    if not re.search(r"^#+\s.*\b(decision|outcome)", rest, I | M):   # sections written as "**Decision:** ..."
        rest = re.sub(r"^(?:\*\*)?(Context|Decision|Consequences|Rationale|Outcome)(?::\*\*|\*\*:?|:)[ \t]*", r"\n## \1\n\n", rest, flags=I | M)
    rest = re.sub(r"^([^\s|>*+#-][^\n]{0,80})\n(={3,}|-{3,})[ \t]*$", lambda m: ("# " if m[2][0] == "=" else "## ") + m[1], rest, flags=M)
    lines = rest.splitlines()
    top = next((i for i, l in enumerate(lines) if re.match(r"#\s", l)), None)
    named = front and re.search(r"^title[ \t]*:[ \t]*[\"']?(.*\w[^\"'\s]?)", front.group(), I | M)
    title = lines.pop(top) if top is not None else named[1] if named else re.sub(r"^\W*(ADR)?[\W\d]*", "", file.stem, flags=I).replace("-", " ")
    number = rf"ADR[-_ #]*\d+|0*{order[0]}\b|\d+(?=[.:)]\s)" if order else r"(?!)"    # also an old number, after the file got another one
    title = re.sub(rf"^#?\s*(?:{number})?\s*[-–—.:)]*\s*", "", title, flags=I).strip()
    parts = re.split(r"^#{1,2}\s+(.+?)\s*$", "\n".join(lines), flags=M)
    said = [(head.lower() or ("header" if re.match(r"\||\W*[\w ]{2,25}\W?:", s) else "text"), s.replace("\0", ""))
            for head, body in [("", parts[0]), *zip(parts[1::2], parts[2::2])] for s in sentences(body)]
    above = "\n".join([front.group() if front else "", *(s for part, s in said if part in ("header", "text"))])
    claims = [" ".join(m.group().split()) for t in (status, above) for m in re.finditer(CLAIM, t, I)]
    kind, day, changes, odd = facts(text)
    header = re.match(FRONT, text, S | M)
    sets = settings.read(header.group(), file.name) if header else {}
    if sets and kind != "choice":
        raise ValueError(f"{file.name} has sets, and those belong in a decision of the kind choice. Nothing was changed. Say kind: choice, or write it in sentences")
    said = [("decision", settings.sentence(k, v)) for k, v in sets.items()] + said
    return Adr(file, text, order, title, said, state_in(status), " ".join(status.split()), " ".join(claims), [k for c in claims for k in numbers_in(c)], kind=kind, date=day, odd=odd, changes=changes, sets=sets)


def without_block(text: str) -> str:
    """The file as its author wrote it."""
    return re.sub(BLOCK, "", text, flags=S)


def with_block(text: str, lines: list[str]) -> str:
    """The file with a block under its title. Everything else stays byte for byte."""
    if not lines:
        return text
    eol = "\r\n" if "\r\n" in text else "\n"
    quiet = blank(rf"<!--.*?-->|{FENCE}", text)
    front = re.match(rf"{FRONT}\n?", quiet, S | M)
    title = re.compile(r"^#[ \t][^\n]*(?:\n|\Z)|^[^\s#>|*+-][^\n]*\n={3,}[ \t]*\r?(?:\n|\Z)", M).search(quiet, front.end() if front else 0)
    at = title.end() if title else front.end() if front else 0
    return text[:at] + eol + (eol * 2).join([OPEN, *lines, CLOSE]) + eol + text[at:]


def blocks(text: str) -> list[list[str]]:
    """The lines in each of our blocks. In a file that git left in conflict, those of both sides."""
    whole = [re.sub(CONFLICT, lambda m: m[side], text, flags=S | M) for side in (1, 2)] if re.search(r"^<{7}", text, M) else [text]
    return [[line.strip() for line in m.group().splitlines() if line.strip() and line.strip() not in (OPEN, CLOSE)] for one in whole for m in re.finditer(BLOCK, one, S)]


def half_marked(text: str) -> bool:
    """Is there one end of a block without the other? Then nobody can tell its lines from those of the author."""
    return bool(re.search(r"^<!-- /?now\b", blank(FENCE, without_block(text)), M))


def merged(text: str) -> str | None:
    """A file that git left with conflicts, when the two sides differ only in our block. None when people have to settle it."""
    if not re.search(r"^<{7}", text, M):
        return text
    ours, theirs = (without_block(re.sub(CONFLICT, lambda m: m[side], text, flags=S | M)) for side in (1, 2))
    return ours if ours == theirs and not re.search(r"^(<{7}|>{7})", ours, M) else None
