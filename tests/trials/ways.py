"""Two ways to find what a new decision changes, for the trials. They ask the real model.

full       what kp does: one request with the whole text of every decision that stands
one line   the model reads one line for each and names those that fail or may fail; then it gets the whole text of only those
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "src")); sys.dont_write_bytecode = True
from kp import model  # noqa: E402
from kp.curate import notice  # noqa: E402

FIRST = """# What to do

The new decision is agreed, and it wins over every older one. The file does not say what it changes. Of each older decision you see one line only; its file says more. Go through them one by one, and name each that fails, or that may fail once its whole text is read. You get the whole text of those next, and of no others.
{rules}

"look_at": the numbers of those decisions. [] when there is none.
"line": the new decision in one line of at most 25 words that says what is decided, with its main number or limit, so that somebody who looks for the subject finds it. When the title says which part of the project it is about, begin with that name. Add nothing.
{{"look_at": [1], "line": ""}}"""


def ask(prompt, read, costs):
    """One request, and a second when the answer cannot be used, as kp does."""
    for last in (False, True):
        try:
            text, cost = model.ask(prompt); costs.append(cost)
            return read(text)
        except model.Refused:
            raise
        except (ValueError, KeyError, TypeError, AttributeError):
            if last:
                raise


def answer(project, name, older, request, costs):
    prompt = notice.question(project, name, older, request.newer, request.asked, request.mine)
    return ask(prompt, lambda text: notice.understood(project, text, older, request.newer, request.asked, request.mine), costs)["changes"]


def full(project, name):
    request, costs = notice.prepare(project, name), []
    return {"changes": answer(project, name, request.older, request, costs), "costs": costs}


def one_line(project, name):
    request, costs, adr = notice.prepare(project, name), [], project.adrs[name]
    first = "\n\n".join(["# Every decision that stands, one line for each", "\n".join(f"- {project.adrs[n].label} {s.line}" for n, s in request.older.items()),
                         "# The new decision", f"### {adr.label} {adr.title}\n{adr.body}", FIRST.format(rules=notice.RULES)])

    def named(text):
        got = json.loads(text[text.index("{"):text.rindex("}") + 1])["look_at"]
        some = {n for n in request.older for k in got if int(str(k).upper().removeprefix("ADR-")) == project.adrs[n].order[0]}
        if len(some) != len(set(map(str, got))):
            raise ValueError(f"it names a decision that was not shown: {got}")
        return some
    look = ask(first, named, costs)
    older = {n: s for n, s in request.older.items() if n in look}
    return {"look_at": sorted(project.adrs[n].order[0] for n in look), "changes": answer(project, name, older, request, costs) if older else [], "costs": costs}


WAYS = {"full": full, "one line": one_line}


def dollars(costs):
    """At list price, as the agent said it. None when it does not say."""
    known = [c.get("dollars") for c in costs]
    return None if None in known else sum(known)


class Purse:
    """What was spent, in a file that several trials share. Nothing is sent when a batch could go over the limit."""

    def __init__(self, file, limit):
        self.file, self.limit = Path(file), limit

    def spent(self):
        return sum(json.loads(line)["dollars"] for line in self.file.read_text().splitlines()) if self.file.exists() else 0.0

    def pay(self, what, much):
        with self.file.open("a") as out:
            out.write(json.dumps({"what": what, "dollars": round(much, 6)}) + "\n")


def run(jobs, purse, done, size=10, guess=0.05):
    """jobs: (id, way, project, name). Small batches, so that a bad price shows early. done: file with the answers, so that a second run goes on."""
    done = Path(done); have = {(r["id"], r["way"]) for r in map(json.loads, done.read_text().splitlines())} if done.exists() else set()
    todo = [j for j in jobs if (j[0], j[1]) not in have]; worst = guess
    for i in range(0, len(todo), size):
        batch = todo[i:i + size]
        if purse and purse.spent() + worst * len(batch) > purse.limit:
            print(f"Stopped: ${purse.spent():.2f} is spent, and {len(batch)} more could go over ${purse.limit:.2f}."); return False

        def one(job):
            try:
                return job, WAYS[job[1]](job[2], job[3]), ""
            except model.Refused as bad:
                return job, None, str(bad)
            except (ValueError, KeyError, TypeError, AttributeError, OSError) as bad:
                return job, {"changes": None, "costs": []}, str(bad)[-300:]
        with ThreadPoolExecutor(5) as pool, done.open("a") as out:
            got = list(pool.map(one, batch))
            for job, r, why in got:
                if r is None:
                    continue
                out.write(json.dumps({"id": job[0], "way": job[1], **r, "why": why}, ensure_ascii=False) + "\n")
                if purse:
                    purse.pay(f"{job[1]} {job[0]}", (dollars(r["costs"]) if r["costs"] else None) or 0.05)      # one that failed: a guess on the high side
        no = [why for _, r, why in got if r is None]
        if no:
            print(no[0]); return False                       # no other request would be answered either; a second run goes on from here
        each = [dollars(r["costs"]) for _, r, _ in got]; worst = max([worst, *(e or 0 for e in each)])
        print(f"{i + len(batch)} of {len(todo)}: this batch " + ("at a price that the agent does not say" if None in each else f"${sum(each):.3f}") + (f", ${purse.spent():.2f} of ${purse.limit:.2f} in all" if purse else ""), flush=True)
    return True
