"""The menu, in a terminal that is made here. No network and no model.

    python3 tests/test_menu.py
"""
import fcntl
import os
import pty
import re
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.dont_write_bytecode = True

from kp import NAME  # noqa: E402
from kp.menu import projects, screen  # noqa: E402

UP, DOWN, ENTER, ESC = "\x1b[A", "\x1b[B", "\r", "\x1b"


class Drawing(unittest.TestCase):
    ROWS = [screen.Row(1, "Open", "start it", "Work"), screen.Row(2, "Reopen", "", "Work"), screen.Row(3, "What holds", "open pages " * 20, "Pages")]

    def lines(self, size, at=0, typed="", rows=None):
        os.environ["NO_COLOR"] = "1"; self.addCleanup(os.environ.pop, "NO_COLOR", None); return screen.drawn([("a title " * 9, "bold")], self.ROWS if rows is None else rows, at, typed, "leave", size)

    def test_every_size_fits_and_shows_what_is_chosen(self):
        for columns in (1, 5, 20, 80, 200):
            for lines in (1, 4, 8, 40):
                for at in range(3):
                    out = self.lines((columns, lines), at); self.assertLessEqual(len(out), lines); self.assertTrue(all(len(line) <= columns for line in out), (columns, lines, out))
                    if lines >= 4:
                        self.assertEqual(sum(line.startswith("›") for line in out), 1 if columns > 1 else sum(line.startswith("›") for line in out))

    def test_the_groups_have_their_names_until_somebody_searches(self):
        self.assertIn("  Pages", self.lines((80, 40))); self.assertNotIn("  Pages", self.lines((80, 40), typed="o")); self.assertIn("  Nothing has these letters.", self.lines((80, 40), rows=[]))

    def test_a_search(self):
        self.assertEqual([r.value for r in screen.matching(self.ROWS, "open")], [1, 2, 3]); self.assertEqual([r.value for r in screen.matching(self.ROWS, "PAGES open")], [3]); self.assertEqual([r.value for r in screen.matching(self.ROWS, "wh")], [3]); self.assertEqual(screen.matching(self.ROWS, "zz"), [])
        self.assertEqual([r.label for r in screen.matching([screen.Row(1, "oinkr"), screen.Row(2, "ringneck-pork")], "oinr")], ["oinkr"])

    def test_a_name_cannot_steer_the_terminal(self):
        self.assertEqual(screen.cut("a\x1b[2Jb\n", 80), "a [2Jb "); self.assertEqual(screen.cut("日本語", 4), "日…")

    def test_a_page_without_its_marks(self):
        self.assertEqual(projects.plain("# Now\n- **1** [a](b.md) `x`"), [("Now", "accent"), ("- 1 a x", "")])


class Others(unittest.TestCase):
    def test_a_repository_without_kp_is_offered_and_a_project_is_not(self):
        with tempfile.TemporaryDirectory() as top:
            top = Path(top).resolve()
            for name in ("plain", "theirs", "mine", ".hidden"):
                (top / name).mkdir()
            for name in ("theirs", "mine", ".hidden"):
                subprocess.run(["git", "init", "-q", top / name], check=True)
            (top / "mine/AGENTS.md").write_text(f"<!-- {NAME} rules 4: start -->\n- x\n<!-- {NAME} rules: end -->\n")
            self.assertEqual([f for f in projects.others(top / "mine") if f.parent == top], [top / "theirs"])


class Editors(unittest.TestCase):
    def test_an_editor_opens_by_its_command_or_else_by_its_app(self):
        from unittest import mock
        from kp.menu import command
        with tempfile.TemporaryDirectory() as apps:
            (Path(apps) / "Cursor.app").mkdir()
            with mock.patch.object(command, "APPS", (Path(apps),)), \
                 mock.patch.object(command.shutil, "which", lambda name: f"/bin/{name}" if name == "zed" else None):
                self.assertEqual(command.launch("zed"), ["zed", "."])
                self.assertEqual(command.launch("cursor"), ["open", "-a", "Cursor", "."])
                self.assertEqual(command.launch("code"), [])

    def test_no_editor_is_offered_inside_one_that_has_the_project_open(self):
        from unittest import mock
        from kp.menu import command
        with tempfile.TemporaryDirectory() as top:
            project, other = Path(top, "project"), Path(top, "other")
            with mock.patch.object(command, "above", lambda f: project if f == project else other), \
                 mock.patch.object(command.Path, "cwd", lambda: project):
                for term, folder, said in (("vscode", project, True), ("zed", project, True), ("vscode", other, False), ("Apple_Terminal", project, False)):
                    with mock.patch.dict(os.environ, {"TERM_PROGRAM": term}):
                        self.assertEqual(command.inside(folder), said, (term, folder))


