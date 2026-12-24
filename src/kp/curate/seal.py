"""What shows that a file still is as this program wrote it. A seal shows an edit; it is no lock: whoever works at it can make one too."""

from __future__ import annotations

import json
import re

from .. import NAME
from .adr import S, short_hash

FORMAT = 3                                                   # one more when an older program would misread the files. 1 had no seals, 2 no kinds
ABOUT = f"written by {NAME}, do not edit"
SEAL = r"<!-- seal (\d+) ([0-9a-f]{8}) -->"
OUTSIDE = ("about", "saw", "said")                           # what a record says about itself
FIELDS = {*OUTSIDE, "key", "line", "changes", "after", "answered", "seen", "by", "review"}


def seal(text: str) -> str:
    """The line that goes under a text."""
    return f"<!-- seal {FORMAT} {short_hash(text)} -->"


def sealed(text: str) -> str:
    """A page with its seal at the end."""
    return f"{text}\n{seal(text)}\n"


def intact(text: str) -> bool:
    """Is this page as it was written?"""
    found = re.fullmatch(rf"(.*)\n{SEAL}\n", text, S)
    return bool(found) and short_hash(found[1]) == found[3]


def newer(text: str) -> bool:
    """Was this page written by a program that is newer than this one?"""
    return any(int(m[1]) > FORMAT for m in re.finditer(rf"^{SEAL}$", text, re.M))


def saw(record: dict) -> str:
    """Stands for the words that the model was shown: those of the decision and those that it was compared with."""
    return short_hash(f"saw {record['key']} {record['seen']}")


def said(record: dict) -> str:
    """Stands for the answer, and whatever else is in the record."""
    return short_hash("said " + json.dumps({k: v for k, v in record.items() if k not in (*OUTSIDE, "key", "seen")}, sort_keys=True, ensure_ascii=False))


def stamped(record: dict) -> dict:
    """A record with its two seals. Two, because a person may correct an answer, but not what was compared."""
    plain = {k: v for k, v in record.items() if k not in OUTSIDE}
    return {"about": ABOUT, **plain, "saw": saw(plain), "said": said(plain)}
