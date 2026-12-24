"""The original test's decisions with one line for each that stands. See docs/trials/2026-12-23-one-line.md.

    python3 tests/trials/one_line.py ADR-NOW/bench WORK [--yes]
"""
import json, random, re, shutil, sys  # noqa: E401
from pathlib import Path

import ways
from kp.curate import gather, notice

BLOCK = r"\r?\n<!-- adr-now: made from docs/now, do not edit -->.*?<!-- /adr-now -->\r?\n"


def items(bench, work):
    dice = random.Random(20261223)
    for part in ("exam", "final", "fresh"):
        for f in sorted((bench / part).glob("*.json")):
            src = bench / f"out/score-{part}" / f.stem; rows = json.loads((bench / f"out/score-{part}/{f.stem}.json").read_text()); files = sorted((src / "docs/adr").glob("*.md")); here = []
            for i, row in enumerate(rows):
                root = work / f.stem / str(row["n"]); shutil.rmtree(root, ignore_errors=True); (root / "docs/adr").mkdir(parents=True); (root / "docs/now").mkdir()
                for file in files[:i + 1]:
                    (root / "docs/adr" / file.name).write_text(re.sub(BLOCK, "", file.read_text(), flags=re.S))
                for file in files[:i]:
                    shutil.copy(src / "docs/now" / f"{file.stem}.json", root / "docs/now")
                project = gather.load(root); here.append((row, project, files[i].stem, len(notice.prepare(project, files[i].stem).older)))
            for some, many in (([h for h in here if h[0]["right"]], 2), ([h for h in here if not h[0]["right"]], 1)):
                for _ in range(many):
                    one = dice.choices(some, [h[3] for h in some])[0]; some.remove(one); yield f"{part}/{f.stem}/{one[0]['n']}", *one


def main():
    bench, work = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).resolve(); some = list(items(bench, work / "projects"))
    print(f"{len(some)} decisions, {sum(bool(r['right']) for _, r, *_ in some)} that change something, {sum(len(r['right']) for _, r, *_ in some)} changes; standing {min(s[-1] for s in some)} to {max(s[-1] for s in some)}, on average {sum(s[-1] for s in some) / len(some):.0f}. Up to {2 * len(some)} requests.")
    if "--yes" not in sys.argv:
        return
    ways.run([(i, "one line", p, n) for i, _, p, n, _ in some], ways.Purse(work / "purse", 4.0), work / "one-line.jsonl")
    got = {r["id"]: r for r in map(json.loads, (work / "one-line.jsonl").read_text().splitlines())}; lost, new, seen, right_part, parts, caught, before = [], [], 0, 0, 0, 0, 0
    for i, row, project, name, stood in some:
        r = got.get(i)
        if not r or r["changes"] is None: print("no answer:", i, r and r["why"]); continue
        said = {int(c["old"]): c for c in r["changes"]}; seen += len(r["look_at"]); was = set(row["said"]) & set(row["right"]); caught += len(set(said) & set(row["right"])); before += len(was)
        lost += [(i, k, "step 1" if k not in r["look_at"] else "step 2") for k in was - set(said)]; new += [(i, k) for k in set(said) - set(row["right"]) - set(row["said"])]
        if row["partial"] is not None:
            for k in set(said) & set(row["right"]): parts += 1; right_part += bool(said[k]["rest"]) == (k in row["partial"])
    cost = [c["dollars"] for r in got.values() for c in r["costs"]]; first = [r["costs"][0]["dollars"] for r in got.values() if r["costs"]]
    print(f"caught {caught}, before {before}\nlost: {lost}\nnew false alarms: {new}\nlooked at {seen} of {sum(s[-1] for s in some)}\nwhole or part as in the key: {right_part} of {parts}\n${sum(cost):.2f}: step 1 ${sum(first):.2f}, step 2 ${sum(cost) - sum(first):.2f}, {len(cost)} requests")
    print(f"the same 60 with the whole texts, without a cache: ${sum(r['cost']['in'] * 4e-6 + r['cost']['out'] * 20e-6 for _, r, *_ in some):.2f}")


main()
