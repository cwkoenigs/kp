"""create, in temporary folders. No model is called; uv keeps what it downloads in .cache/ here.

    python3 tests/test_create.py          everything
    python3 tests/test_create.py Real     only the tests that install and run each type
"""
import hashlib
import json
import os
import pty
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.dont_write_bytecode = True
os.environ["KP_SKILLS_FROM"] = ""                                    # no test asks a real repository
from kp import NAME, VERSION  # noqa: E402
from kp.create import command  # noqa: E402
from kp.generate import render, rules  # noqa: E402

KINDS = list(render.kinds())
DECISION = "# 9. {title}\n\n## Status\n\n{status}\n\n## Decision\n\n{words}\n"


class Base(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory(); self.addCleanup(hold.cleanup)
        self.top = Path(hold.name).resolve(); self.bin = self.top / "bin"; self.bin.mkdir()
        (self.top / "home").mkdir()
        (self.top / "gitconfig").write_text("[user]\nname = t\nemail = t@example.invalid\n[commit]\ngpgsign = false\n")
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_GLOBAL": str(self.top / "gitconfig"), "GIT_CONFIG_SYSTEM": "/dev/null",
                    "UV_CACHE_DIR": str(ROOT / ".cache/uv"), "PATH": f"{self.bin}:{os.environ['PATH']}", f"{NAME.upper()}_AGENT": "claude"}

    def run_it(self, *words, cwd=None, ok=True, **more):
        done = subprocess.run([str(w) for w in words], cwd=cwd or self.top, capture_output=True, text=True, env=self.env, **{"stdin": subprocess.DEVNULL, **more})
        if ok:
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done

    def create(self, name, kind=None, *words, **more):
        return self.run_it(sys.executable, ROOT / "create", name, *(["--type", kind] if kind else []), *words, **more)

    def files(self, at):
        return {str(f.relative_to(at)): (os.readlink(f).encode(), 0) if f.is_symlink() else (f.read_bytes(), f.stat().st_mode) for f in at.rglob("*") if (f.is_file() or f.is_symlink()) and ".git/" not in f"{f.relative_to(at)}"}



class Files(Base):
    def test_the_dry_run_lists_what_is_written(self):
        for kind in KINDS:
            with self.subTest(kind):
                listed = [l.strip() for l in self.create(f"a-{kind}", kind, "--dry-run").stdout.splitlines() if l.startswith("  ")]
                self.assertFalse((self.top / f"a-{kind}").exists())
                self.create(f"a-{kind}", kind, "--no-install", "--no-git")
                self.assertEqual(sorted(self.files(self.top / f"a-{kind}")), listed)
                for path, (data, mode) in self.files(self.top / f"a-{kind}").items():
                    self.assertNotIn(b"{{", data.replace(b"${{", b""), path); self.assertEqual(bool(mode & 0o111), path == ".githooks/pre-push", path)
        self.assertEqual([p.name for p in self.top.iterdir() if p.name.startswith(".")], [])

    def test_the_first_decisions_are_plain_files(self):
        for kind in KINDS:
            with self.subTest(kind):
                at = self.top / f"b-{kind}"; self.create(at, kind, "--no-install", "--no-git"); adrs = sorted((at / "docs/adr").glob("*.md"))
                self.assertGreaterEqual(len(adrs), 5); self.assertEqual([a.name[:3] for a in adrs], [f"{n:03d}" for n in range(1, len(adrs) + 1)])
                self.assertTrue(all("## Status\n\naccepted\n" in a.read_text() and "{{" not in a.read_text() for a in adrs))
                self.assertEqual([p for p in self.files(at) if p.startswith(("docs/now", "docs/history"))], ["docs/now.md"]); self.assertIn(f"up to ADR {len(adrs):03d} on ", (at / "docs/now.md").read_text())
                self.assertIn("write up the changes", (at / "AGENTS.md").read_text())

    def test_each_type_has_the_decisions_of_its_own_layers(self):
        plain = {p for p in render.render("x", "base", "3.12") if p.startswith("docs/adr/")}
        for kind in KINDS[1:]:
            files = render.render("x", kind, "3.12"); more = {p for p in files if p.startswith("docs/adr/")} - plain
            self.assertEqual(len(more), len(list((render.TEMPLATES / kind / "decisions").glob("*.md")))); self.assertTrue(more); self.assertTrue(plain < set(files))

    def test_a_folder_that_is_something_else_is_refused(self):
        self.create("c", "base", "--no-install", "--no-git"); self.run_it("cp", "-R", "c", "c2"); (self.top / "own").mkdir(); (self.top / "own/pyproject.toml").write_text('[project]\nname = "own"\n')
        (self.top / "empty").mkdir(); (self.top / "file").write_text("x"); (self.top / "odd").mkdir(); (self.top / "odd/pyproject.toml").write_bytes(b"\xff\xfe"); was = self.files(self.top)
        for name, words, why in (("c", ("--type", "ml"), "of type base, not ml"), ("c", ("--type", "base", "--python", "3.13"), "for Python 3.12, not 3.13"), ("c2", ("--type", "base"), "holds the project c"),
                                 ("own", ("--type", "base"), "was not made by"), ("empty", ("--type", "base"), "was not made by"), ("file", ("--type", "base"), "was not made by"), ("odd", ("--type", "base"), "was not made by")):
            with self.subTest(name + why):
                done = self.create(name, None, *words, "--no-install", ok=False); self.assertEqual(done.returncode, 1); self.assertIn(why, done.stderr); self.assertIn("left untouched", done.stderr); self.assertEqual(self.files(self.top), was)
                self.assertFalse((self.top / name / ".git").exists())
        (self.top / "d").symlink_to(self.top / "nowhere"); self.assertEqual(self.create("d", "base", ok=False).returncode, 1); self.assertTrue((self.top / "d").is_symlink())

    def test_names_and_types_that_cannot_be(self):
        for name in ("My-Tool", "1a", "a--b", "a_b", "class", "json", "a b", "x" * 65):
            self.assertEqual(self.create(name, "base", "--dry-run", ok=False).returncode, 1, name)
        for name, kind in (("pytest", "base"), ("pandas", "analysis"), ("streamlit", "streamlit-app")):
            self.assertIn("the project itself uses", self.create(name, kind, "--dry-run", ok=False).stderr, name)
        for name in ("kp", "pandas-notes", "my-tool2"):
            self.create(name, "analysis", "--dry-run")
        self.assertIn("Choose from base", self.create("x", "../base", ok=False).stderr); self.assertIn("no version", self.create("x", "base", "--python", "3", ok=False).stderr)
        self.assertIn('requires-python = ">=3.13,<3.14"', render.render("x", "base", "3.13")["pyproject.toml"])

    def test_it_asks_for_the_type(self):
        done = self.create("x", ok=False); self.assertEqual(done.returncode, 1); self.assertIn("--type", done.stderr)
        for said, kind in (("1", "base"), ("3", KINDS[2]), ("ml", "ml"), ("9", None), ("", None)):
            with self.subTest(said):
                here, there = pty.openpty(); os.write(here, f"{said}\n".encode())
                done = self.create(f"e{said or 'none'}", None, "--dry-run", ok=False, stdin=there); os.close(here); os.close(there)
                self.assertIn("1  base", done.stdout); self.assertEqual(done.returncode, 0 if kind else 1)
                self.assertIn(f"type {kind}:" if kind else "Nothing was written", done.stdout + done.stderr)

    def test_nothing_is_left_when_it_fails_half_way(self):
        with self.assertRaises(OSError):
            command.place(self.top / "f", {"a": "x", "a/b": "y"})
        self.assertEqual(sorted(p.name for p in self.top.iterdir()), ["bin", "gitconfig", "home"])


