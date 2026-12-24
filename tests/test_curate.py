"""The program with a stand-in `claude` that answers what the test tells it. No model is called.

    python3 tests/test_curate.py
"""
import json
import os
import pty
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("UNDER_TEST", HERE.parent))
RUN = ROOT / "curate"
sys.path.insert(0, str(ROOT / "src"))
sys.dont_write_bytecode = True
os.environ["KP_SKILLS_FROM"] = ""                                    # no test asks a real repository
from kp import NAME, model  # noqa: E402
from kp.curate import adr, command, gather, notice  # noqa: E402

AGENT = f"{NAME.upper()}_AGENT"

PAY = "Pay in 30 days. Pay by card."
STYLES = {
    "section": "# 1. Pay\n\n## Status\n\naccepted\n\n## Decision\n\nPay in 30 days. Pay by card.\n",
    "yaml": "---\nstatus: accepted\ndate: 2026-01-02\n---\n# Pay\n\n## Decision\n\nPay in 30 days. Pay by card.\n",
    "yaml title": "---\ntitle: Pay\nstatus: accepted\n---\n\n## Decision\n\nPay in 30 days. Pay by card.\n",
    "line": "# Pay\n\n* Status: Accepted\n* Date: 2026-01-02\n\n## Decision\n\nPay in 30 days. Pay by card.\n",
    "none": "# Pay\n\n## Decision\n\nPay in 30 days. Pay by card.",
    "underlined": "Pay\n===\n\nStatus\n------\n\naccepted\n\nDecision\n--------\n\nPay in 30 days. Pay by card.\n",
    "windows": "# 1. Pay\r\n\r\n## Status\r\n\r\naccepted\r\n\r\n## Decision\r\n\r\nPay in 30 days. Pay by card.\r\n",
    "bold": "# Pay\n\n**Status:** accepted\n\n**Decision:** Pay in 30 days. Pay by card.\n",
}


def part(old, rest, line="", open=""):
    return {"old": old, "how": "part", "rest": rest, "line": line, "open": open}


def whole(old, open=""):
    return {"old": old, "how": "whole", "rest": "", "line": "", "open": open}


