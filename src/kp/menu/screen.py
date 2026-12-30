"""Draw a list to choose from in a terminal, with the arrow keys or by typing. It knows nothing of projects."""

from __future__ import annotations

import contextlib
import os
import re
import select
import shutil
import sys
import termios
import tty
import unicodedata
from typing import NamedTuple

STYLES = {"bold": "1", "dim": "2", "accent": "1;36", "good": "32", "warn": "33", "chosen": "1;7"}
KEYS = {b"\x1b[A": "up", b"\x1bOA": "up", b"\x1b[B": "down", b"\x1bOB": "down", b"\x1b[5~": "first", b"\x1b[6~": "last", b"\x1b[H": "first", b"\x1b[F": "last",
        b"\r": "enter", b"\n": "enter", b"\x1b": "back", b"\x03": "quit", b"\x04": "quit", b"\x7f": "erase", b"\x08": "erase", b"\x10": "up", b"\x0e": "down"}


class Row(NamedTuple):
    """One line to choose. Rows of the same group stand together under its name."""

    value: object
    label: str
    hint: str = ""
    group: str = ""


class Quit(Exception):
    """The person wants to leave, from wherever they are."""


def able() -> bool:
    """Is a person at a terminal that can move its cursor?"""
    return sys.stdin.isatty() and sys.stdout.isatty() and os.environ.get("TERM", "dumb") != "dumb"


def paint(words: str, style: str) -> str:
    """The words in a color, unless the person wants none."""
    return words if not words or "NO_COLOR" in os.environ else f"\x1b[{STYLES[style]}m{words}\x1b[0m"


def wide(char: str) -> int:
    """How many columns a character takes."""
    return 0 if unicodedata.combining(char) else 2 if unicodedata.east_asian_width(char) in "WF" else 1


def cut(words: str, size: int) -> str:
    """The words on one line of at most this size, with nothing in them that steers a terminal."""
    words = "".join(c if c.isprintable() else " " for c in words)
    if sum(map(wide, words)) <= size:
        return words
    out, used = "", 0
    for char in words:
        used += wide(char)
        if used > size - 1:
            break
        out += char
    return out + "…" if size > 0 else ""


def matching(rows: list[Row], typed: str) -> list[Row]:
    """The rows that have every word that was typed. Those whose label begins with it come first. When none has them, a typo is
    forgiven: the rows whose label has the letters of each word in that order, so that oinr finds oinkr."""
    words = typed.lower().split()
    found = [row for row in rows if all(word in f"{row.label} {row.hint}".lower() for word in words)]
    found = found or [row for row in rows if all(in_order(word, row.label.lower()) for word in words)]
    return sorted(found, key=lambda row: not row.label.lower().startswith(typed.lower().strip())) if words else found


def in_order(word: str, label: str) -> bool:
    """Has the label every letter of the word, in this order, with others between?"""
    rest = iter(label)
    return all(letter in rest for letter in word)


def drawn(head: list[tuple[str, str]], rows: list[Row], at: int, typed: str, back: str, size: tuple[int, int]) -> list[str]:
    """Every line of the screen, none longer than it is wide, and no more than it is high."""
    columns, lines = max(size[0] - 1, 1), size[1]
    out = ["", *(paint(cut(f"  {words}", columns), style) if style else cut(f"  {words}", columns) for words, style in head), ""]
    if lines < len(out) + 8:                                 # a low window: the list matters more than the words above it
        out = out[1:2]
    body, chosen, left = [], 0, min(max((sum(map(wide, row.label)) for row in rows), default=0), max(columns // 2, 12))
    for i, row in enumerate(rows):
        if row.group and not typed and (i == 0 or rows[i - 1].group != row.group):
            body += [*([""] if i else []), paint(cut(f"  {row.group}", columns), "dim")]
        label = cut(row.label, left)
        label += " " * (left - sum(map(wide, label)))
        hint = cut(row.hint, max(columns - left - 6, 0))
        if i == at:
            chosen = len(body)
        body.append(paint(f"› {label}"[:columns], "accent") + ("  " + hint if hint else "") if i == at else f"  {label}"[:columns] + ("  " + paint(hint, "dim") if hint else ""))
    if not rows:
        body = [paint(cut("  Nothing has these letters.", columns), "warn")]
    room = max(lines - len(out) - 3, 1)
    start = min(max(chosen - room // 2, 0), max(len(body) - room, 0))
    foot = f"  Search: {typed}" if typed else f"  ↑↓ move   Enter choose   type to search   Esc {back}"
    return [*out, *body[start:start + room], "", paint(cut(foot, columns), "dim")][:lines]


def key(typed: int, wait: float) -> str | bytes | None:
    """The next key: its name, or the letters that it gives. None when nothing came in that time."""
    if not select.select([typed], [], [], wait)[0]:
        return None
    got = os.read(typed, 1)
    if not got:
        return "quit"                                        # the terminal is gone
    if got == b"\x1b":                                       # Esc alone, or the beginning of an arrow
        while len(got) < 8 and select.select([typed], [], [], 0.05)[0]:
            got += os.read(typed, 1)
            if re.fullmatch(rb"\x1b(\[[0-9;]*[A-Za-z~]|O[A-Za-z]|[^\[O])", got):
                break
        return KEYS.get(got, "other")
    if got[0] >= 0xC0:                                       # a letter of several bytes
        got += b"".join(os.read(typed, 1) for _ in range(1 + (got[0] >= 0xE0) + (got[0] >= 0xF0)))
    return KEYS.get(got) or (got if got[0] >= 0x20 else "other")


@contextlib.contextmanager
def whole_screen():
    """Take the screen and the keys, and give both back as they were, whatever happens."""
    typed = sys.stdin.fileno()
    was = termios.tcgetattr(typed)
    try:
        tty.setraw(typed)
        sys.stdout.write("\x1b[?1049h\x1b[?25l")
        yield typed
    finally:
        sys.stdout.write("\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
        termios.tcsetattr(typed, termios.TCSADRAIN, was)


def choose(head: list[tuple[str, str]], rows: list[Row], back: str = "back"):
    """Let the person choose a row, and give its value. None when they go back. Ctrl-C and Ctrl-D leave."""
    at, search, size = 0, "", None
    with whole_screen() as typed:
        while True:
            seen, now = matching(rows, search), tuple(shutil.get_terminal_size())
            if size is None or size != now or pressed is not None:
                size = now
                lines = drawn(head, seen, at, search, back, size)
                sys.stdout.write("\x1b[H" + "\r\n".join(f"{line}\x1b[K" for line in lines) + "\x1b[J")
                sys.stdout.flush()
            pressed = key(typed, 0.3)                        # and look now and then whether the window has another size
            if pressed == "quit":
                raise Quit
            if pressed == "enter" and seen:
                return seen[at].value
            if pressed == "back":
                if not search:
                    return None
                at, search = 0, ""
            elif pressed in ("up", "down") and seen:
                at = (at + (1 if pressed == "down" else -1)) % len(seen)
            elif pressed in ("first", "last") and seen:
                at = 0 if pressed == "first" else len(seen) - 1
            elif pressed == "erase":
                at, search = 0, search[:-1]
            elif isinstance(pressed, bytes):
                at, search = 0, (search + pressed.decode("utf-8", "ignore")).lstrip()


def asked(question: str, usual: str = "") -> str:
    """A line that the person types. Ctrl-C leaves this question, not the program."""
    try:
        return input(paint(question, "bold") + (paint(f" [{usual}]", "dim") if usual else "") + " ").strip() or usual
    except (KeyboardInterrupt, EOFError):
        print()
        return ""