class Rules(Base):
    """A project carries pointers, and the steps are in a skill elsewhere. So what is in many projects cannot go out of date without a word."""

    def setUp(self):
        super().setUp(); self.create("r", "base", "--no-install"); self.at = self.top / "r"

    def kp(self, *words, code=0):
        done = self.run_it(sys.executable, ROOT / "main", *words, cwd=self.at, ok=False); code is None or self.assertEqual(done.returncode, code, done.stdout + done.stderr); return done.stdout + done.stderr

    def test_a_project_has_pointers_and_no_skill(self):
        """Codex and Cortex Code read AGENTS.md, Claude Code comes there from CLAUDE.md, Copilot from its own file."""
        self.assertEqual([p for p in self.files(self.at) if "SKILL" in p or p.startswith((".claude", ".agents"))], []); self.assertEqual((self.at / "CLAUDE.md").read_text(), "@AGENTS.md\n")
        self.assertIn("`AGENTS.md`", (self.at / ".github/copilot-instructions.md").read_text()); self.assertIn(f"`{NAME} skills`", (self.at / "AGENTS.md").read_text()); self.assertNotIn(f"{NAME}-changes", "".join(self.files(self.at).values()) if isinstance(next(iter(self.files(self.at).values())), str) else "")

    def test_the_version_says_how_to_update(self):
        self.assertIn(f"{NAME} {VERSION}. ", self.kp("version")); self.assertIn("pull", self.kp("version"))

    def test_what_a_project_carries_has_no_detail_that_can_go_out_of_date(self):
        carried = {**{p: t for p, t in rules.files().items() if p != ".githooks/pre-push"}, "AGENTS.md": rules.section()}
        for path, text in carried.items():
            self.assertLess(len(text.splitlines()), 22, path); self.assertNotIn("://", text); self.assertNotRegex(text, r" --\w|\$\d|\bcents?\b", path)
            self.assertLessEqual(set(re.findall(rf"\b{NAME} (?!rules)([a-z]+)", text)), {"skills"}, path)

    def test_a_change_to_what_a_project_carries_gets_a_new_number(self):
        """After a change to a file in generate/rules that projects carry, raise REVISION and put the new pair here. Then a project says that its own are older, and an older kp does not undo them."""
        self.assertEqual((rules.REVISION, hashlib.sha256(repr([*rules.files().items(), rules.section()]).encode()).hexdigest()[:12]), (7, "27e386f8ca42"))

    def test_an_edit_is_shown_and_restored_only_when_asked(self):
        self.assertIn("are as this program writes them", self.kp("guidance")); agents = self.at / "AGENTS.md"; stub = self.at / ".github/copilot-instructions.md"
        agents.write_text(agents.read_text().replace("An ADR has the form", "Do as you like") + "- My own rule.\n"); stub.write_text(stub.read_text() + "And more.\n"); was = self.files(self.at)
        for words, code in ((("skills",), None),):                                                                     # said in one line, and no reason to stop
            said = self.kp(*words, code=code); self.assertEqual(said.count(f"The rules for agents differ from what this {NAME} writes"), 1); self.assertIn("AGENTS.md", said)
        said = self.kp("guidance", code=1); self.assertIn("-And more.", said); self.assertIn("Do as you like", said); self.assertNotIn("My own rule", said); self.assertEqual(self.files(self.at), was)
        self.kp("guidance", "--restore"); self.kp("guidance"); self.assertIn("- My own rule.", agents.read_text()); self.assertNotIn("Do as you like", agents.read_text()); self.assertNotIn("And more", stub.read_text())

    def test_a_push_goes_out_all_the_same(self):
        (self.bin / NAME).symlink_to(ROOT / "main"); self.run_it("git", "init", "-q", "--bare", "far"); (self.at / "AGENTS.md").write_text("mine\n"); self.run_it("git", "add", "-A", cwd=self.at); self.run_it("git", "commit", "-qm", "x", cwd=self.at)
        self.run_it("git", "push", "-q", self.top / "far", "HEAD:main", cwd=self.at)

    def test_an_older_project_gets_them_and_keeps_its_own(self):
        shutil.rmtree(self.at / ".github")
        (self.at / "AGENTS.md").write_text("- My own rule.\n"); (self.at / "README.md").unlink(); was = self.files(self.at)
        self.assertIn("missing", self.kp("guidance", code=1)); self.assertEqual(self.files(self.at), was); self.assertIn("The rest of the file is as it was", self.kp("guidance", "--restore"))
        now = self.files(self.at); self.assertTrue((self.at / "AGENTS.md").read_text().startswith("- My own rule.\n")); self.assertNotIn("README.md", now); self.assertEqual({p for p in was if now[p] != was[p]}, {"AGENTS.md"}); self.kp("guidance")
        (self.top / "own").mkdir(); self.kp("guidance", self.top / "own", "--restore", code=2); self.assertEqual(list((self.top / "own").iterdir()), [])

    def test_an_older_kp_does_not_undo_newer_rules(self):
        for path in (".github/copilot-instructions.md", "AGENTS.md"):
            file = self.at / path; file.write_text(file.read_text().replace(f"{NAME} rules {rules.REVISION}", f"{NAME} rules {rules.REVISION + 1}").replace("Read", "See"))
        was = self.files(self.at); self.assertIn(f"from a newer {NAME} than yours", self.kp("skills", code=None)); self.assertIn("pull", self.kp("guidance", "--restore", code=2)); self.assertEqual(self.files(self.at), was)