class Base(unittest.TestCase):
    def setUp(self):
        self.hold = tempfile.TemporaryDirectory()
        self.addCleanup(self.hold.cleanup)
        self.top = Path(self.hold.name).resolve()
        self.at, self.bin = self.top / "p", self.top / "bin"
        (self.at / "docs/adr").mkdir(parents=True)
        self.bin.mkdir()
        fake = self.bin / "claude"
        fake.write_text(f"#!/bin/sh\ncat > {self.top}/asked\necho x >> {self.top}/calls\ncat {self.top}/answer\n")
        fake.chmod(0o755)

    def file(self, n):
        return self.at / "docs/adr" / (n if isinstance(n, str) else f"{n:03d}-x.md")

    def add(self, n, words, status="accepted", title=None):
        number = n if isinstance(n, int) else int(n.split("-")[0])
        self.file(n).write_text(f"# {number}. {title or f'T{number}'}\n\n## Status\n\n{status}\n\n## Decision\n\n{words}\n")

    def adr(self, n):
        return self.file(n).read_bytes().decode()

    def page(self):
        return (self.at / "docs/now.md").read_text()

    def calls(self):
        return len((self.top / "calls").read_text().split()) if (self.top / "calls").exists() else 0

    def asked(self):
        return (self.top / "asked").read_text().split("# What to do")[0]

    def run_it(self, *words):
        """curate, with the yes that a request needs."""
        return self.plain(*words, *(["--yes"] if not {"--check", "--dry-run", "--rebuild"} & set(words) else []))

    def plain(self, *words):
        return subprocess.run([sys.executable, RUN, self.at, *words, "--json"], capture_output=True, text=True,
                              env={**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", AGENT: "claude"})

    def go(self, n, *changes, line=None, answered=(), after=None, raw=None, ok=True):
        """Add nothing, check decision n, and answer the one request with these changes."""
        said = raw if raw is not None else json.dumps({"changes": list(changes), "answered": list(answered), "line": line or f"line of {n}", "after": after})
        (self.top / "answer").write_text(json.dumps({"type": "result", "result": said, "usage": {}}) + "\n")
        done = self.run_it("--only", f"docs/adr/{self.file(n).name}")
        if ok:
            self.assertEqual(done.returncode, 0, done.stderr)
        return done

    def rebuild(self):
        done = self.run_it("--rebuild")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def all_files(self):
        return {f: f.read_bytes() for f in self.at.rglob("*") if f.is_file() and ".git/" not in str(f)}


class Marks(Base):
    def test_part_and_undo_in_every_style(self):
        for name, text in STYLES.items():
            with self.subTest(name):
                self.setUp()
                self.file(1).write_bytes(text.encode())
                self.go(1)
                self.assertEqual(self.adr(1), text)
                self.add(2, "Pay in 45 days.")
                self.go(2, part(1, "Pay by card.", "Payment is by card.", "Who pays late fees?"))
                lines = [l.strip() for l in self.adr(1).splitlines()]
                self.assertIn("**Changed in part by ADR-002.**", lines)
                self.assertIn("This still holds: Pay by card.", lines)
                self.assertIn("Not decided: Who pays late fees?", lines)
                self.assertEqual(adr.without_block(self.adr(1)), text)
                self.assertEqual("\r\n" in text, "\r\n" in self.adr(1))
                self.assertIn("- 001 Payment is by card. (in part; changed by ADR-002)", self.page())
                self.assertIn("## Not decided\n\n- Who pays late fees? (open since ADR-002 changed ADR-001)", self.page())
                self.file(2).unlink()
                self.rebuild()
                self.assertEqual(self.adr(1), text)

    def test_replaced(self):
        self.add(1, PAY); self.go(1); before = self.adr(1)
        self.add(2, "No pay."); self.go(2, whole(1))
        self.assertIn("**Replaced by ADR-002.**", self.adr(1))
        self.assertEqual(adr.without_block(self.adr(1)), before)
        self.assertNotIn("- 001", self.page())
        self.assertIn("- 002 line of 2", self.page())

    def test_the_new_file_is_not_touched(self):
        self.add(1, PAY); self.go(1); self.add(2, "No pay."); before = self.adr(2)
        self.go(2, whole(1))
        self.assertEqual(self.adr(2), before)

    def test_what_is_left_is_shown_to_the_next_one_and_can_go_too(self):
        self.add(1, PAY); self.go(1); self.add(2, "Pay in 45 days."); self.go(2, part(1, "Pay by card."))
        self.add(3, "Pay by bank."); self.go(3, whole(1))
        self.assertIn("what is left of it: Pay by card.", self.asked())
        self.assertNotIn("30 days", self.asked())
        self.assertIn("**Replaced by ADR-002 and ADR-003.**", self.adr(1))
        self.assertNotIn("- 001", self.page())

    def test_a_replaced_one_is_not_shown_again(self):
        self.add(1, PAY); self.go(1); self.add(2, "No pay."); self.go(2, whole(1)); self.add(3, "Tea."); self.go(3)
        self.assertNotIn("30 days", self.asked())

    def test_a_person_can_correct_a_wrong_mark(self):
        self.add(1, PAY); self.go(1); before = self.adr(1); self.add(2, "Tea."); self.go(2, whole(1))
        file = self.at / "docs/now/002-x.json"
        record = json.loads(file.read_text()); record["changes"] = []; file.write_text(json.dumps(record))
        self.assertEqual(self.rebuild()["to_check"], [])
        self.assertEqual(self.adr(1), before)
        self.assertIn("- 001 line of 1", self.page())

    def test_status_of_the_author_wins(self):
        for status, stands in (("Superseded by ADR-009", False), ("Rejected", False), ("Deprecated", False), ("Deferred", False), ("Accepted, but only for the web shop", True), ("", True)):
            with self.subTest(status):
                self.setUp(); self.add(1, PAY, status=status); self.go(1)
                self.assertEqual("- 001 " in self.page(), stands)
        self.setUp(); self.add(1, PAY, status="Deferred"); self.rebuild()
        self.assertIn("was not understood", self.page())

    def test_a_mark_is_not_read_as_a_status(self):
        self.add(1, PAY); self.go(1); self.add(2, "Pay in 45 days."); self.go(2, part(1, "Pay by card."))
        self.assertEqual(gather.load(self.at).adrs["001-x"].status, "accepted")

    def test_two_questions_and_one_answer(self):
        self.add(1, "Pay in 30 days. Pay by card. Refund in 5 days."); self.go(1)
        self.add(2, "No cards."); self.go(2, part(1, "Pay in 30 days. Refund in 5 days.", open="How do people pay?"))
        self.add(3, "No refunds."); self.go(3, part(1, "Pay in 30 days.", open="What about broken goods?"))
        self.add(4, "Pay by bank."); self.go(4, answered=["Q2"])
        q2 = [l for l in self.asked().splitlines() if l.startswith("Q2: ")][0][4:]
        self.assertNotIn(q2, self.page()); self.assertNotIn(q2, self.adr(1))
        self.assertEqual(self.page().count("(open since"), 1)

    def test_an_author_who_names_a_change_that_was_not_found(self):
        self.add(1, PAY); self.go(1); self.add(2, "Pay in 45 days.", status="accepted\n\nSupersedes ADR-001"); self.go(2)
        self.assertIn("Its status says: Supersedes ADR-001", self.asked())
        self.assertIn("ADR-002 says that it changes ADR-001, but the check found no change.", self.page())


class Requests(Base):
    def test_one_request_for_each_decision_and_none_when_nothing_changed(self):
        self.add(1, PAY); self.go(1); self.add(2, "Pay in 45 days."); first = self.go(2, part(1, "Pay by card."))
        self.assertEqual(self.calls(), 2)
        times = {f: f.stat().st_mtime_ns for f in self.all_files()}; was = self.all_files()
        again = self.go(2, whole(1)); self.go(1); self.rebuild(); self.run_it()
        self.assertEqual(self.calls(), 2)
        self.assertEqual(self.all_files(), was)
        self.assertEqual({f: f.stat().st_mtime_ns for f in self.all_files()}, times)
        self.assertEqual(json.loads(first.stdout)["changes"], json.loads(again.stdout)["changes"])

    def test_the_page_can_be_made_again(self):
        self.add(1, PAY); self.go(1); self.add(2, "Pay in 45 days."); self.go(2, part(1, "Pay by card.", open="Who?")); was = self.all_files()
        (self.at / "docs/now.md").unlink(); self.file(1).write_text(adr.without_block(self.adr(1)))
        self.rebuild()
        self.assertEqual(self.all_files(), was); self.assertEqual(self.calls(), 2)

    def test_an_unreadable_answer_marks_nothing_and_says_so(self):
        good = {"changes": [part(1, "Pay by card.")], "answered": [], "line": "x"}
        for name, raw in {"words": "I am not sure.", "cut": '{"changes": [{"old": 1', "unknown": json.dumps({**good, "changes": [part(11, "x")]}), "twice": json.dumps({**good, "changes": [part(1, "x"), whole(1)]}),
                          "no how": json.dumps({**good, "changes": [{"old": 1, "rest": "x"}]}), "list": json.dumps({**good, "changes": [{**part(1, ""), "rest": ["x"]}]}), "no line": '{"changes": []}', "empty": ""}.items():
            with self.subTest(name):
                self.setUp(); self.add(1, PAY); self.go(1); before = self.adr(1); self.add(2, "Pay in 45 days.")
                done = self.go(2, raw=raw, ok=False)
                self.assertEqual(done.returncode, 2)
                self.assertIn("ADR-002 was not checked, and nothing was marked", done.stderr)
                self.assertEqual(self.calls(), 3)                         # one for 001, and one retry for 002
                self.assertEqual(self.adr(1), before)
                self.assertIn("ADR-002 has to be checked", self.page())
                self.assertFalse((self.at / "docs/now/002-x.json").exists())

    def test_the_agent_fails(self):
        self.add(1, PAY)
        (self.bin / "claude").write_text("#!/bin/sh\necho 'not signed in' >&2\nexit 1\n")
        done = self.run_it("--only", "docs/adr/001-x.md")
        self.assertEqual(done.returncode, 2); self.assertIn("not signed in", done.stderr)

    def test_a_refusal_is_told_in_plain_words(self):
        """The words of the programs themselves. Cortex Code's is what `cortex exec` 1.2.46 says to an account that may not use it."""
        print_mode = "Error: --print mode is not available for subscription/trial accounts."
        for agent, says, code, words in (("cortex", f"echo '{print_mode}' >&2", 1, ("Cortex Code works for a person, but this account may not", print_mode, "KP_AGENT=claude")),
                                         ("cortex", f"echo '{print_mode}'", 0, ("this account may not", print_mode)),
                                         ("cortex", "echo 'No Snowflake connections are configured.' >&2", 1, ("Cortex Code is not signed in", "cortex connections list")),
                                         ("codex", "echo 'Not logged in. Run `codex login` or set CODEX_API_KEY.' >&2", 1, ("Codex is not signed in", "Run codex login")),
                                         ("claude", """echo '{"is_error": true, "result": "Not logged in · Please run /login"}'""", 1, ("Claude Code is not signed in", "sign in with /login")),
                                         ("claude", "echo 'Your organization has disabled this' >&2", 1, ("Claude Code may not do this", "Ask whoever runs the account")),
                                         ("claude", """echo '{"is_error": true, "result": "Claude usage limit reached"}'""", 1, ("has reached a limit",)),
                                         ("cortex", None, 0, ("Cortex Code was not found", "Install it"))):
            with self.subTest(f"{agent}: {says}"):
                self.setUp(); self.add(1, PAY); self.add(2, "Pay in 45 days."); (self.bin / "claude").unlink()
                if says:
                    (self.bin / agent).write_text(f"#!/bin/sh\ncat > /dev/null\necho x >> {self.top}/calls\n{says.replace('`', chr(96))}\nexit {code}\n"); (self.bin / agent).chmod(0o755)
                done = subprocess.run([sys.executable, RUN, self.at, "--yes"], capture_output=True, text=True, env={"PATH": f"{self.bin}:/usr/bin:/bin", "HOME": str(self.top), AGENT: agent})
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr); self.assertEqual(self.calls(), 1 if says else 0)        # no second try, and not the other decision
                for part in (*words, "ADR-001 was not checked, and nothing was marked", "What to do:"):
                    self.assertIn(part, done.stderr)
                self.assertEqual(list((self.at / "docs/now").glob("*.json")), []); self.assertIn("To check: docs/adr/002-x.md", done.stdout)

    def test_the_other_agents(self):
        for agent in ("codex", "cortex"):
            with self.subTest(agent):
                self.setUp(); self.add(1, PAY)
                fake = self.bin / agent
                fake.write_text("#!/bin/sh\ncat > /dev/null\nwhile [ $# -gt 0 ]; do [ \"$1\" = --output-last-message ] && out=$2; shift; done\n"
                                "echo '{\"changes\": [], \"answered\": [], \"line\": \"by the other\"}' > \"$out\"\n")
                fake.chmod(0o755)
                done = subprocess.run([sys.executable, RUN, self.at, "--yes", "--only", "docs/adr/001-x.md"], capture_output=True, text=True, env={**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", AGENT: agent})
                self.assertEqual(done.returncode, 0, done.stderr); self.assertIn("- 001 by the other", self.page())

    def test_a_damaged_record_counts_as_missing(self):
        self.add(1, PAY); self.go(1); (self.at / "docs/now/001-x.json").write_text("{")
        self.assertEqual(self.rebuild()["to_check"], ["001-x.md"])
        self.assertIn("- 001 T1: Pay in 30 days.", self.page())
        self.go(1); self.assertIn("- 001 line of 1", self.page())

    def test_all(self):
        self.add(1, PAY); self.add(2, "Tea."); self.add(3, "Coffee.")
        (self.top / "answer").write_text(json.dumps({"result": '{"changes": [], "answered": [], "line": "x"}'}))
        self.assertEqual(self.run_it().returncode, 0)
        self.assertEqual(self.calls(), 3); self.assertNotIn("To look at", self.page())


class Proposed(Base):
    """Fault (a): a decision that is only proposed must not cancel an older one."""

    def test_a_proposal_cancels_nothing_until_it_is_accepted(self):
        self.add(1, PAY); self.go(1); before = self.adr(1)
        self.add(2, "No pay.", status="proposed"); self.go(2, whole(1))
        self.assertEqual(self.adr(1), before); self.assertIn("- 001 line of 1", self.page()); self.assertNotIn("- 002 line", self.page())
        self.assertIn("## Only proposed, not agreed\n\n- 002 T2", self.page())
        self.add(2, "No pay."); self.assertEqual(self.rebuild()["to_check"], ["002-x.md"])
        self.go(2, whole(1)); self.assertIn("Replaced by ADR-002", self.adr(1)); self.assertNotIn("proposed", self.page())

    def test_back_to_proposed_or_rejected_brings_the_old_one_back(self):
        for status in ("proposed", "rejected"):
            with self.subTest(status):
                self.setUp(); self.add(1, PAY); self.go(1); before = self.adr(1); self.add(2, "No pay."); self.go(2, whole(1))
                self.add(2, "No pay.", status=status); self.rebuild()
                self.assertEqual(self.adr(1), before); self.assertIn("- 001 line of 1", self.page())

    def test_a_proposal_is_not_shown_and_answers_nothing(self):
        self.add(1, PAY); self.go(1); self.add(2, "No cards."); self.go(2, part(1, "Pay in 30 days.", open="How do people pay?"))
        self.add(3, "Pay by bank.", status="proposed"); self.go(3, answered=["Q1"]); self.assertIn("- How do people pay?", self.page())
        self.add(4, "Tea."); self.go(4); self.assertNotIn("Pay by bank", self.asked())

    def test_one_that_ended_does_not_bring_back_what_it_replaced(self):
        self.add(1, PAY); self.go(1); self.add(2, "Pay in 45 days."); self.go(2, whole(1)); self.add(2, "Pay in 45 days.", status="deprecated"); self.rebuild()
        self.assertIn("Replaced by ADR-002", self.adr(1)); self.assertNotIn("- 001", self.page()); self.assertNotIn("- 002", self.page())


class Late(Base):
    """Fault (b): a decision that comes in late, with a lower number, must be compared with the newer ones."""

    def test_the_newer_ones_are_in_its_question_and_win(self):
        self.add(1, "Tea."); self.go(1); self.add(3, "Pay in 45 days."); self.go(3)
        self.add(2, PAY)
        self.assertIn("ADR-002 has to be checked", (self.rebuild(), self.page())[1])
        self.go(2, after={"by": [3], "how": "part", "rest": "Pay by card.", "line": "By card.", "open": "Who?"})
        self.assertIn("# Decided after the new one", self.asked()); self.assertIn("45 days", self.asked().split("# Decided after")[1])
        self.assertIn("**Changed in part by ADR-003.**", self.adr(2)); self.assertIn("- 002 By card. (in part; changed by ADR-003)", self.page())
        self.assertIn("- Who? (open since ADR-003 changed ADR-002)", self.page())
        self.assertNotIn("has to be checked", self.page()); self.assertEqual(self.calls(), 3)

    def test_it_can_be_gone_at_once_and_still_change_an_older_one(self):
        self.add(1, "Pay in 10 days."); self.go(1); self.add(3, "Pay in 45 days."); self.go(3)
        self.add(2, "Pay in 30 days."); self.go(2, whole(1), after={"by": ["ADR-003"], "how": "whole", "rest": "", "line": "", "open": ""})
        self.assertIn("Replaced by ADR-003", self.adr(2)); self.assertIn("Replaced by ADR-002", self.adr(1)); self.assertNotIn("has to be checked", self.page())

    def test_when_the_newer_one_goes_the_late_one_is_whole_again(self):
        self.add(3, "Pay in 45 days."); self.go(3); self.add(2, PAY); self.go(2, after={"by": [3], "how": "whole", "rest": "", "line": "", "open": ""})
        self.assertNotIn("- 002", self.page()); self.file(3).unlink(); self.rebuild()
        self.assertIn("- 002 line of 2", self.page()); self.assertNotIn("<!--", self.adr(2))

    def test_a_later_one_after_that_sees_what_is_left(self):
        self.add(3, "Pay in 45 days."); self.go(3); self.add(2, PAY); self.go(2, after={"by": [3], "how": "part", "rest": "Pay by card.", "line": "", "open": ""})
        self.add(4, "Pay by bank."); self.go(4, whole(2)); self.assertIn("what is left of it: Pay by card.", self.asked())
        self.assertNotIn("- 002", self.page()); self.assertEqual(self.rebuild()["to_check"], [])

    def test_an_old_project_is_read_in_order_without_a_late_section(self):
        for n in (1, 2, 3):
            self.add(n, f"Thing {n}.")
        self.go(1); self.assertNotIn("Decided after", self.asked()); self.go(2); self.go(3); self.assertNotIn("To look at", self.page())


class Undo(Base):
    """Fault (c): rewording or deleting a decision undoes what it replaced, and has it checked again."""

    def setUp(self):
        super().setUp()
        self.add(1, PAY); self.go(1); self.before = self.adr(1)
        self.add(2, "Pay in 45 days."); self.go(2, part(1, "Pay by card.", open="Who?"))

    def test_deleting(self):
        self.file(2).unlink(); self.rebuild()
        self.assertEqual(self.adr(1), self.before); self.assertIn("- 001 line of 1", self.page()); self.assertNotIn("Who?", self.page())
        self.assertFalse((self.at / "docs/now/002-x.json").exists())

    def test_rewording(self):
        self.add(2, "Drink tea."); got = self.rebuild()
        self.assertEqual(self.adr(1), self.before); self.assertEqual(got["to_check"], ["002-x.md"]); self.assertIn("- 001 line of 1", self.page())
        self.go(2); self.assertEqual(self.calls(), 3); self.assertNotIn("To look at", self.page()); self.assertEqual(self.adr(1), self.before)

    def test_rewording_the_old_one(self):
        self.add(1, "Pay in 30 days. Pay by cheque."); got = self.rebuild()
        self.assertEqual(got["to_check"], ["001-x.md"]); self.assertNotIn("Pay by card", self.adr(1))
        self.go(1, after={"by": [2], "how": "part", "rest": "Pay by cheque.", "line": "By cheque.", "open": ""})
        self.assertIn("This still holds: Pay by cheque.", self.adr(1)); self.assertNotIn("To look at", self.page())

    def test_one_that_never_saw_what_came_back_is_compared_with_it(self):
        self.add(3, "Pay in 60 days."); self.go(3, whole(2)); self.add(4, "Tea."); self.go(4); self.assertNotIn("30 days", self.asked())
        self.file(2).unlink(); got = self.rebuild()
        self.assertEqual(got["to_check"], ["001-x.md"])                   # one request settles it with both 003 and 004
        self.go(1, after={"by": [3], "how": "part", "rest": "Pay by card.", "line": "By card.", "open": ""})
        self.assertIn("60 days", self.asked()); self.assertNotIn("To look at", self.page()); self.assertIn("- 001 By card.", self.page())

    def test_changing_only_the_status_date_or_number_asks_nothing(self):
        self.file(2).write_text(self.adr(2).replace("accepted", "Accepted on 2026-03-04")); self.file(2).rename(self.file("007-x.md"))
        self.assertEqual(self.rebuild()["to_check"], []); self.assertIn("Changed in part by ADR-007", self.adr(1)); self.assertTrue((self.at / "docs/now/007-x.json").exists())


class Branches(Base):
    """Fault (d): two branches that each add a decision."""

    def git(self, *words, ok=True):
        done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *words], cwd=self.at,
                              capture_output=True, text=True, env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"})
        if ok:
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done

    def commit(self, words):
        self.git("add", "-A"); self.git("commit", "-qm", words)

    def two(self, a, b):
        """Make two branches with these steps, merge them, and give the files in conflict."""
        self.git("init", "-qb", "main"); self.add(1, PAY); self.go(1); self.add(2, "Ship by post. Ship on Mondays."); self.go(2); self.commit("base")
        self.git("checkout", "-qb", "a"); a(); self.commit("a")
        self.git("checkout", "-q", "main"); self.git("checkout", "-qb", "b"); b(); self.commit("b"); self.git("checkout", "-q", "a")
        self.git("merge", "b", ok=False)
        return self.git("diff", "--name-only", "--diff-filter=U").stdout.split()

    def test_different_old_files(self):
        files = self.two(lambda: (self.add(3, "Pay in 45 days."), self.go(3, part(1, "Pay by card."))), lambda: (self.add(4, "Ship on Fridays."), self.go(4, part(2, "Ship by post."))))
        self.assertEqual(sorted(files), ["docs/history.md", "docs/now.md"])
        got = self.rebuild(); self.assertNotIn("<<<<", self.page())
        self.assertIn("(in part; changed by ADR-003)", self.page()); self.assertIn("(in part; changed by ADR-004)", self.page())
        self.assertEqual(got["to_check"], ["004-x.md"]); self.assertIn("ADR-004 has to be checked: it was never compared with ADR-003", self.page())
        self.go(4, part(2, "Ship by post.")); self.assertIn("45 days", self.asked()); self.assertNotIn("To look at", self.page())

    def test_the_same_number_on_both(self):
        files = self.two(lambda: (self.add("003-pay.md", "Pay in 45 days."), self.go("003-pay.md", part(1, "Pay by card."))), lambda: (self.add("003-ship.md", "Ship on Fridays."), self.go("003-ship.md", part(2, "Ship by post."))))
        self.assertEqual(sorted(files), ["docs/history.md", "docs/now.md"])
        self.rebuild(); self.assertIn("2 files have the number 003", self.page()); self.assertIn("Changed in part by ADR-003-ship", self.adr(2))
        self.file("003-ship.md").rename(self.file("004-ship.md")); self.rebuild(); self.assertNotIn("have the number", self.page()); self.assertIn("Changed in part by ADR-004.", self.adr(2))

    def test_the_same_old_file_on_both(self):
        files = self.two(lambda: (self.add(3, "Pay in 45 days."), self.go(3, part(1, "Pay by card."))), lambda: (self.add(4, "Pay by bank."), self.go(4, part(1, "Pay in 30 days."))))
        self.assertEqual(set(files), {"docs/history.md", "docs/now.md", "docs/adr/001-x.md"})
        got = self.rebuild(); self.assertNotIn("<<<<", self.adr(1)); self.assertEqual(got["to_check"], ["004-x.md"])
        self.go(4, whole(1)); self.assertIn("Pay by card.", self.asked()); self.assertNotIn("To look at", self.page()); self.assertIn("Replaced by ADR-003 and ADR-004", self.adr(1))

    def test_a_conflict_in_the_words_of_people_is_left_to_them(self):
        self.two(lambda: self.add(1, "Pay in 31 days."), lambda: self.add(1, "Pay in 32 days.")); was = self.all_files()
        done = self.run_it(); self.assertEqual(done.returncode, 2); self.assertIn("merge conflict", done.stderr); self.assertEqual(self.all_files(), was)


class Command(Base):
    """What curate adds to the program it came from: --check, --dry-run, and asking first."""

    def answer(self, said='{"changes": [], "answered": [], "line": "x"}'):
        (self.top / "answer").write_text(json.dumps({"result": said}))

    def test_check_names_what_is_unchecked_and_changes_nothing(self):
        self.add(1, PAY); self.go(1); self.add(2, "Tea."); was, calls = self.all_files(), self.calls()
        done = self.run_it("--check"); got = json.loads(done.stdout)
        self.assertEqual((done.returncode, got["to_check"]), (1, ["002-x.md"])); self.assertEqual((self.all_files(), self.calls()), (was, calls))
        self.go(2); done = self.run_it("--check"); self.assertEqual((done.returncode, json.loads(done.stdout)), (0, {"to_check": [], "out_of_date": [], "not_read": [], "by_hand": {}}))

    def test_check_sees_every_file_that_is_out_of_date(self):
        def begin():
            self.setUp(); self.add(1, PAY); self.go(1); self.add(2, "Pay in 45 days."); self.go(2, part(1, "Pay by card."))
            self.assertEqual(self.run_it("--check").returncode, 0)
        for name, harm in {"deleted": lambda: self.file(2).unlink(), "mark gone": lambda: self.file(1).write_text(adr.without_block(self.adr(1))), "page": lambda: (self.at / "docs/now.md").write_text(""),
                           "proposed": lambda: self.add(3, "Tea.", status="proposed"), "renamed": lambda: self.file(2).rename(self.file("002-y.md")), "record gone": lambda: (self.at / "docs/now/002-x.json").unlink()}.items():
            with self.subTest(name):
                begin(); harm(); was = self.all_files()
                self.assertEqual(self.run_it("--check").returncode, 1); self.assertEqual(self.all_files(), was)
                self.answer(); self.rebuild()
                self.assertEqual(self.run_it("--check").returncode, 1 if name == "record gone" else 0)

    def test_check_fails_on_a_merge_conflict_and_a_wrong_folder(self):
        self.add(1, PAY); self.go(1); self.file(1).write_text("<<<<<<< a\nPay\n=======\nTea\n>>>>>>> b\n"); done = self.run_it("--check")
        self.assertEqual(done.returncode, 2); self.assertIn("merge conflict", done.stderr)
        done = subprocess.run([sys.executable, RUN, self.top / "none", "--check"], capture_output=True, text=True); self.assertEqual(done.returncode, 2); self.assertIn("no such folder", done.stderr)

    def test_dry_run_counts_and_sends_nothing(self):
        for n in (1, 2, 3):
            self.add(n, f"Thing {n}.")
        was = self.all_files(); done = self.run_it("--dry-run"); got = json.loads(done.stdout)
        self.assertEqual((done.returncode, got["requests"], got["to_check"]), (0, 3, ["001-x.md", "002-x.md", "003-x.md"])); self.assertGreater(got["tokens"], 3000); self.assertGreater(got["dollars"], 0)
        self.assertEqual((self.all_files(), self.calls()), (was, 0))
        self.answer(); self.assertEqual(self.run_it().returncode, 0); self.assertEqual(self.calls(), 3)
        got = json.loads(self.run_it("--dry-run").stdout); self.assertEqual((got["requests"], got["tokens"]), (0, 0))

    def test_with_no_options_it_sends_nothing(self):
        """Nobody is there to say yes. What costs nothing is done all the same, and the rest is said."""
        self.answer(); self.add(1, PAY); self.add(2, "Tea.")
        for words in ((), ("--only", "docs/adr/001-x.md")):
            done = self.plain(*words); self.assertEqual((done.returncode, self.calls()), (1, 0)); self.assertIn(f"This takes {1 if words else 2} request", done.stderr); self.assertIn("--yes", done.stderr)
            self.assertIn("ADR-001 has to be checked", self.page()); self.assertEqual(json.loads(done.stdout)["to_check"], ["001-x.md", "002-x.md"])
        self.assertEqual(self.plain("--yes").returncode, 0); self.assertEqual(self.calls(), 2)
        was = self.all_files(); self.assertEqual(self.plain().returncode, 0); self.assertEqual((self.all_files(), self.calls()), (was, 2))          # nothing is due, so no yes is needed

    def test_one_retry_and_no_more(self):
        self.add(1, PAY); (self.bin / "claude").write_text(f"#!/bin/sh\ncat > /dev/null\necho x >> {self.top}/calls\n[ $(wc -l < {self.top}/calls) = 1 ] && echo no || cat {self.top}/answer\n")
        self.answer(); done = self.plain("--yes"); self.assertEqual((done.returncode, self.calls()), (0, 2)); self.assertEqual(json.loads(done.stdout)["cost"]["requests"], 2)
        self.setUp(); self.add(1, PAY); self.answer("no"); self.assertEqual((self.plain("--yes").returncode, self.calls()), (2, 2))

    def test_an_agent_that_is_not_installed(self):
        self.add(1, PAY); done = subprocess.run([sys.executable, RUN, self.at, "--yes", "--json"], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "HOME": str(self.top), AGENT: "claude"})
        self.assertEqual(done.returncode, 2); self.assertIn("claude is not installed", done.stderr); self.assertEqual(json.loads(done.stdout)["cost"]["requests"], 0)

    def test_a_person_can_say_yes_or_no(self):
        for said, calls in (("y", 2), ("", 0), ("no", 0)):
            with self.subTest(said):
                self.setUp(); self.answer()
                for n in range(1, 3):
                    self.add(n, f"Thing {n}.")
                here, there = pty.openpty()
                os.write(here, f"{said}\n".encode())
                done = subprocess.run([sys.executable, RUN, self.at], stdin=there, capture_output=True, text=True, env={**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", AGENT: "claude"})
                os.close(here); os.close(there)
                self.assertIn("Go on?", done.stderr); self.assertEqual((self.calls(), done.returncode), (calls, 0 if calls else 1))

    def test_a_failed_check_is_not_called_done(self):
        self.add(1, PAY); self.answer("no"); done = subprocess.run([sys.executable, RUN, self.at, "--yes"], capture_output=True, text=True, env={**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", AGENT: "claude"})
        self.assertEqual(done.returncode, 2); self.assertIn("but 1 still to check", done.stdout); self.assertEqual(self.calls(), 2); self.assertNotIn("No older decision", done.stdout)

    def test_only_one_file_starts_a_model(self):
        starts = [str(f.relative_to(ROOT)) for f in (ROOT / "src").rglob("*.py") if any(a in f.read_text() for a in ('"claude"', '"codex"', '"cortex"')) and "Popen" in f.read_text().replace('Popen(["git"', "")]
        self.assertEqual(starts, [f"src/{NAME}/model.py"])
        self.assertEqual([f.name for f in (ROOT / "src").rglob("*.py") if "model.ask(" in f.read_text()], ["notice.py"])


class ByHand(Base):
    """Agents and people edit the files that kp makes. It never says checked for what the model did not see, and drops nothing without a word."""

    def setUp(self):
        super().setUp()
        self.add(1, PAY); self.go(1); self.add(2, "Pay in 45 days."); self.go(2, part(1, "Pay by card.", "By card.", "Who pays late fees?")); self.add(3, "Tea."); self.go(3)
        self.record = lambda n: self.at / f"docs/now/{n:03d}-x.json"
        (self.top / "answer").write_text(json.dumps({"result": '{"changes": [], "answered": [], "line": "x"}'}))

    git, commit = Branches.git, Branches.commit

    def edit(self, file, old, new):
        text = file.read_text(); self.assertIn(old, text); file.write_text(text.replace(old, new, 1))

    def change(self, n, **what):
        record = json.loads(self.record(n).read_text()); record.update(what); self.record(n).write_text(json.dumps(record, indent=1) + "\n")

    def check(self):
        done = self.run_it("--check"); return done.returncode, json.loads(done.stdout)

    def stops(self, *words):
        """Nothing is changed and nothing is asked, the words are shown, and --set-aside keeps them and goes on."""
        was, calls = self.all_files(), self.calls(); self.assertEqual(self.check()[0], 1)
        for how in ((), ("--yes",), ("--rebuild",)):
            done = self.plain(*how); self.assertEqual((done.returncode, self.calls()), (2, calls), done.stderr); self.assertEqual(self.all_files(), was)
            for word in (*words, "Nothing was changed", "docs/adr/", "--set-aside"):
                self.assertIn(word, done.stderr)
        done = self.plain("--set-aside"); self.assertNotEqual(done.returncode, 2, done.stderr); kept = (self.at / "docs/set-aside.md").read_text()
        for word in words:
            self.assertIn(word, kept)
        seen = self.all_files(); self.plain("--set-aside"); self.assertEqual(self.all_files(), seen)

    # what the model did not see is not called checked

    def test_a_file_that_is_not_read_is_not_called_checked(self):
        for name in ("eat-cake.md", "004-cake.markdown", "004-cake.txt", "4_cake.MD", "more/004-cake.md", "../decisions/004-cake.md"):
            with self.subTest(name):
                self.setUp(); file = self.at / "docs/adr" / name; file.parent.mkdir(exist_ok=True); file.write_text("# 4. Cake\n\nEat cake.\n")
                code, got = self.check(); self.assertEqual((code, len(got["not_read"])), (1, 1)); done = self.plain("--yes"); self.assertEqual(done.returncode, 1); self.assertEqual(self.calls(), 3)
        self.setUp(); (self.at / "docs/adr/img").mkdir(); (self.at / "docs/adr/img/1.png").write_text("x"); (self.at / "docs/adr/img/notes.md").write_text("x"); (self.at / "docs/adr/README.md").write_text("x"); self.assertEqual(self.check()[0], 0)

    def test_a_status_that_is_not_understood_is_not_called_checked(self):
        self.add(4, "Cake.", status="LGTM"); self.rebuild(); code, got = self.check(); self.assertEqual((code, got["not_read"]), (1, ["docs/adr/004-x.md"]))

    def test_an_edited_fingerprint_does_not_count(self):
        self.edit(self.file(3), "Tea.", "Coffee."); self.change(3, key=gather.load(self.at).adrs["003-x"].key)
        self.assertEqual(self.rebuild()["to_check"], ["003-x.md"]); self.assertIn("edited in its record what was compared", self.page()); self.assertEqual(self.check()[0], 1)
        self.setUp(); self.change(3, seen="00000000"); self.assertIn("003-x.md", self.rebuild()["to_check"])

    def test_a_record_that_was_made_by_hand_does_not_count(self):
        self.add(4, "Cake."); project = gather.load(self.at); keys = " ".join(a.key for n, a in project.adrs.items() if n != "004-x")
        self.record(4).write_text(json.dumps({"key": project.adrs["004-x"].key, "line": "Cake", "changes": [], "after": None, "answered": [], "seen": keys}))
        self.assertEqual(self.rebuild()["to_check"], ["004-x.md"]); self.assertIn("its record has no seal", self.page())

    def test_an_edited_answer_counts_and_the_page_says_so(self):
        self.change(3, line="Coffee"); self.assertEqual(self.rebuild()["to_check"], []); self.assertIn("- 003 Coffee", self.page()); self.assertIn("The answer about ADR-003 was edited by hand", self.page())

    # what somebody wrote is not dropped

    def test_a_fact_in_the_page(self):
        self.edit(self.at / "docs/now.md", "- 003", "- The key rotates on Monday.\n- 003"); self.stops("The key rotates on Monday.")

    def test_a_line_of_the_page_that_was_reworded(self):
        self.edit(self.at / "docs/now.md", "line of 3", "green tea"); self.add(4, "Cake."); self.stops("- 003 green tea")

    def test_a_fact_in_a_block(self):
        self.edit(self.file(1), "<!-- /now -->", "Refunds take five days.\n\n<!-- /now -->"); self.stops("Refunds take five days.")

    def test_a_mark_that_somebody_made(self):
        self.edit(self.file(3), "## Status", f"{adr.OPEN}\n\n**Replaced by ADR-002.**\n\n{adr.CLOSE}\n\n## Status"); self.stops("**Replaced by ADR-002.**")

    def test_a_note_in_a_record(self):
        self.edit(self.record(3), "{", "{ remember the milk"); self.stops("remember the milk")
        self.setUp(); self.change(3, note="remember the milk"); self.edit(self.file(3), "Tea.", "Coffee."); self.stops("remember the milk")
        self.setUp(); self.change(3, note="remember the milk"); self.file(3).unlink(); self.stops("remember the milk")

    def test_a_correction_that_no_longer_counts(self):
        self.change(3, line="Coffee, said the owner"); self.rebuild(); self.edit(self.file(3), "Tea.", "Milk."); self.stops("Coffee, said the owner")

    def test_what_belongs_to_nobody_here_is_left_alone(self):
        (self.at / "docs/now/notes.md").write_text("x"); (self.at / "docs/now/extra.json").write_text('{"a": 1}'); self.rebuild(); self.assertEqual(self.check()[0], 0); self.assertTrue((self.at / "docs/now/extra.json").exists())

    def test_what_kp_wrote_itself_never_stops_it(self):
        """Also when nothing was committed in between, and when a line is only gone."""
        self.edit(self.file(2), "45", "50"); self.rebuild(); self.edit(self.file(2), "50", "45"); self.rebuild(); self.file(2).unlink(); self.rebuild()
        self.edit(self.at / "docs/now.md", "- 003 line of 3\n", ""); self.rebuild(); self.assertIn("- 003 line of 3", self.page()); (self.at / "docs/now.md").unlink(); self.rebuild()

    def test_half_a_block(self):
        for gone in (adr.OPEN, adr.CLOSE):
            with self.subTest(gone):
                self.setUp(); self.edit(self.file(1), gone + "\n", ""); was = self.all_files(); done = self.plain("--yes")
                self.assertEqual((done.returncode, self.all_files()), (2, was)); self.assertIn("docs/adr/001-x.md has only one end of the block", done.stderr)

    # two branches

    def fork(self, a, b):
        self.git("init", "-qb", "main"); self.commit("base"); self.git("checkout", "-qb", "a"); a(); self.commit("a"); self.git("checkout", "-q", "main"); self.git("checkout", "-qb", "b"); b(); self.commit("b")
        self.git("merge", "a", ok=False); return self.git("diff", "--name-only", "--diff-filter=U").stdout.split()

    def test_both_checked_the_same_words(self):
        def one(line): return lambda: (self.add(4, "Cake."), self.go(4, line=line))
        got = []
        for order in (("one", "two"), ("two", "one")):
            self.setUp(); self.assertIn("docs/now/004-x.json", self.fork(*map(one, order))); calls = self.calls()
            done = self.plain(); self.assertEqual((done.returncode, self.calls()), (0, calls), done.stderr); self.assertIn("One was kept", done.stderr); self.assertEqual(self.check()[0], 0); got.append(self.page())
        self.assertEqual(*got)                               # the same one, whoever merges

    def test_the_answer_that_found_more_is_kept(self):
        self.fork(lambda: (self.add(4, "Pay cash."), self.go(4)), lambda: (self.add(4, "Pay cash."), self.go(4, whole(2)))); self.rebuild(); self.assertIn("Replaced by ADR-004", self.adr(2))

    def test_a_correction_wins_and_two_need_a_person(self):
        def fix(line): return lambda: (self.change(3, line=line), self.rebuild())
        self.fork(fix("one"), lambda: (self.change(1, line="other"), self.rebuild())); self.rebuild(); self.assertIn("- 003 one", self.page())
        self.setUp(); self.fork(fix("one"), fix("two")); was = self.all_files(); done = self.plain(); self.assertEqual((done.returncode, self.all_files()), (2, was)); self.assertIn("corrected by hand in both branches", done.stderr)

    def test_a_fact_in_a_page_with_a_conflict(self):
        def page(): self.edit(self.at / "docs/now.md", "- 003", "- The key rotates on Monday.\n- 003")
        files = self.fork(lambda: (self.add(4, "Cake."), self.go(4)), lambda: (self.add(5, "Milk."), self.go(5), page())); self.assertEqual(sorted(files), ["docs/history.md", "docs/now.md"]); self.stops("The key rotates on Monday.")

    def test_a_page_that_git_merged_in_parts(self):
        self.fork(lambda: (self.add(4, "Pay cash."), self.go(4, whole(2))), lambda: (self.add(5, "Milk."), self.go(5), self.add(6, "Maybe.", status="proposed"), self.rebuild()))
        self.rebuild(); self.assertNotIn("<<<<", self.page())

    # another version of kp

    def old(self):
        """The project as the first version left it: no seals."""
        for file in (self.at / "docs/now").glob("*.json"):
            record = json.loads(file.read_text()); [record.pop(k) for k in ("about", "saw", "said")]; file.write_text(json.dumps(record, indent=1) + "\n")
        for file in (self.at / "docs/now.md", self.file(1)):
            lines = [line for line in file.read_text().splitlines(True) if not line.startswith("<!-- seal")]; file.write_text("".join(lines).rstrip("\n") + "\n")

    def test_a_project_of_the_first_version_is_taken_over_for_nothing(self):
        self.old(); self.assertEqual(self.check()[0], 1); calls = self.calls(); done = self.plain(); self.assertEqual((done.returncode, self.calls()), (0, calls), done.stderr); self.assertEqual(self.check()[0], 0)
        self.assertIn('"saw"', self.record(1).read_text())
        self.setUp(); self.old(); self.git("init", "-qb", "main"); self.commit("old"); self.file(2).unlink(); self.rebuild()       # its own lines do not count as written by hand

    def test_a_teammate_with_the_first_version(self):
        """It leaves a record and a page without seals. The decision is checked again, and its line is not taken for something that a person wrote."""
        self.add(4, "Cake."); self.go(4, line="cake"); record = json.loads(self.record(4).read_text()); [record.pop(k) for k in ("about", "saw", "said")]; self.record(4).write_text(json.dumps(record))
        page = self.at / "docs/now.md"; page.write_text(page.read_text().rpartition("\n<!-- seal")[0]); calls = self.calls()
        done = self.plain(); self.assertEqual((done.returncode, self.calls()), (1, calls), done.stderr); self.assertIn("or by an older kp", self.page()); self.assertEqual(self.plain("--yes").returncode, 0); self.assertEqual(self.check()[0], 0)

    def test_a_project_of_a_newer_version(self):
        text = self.page(); (self.at / "docs/now.md").write_text(text.replace("<!-- seal 3", "<!-- seal 4")); was = self.all_files()
        for how in ("--check", "--yes"):
            done = self.plain(how); self.assertEqual((done.returncode, self.all_files()), (2, was)); self.assertIn("newer kp than yours", done.stderr); self.assertIn("pull. Then", done.stderr)

    # the status in the header

    def test_a_status_in_the_header(self):
        """Moving it there asks nothing, both styles are read, and two that disagree stop everything."""
        self.add(4, "Cake."); self.go(4); file = self.file(4); old = file.read_text(); new = "---\nstatus: accepted\n---\n\n" + old.replace("## Status\n\naccepted\n\n", ""); self.assertNotEqual(old, new)
        calls = self.calls(); file.write_text(new); self.assertEqual(self.plain().returncode, 0); self.assertEqual(self.plain("--check").returncode, 0); self.assertEqual(self.calls(), calls)
        file.write_text(new.replace("status: accepted", "status: proposed")); self.plain(); self.assertEqual(gather.load(self.at).adrs[file.stem].status, "proposed")
        file.write_text("---\nstatus: accepted\n---\n\n" + old.replace("## Status\n\naccepted", "## Status\n\nproposed")); was = self.all_files()
        done = self.plain(); self.assertEqual(done.returncode, 2); self.assertIn("two states", done.stderr); self.assertIn("proposed", done.stderr); self.assertEqual(self.all_files(), was)

    # what changed since

    def test_what_changed_since_the_last_curate(self):
        main = lambda *words, ok=0: (lambda done: (self.assertEqual(done.returncode, ok, done.stderr), done.stdout)[1])(subprocess.run([sys.executable, ROOT / "main", "changes", self.at, *words], capture_output=True, text=True))
        main(ok=2)
        self.git("init", "-qb", "main"); main("--json", ok=2); self.commit("base"); self.assertIn("Nothing changed since", main()); self.assertIn("has the number 004", main())
        (self.at / "a.py").write_text("1"); self.commit("add a"); (self.at / "a.py").write_text("2"); (self.at / "b c.py").write_text("3"); was, calls = self.all_files(), self.calls()
        got = json.loads(main("--json")); self.assertEqual((got["files"], got["new"], len(got["commits"]), got["next"]), (["A a.py"], ["b c.py"], 1, 4)); self.assertEqual((self.all_files(), self.calls()), (was, calls))
        self.add(4, "Cake."); self.go(4); self.commit("decide"); self.assertEqual(json.loads(main("--json"))["files"], [])
        (self.at / "docs/now.md").write_text(self.page().replace("<!-- seal 3", "<!-- seal 4")); main(ok=2)


class Cost(Base):
    """Review finding 4: the cost of a run is that of all its requests, and what is unknown is not zero."""

    def answers(self, *all_of_them):
        """The stand-in gives these answers one after the other: (tokens in, tokens out, dollars), None for unknown, or "bad" with a cost."""
        for i, (use, bad) in enumerate(all_of_them, 1):
            said = "no" if bad else '{"changes": [], "answered": [], "line": "x"}'
            (self.top / f"answer{i}").write_text(json.dumps({"result": said, **({"usage": {"input_tokens": use[0], "output_tokens": use[1]}, "total_cost_usd": use[2]} if use else {})}))
        (self.bin / "claude").write_text(f"#!/bin/sh\ncat > /dev/null\necho x >> {self.top}/calls\ncat {self.top}/answer$(($(wc -l < {self.top}/calls)))\n")

    def run_cost(self, *words, code=0):
        done = self.run_it(*words); self.assertEqual(done.returncode, code, done.stderr); return json.loads(done.stdout)["cost"]

    def two(self, *answers):
        self.add(1, PAY); self.add(2, "Tea."); self.answers(*answers)

    def test_two_requests_add_up(self):
        self.two(((100, 2, .05), False), ((100, 2, .05), False)); self.assertEqual(self.run_cost(), {"requests": 2, "in": 200, "out": 4, "dollars": .1, "incomplete": False})
        self.assertEqual(self.run_cost(), {"requests": 0, "in": 0, "out": 0, "dollars": 0, "incomplete": False}); self.assertEqual(self.calls(), 2)

    def test_known_and_unknown(self):
        self.two(((100, 2, .05), False), (None, False)); self.assertEqual(self.run_cost(), {"requests": 2, "in": 100, "out": 2, "dollars": .05, "incomplete": True})

    def test_all_unknown_is_not_zero(self):
        self.two((None, False), (None, False)); self.assertEqual(self.run_cost(), {"requests": 2, "in": None, "out": None, "dollars": None, "incomplete": True})

    def test_a_request_that_failed_was_paid_too(self):
        self.two(((100, 2, .05), True), ((100, 2, .05), True), ((100, 2, .05), False)); self.assertEqual(self.run_cost(code=2), {"requests": 3, "in": 300, "out": 6, "dollars": .15, "incomplete": False})

    def test_no_answer_at_all_is_unknown(self):
        self.two(((100, 2, .05), False), (None, False), (None, False)); [(self.top / f"answer{n}").write_text("") for n in (2, 3)]; self.assertEqual(self.run_cost(code=2), {"requests": 3, "in": 100, "out": 2, "dollars": .05, "incomplete": True})

    def test_one_decision(self):
        self.two(((100, 2, .05), False)); self.assertEqual(self.run_cost("--only", "docs/adr/001-x.md"), {"requests": 1, "in": 100, "out": 2, "dollars": .05, "incomplete": False})
        self.assertEqual(self.run_cost("--only", "docs/adr/001-x.md")["requests"], 0)

    def test_a_person_sees_it_too(self):
        self.two(((100, 2, .05), False), (None, False)); done = subprocess.run([sys.executable, RUN, self.at, "--yes"], capture_output=True, text=True, env={**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", AGENT: "claude"})
        self.assertIn("Used 2 requests, 102 tokens, $0.05, and more: not every answer said what it took.", done.stdout)


class Anything(Base):
    """Random histories: whatever happens, the marks follow from the files, asking ends, and a second rebuild changes nothing."""

    def test_random_histories(self):
        (self.top / "answer").write_text("")
        for seed in range(int(os.environ.get("SEEDS", 150))):
            dice = random.Random(seed)
            for f in self.at.rglob("*"):
                if f.is_file():
                    f.unlink()

            def ask(prompt):
                """A model that changes things at random, but only what it was shown."""
                stands, _, rest = prompt.partition("# The new decision")
                later = rest.partition("# Decided after the new one")[2].partition("# What to do")[0]
                labels = lambda text: [l.split()[1] for l in text.splitlines() if l.startswith("### ")]
                edit = lambda k: dice.choice([whole(k, dice.choice(["", "Q?"])), part(k, f"rest {dice.randrange(99)}", "", dice.choice(["", f"Open {dice.randrange(99)}?"]))])
                after = {**edit(0), "by": dice.sample(labels(later), 1)} if labels(later) and dice.random() < .5 else None
                return json.dumps({"changes": [edit(k) for k in labels(stands) if dice.random() < .3], "answered": ["Q1"] if dice.random() < .3 else [], "line": "x", "after": after}), {}
            was, model.ask = model.ask, ask
            try:
                for _ in range(12):
                    n = dice.randrange(1, 9)
                    if dice.random() < .15 and self.file(n).exists():
                        self.file(n).unlink()
                    else:
                        self.add(n, f"Words {dice.randrange(99)}.", status=dice.choice(["accepted"] * 6 + ["proposed", "rejected", "deprecated"]))
                    project = command.rebuild(self.at)
                    if dice.random() < .6:
                        for turn in range(40):
                            due = notice.to_check(project, gather.view(project))
                            if not due:
                                break
                            project, _ = command.notice(self.at, project, next(iter(due)))
                        self.assertFalse(due, f"seed {seed}: asking does not end")
                    seen = self.all_files(); command.rebuild(self.at); self.assertEqual(self.all_files(), seen, f"seed {seed}")
                    for one in project.adrs.values():
                        self.assertEqual(adr.without_block(one.file.read_text()), one.text)
                for f in (self.at / "docs/adr").glob("*.md"):
                    f.unlink()
                self.add(20, "Last."); command.rebuild(self.at); self.assertEqual(list((self.at / "docs/now").glob("*.json")), [])
            finally:
                model.ask = was


class Kinds(Base):
    """Two kinds, dates, and the page with every decision so far."""

    def git(self, *words, on="2026-02-03"):
        day = f"{on}T12:00:00"
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-C", self.at, *words], check=True, capture_output=True, text=True, env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_AUTHOR_DATE": day, "GIT_COMMITTER_DATE": day}).stdout

    def head(self, n, *lines):
        self.file(n).write_text("\n".join(["---", *lines, "---", ""]) + self.adr(n))

    def commit(self, on="2026-02-03"):
        self.git("init", "-q"); self.git("add", "-A"); self.git("commit", "-qm", "x", on=on)

    def past(self):
        return (self.at / "docs/history.md").read_text()

    def row(self, n):
        return [c.strip() for c in next(line for line in self.past().splitlines() if line.startswith(f"| {n:03d} ")).split(" | ")]

    def fine(self):
        done = self.run_it("--check"); self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_kind_and_date_ask_nothing_and_sort_the_page(self):
        for n in (1, 2, 3):
            self.add(n, f"Tea {n}."); self.go(n)
        self.assertIn("## No kind given: 3\n\n- 001", self.page()); calls = self.calls()
        self.head(1, "kind: choice", "date: 2025-01-02"); self.head(3, "Kind: 'Architecture'  # hard to undo", "date: 2025-03-04T10:00:00Z"); self.assertEqual(self.plain().returncode, 0); self.assertEqual(self.calls(), calls); self.fine()
        page = self.page(); places = [page.index(x) for x in ("## Architecture", "- 003", "## Choices", "- 001", "## No kind given: 1", "- 002")]; self.assertEqual(places, sorted(places)); self.assertNotIn("To look at", page)
        self.assertEqual((self.row(1)[1], self.row(1)[3], self.row(3)[1], self.row(3)[3], self.row(2)[3]), ("2025-01-02", "choice", "2025-03-04", "architecture", "-"))

    def test_a_kind_or_a_date_that_nobody_understands_is_named(self):
        self.add(1, "Tea."); self.head(1, "kind: tool", "date: 2026-13-45"); self.go(1); self.assertIn('its kind "tool" is neither', self.page()); self.assertIn('its date "2026-13-45" is no day', self.page()); self.assertIn("No kind given: 1", self.page())

    def test_the_whole_of_a_long_one_is_sent(self):
        """A change that stands only deep in the reasoning, on either side."""
        long = lambda n, deep: f"---\nstatus: accepted\nkind: architecture\n---\n\n# {n}. T{n}\n\n## Context\n\n" + "Much happened before. " * 400 + f"\n\n### Then\n\n{deep}\n\n## Options considered\n\n1. **Tea** (chosen).\n2. **Milk.** Lost: it turns.\n\n## Decision\n\nD{n}.\n\n## Consequences\n\n- **More.** The key rotates {n} times.\n"
        self.file(1).write_text(long(1, "The cellar opens at nine.")); self.go(1); self.file(2).write_text(long(2, "Nobody uses the cellar any more.")); self.go(2, part("001", "D1."))
        for words in ("The cellar opens at nine.", "Nobody uses the cellar any more.", "Lost: it turns.", "The key rotates 1 times.", "The key rotates 2 times."):
            self.assertIn(words, self.asked())

    def test_what_became_of_each(self):
        for n in range(1, 5):
            self.add(n, f"Tea {n}.", title="Tea | [milk](x)" if n == 1 else None)
        self.go(1); self.go(2); self.go(3, whole("001"), part("002", "Tea.")); self.go(4); self.add(5, "Beer.", status="proposed"); self.add(6, "Wine.", status="rejected"); self.add(7, "Rum.", status="superseded by ADR-004"); self.add(8, "Gin."); self.rebuild()
        self.assertEqual([self.row(n)[-1].rstrip(" |") for n in range(1, 9)], ["replaced by ADR-003", "holds in part, changed by ADR-003", "holds", "holds", "proposed", "rejected", "superseded by ADR-004", "holds, not checked yet"]); self.assertNotIn("001 ", self.page().split("## To look at")[0].replace("ADR-001", ""))
        self.go(8); self.fine(); was = self.all_files(); self.rebuild(); self.assertEqual(self.all_files(), was)

    def test_a_date_comes_from_the_file_then_from_git_and_stays(self):
        self.add(1, "Tea."); self.go(1); (self.at / "docs/history.md").unlink(); (self.at / "docs/now.md").unlink(); self.commit("2026-02-03")
        self.file(2).write_text("# 2. T2\n\n## Status\n\naccepted\n\n## Date\n\n2025-11-29\n\n## Decision\n\nMilk.\n\n## Review Date\n\n2027-01-01\n"); self.go(2)
        self.assertEqual((self.row(1)[1], self.row(2)[1]), ("2026-02-03", "2025-11-29")); self.commit("2026-04-05"); self.fine()
        self.git("mv", "docs/adr/001-x.md", "docs/adr/001-tea.md"); self.rebuild(); self.assertEqual(self.row(1)[1], "2026-02-03"); self.assertEqual(self.past().count("| T1") + self.past().count("[T1]"), 1); self.assertNotIn("deleted", self.past())
        self.git("add", "-A"); self.git("commit", "-qm", "y", on="2026-05-06"); here = self.at; page = here / "docs/history.md"                      # and where Git knows less, the page still says it
        def shallow(name):
            self.at = here; far = self.top / name; subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{here}", far], check=True, capture_output=True); self.at = far
        shallow("a"); self.fine(); (self.at / "docs/history.md").unlink(); self.rebuild(); self.assertEqual(self.row(1)[1], "2026-02-03")
        page.unlink(); self.at = here; self.git("add", "-A"); self.git("commit", "-qm", "z"); shallow("b"); self.rebuild(); self.assertEqual(self.row(1)[1], "unknown")

    def test_a_new_one_has_the_day_of_its_first_curate(self):
        self.add(1, "Tea."); self.go(1); day = self.row(1)[1]; self.assertRegex(day, r"^20\d\d-\d\d-\d\d$"); self.commit("2031-01-01"); self.fine(); self.rebuild(); self.assertEqual(self.row(1)[1], day)

    def test_a_deleted_one_keeps_its_line_when_it_was_committed(self):
        for n in (1, 2):
            self.add(n, f"Tea {n}."); self.go(n)
        self.commit(); self.add(3, "Milk."); self.go(3); self.file(3).unlink(); self.rebuild(); self.assertNotIn("T3", self.past()); self.fine()
        self.file(1).unlink(); self.assertEqual(self.run_it("--check").returncode, 1); self.rebuild(); self.assertIn("| T1 (`001-x.md`) | - | - | deleted |", self.past()); self.fine(); self.commit("2026-03-03"); self.fine(); self.rebuild(); self.fine()
        self.git("checkout", "-q", "HEAD~1", "--", "docs/adr"); self.rebuild(); self.assertNotIn("deleted", self.past()); self.assertIn("[T1]", self.past())

    def test_a_push_sees_the_page_too(self):
        self.add(1, "Tea."); self.go(1); self.commit(); check = lambda: subprocess.run([sys.executable, RUN, "--pushed"], cwd=self.at, input=f"refs/heads/main {self.git('rev-parse', 'HEAD').strip()} refs/heads/main {'0' * 40}\n", capture_output=True, text=True)
        self.assertEqual(check().returncode, 0, check().stderr); (self.at / "docs/history.md").unlink(); self.commit(); self.assertEqual(check().returncode, 1); self.assertIn("docs/history.md", check().stderr)

    def test_words_in_the_page_by_hand_are_kept(self):
        self.add(1, "Tea."); self.go(1); self.commit(); file = self.at / "docs/history.md"; file.write_text(self.past().replace("| holds |", "| holds, says Kim |") + "We chose tea in the cellar.\n"); was = self.all_files()
        done = self.run_it("--rebuild"); self.assertEqual(done.returncode, 2); self.assertIn("We chose tea in the cellar.", done.stderr); self.assertIn("says Kim", done.stderr); self.assertEqual(self.all_files(), was)
        self.assertEqual(self.run_it("--rebuild", "--set-aside").returncode, 0); self.assertIn("in the cellar", (self.at / "docs/set-aside.md").read_text()); self.assertNotIn("Kim", self.past()); self.assertEqual(self.row(1)[1], self.row(1)[1]); self.fine()

    def test_what_an_author_says_is_compared_and_never_believed(self):
        self.add(1, "Tea."); self.go(1); self.add(2, "Milk."); self.go(2); self.add(3, "No tea."); plain = adr.read_adr(self.file(3), self.adr(3)).key
        self.head(3, "kind: choice", "changes: [2]"); self.assertEqual(adr.read_adr(self.file(3), self.adr(3)).key, plain)
        self.rebuild(); self.assertIn("ADR-003 has to be checked", self.page()); self.assertIn("It changes ADR-002 (declared, not checked).", self.page()); self.assertEqual(self.row(3)[4], "ADR-002 (declared, not checked)")
        self.assertIn("- 002 line of 2\n", self.page()); self.assertNotIn("<!-- now:", self.adr(2)); self.assertEqual(self.run_it("--check").returncode, 1)          # it is no mark, and still due
        self.go(3, whole("001")); self.assertNotIn("changes", self.asked().split("T3")[1]); self.assertNotIn("declared", self.page())
        self.assertIn("- ADR-003 says that it changes ADR-002, but the check found no change.\n", self.page()); self.assertIn("- ADR-003 also changes ADR-001, as the check found.", self.page())
        self.assertEqual((self.row(3)[4], self.row(1)[-1], self.row(2)[-1]), ("ADR-001", "replaced by ADR-003 |", "holds |")); calls = self.calls(); self.assertIn("To look at: ADR-003 says", subprocess.run([sys.executable, RUN, self.at, "--check"], capture_output=True, text=True).stdout)
        self.file(3).write_text(self.adr(3).replace("changes: [2]", "changes: [1]")); self.assertEqual(self.plain().returncode, 0); self.assertNotIn("To look at", self.page()); self.assertEqual(self.calls(), calls); self.fine()

    def test_the_request_is_the_same_with_and_without_it(self):
        self.add(1, "Tea."); self.go(1); self.add(2, "Milk."); self.go(2); was = (self.top / "asked").read_bytes(); self.at = self.top / "q"; (self.at / "docs/adr").mkdir(parents=True)
        self.add(1, "Tea."); self.go(1); self.add(2, "Milk."); self.head(2, "kind: architecture", "date: 2026-01-02", "changes: [1]"); self.go(2); self.assertEqual((self.top / "asked").read_bytes(), was)

    def test_a_number_that_cannot_be_right_is_named(self):
        for n in (1, 2, 3):
            self.add(n, f"Tea {n}."); self.go(n)
        self.head(2, "changes: [9, 3, 2]"); self.rebuild(); page = self.page()
        for number, why in (("009", "there is no decision with that number"), ("003", "it is no older decision"), ("002", "it is no older decision")): self.assertIn(f"ADR-002 says that it changes ADR-{number}, but {why}.", page)
        self.head(1, "changes: soon"); self.rebuild(); self.assertIn('ADR-001: its changes "soon" are no list of numbers', self.page())

    def test_only_who_uses_the_line_hears_that_it_is_short(self):
        self.add(1, "Tea."); self.go(1); self.add(2, "No tea."); self.go(2, whole("001")); self.assertNotIn("To look at", self.page())
        self.head(2, "changes: []"); self.rebuild(); self.assertIn("ADR-002 also changes ADR-001", self.page())

    def test_a_proposed_one_says_what_it_would_change(self):
        self.add(1, "Tea."); self.go(1); self.add(2, "Milk.", status="proposed"); self.head(2, "changes: 1"); self.rebuild()
        self.assertIn("- 002 T2; changes ADR-001 (declared, not checked)", self.page()); self.assertEqual(self.row(2)[4], "ADR-001 (declared, not checked)"); self.assertEqual(self.row(1)[-1], "holds |"); self.fine()

    def test_every_way_to_write_the_list(self):
        for text, want in (("[6, 8]", [6, 8]), ("[]", []), ("", []), ("6", [6]), ("[ADR-006, '008']  # two", [6, 8]), ("\n  - 6\n- ADR-8-tea", [6, 8]), ("none", []), ("[006-pay-later]", [6])):
            self.assertEqual(adr.named(f"---\nstatus: accepted\nchanges: {text}\ndate: 2026-01-02\n---\n"), (want, []), text)
        for text in ("[6,", "6-8", "[six]", "[[6]]"): self.assertTrue(adr.named(f"---\nchanges: {text}\n---\n")[1], text)
        self.assertEqual(adr.named("---\nstatus: accepted\n---\n"), (None, []))

    def test_no_request_fills_a_cache(self):
        (self.bin / "claude").write_text(f"#!/bin/sh\ncat > /dev/null\necho \"$DISABLE_PROMPT_CACHING\" > {self.top}/cache\ncat {self.top}/answer\n"); self.add(1, "Tea."); self.go(1); self.assertEqual((self.top / "cache").read_text(), "1\n")

    def data(self, n, sets, *more, words="", title=None, status="accepted"):
        self.file(n).write_text("\n".join(["---", f"status: {status}", "kind: choice", *more, "sets:", *(f"  {k}: {v}" for k, v in sets.items()), "---", "", f"# {n}. {title or f'T{n}'}", "", *(["## Decision", "", words, ""] if words else []), "## Why", "", "Kim said so.", ""]))

    def settings(self, *more):
        done = subprocess.run([sys.executable, ROOT / "main", "settings", self.at, *more], capture_output=True, text=True); self.assertEqual(done.returncode, 0, done.stderr); return done.stdout

    def test_a_setting_that_is_set_again_changes_that_name_alone(self):
        self.data(1, {"tables": "pandas", "charts": "matplotlib"}); self.go(1, line="something else"); self.assertIn("- 001 tables = pandas, charts = matplotlib\n", self.page())
        self.data(2, {"tables": "polars"}); self.rebuild(); self.assertIn("- 001 charts = matplotlib (in part; changed by ADR-002)", self.page())              # before any model was asked
        self.assertIn("ADR-002 sets tables to polars, and ADR-001 to pandas. Nobody compared the two yet; the later one counts.", self.page())
        self.go(2, part("001", "Charts are drawn with matplotlib.")); self.assertIn("decision: The setting tables is pandas.\ndecision: The setting charts is matplotlib.\nwhy: Kim said so.", self.asked())
        self.assertIn("This still holds: The setting charts is matplotlib.", self.adr(1)); self.assertNotIn("To look at", self.page()); self.fine()
        self.data(3, {"charts": "plotly"}); self.go(3, whole("001")); self.assertIn("what is left of it: The setting charts is matplotlib.", self.asked()); self.assertIn("**Replaced by ADR-002 and ADR-003.**", self.adr(1)); self.assertNotIn("- 001", self.page()); self.fine()
        self.assertEqual(self.settings(), "charts  plotly  (ADR-003)\ntables  polars  (ADR-002)\n"); self.assertEqual(json.loads(self.settings("--json"))[0]["decision"], "003-x.md")

    def test_the_values_win_over_the_model(self):
        self.data(1, {"tables": "pandas", "charts": "matplotlib"}); self.go(1); self.data(2, {"tables": "polars", "charts": "Matplotlib"})
        self.go(2); self.assertIn("- 001 charts = matplotlib (in part", self.page()); self.assertIn("- ADR-002 and ADR-001 both set tables, to different values, but the check did not say so. The later one counts.", self.page()); self.fine()
        self.go(2); self.setUp(); self.data(1, {"tables": "pandas"}); self.go(1); self.data(2, {"tables": "pandas"}); self.go(2, whole("001"))
        self.assertIn("- 001 tables = pandas\n", self.page()); self.assertNotIn("<!-- now:", self.adr(1)); self.assertIn("both set tables, to the same value, but the check says that the older one no longer holds. It holds.", self.page()); self.fine()

    def test_a_clash_that_no_name_shows_is_the_models(self):
        self.data(1, {"tables": "pandas", "charts": "matplotlib"}); self.go(1); self.add(2, "Charts are drawn in the browser with D3."); self.go(2, part("001", "Tables are pandas.", "Tables: pandas."))
        self.assertIn("- 001 Tables: pandas. (in part; changed by ADR-002)", self.page()); self.assertEqual(self.settings(), "tables  pandas  (ADR-001)\n"); self.assertNotIn("To look at", self.page())
        self.data(3, {"tables": "polars"}); self.go(3, whole("001")); self.assertIn("**Replaced by", self.adr(1)); self.fine()

    def test_settings_beside_sentences(self):
        self.data(1, {"environment": "uv", "python": '"3.12"  # for now'}, words="Both files are committed. Add a package with uv add."); self.go(1, line="uv, both files committed."); self.assertIn("- 001 uv, both files committed.\n", self.page())
        self.data(2, {"python": "3.13"}); self.rebuild(); self.assertIn("This still holds: The setting environment is uv. Both files are committed. Add a package with uv add.", self.adr(1))
        self.go(2, part("001", "The environment is uv. Both files are committed. Add a package with uv add.", "environment uv, both files.")); self.assertIn("- 001 environment uv, both files. (in part", self.page()); self.assertNotIn("To look at", self.page()); self.fine()
        (self.at / "docs/now/002-x.json").unlink(); self.go(2, part("001", "It is uv on 3.12. Both files are committed.")); self.assertIn("- 001 environment = uv; Both files are committed. (in part", self.page()); self.assertIn("both set python, to different values", self.page())

    def test_settings_are_words_and_ask_once(self):
        self.data(1, {"tables": "pandas"}); self.go(1); calls = self.calls(); self.data(1, {"tables": "polars"}); self.assertEqual(self.run_it("--check").returncode, 1); self.go(1); self.assertEqual(self.calls(), calls + 1); self.fine()
        self.data(2, {"tables": "duckdb"}, status="proposed"); self.rebuild(); self.assertIn("- 001 tables = polars\n", self.page()); self.assertNotIn("duckdb", self.settings())

    def test_a_setting_that_is_no_flat_name_with_a_plain_value(self):
        for lines in ("sets: {tables: pandas}", "sets:\n  Tables: pandas", "sets:\n  tables:\n    small: pandas", "sets:\n  tables: [a, b]", "sets:\n  tables:", "sets:\n  - tables", "sets:\n  tables: a\n  tables: b", "sets:\n  data frames: a", "sets:\n  a: b: c"):
            with self.subTest(lines):
                self.file(1).write_text(f"---\nstatus: accepted\nkind: choice\n{lines}\n---\n\n# 1. T\n\n## Why\n\nX.\n"); done = self.plain("--check"); self.assertEqual(done.returncode, 2, done.stdout); self.assertIn("001-x.md", done.stderr); self.assertIn("tables: pandas", done.stderr)
        self.file(1).write_text("---\nstatus: accepted\nkind: architecture\nsets:\n  a: b\n---\n\n# 1. T\n"); self.assertIn("belong in a decision of the kind choice", self.plain("--check").stderr)

    def test_two_branches_set_one_name(self):
        self.add(1, "Tea."); self.go(1); self.commit(); main = self.git("branch", "--show-current").strip()
        self.git("checkout", "-qb", "b"); self.data(2, {"tables": "pandas"}); self.go(2); self.commit(); self.git("checkout", "-q", main); self.data(3, {"tables": "polars"}); self.go(3); self.commit()
        subprocess.run(["git", "-C", self.at, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "merge", "-q", "b"], capture_output=True); self.rebuild()
        self.assertIn("ADR-003 sets tables to polars, and ADR-002 to pandas. They came from two branches, and the later one counts.", self.page()); self.assertEqual(self.settings(), "tables  polars  (ADR-003)\n")
        self.file(3).write_text(self.adr(3).replace("sets:", "changes: [2]\nsets:")); self.rebuild(); self.assertNotIn("To look at", self.page()); self.fine()

    def test_a_new_name_is_mentioned_and_stops_nothing(self):
        self.data(1, {"tables": "pandas"}); see = lambda: subprocess.run([sys.executable, RUN, self.at, "--dry-run"], capture_output=True, text=True).stdout; self.assertIn(f"New name in ADR-001: tables. The names in use: {NAME} settings", see()); self.go(1)
        self.data(2, {"tables": "polars", "dataframes": "polars"}); self.assertIn("New name in ADR-002: dataframes.", see()); self.assertNotIn("New name in ADR-002: tables", see())

    def test_two_branches_meet(self):
        self.add(1, "Tea."); self.go(1); self.commit(); main = self.git("branch", "--show-current").strip()
        self.git("checkout", "-qb", "b"); self.add(2, "Milk."); self.go(2); self.commit(); self.git("checkout", "-q", main); self.add("003-y.md", "Rum."); self.go("003-y.md"); self.commit()
        with self.assertRaises(subprocess.CalledProcessError): self.git("merge", "b")
        self.rebuild(); self.assertEqual([self.row(n)[0] for n in (1, 2, 3)], ["| 001", "| 002", "| 003"]); self.assertNotIn("<<<", self.past()); self.assertNotIn("deleted", self.past())


if __name__ == "__main__":
    unittest.main()
