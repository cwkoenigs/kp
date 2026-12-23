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
from core import NAME, model  # noqa: E402
from core.curate import adr, command, gather, notice  # noqa: E402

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
        self.assertIn("ADR-002 says that it changes ADR-001, but the comparison found nothing.", self.page())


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
        for agent, says, code, words in (("cortex", f"echo '{print_mode}' >&2", 1, ("Cortex Code works for a person, but this account may not", print_mode, "CORE_AGENT=claude")),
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
        self.assertEqual(files, ["docs/now.md"])
        got = self.rebuild(); self.assertNotIn("<<<<", self.page())
        self.assertIn("(in part; changed by ADR-003)", self.page()); self.assertIn("(in part; changed by ADR-004)", self.page())
        self.assertEqual(got["to_check"], ["004-x.md"]); self.assertIn("ADR-004 has to be checked: it was never compared with ADR-003", self.page())
        self.go(4, part(2, "Ship by post.")); self.assertIn("45 days", self.asked()); self.assertNotIn("To look at", self.page())

    def test_the_same_number_on_both(self):
        files = self.two(lambda: (self.add("003-pay.md", "Pay in 45 days."), self.go("003-pay.md", part(1, "Pay by card."))), lambda: (self.add("003-ship.md", "Ship on Fridays."), self.go("003-ship.md", part(2, "Ship by post."))))
        self.assertEqual(files, ["docs/now.md"])
        self.rebuild(); self.assertIn("2 files have the number 003", self.page()); self.assertIn("Changed in part by ADR-003-ship", self.adr(2))
        self.file("003-ship.md").rename(self.file("004-ship.md")); self.rebuild(); self.assertNotIn("have the number", self.page()); self.assertIn("Changed in part by ADR-004.", self.adr(2))

    def test_the_same_old_file_on_both(self):
        files = self.two(lambda: (self.add(3, "Pay in 45 days."), self.go(3, part(1, "Pay by card."))), lambda: (self.add(4, "Pay by bank."), self.go(4, part(1, "Pay in 30 days."))))
        self.assertEqual(set(files), {"docs/now.md", "docs/adr/001-x.md"})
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
        self.go(2); done = self.run_it("--check"); self.assertEqual((done.returncode, json.loads(done.stdout)), (0, {"to_check": [], "out_of_date": []}))

    def test_check_sees_every_file_that_is_out_of_date(self):
        def begin():
            self.setUp(); self.add(1, PAY); self.go(1); self.add(2, "Pay in 45 days."); self.go(2, part(1, "Pay by card."))
            self.assertEqual(self.run_it("--check").returncode, 0)
        for name, harm in {"deleted": lambda: self.file(2).unlink(), "mark gone": lambda: self.file(1).write_text(adr.without_block(self.adr(1))), "page": lambda: (self.at / "docs/now.md").write_text("x"),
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
        starts = [str(f.relative_to(ROOT)) for f in (ROOT / "src").rglob("*.py") if any(a in f.read_text() for a in ('"claude"', '"codex"', '"cortex"')) and "Popen" in f.read_text()]
        self.assertEqual(starts, [f"src/{NAME}/model.py"])
        self.assertEqual([f.name for f in (ROOT / "src").rglob("*.py") if "model.ask(" in f.read_text()], ["notice.py"])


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


if __name__ == "__main__":
    unittest.main()