class Again(Base):
    """The same command once more is safe: it finishes what is missing, and never touches what is there."""

    def git(self, at, *words, **more):
        return self.run_it("git", *words, cwd=at, **more)

    def state(self, at):
        """Contents, modes and times of everything outside .git, and what Git holds."""
        return {str(f.relative_to(at)): (f.lstat().st_mode, f.lstat().st_mtime_ns, f.read_bytes() if f.is_file() and not f.is_symlink() else b"") for f in at.rglob("*") if ".git" not in f.relative_to(at).parts}, \
            [self.git(at, *w).stdout for w in (("log", "--all", "--format=%H"), ("config", "--local", "--list"), ("ls-files", "-s"), ("status", "--porcelain"), ("reflog",))]

    def test_a_whole_project_is_left_as_it_is(self):
        self.create("a", "python-cli"); at = self.top / "a"
        (at / "README.md").write_text("mine"); (at / "src/a/cli.py").unlink(); (at / "notes.txt").write_text("mine"); self.git(at, "add", "README.md"); was = self.state(at)
        for words in (("--type", "python-cli"), ()):
            done = self.create("a", None, *words); self.assertIn("is already there, type python-cli. Nothing was changed.", done.stdout); self.assertIn(f"&& {NAME}   It shows what you can do", done.stdout); self.assertEqual(self.state(at), was)
        self.assertIn("Nothing is missing", self.create("a", "python-cli", "--dry-run").stdout); self.assertEqual(self.state(at), was)

    def test_a_first_run_that_was_cut_short_is_finished(self):
        """Cut after each step. A person has already worked on it."""
        def cut_files(at): shutil.rmtree(at / ".git"); shutil.rmtree(at / ".venv"); (at / "uv.lock").unlink()
        def cut_sync(at): shutil.rmtree(at / ".git"); shutil.rmtree(next((at / ".venv/lib").glob("python*/site-packages/pytest")).parent)
        def cut_init(at): shutil.rmtree(at / ".git"); (at / ".git").mkdir()
        def cut_commit(at): shutil.rmtree(at / ".git"); self.git(at, "init", "-q", "-b", "main"); self.git(at, "add", "-A")
        self.run_it("git", "init", "-q", self.top / "above"); above = sorted((p, p.read_bytes()) for p in (self.top / "above/.git").rglob("*") if p.is_file())
        for cut in (cut_files, cut_sync, cut_init, cut_commit):
            with self.subTest(cut.__name__):
                name = "above/" + cut.__name__.replace("_", "-"); self.create(name, "base"); at = self.top / name; cut(at)
                (at / "README.md").write_text("mine"); (at / "notes.txt").write_text("mine"); (at / "tests").rename(at / "checks"); kept = {k: v for k, v in self.state_files(at).items()}
                said = self.create(name, "base", "--dry-run").stdout; self.assertIn("Missing", said); self.assertEqual(self.state_files(at), kept)
                done = self.create(name, "base"); self.assertIn("is already there", done.stdout); self.assertIn("First commit made", done.stdout)
                now = self.state_files(at); now.pop("uv.lock"); kept.pop("uv.lock", None); self.assertEqual(now, kept)
                self.assertEqual(self.git(at, "status", "--porcelain").stdout, ""); self.assertEqual(self.git(at, "rev-list", "--count", "HEAD").stdout.strip(), "1")
                self.run_it(at / ".venv/bin/python", "-c", "import pytest", cwd=at); was = self.state(at); self.assertIn("Nothing was changed", self.create(name, "base").stdout); self.assertEqual(self.state(at), was)
        self.assertEqual(sorted((p, p.read_bytes()) for p in (self.top / "above/.git").rglob("*") if p.is_file()), above)

    def state_files(self, at):
        return {k: v for k, v in self.files(at).items() if not k.startswith(".venv/")}

    def test_what_a_person_added_to_the_environment_and_the_lock_stays(self):
        self.create("b", "base"); at = self.top / "b"; self.run_it("uv", "pip", "install", "-q", "--python", at / ".venv/bin/python", "iniconfig", "six", cwd=at)
        text = (at / "pyproject.toml").read_text(); (at / "pyproject.toml").write_text(text.replace("dependencies = []", 'dependencies = ["six"]')); was = self.state(at)
        self.assertIn("Nothing was changed", self.create("b", "base").stdout); self.assertEqual(self.state(at), was)
        shutil.rmtree(at / ".venv"); lock = (at / "uv.lock").read_bytes(); self.assertIn("Environment ready", self.create("b", "base").stdout); self.assertEqual((at / "uv.lock").read_bytes(), lock)

    def test_a_clone_gets_its_environment(self):
        self.create("e", "base"); self.run_it("git", "clone", "-q", self.top / "e", self.top / "there/e"); at = self.top / "there/e"
        done = self.create("there/e", "base"); self.assertIn("Environment ready", done.stdout); self.assertEqual(self.git(at, "rev-list", "--count", "HEAD").stdout.strip(), "1")



