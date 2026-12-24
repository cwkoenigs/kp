"""Say which version this program is, and how to get a newer one."""

from __future__ import annotations

from pathlib import Path

from . import NAME, VERSION

HERE = Path(__file__).resolve().parents[2]


def update() -> str:
    """How to get a newer program."""
    return f"run: git -C {HERE} pull"


def main() -> int:
    """Print both."""
    print(f"{NAME} {VERSION}. To update it, {update()}")
    return 0