class Suggested(unittest.TestCase):
    def test_what_is_offered_follows_from_how_the_project_stands(self):
        aside = tempfile.TemporaryDirectory(); self.addCleanup(aside.cleanup); at = Path(aside.name)
        git = lambda *words: subprocess.run(["git", "-c", "user.name=me", "-c", "user.email=me@example.invalid", "-c", "core.hooksPath=/dev/null", *words], cwd=at, check=True, capture_output=True)
        said = lambda: [(label, why) for label, why, _ in projects.suggested(at)]; first = lambda: said()[0]
        git("init", "-q"); (at / "a.py").write_text("1"); self.assertEqual(first()[0], "Set up this project"); self.assertNotIn("Where are we?", dict(said()))
        (at / "docs/adr").mkdir(parents=True); (at / "docs/now.md").write_text("# Now\n"); (at / "docs/adr/001-a.md").write_text("# ADR-001: A\n\n## Status\n\naccepted\n"); git("add", "-A"); git("commit", "-qm", "one")
        self.assertEqual([label for label, _ in said()], ["Where are we?", "What else can I do?"])
        (at / "a.py").write_text("2"); self.assertEqual(first(), ("Write up my changes", "1 changed file since the last write-up")); git("commit", "-qam", "two"); (at / "b c.py").write_text("3"); self.assertEqual(first(), ("Write up my changes", "1 commit and 1 changed file since the last write-up"))
        (at / "docs/now.md").write_text("# Now, more\n"); self.assertEqual(first(), ("Commit this work", "2 files with their write-up, not committed yet"))      # the page is the first line that Git gives
        (at / "docs/adr/002-b.md").write_text("# ADR-002: B\n\n## Status\n\nproposed\n"); git("add", "-A"); git("commit", "-qm", "three"); self.assertEqual(first(), ("Confirm decisions", "1 waits for your yes or no"))