class Repository(Base):
    def git(self, at, *words, **more):
        return self.run_it("git", *words, cwd=at, **more)

    def test_first_commit(self):
        self.create("g", "base", "--no-install"); at = self.top / "g"
        self.assertEqual(self.git(at, "status", "--porcelain").stdout, ""); self.assertEqual(self.git(at, "rev-list", "--count", "HEAD").stdout.strip(), "1")
        self.assertEqual(self.git(at, "config", "core.hooksPath").stdout.strip(), ".githooks"); self.assertEqual(self.git(at, "remote").stdout, "")

    def test_git_does_not_know_who_you_are(self):
        (self.top / "gitconfig").write_text("[user]\nuseConfigOnly = true\n"); done = self.create("h", "base", "--no-install", ok=False)
        self.assertEqual(done.returncode, 2); self.assertIn("Git does not know who you are", done.stderr); at = self.top / "h"
        self.assertEqual(self.git(at, "diff", "--cached", "--name-only").stdout, "")
        for line in done.stderr.splitlines():
            if line.startswith("  git"):
                self.run_it("sh", "-c", line, cwd=at)
        self.assertEqual(self.git(at, "status", "--porcelain").stdout, "")

    def test_the_hook_refuses_a_page_that_is_behind(self):
        """A marker alone cannot repair a stale page. A corrected tip can follow a stale commit."""
        self.create("k", "base", "--no-install"); at = self.top / "k"; self.run_it("git", "init", "-q", "--bare", self.top / "far.git"); self.git(at, "remote", "add", "origin", self.top / "far.git")
        self.env.update(PATH="/usr/bin:/bin"); self.git(at, "push", "-q", "origin", "main")
        (at / "docs/adr/010-tea.md").write_text(DECISION.format(title="Tea", status="accepted", words="Tea.")); self.git(at, "add", "-A"); self.git(at, "commit", "-qm", "x")
        done = self.git(at, "push", "-q", "origin", "main", ok=False); self.assertNotEqual(done.returncode, 0); self.assertIn("written up to ADR 005, and docs/adr has 010", done.stderr)
        self.git(at, "push", "-q", "origin", "main:other", ok=False); self.assertNotIn("other", self.git(self.top / "far.git", "branch").stdout)
        page = at / "docs/now.md"
        page.write_text(page.read_text().replace("up to ADR 005", "up to ADR 010"))
        self.git(at, "commit", "-qam", "marker only")
        done = self.git(at, "push", "-q", "origin", "main", ok=False)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("line citing ADR 010", done.stderr)
        page.write_text(page.read_text() + "- Choose tea. (010)\n")
        self.git(at, "commit", "-qam", "summarize tea")
        self.git(at, "push", "-q", "origin", "main")
        self.git(at, "push", "-q", "origin", "--delete", "main", ok=False)

    def test_the_hook_checks_the_committed_sources_and_the_page_together(self):
        self.create("sources", "base", "--no-install")
        at = self.top / "sources"
        page = at / "docs/now.md"
        first = page.read_text()
        far = self.top / "far.git"
        self.run_it("git", "init", "-q", "--bare", "-b", "main", far)
        self.git(at, "push", "-q", far, "main")

        def commit(message):
            self.git(at, "add", "-A")
            self.git(at, "commit", "-qm", message)

        def refused(reason, *refs):
            done = self.git(at, "push", "-q", far, *(refs or ("main",)), ok=False)
            self.assertNotEqual(done.returncode, 0)
            self.assertIn(reason, done.stderr)

        cases = [
            (first.replace("ADR 005", "ADR 999"), "up to ADR 999, and docs/adr has 005"),
            (first.replace("ADR 005", "ADR 005x"), "opening line"),
            (first + "\nup to ADR 005\n", "duplicate ADR marker"),
            (first.replace("(001)", "(002)"), "line citing ADR 001"),
            (first.replace(" (001)", ""), "line citing ADR 001"),
            (first.replace("(004)", "(004, partly 099)"), "unknown source ADR 099"),
            ("up to ADR 005\n", "line citing ADR 005"),
        ]
        for text, reason in cases:
            with self.subTest(reason):
                page.write_text(text)
                commit(reason)
                refused(reason)

        page.write_text(first)
        commit("restore the whole summary")
        self.git(at, "branch", "ok")
        record = at / "docs/adr/002-python-version.md"
        record.write_text(record.read_text().replace("3.12", "3.13"))
        commit("edit a decision without adding a number")
        page.write_text(first.replace("3.12", "3.13"))
        refused("changed since the last update", "ok", "main")
        self.assertEqual(self.git(far, "branch", "--list", "ok").stdout, "")
        commit("update the summary too")
        self.git(at, "push", "-q", far, "main")
        record.write_text(record.read_text() + "\nA note that changes nothing.\n")                       # the page would come out the same: the refusal says how to go on
        commit("a note")
        refused("put the time after the date")
        page.write_text(re.sub(r"(up to ADR 005[^.\n]*)", r"\1 at 14:05", page.read_text(), count=1))
        commit("read again")
        self.git(at, "push", "-q", far, "main")
        self.git(at, "tag", "-a", "verified", "-m", "verified")
        self.git(at, "push", "-q", far, "verified")
        self.git(at, "push", "-q", far, "--delete", "verified")
        self.git(at, "tag", "snapshot", "HEAD:docs/now.md")
        self.git(at, "push", "-q", far, "snapshot")

    def test_the_hook_checks_proposals_and_quoted_names(self):
        self.create("proposal", "base", "--no-install")
        at = self.top / "proposal"
        far = self.top / "far.git"
        self.run_it("git", "init", "-q", "--bare", far)
        page = at / "docs/now.md"
        records = at / "docs/adr"
        original = page.read_text().split("## First choices", 1)[1]
        item = records / "010-café menu.md"
        item.write_text("---\nstatus: proposed\nkind: choice\n---\n\n# 10. Serve tea\n")
        self.git(at, "config", "core.quotePath", "true")

        def try_push(body, reason=None):
            page.write_text("# What is decided now\n\nRewritten whole from docs/adr up to ADR " + body)
            self.git(at, "add", "-A")
            self.git(at, "commit", "-qm", reason or "current")
            done = self.git(at, "push", "-q", far, "main", ok=not reason)
            if reason:
                self.assertNotEqual(done.returncode, 0)
                self.assertIn(reason, done.stderr)

        try_push("005.\n\n- Use .env. (005)\n", "docs/adr has 010")
        try_push("010.\n\n- Serve tea. (010)\n", "belongs under Not confirmed yet")
        try_push("010." + original + "\n## Only proposed\n\n- 005 Use .env.\n", "line citing ADR 010")
        intro = "010 on 2026-12-31.\n\n## Tools" + original
        current = intro + "\n## Only proposed\n\n- 010 Serve tea.\n"
        try_push(current)
        item.write_text("# ADR-010: Serve tea\n\n## Status\n\nproposed\n")
        try_push("010.\n\n- Serve tea. (010)\n", "belongs under Not confirmed yet")
        current = intro + "\n## Not confirmed yet\n\n- Serve tea. (010)\n"
        try_push(current)
        old = records / "002-python-version.md"
        old.write_text(old.read_text().replace("accepted", "superseded"))
        try_push("010.\n\n- Keep Python. (002)\n\n## Not confirmed yet\n\n- Serve tea. (010)\n", "ADR 002 is superseded")
        current = "".join(line for line in current.splitlines(True) if "(002)" not in line)
        try_push(current)
        (records / "10-other.md").write_text("# Another decision\n")
        try_push(current, "duplicate ADR number")

    def test_the_hook_refuses_no_page_for_its_words(self):
        """Lines that Claude and Codex wrote in trials, all true. A check that refuses those teaches people to go around it."""
        self.create("words", "base", "--no-install"); at = self.top / "words"; far = self.top / "far.git"; self.run_it("git", "init", "-q", "--bare", far); page = at / "docs/now.md"; adr = at / "docs/adr"; first = page.read_text()
        (adr / "006-argparse.md").write_text("# ADR-006: argparse\n\n## Status\n\naccepted\n"); (adr / "007-old.md").write_text("# ADR-007: Old\n\n## Status\n\nsuperseded\n")
        (adr / "008-typer.md").write_text("# ADR-008: Typer\n\n## Status\n\nproposed\n\nSupersedes: ADR-006\n"); (adr / "009-gone.md").write_text("# ADR-009: Gone\n\n## Status\n\nsuperseded\n")      # the newest one can be replaced too

        def push(settled, proposal, more="", reason=None):
            page.write_text(first.replace("up to ADR 005", "up to ADR 009") + f"\n## Tools\n\n{settled}\n\n## Not confirmed yet\n\n{proposal}\n{more}"); self.git(at, "add", "-A"); self.git(at, "commit", "-qm", "x", "--allow-empty")
            done = self.git(at, "push", "-q", far, "main", ok=False)
            with self.subTest(settled=settled, proposal=proposal, more=more):
                self.assertEqual(done.returncode != 0, bool(reason), done.stderr); self.assertIn(reason or "", done.stderr)
        for sources in ("(006)", "(006, partly replaced by 008)", "(006, still holds under 008)", "(006; partly 007)", "([006](adr/006-argparse.md))", "(ADR-006, with the checks of 007)."):
            push(f"- Each action is a subcommand. {sources}", "- Typer. (008)")
        for proposal in ("- Typer, in place of argparse. (008, replaces part of 006)", "- 2 commands use Typer. (008)", "- 008 Typer.", "These are in use, and nobody confirmed them.\n\n- Typer. (008)", "- Typer. (008)\n- A part of it is open. (006)"):
            push("- Each action is a subcommand. (006)", proposal)
        push("- A pig weighs at most this much. (450 kg)\n- Subcommands. (006)", "- Typer. (008)", "\n## Not decided\n\n- Which version of Typer? (008)\n- Who releases?\n")
        push("- Subcommands. (006)\n- Typer. (008)", "- Later. (008)", reason="ADR 008 belongs under Not confirmed yet"); push("- Old. (007)\n- Subcommands. (006)", "- Typer. (008)", reason="ADR 007 is superseded")
        push("- Subcommands.", "- Typer. (008)\n- Open. (006)", reason="line citing ADR 006"); push("- Subcommands. (006, partly 099)", "- Typer. (008)", reason="unknown source ADR 099"); push("- Subcommands. (006)", "- Later.", reason="line citing ADR 008")

    def test_the_hook_skips_a_repository_without_decisions(self):
        at = self.top / "empty"
        self.run_it("git", "init", "-q", "-b", "main", at)
        self.run_it(ROOT / "main", "guidance", "--restore", cwd=at)
        self.git(at, "add", "-A")
        self.git(at, "commit", "-qm", "no decisions yet")
        self.run_it("git", "init", "-q", "--bare", self.top / "far.git")
        self.git(at, "push", "-q", self.top / "far.git", "main")

    def test_a_repository_made_some_other_way_takes_it_over(self):
        """guidance --restore in a Git repository without the rules adds kp's parts only, leaves a file of somebody else, and turns the check on."""
        at = self.top / "own"; at.mkdir(); self.git(at, "init", "-q", "-b", "main"); (at / "docs/adr").mkdir(parents=True); (at / ".github").mkdir()
        (at / "docs/adr/003-tea.md").write_text(DECISION.format(title="Tea", status="accepted", words="Tea.")); (at / "AGENTS.md").write_text("- My own rule.\n"); (at / ".github/copilot-instructions.md").write_text("Theirs.\n")
        self.git(at, "add", "-A"); self.git(at, "commit", "-qm", "x"); was = self.files(at); kp = (sys.executable, ROOT / "main", "guidance")
        done = self.run_it(*kp, cwd=at, ok=False); self.assertEqual(done.returncode, 2); self.assertIn("--restore", done.stderr); self.assertEqual(self.files(at), was)
        said = self.run_it(*kp, "--restore", cwd=at).stdout; self.assertIn("Added kp to own:", said); self.assertIn("set up this repo", said); self.assertNotIn("what is decided now", said); self.assertLess(len(said.splitlines()), 8)
        self.assertTrue((at / "AGENTS.md").read_text().startswith("- My own rule.\n")); self.assertIn(f"`{NAME} skills`", (at / "AGENTS.md").read_text())
        self.assertEqual((at / ".github/copilot-instructions.md").read_text(), "Theirs.\n"); self.assertEqual(self.git(at, "config", "core.hooksPath").stdout.strip(), ".githooks")
        self.run_it("git", "init", "-q", "--bare", self.top / "far.git"); self.git(at, "add", "-A"); self.git(at, "commit", "-qm", "y")
        done = self.git(at, "push", "-q", self.top / "far.git", "main", ok=False); self.assertNotEqual(done.returncode, 0); self.assertIn("up to ADR none, and docs/adr has 003", done.stderr)
        (at / "docs/now.md").write_text("# What is decided now\n\nRewritten whole from docs/adr up to ADR 003 on 2026-12-30.\n\n## Drinks\n\n- Choose tea. (003)\n"); self.git(at, "add", "-A"); self.git(at, "commit", "-qm", "z")
        self.git(at, "push", "-q", self.top / "far.git", "main"); self.assertIn("as this program writes them", self.run_it(*kp, cwd=at).stdout)

    def test_a_step_that_fails_is_said_and_the_next_is_tried(self):
        (self.bin / "uv").write_text("#!/bin/sh\necho 'no network' >&2\nexit 2\n"); (self.bin / "uv").chmod(0o755)
        done = self.create("i", "base", ok=False); self.assertEqual(done.returncode, 2); self.assertIn("uv sync failed: no network", done.stderr); self.assertIn("run the same command again", done.stderr)
        self.assertEqual(self.git(self.top / "i", "rev-list", "--count", "HEAD").stdout.strip(), "1")



