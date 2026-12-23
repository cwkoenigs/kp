"""Take each of the four fixes out of a copy of the program, and see that its tests then fail.

    python3 tests/without_the_fix.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
WITHOUT = {
    "(a) a proposal counts like an accepted one": ("Proposed", [
        ('return self.adrs[name].status in ("accepted", "ended") and self.fresh(name)', "return self.fresh(name)"),
        ("return Adr(file, text, order, title, said, state_in(status),", 'return Adr(file, text, order, title, said, state_in(status).replace("proposed", "accepted"),')]),
    "(b) a late one is compared with older ones only": ("Late", [
        ("and project.fresh(n) and not covers(project, seen, n, name)}", "and False}"),
        ("if met[b].isdisjoint(was[a]) and met[a].isdisjoint(was[b])}", "if False}")]),
    "(c) a change counts after its file was reworded or deleted": ("Undo", [
        ('return self.records.get(name, {}).get("key") == self.adrs[name].key', "return name in self.records"),
        ("for name in [n for n in project.records if n not in project.adrs]:", "for name in []:")]),
    "(d) one file for all records": ("Branches", [
        ('write(project.root / RECORDS / f"{name}.json", json.dumps(record, indent=1, ensure_ascii=False) + "\\n")',
         'write(project.root / RECORDS / f"{name}.json", json.dumps(record, indent=1, ensure_ascii=False) + "\\n"); (project.root / RECORDS / "all.txt").write_text("".join(f.read_text() for f in sorted((project.root / RECORDS).glob("*.json"))))')]),
    "(d) conflicts over marks are left to people": ("Branches", [
        ("return ours if ours == theirs and", "return None if True else ours if ours == theirs and")]),
}


def one(item) -> tuple:
    """Run the tests of one fix against a copy without it."""
    name, (tests, swaps) = item
    with tempfile.TemporaryDirectory() as hold:
        copy = Path(hold) / "copy"
        shutil.copytree(HERE.parent, copy, ignore=shutil.ignore_patterns(".git", "docs", "tests", ".venv", ".cache"))
        for old, new in swaps:
            files = [f for f in copy.rglob("*.py") if old in f.read_text()]
            assert len(files) == 1 and files[0].read_text().count(old) == 1, (name, old, files)
            files[0].write_text(files[0].read_text().replace(old, new))
        done = subprocess.run([sys.executable, HERE / "test_curate.py", tests], capture_output=True, text=True, env={**os.environ, "UNDER_TEST": str(copy)})
    failed = sorted({line.split()[1] for line in done.stderr.splitlines() if line.startswith(("FAIL:", "ERROR:"))})
    return name, failed


if __name__ == "__main__":
    with ThreadPoolExecutor(5) as pool:
        got = list(pool.map(one, WITHOUT.items()))
    for name, failed in got:
        print(f"without {name}: {len(failed)} tests fail" + (f" ({', '.join(failed)})" if failed else "  <- THE TESTS DO NOT SEE IT"))
    sys.exit(not all(failed for _, failed in got))