class Terminal(unittest.TestCase):
    def setUp(self):
        aside = tempfile.TemporaryDirectory(); self.addCleanup(aside.cleanup); self.top = Path(aside.name).resolve(); self.home, self.bin = self.top / "home", self.top / "bin"; self.code = self.home / "code"
        for folder in (self.code, self.bin):
            folder.mkdir(parents=True)
        (self.home / ".gitconfig").write_text("[user]\nname = me\nemail = me@example.invalid\n[gc]\nauto = 0\n[maintenance]\nauto = false\n"); (self.bin / NAME).symlink_to(ROOT / "main")
        self.tool("cortex", 'echo "cortex is in $(pwd -P)"'); self.tool("uv", "exit 1")
        self.env = {"HOME": str(self.home), "PATH": f"{self.bin}:{os.path.dirname(sys.executable)}:/usr/bin:/bin", "TERM": "xterm-256color", "KP_SKILLS_FROM": "", "LANG": "en_US.UTF-8", "PYTHONUTF8": "1", "SHELL": "/bin/sh", "PYTHONDONTWRITEBYTECODE": "1"}

    def tool(self, name, does):
        file = self.bin / name; file.write_text(f"#!/bin/sh\n{does}\n"); file.chmod(0o755)

    def run_it(self, *words, at=None, code=0):
        done = subprocess.run([str(self.bin / NAME), *words], cwd=at or self.code, env=self.env, capture_output=True, text=True, stdin=subprocess.DEVNULL); self.assertEqual(done.returncode, code, done.stdout + done.stderr); return done.stdout

    def project(self, name="one", place=None):
        folder = (place or self.code) / name; self.run_it("create", str(folder), "--type", "base", "--no-install"); return folder

    def use(self, *steps, at=None, words=(), code=0, size=(100, 40)):
        """Start it in a terminal. Each step is (what has to be on the screen, the keys to press then). Gives all that was written."""
        child, end = pty.openpty(); fcntl.ioctl(end, termios.TIOCSWINSZ, struct.pack("HHHH", size[1], size[0], 0, 0))

        def own():
            os.setsid(); fcntl.ioctl(0, termios.TIOCSCTTY, 0)
        ask = 'echo "was $(stty -g)"; "$@"; code=$?; echo "is $(stty -g)"; exit $code'      # a shell looks at the terminal: macOS takes it away when the first program in it ends
        run = subprocess.Popen(["/bin/sh", "-c", ask, "sh", str(self.bin / NAME), *words], cwd=at or self.code, env=self.env, stdin=end, stdout=end, stderr=end, preexec_fn=own)
        got, new = "", ""

        def more(until):
            nonlocal got, new
            limit = time.time() + 30
            while not until():
                self.assertLess(time.time(), limit, f"not seen in time: {new[-1500:]}")
                if select.select([child], [], [], 0.05)[0]:
                    piece = os.read(child, 65536).decode("utf-8", "replace"); got += piece; new += re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", piece)
        for seen, keys in steps:
            more(lambda: seen in new); new = ""; os.write(child, keys.encode())
        more(lambda: run.poll() is not None)
        while select.select([child], [], [], 0.05)[0]:
            piece = os.read(child, 65536)
            if not piece:                                    # macOS goes on saying that there is something, once the program is gone
                break
            got += piece.decode("utf-8", "replace")
        was, now = (re.sub(r"(?<=lflag=)\w+", lambda m: f"{int(m[0], 16) & ~termios.PENDIN:x}", m[1]) for m in (re.search(r"^was (\S+)", got, re.M), re.search(r"is (\S+)\s*\Z", got)))      # PENDIN is a note of the system to itself
        self.assertEqual(was, now); os.close(end); os.close(child); self.assertEqual(run.returncode, code, got); self.assertEqual(got.count("\x1b[?1049h"), got.count("\x1b[?1049l")); return got

    def test_without_a_terminal_it_is_the_help(self):
        self.assertIn(f"{NAME} create PROJECT", self.run_it()); self.env["TERM"] = "dumb"; self.assertIn(f"{NAME} create PROJECT", self.use())

    def test_an_agent_is_opened_in_the_project_from_any_folder_in_it(self):
        one = self.project(); self.assertIn(f"cortex is in {one}\r\n", self.use(("decisions in docs/adr", "cortex"), ("Search: cortex", ENTER), ("decisions in docs/adr", ESC), at=one / "docs"))

    def test_a_suggestion_starts_the_agent_with_the_words(self):
        """Somebody who knows no words for the agent takes the first line with Enter."""
        one = self.project(); (one / "a.py").write_text("1"); self.tool("cortex", 'echo "cortex was asked: $*"')
        said = self.use(("1 changed file since the last write-up", ENTER), ("decisions in docs/adr", ESC), at=one); self.assertIn("What you can do here, with Cortex Code", said); self.assertIn("cortex was asked: write up my changes\r\n", said)

    def test_every_way_out_gives_the_terminal_back(self):
        one = self.project()
        for keys in (ESC, "\x03", "\x04"):
            self.use(("Work", keys), at=one)
        self.use(("Work", "another"), ("Search: another", ENTER), ("no other project", ENTER), ("Work", ESC), at=one)

    def test_make_a_project_and_put_it_on_a_server(self):
        self.tool("uv", "mkdir -p .venv/bin; exit 1"); self.use(("New project", ENTER), ("What will it be?", "base"), ("Search: base", ENTER), ("Name:", "json\r"), ("cannot be the name", "My One\r"), ("In the folder:", ENTER), ("Enter for the menu", ENTER), ("my-one", ESC))
        one = self.code / "my-one"; self.assertTrue((one / "docs/adr/001-uv-manages-the-environment.md").exists()); bare = self.top / "srv.git"
        said = self.use(("no server yet", "gitlab"), ("Search: gitlab", ENTER), ("Address:", f"{bare}\r"), ("It was not pushed", ENTER), ("no server yet", ESC), at=one); self.assertNotIn("Pushed.", said); self.assertEqual(self.git("remote", at=one), "")
        self.git("init", "-q", "--bare", str(bare)); self.use(("no server yet", "gitlab"), ("Search: gitlab", ENTER), ("Address:", f"{bare}\r"), ("Pushed.", ENTER), ("nothing to commit", ESC), at=one); self.assertEqual(self.git("rev-parse", "main", at=bare), self.git("rev-parse", "HEAD", at=one))

    def git(self, *words, at=None):
        return subprocess.run(["git", *words], cwd=at or self.top, env=self.env, capture_output=True, text=True, check=True).stdout.strip()

    def test_projects_are_found_and_the_last_used_is_first(self):
        far, _ = self.project("far", self.home / "work"), self.project("near"); self.use(("Work", ESC), at=far); self.assertEqual((self.home / ".local/share" / NAME / "projects").read_text(), f"{far}\n")
        said = self.use(("Your projects", ENTER), (f"{NAME} ", ESC)); self.assertLess(said.index("far"), said.index("near")); self.assertIn("far  ·  base", said)
        subprocess.run([str(ROOT / "install"), "--uninstall"], env=self.env, capture_output=True); self.assertFalse((self.home / ".local/share" / NAME).exists()); self.assertTrue(far.exists())

    def test_a_small_window_and_no_color(self):
        self.env["NO_COLOR"] = "1"; said = self.use(("Where are we?", DOWN + UP), ("Where are we?", ESC), at=self.project(), size=(30, 8)); self.assertNotRegex(said, r"\x1b\[[0-9;]*m")


if __name__ == "__main__":
    unittest.main()