class Environment(Base):
    """Review finding 2: uv works in the new project and nowhere else, and "ready" is only said when it is."""

    def ready(self, name, kind="python-cli"):
        at = self.top / name; done = self.create(at, kind); self.assertIn("Environment ready", done.stdout)
        clean = {k: v for k, v in self.env.items() if not k.startswith("UV_")}
        out = subprocess.run([at / ".venv/bin" / at.name, "hello"], capture_output=True, text=True, env=clean); self.assertEqual(out.stdout, "Hello, world.\n", out.stderr)

    def test_an_environment_of_another_project_is_left_alone(self):
        foreign = self.top / "foreign"; self.run_it("uv", "venv", "-q", foreign); (foreign / "sentinel").write_text("x"); was = self.files(foreign)
        self.env["UV_PROJECT_ENVIRONMENT"] = str(foreign); self.ready("q1"); self.assertEqual(self.files(foreign), was)

    def test_one_that_does_not_exist_is_not_made(self):
        self.env["UV_PROJECT_ENVIRONMENT"] = str(self.top / "none"); self.ready("q2"); self.assertFalse((self.top / "none").exists())

    def test_a_space_in_the_path(self):
        (self.top / "my work").mkdir(); self.ready("my work/q3")

    def test_other_variables_that_send_uv_elsewhere(self):
        other = self.top / "other"; self.create("other", "base", "--no-install", "--no-git"); was = self.files(other)
        self.env.update(UV_PROJECT=str(other), UV_WORKING_DIR=str(other), UV_WORKING_DIRECTORY=str(other), UV_NO_INSTALL_PROJECT="1", UV_NO_DEV="1", UV_FROZEN="1", UV_PYTHON="3.13", VIRTUAL_ENV=str(other / ".venv"))
        self.ready("q4"); self.assertEqual(self.files(other), was); self.assertTrue((self.top / "q4/uv.lock").exists()); self.assertTrue((self.top / "q4/.venv/bin/pytest").exists())

    def test_ready_is_not_said_when_the_environment_is_not_there(self):
        fake = self.bin / "uv"; fake.write_text("#!/bin/sh\nexit 0\n"); fake.chmod(0o755); done = self.create("q5", "base", ok=False)
        self.assertEqual(done.returncode, 2); self.assertNotIn("Environment ready", done.stdout); self.assertIn(".venv", done.stderr)

    def test_inside_a_workspace_of_another_project(self):
        (self.top / "ws").mkdir(); (self.top / "ws/pyproject.toml").write_text('[project]\nname = "ws"\nversion = "1"\nrequires-python = ">=3.12"\n[tool.uv.workspace]\nmembers = ["*"]\n'); was = self.files(self.top / "ws")
        done = self.create("ws/q6", "base", ok=False); self.assertEqual(done.returncode, 2); self.assertIn("workspace", done.stderr); self.assertEqual({k: v for k, v in self.files(self.top / "ws").items() if not k.startswith("q6/")}, was)
        self.assertFalse((self.top / "ws/.venv").exists())

    def test_no_install_starts_no_uv(self):
        fake = self.bin / "uv"; fake.write_text(f"#!/bin/sh\ntouch {self.top}/started\n"); fake.chmod(0o755); self.create("q7", "base", "--no-install"); self.assertFalse((self.top / "started").exists())

    def test_git_variables_of_another_repository(self):
        self.run_it("git", "init", "-q", "far"); was = sorted((self.top / "far/.git").rglob("*")); self.env.update(GIT_DIR=str(self.top / "far/.git"), GIT_OBJECT_DIRECTORY=str(self.top / "far/.git/objects"), GIT_COMMON_DIR=str(self.top / "far/.git"))
        self.create("q8", "base", "--no-install"); self.assertEqual(sorted((self.top / "far/.git").rglob("*")), was); self.assertTrue((self.top / "q8/.git/refs/heads/main").exists())


