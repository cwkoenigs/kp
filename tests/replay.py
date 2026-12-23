"""Does curate still write what adr-now wrote? Both run over the made-up projects of the scored runs, with the answers that were kept then.

    python3 tests/replay.py ~/dev/adr-now

No model is called. The raw answers were not kept, so each is put together again from its record in docs/now/. After every decision
the text that was sent, the result and all files have to be the same, but for the name in the two comments and the page's first line.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE, OLD = Path(__file__).resolve().parent, Path(sys.argv[1]).expanduser().resolve()
FAKE = r'''#!%s
import hashlib, json, os, re, sys
from pathlib import Path
prompt, log = sys.stdin.read(), Path(os.environ["LOG"])
log.write_text(json.dumps([sys.argv[1:], prompt]))
label = re.search(r"^# The new decision\n\n### (\S+)", prompt, re.M)[1]
record = json.loads(next(Path(os.environ["SAVED"]).glob(label + "-*.json")).read_text())
asked = {hashlib.sha256(q.encode()).hexdigest()[:8]: "Q" + n for n, q in re.findall(r"^Q(\d+): (.*)$", prompt.split("# The new decision")[0], re.M)}
changes = [{"old": c["old"], "how": "part" if c["rest"] else "whole", **{k: c[k] for k in ("rest", "line", "open")}} for c in record["changes"]]
assert not record["after"]
print(json.dumps({"result": json.dumps({"changes": changes, "answered": [asked[k] for k in record["answered"]], "line": record["line"]}), "usage": {}}))
''' % sys.executable


def files(at: Path) -> dict:
    """Every file, with the words that were renamed on purpose as they are now."""
    swap = ((b"<!-- adr-now: made", b"<!-- now: made"), (b"<!-- /adr-now -->", b"<!-- /now -->"), (b"Made by adr-now:", b"Made from docs/now:"))
    out = {}
    for f in at.rglob("*"):
        if f.is_file():
            data = f.read_bytes()
            for a, b in swap:
                data = data.replace(a, b)
            out[str(f.relative_to(at))] = data
    return out


def replay(item: tuple) -> tuple:
    """One project, one decision after another, with both programs."""
    name, saved = item
    with tempfile.TemporaryDirectory() as hold:
        top = Path(hold).resolve(); (top / "bin").mkdir(); fake = top / "bin/claude"; fake.write_text(FAKE); fake.chmod(0o755)
        way = {"old": [sys.executable, OLD / "adr_now.py"], "new": [sys.executable, HERE.parent / "curate"]}
        decisions, wrong, sizes = sorted((saved / "docs/adr").glob("*.md")), [], []
        for file in decisions:
            text, got = re.sub(r"\n<!-- adr-now.*?/adr-now -->\n", "", file.read_text(), flags=re.S), {}
            for side, program in way.items():
                at = top / side; (at / "docs/adr").mkdir(parents=True, exist_ok=True); (at / "docs/adr" / file.name).write_text(text)
                env = {**os.environ, "PATH": f"{top / 'bin'}:{os.environ['PATH']}", "SAVED": str(saved / "docs/now"), "LOG": str(top / f"{side}.log")}
                about = json.loads(subprocess.run([*program, at, "--dry-run", "--json"], capture_output=True, text=True, env=env).stdout)["tokens"] if side == "new" else None
                done = subprocess.run([*program, at, *([f"docs/adr/{file.name}"] if side == "old" else ["--yes"]), "--json"], capture_output=True, text=True, env=env)
                sent = (top / f"{side}.log").read_text(); (top / f"{side}.log").write_text("")
                said = {k: v for k, v in json.loads(done.stdout).items() if k != "cost"}      # curate adds the cost up, adr-now gives the last one
                got[side] = (done.returncode, done.stderr, said, sent, files(at))
            wrong += [f"{name}/{file.name}: {what}" for what, a, b in zip(("exit", "errors", "result", "request", "files"), got["old"], got["new"]) if a != b]
            sizes.append((len(json.loads(got["new"][3])[1]), about))
        kept = {k: v for k, v in files(saved).items() if k.startswith("docs/")}
        wrong += [f"{name}: the files differ from those of the scored run"] if got["new"][4] != kept else []
    return name, len(decisions), wrong, sizes


if __name__ == "__main__":
    out = OLD / "bench/out"
    items = [(p.name, p) for s in ("score-exam", "score-final", "score-fresh") for p in sorted((out / s).iterdir()) if p.is_dir() and "@" not in p.name] + [("town", out / "town/repo")]
    with ThreadPoolExecutor(8) as pool:
        done = list(pool.map(replay, items))
    wrong = [w for _, _, ws, _ in done for w in ws]
    print(f"{len(done)} projects, {sum(n for _, n, _, _ in done)} decisions, {len(wrong)} differences")
    print("\n".join(wrong[:20]))
    # how good is the estimate of --dry-run? The tokens that were counted then against the text that was sent
    pairs = []
    for (name, saved), (_, _, _, sizes) in zip(items, done):
        rows = json.loads((saved.parent / "steps.json" if name == "town" else saved.with_suffix(".json")).read_text())
        pairs += [(chars, about, r["cost"]["in"], r["cost"]["out"], r["cost"]["dollars"]) for (chars, about), r in zip(sizes, rows) if r.get("cost")]
    n, xs, ys = len(pairs), [p[0] for p in pairs], [p[2] for p in pairs]
    mx, my = sum(xs) / n, sum(ys) / n
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    print(f"tokens = {my - slope * mx:.0f} + characters / {1 / slope:.2f}, answer {sum(p[3] for p in pairs) / n:.0f} tokens on average, over {n} requests; dry-run said {sum(p[1] for p in pairs):,} tokens, it was {sum(ys):,}, worst {max(abs(p[1] / p[2] - 1) for p in pairs):.0%} off")
    sys.exit(bool(wrong))
