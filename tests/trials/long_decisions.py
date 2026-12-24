"""Does kp find what a long architecture decision changes? 20 decisions of made-up projects with a known answer.

    python3 tests/trials/long_decisions.py                    say how many requests it would make
    python3 tests/trials/long_decisions.py --yes              make them
    KP_AGENT=cortex python3 tests/trials/long_decisions.py --yes

--one-line: the model reads one line for each decision that stands, then the whole text of those it names. Two requests at most for each.
--limit 1.50: stop before this many dollars. --purse FILE: count together with other trials. --into FOLDER: where the answers go; a second
run goes on from there. Nothing in the project that you are in is read or changed. Plan and results: docs/trials/2026-12-23-long-decisions.md.
"""
import argparse, json, shutil, tempfile  # noqa: E401
from pathlib import Path

import ways
from kp import model
from kp.curate import gather, notice

LONG = Path(__file__).resolve().parent / "long"


def items(work):
    for key in sorted(LONG.glob("*/key.json")):
        for name, right in json.loads(key.read_text()).items():
            root = work / key.parent.name / name; shutil.rmtree(root, ignore_errors=True); shutil.copytree(key.parent / "stands", root / "docs/adr")
            new = f"{len(list((root / 'docs/adr').iterdir())) + 1:03d}-{name[2:]}"; shutil.copy(key.parent / "new" / f"{name}.md", root / f"docs/adr/{new}.md")
            yield f"{key.parent.name}/{name}", right, gather.load(root), new


def main():
    say = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    say.add_argument("--yes", action="store_true"); say.add_argument("--one-line", action="store_true"); say.add_argument("--limit", type=float, default=2.0); say.add_argument("--purse"); say.add_argument("--into")
    ask = say.parse_args(); way = "one line" if ask.one_line else "full"
    work = Path(ask.into or tempfile.mkdtemp(prefix="kp-long-")).resolve(); work.mkdir(parents=True, exist_ok=True); some = list(items(work / "projects"))
    size = sum(924 + len(notice.prepare(p, n).prompt) / 3.23 for _, _, p, n in some)
    print(f"{len(some)} decisions, asked of {model.PROGRAMS[model.AGENT][0]}: {f'up to {2 * len(some)}' if ask.one_line else len(some)} requests, a few more when an answer cannot be used."
          + ("" if ask.one_line else f" About {size:,.0f} tokens in, about ${size * 4e-6 + len(some) * 400 * 20e-6:.2f} at the list price of Claude Opus.") + f" Answers go in {work}")
    if not ask.yes:
        return print("Nothing was sent. Add --yes to send them.")
    answers = work / f"{way.replace(' ', '-')}.jsonl"
    ways.run([(i, way, p, n) for i, _, p, n in some], ways.Purse(ask.purse or work / "purse", ask.limit), answers, size=5)
    got = {r["id"]: r for r in map(json.loads, answers.read_text().splitlines())}; found = total = false = lured = parts = right_part = 0
    for i, right, *_ in some:
        r = got.get(i)
        if not r or r["changes"] is None:
            print(f"{i}: no answer. {r['why'] if r else ''}"); continue
        said = {str(int(c["old"])): c for c in r["changes"]}; total += len(right["changes"]); found += len(set(said) & set(right["changes"]))
        for k in right["changes"]:
            if k not in said: print(f"{i}: missed {k}" + (" at the first step" if ask.one_line and int(k) not in r["look_at"] else ""))
            elif right["changes"][k]: parts += 1; right_part += bool(said[k]["rest"]) == (right["changes"][k] == "part")
        for k in set(said) - set(right["changes"]):
            false += 1; lured += int(k) in right["rejected"]; print(f"{i}: false alarm {k}" + (", which a rejected option was about" if int(k) in right["rejected"] else "") + f". It says that this is left: {said[k]['rest']!r}")
    costs = [ways.dollars(r["costs"]) for r in got.values()]
    print(f"\nFound {found} of {total}. False alarms: {false}, {lured} of them where a rejected option was about it. Whole or in part, as in the key: {right_part} of {parts}.\n"
          f"{sum(len(r['costs']) for r in got.values())} requests, " + ("at a price that the agent does not say." if None in costs else f"${sum(costs):.2f}."))


main()