class Install(Base):
    """The one command, in a home folder of its own."""

    def setUp(self):
        super().setUp(); self.home = self.top / "home"; self.link = self.home / ".local/bin" / NAME
        self.env.update(HOME=str(self.home), PATH=f"{self.home}/.local/bin:/usr/bin:/bin")

    def test_install_twice_and_uninstall_twice(self):
        for said in ("Installed", "installed already"):
            self.assertIn(said, self.run_it(ROOT / "install").stdout); self.assertEqual(self.link.resolve(), ROOT / "main")
        self.assertIn("No agent", self.run_it(ROOT / "install").stdout)
        self.assertIn(f"{NAME} create PROJECT", self.run_it(NAME).stdout); self.assertEqual([p.name for p in self.link.parent.iterdir()], [NAME])
        for said in ("Removed", "not installed"):
            self.assertIn(said, self.run_it(ROOT / "install", "--uninstall").stdout); self.assertFalse(self.link.is_symlink())

    def test_what_is_not_ours_stays(self):
        self.link.parent.mkdir(parents=True); (self.top / "theirs").write_text("x")
        for make in (lambda: self.link.write_text("mine"), lambda: self.link.symlink_to(self.top / "theirs"), lambda: self.link.symlink_to(self.top / "gone"), lambda: self.link.mkdir()):
            make(); was = os.lstat(self.link)[:7]
            for words in ((), ("--uninstall",)):
                done = self.run_it(ROOT / "install", *words, ok=False); self.assertEqual(done.returncode, 1); self.assertIn("Nothing was changed", done.stderr); self.assertEqual(os.lstat(self.link)[:7], was)
            self.link.rmdir() if self.link.is_dir() and not self.link.is_symlink() else self.link.unlink()

    def test_another_command_of_that_name(self):
        other = self.bin / NAME; other.write_text("#!/bin/sh\n"); other.chmod(0o755); self.env["PATH"] = f"{self.home}/.local/bin:{self.bin}:/usr/bin:/bin"
        done = self.run_it(ROOT / "install", ok=False); self.assertEqual(done.returncode, 1); self.assertIn(str(other), done.stderr); self.assertFalse(self.link.is_symlink())
        other.unlink(); self.run_it(ROOT / "install"); other.write_text("#!/bin/sh\n"); other.chmod(0o755); self.env["PATH"] = f"{self.bin}:{self.home}/.local/bin:/usr/bin:/bin"
        self.assertIn("comes first", self.run_it(ROOT / "install", ok=False).stderr)

    def test_a_folder_that_is_not_on_the_path(self):
        (self.home / ".zshrc").write_text("# mine\n"); self.env["PATH"] = "/usr/bin:/bin"; self.assertIn("is not on your PATH", self.run_it(ROOT / "install").stdout)
        self.assertEqual((self.home / ".zshrc").read_text(), "# mine\n"); self.assertEqual(sorted(p.name for p in self.home.iterdir()), [".local", ".zshrc"])

    def test_the_skills_go_to_the_agents_that_are_here(self):
        names = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")); self.assertEqual(len(names), 1)
        def links(): return sorted(str(p.relative_to(self.home)) for p in self.home.rglob("skills/*"))
        self.assertIn("No agent was found", self.run_it(ROOT / "install").stdout); self.assertEqual(links(), [])
        (self.home / ".snowflake/cortex").mkdir(parents=True); self.run_it(ROOT / "install"); self.assertEqual(links(), [f".snowflake/cortex/skills/{n}" for n in names])
        self.run_it(ROOT / "install", "--uninstall"); self.assertEqual(links(), [])
        (self.home / ".claude/skills/mine").mkdir(parents=True); (self.home / ".codex").mkdir()                   # Cortex Code reads Claude Code's
        self.run_it(ROOT / "install"); self.assertEqual(links(), sorted([".claude/skills/mine", *(f"{a}/skills/{n}" for a in (".claude", ".codex") for n in names)]))
        self.assertTrue(all((self.home / ".claude/skills" / n).resolve() == ROOT / "skills" / n for n in names)); self.assertNotIn("Skill added", self.run_it(ROOT / "install").stderr)
        self.run_it(ROOT / "install", "--uninstall"); self.assertEqual(links(), [".claude/skills/mine"])
        theirs = self.home / ".claude/skills" / names[0]; theirs.mkdir(); done = self.run_it(ROOT / "install", ok=False)
        self.assertEqual(done.returncode, 1); self.assertIn(str(theirs), done.stderr); self.assertFalse(theirs.is_symlink()); self.run_it(ROOT / "install", "--uninstall"); self.assertTrue(theirs.is_dir())

    def test_the_link_of_a_skill_that_moved_away_is_removed(self):
        at = self.home / ".claude/skills"; at.mkdir(parents=True); (at / NAME).symlink_to(ROOT / "skills/gone"); (at / "theirs").symlink_to(self.top / "gone"); self.assertIn("Removed", self.run_it(ROOT / "install").stderr)
        self.assertFalse((at / NAME).is_symlink()); self.assertTrue((at / "theirs").is_symlink())

    def test_the_words_go_to_the_right_part(self):
        self.run_it(ROOT / "install"); self.run_it(NAME, "create", "v", "--type", "ml", "--no-install", "--no-git"); at = self.top / "v"
        self.assertIn("as this program writes them", self.run_it(NAME, "guidance", cwd=at).stdout); self.assertIn("as this program writes them", self.run_it(NAME, "guidance", at).stdout)
        for part in ("create",):
            self.assertIn(f"usage: {NAME} {part}", self.run_it(NAME, part, "--help").stdout); self.assertIn(f"usage: {part}", self.run_it(ROOT / part, "--help").stdout)
            self.assertIn(f"\n    {NAME} {part} ", self.run_it(NAME, part, "--help").stdout)
        self.assertEqual(self.run_it(NAME, "wiki", ok=False).returncode, 2)


class Real(Base):
    """Each type is installed, its tests pass, and the command in its README does what the README says."""

    def real(self, kind):
        self.create(f"l-{kind}", kind); at = self.top / f"l-{kind}"
        listed = {l.strip() for l in self.create(f"m-{kind}", kind, "--dry-run").stdout.splitlines() if l.startswith("  ")}
        tracked = set(self.run_it("git", "ls-files", cwd=at).stdout.split()); pkg = lambda p: p.replace("l_", "m_")
        self.assertEqual({pkg(p) for p in tracked}, listed | {"uv.lock"}); self.assertEqual(self.run_it("git", "status", "--porcelain", cwd=at).stdout, "")
        self.assertIn(" passed", self.run_it("uv", "run", "pytest", "-q", cwd=at).stdout)
        example = shlex.split(render.fill(render.about(kind)["example"], {"name": f"l-{kind}", "pkg": f"l_{kind.replace('-', '_')}"}))
        if kind == "streamlit-app":                          # the page itself, without a server
            example = ["uv", "run", "python", "-c", "from streamlit.testing.v1 import AppTest; a = AppTest.from_file('app.py').run(timeout=60); assert not a.exception; print(a.table[0].value.to_dict())"]
        out = self.run_it(*example, cwd=at).stdout
        self.assertIn({"base": "0.1.0", "analysis": '"mean": 5.3333', "ml": '"status": "complete"', "python-cli": "Hello, Team.", "python-package": "0.75", "streamlit-app": "'West'"}[kind], out)


for _kind in KINDS:
    setattr(Real, f"test_{_kind.replace('-', '_')}", lambda self, kind=_kind: self.real(kind))

if __name__ == "__main__":
    unittest.main()
