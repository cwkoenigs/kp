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
from kp.curate import gather, notice  # noqa: E402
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

    def curate(self, at, *words, **more):
        return self.run_it(sys.executable, ROOT / "curate", at, *(words or ["--yes"]), **more)

    def files(self, at):
        return {str(f.relative_to(at)): (os.readlink(f).encode(), 0) if f.is_symlink() else (f.read_bytes(), f.stat().st_mode) for f in at.rglob("*") if (f.is_file() or f.is_symlink()) and ".git/" not in f"{f.relative_to(at)}"}

    def model(self, **said):
        """A stand-in that counts how often it is asked."""
        (self.top / "answer").write_text(json.dumps({"result": json.dumps({"changes": [], "answered": [], "line": "the new line", **said})}))
        fake = self.bin / "claude"; fake.write_text(f"#!/bin/sh\ncat > /dev/null\necho x >> {self.top}/calls\ncat {self.top}/answer\n"); fake.chmod(0o755)

    def calls(self):
        return len((self.top / "calls").read_text().split()) if (self.top / "calls").exists() else 0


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

    def test_a_new_project_is_checked_and_needs_no_request(self):
        self.model()
        for kind in KINDS:
            with self.subTest(kind):
                at = self.top / f"b-{kind}"; self.create(at, kind, "--no-install", "--no-git"); was = self.files(at)
                self.assertEqual(json.loads(self.curate(at, "--check", "--json").stdout), {"to_check": [], "out_of_date": [], "not_read": [], "by_hand": {}})
                self.assertEqual(json.loads(self.curate(at, "--dry-run", "--json").stdout)["requests"], 0)
                self.curate(at); self.assertEqual((self.calls(), self.files(at)), (0, was))
                project = gather.load(at); self.assertEqual(project.notes, [])
                self.assertGreaterEqual(len(project.adrs), 5); self.assertEqual({a.status for a in project.adrs.values()}, {"accepted"})
                page = (at / "docs/now.md").read_text(); self.assertNotIn("To look at", page); self.assertEqual(page.count("\n- "), len(project.adrs))
                self.assertEqual({a.kind for a in project.adrs.values()}, {"choice"}); self.assertNotIn("No kind", page); self.assertEqual((at / "docs/history.md").read_text().count(" | choice | - | holds |"), len(project.adrs))
                self.assertIn("Read `docs/now.md` too", (at / "AGENTS.md").read_text())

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
        done = self.run_it(sys.executable, ROOT / "main", *words, cwd=self.at, ok=False); self.assertEqual(done.returncode, code, done.stdout + done.stderr); return done.stdout + done.stderr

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
        self.assertEqual((rules.REVISION, hashlib.sha256(repr([*rules.files().items(), rules.section()]).encode()).hexdigest()[:12]), (2, "4f217fb02d20"))

    def test_an_edit_is_shown_and_restored_only_when_asked(self):
        self.assertIn("are as this program writes them", self.kp("guidance")); agents = self.at / "AGENTS.md"; stub = self.at / ".github/copilot-instructions.md"
        agents.write_text(agents.read_text().replace("A decision is a new file", "Do as you like") + "- My own rule.\n"); stub.write_text(stub.read_text() + "And more.\n"); was = self.files(self.at)
        for words, code in ((("curate", "--check"), 0), (("curate",), 0), (("changes",), 0)):                       # said in one line, and no reason to stop
            said = self.kp(*words, code=code); self.assertEqual(said.count(f"The rules for agents differ from what this {NAME} writes"), 1); self.assertIn("AGENTS.md", said)
        said = self.kp("guidance", code=1); self.assertIn("-And more.", said); self.assertIn("Do as you like", said); self.assertNotIn("My own rule", said); self.assertEqual(self.files(self.at), was)
        self.kp("guidance", "--restore"); self.kp("guidance"); self.assertIn("- My own rule.", agents.read_text()); self.assertNotIn("Do as you like", agents.read_text()); self.assertNotIn("And more", stub.read_text())

    def test_a_push_goes_out_all_the_same(self):
        (self.bin / NAME).symlink_to(ROOT / "main"); self.run_it("git", "init", "-q", "--bare", "far"); (self.at / "AGENTS.md").write_text("mine\n"); self.run_it("git", "add", "-A", cwd=self.at); self.run_it("git", "commit", "-qm", "x", cwd=self.at)
        self.run_it("git", "push", "-q", self.top / "far", "HEAD:main", cwd=self.at)

    def test_an_older_project_gets_them_and_keeps_its_own(self):
        shutil.rmtree(self.at / ".github")
        (self.at / "AGENTS.md").write_text("- My own rule.\n"); (self.at / "README.md").unlink(); was = self.files(self.at)
        self.assertIn("missing", self.kp("guidance", code=1)); self.assertEqual(self.files(self.at), was); self.assertIn("everything else was left as it is", self.kp("guidance", "--restore"))
        now = self.files(self.at); self.assertTrue((self.at / "AGENTS.md").read_text().startswith("- My own rule.\n")); self.assertNotIn("README.md", now); self.assertEqual({p for p in was if now[p] != was[p]}, {"AGENTS.md"}); self.kp("guidance")
        (self.top / "own").mkdir(); self.kp("guidance", self.top / "own", "--restore", code=2); self.assertEqual(list((self.top / "own").iterdir()), [])

    def test_an_older_kp_does_not_undo_newer_rules(self):
        for path in (".github/copilot-instructions.md", "AGENTS.md"):
            file = self.at / path; file.write_text(file.read_text().replace(f"{NAME} rules {rules.REVISION}", f"{NAME} rules {rules.REVISION + 1}").replace("Read", "See"))
        was = self.files(self.at); self.assertIn(f"from a newer {NAME} than yours", self.kp("curate", "--check")); self.assertIn("pull", self.kp("guidance", "--restore", code=2)); self.assertEqual(self.files(self.at), was)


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
            done = self.create("a", None, *words); self.assertIn("is already there, type python-cli. Nothing was changed.", done.stdout); self.assertEqual(self.state(at), was)
        self.assertIn("Nothing is missing", self.create("a", "python-cli", "--dry-run").stdout); self.assertEqual(self.state(at), was)

    def test_a_first_run_that_was_cut_short_is_finished(self):
        """Cut after each step. A person has already worked on it."""
        def cut_files(at): shutil.rmtree(at / ".git"); shutil.rmtree(at / ".venv"); (at / "uv.lock").unlink()
        def cut_sync(at): shutil.rmtree(at / ".git"); shutil.rmtree(next((at / ".venv/lib").glob("python*/site-packages/pytest")).parent)
        def cut_init(at): shutil.rmtree(at / ".git"); (at / ".git").mkdir()
        def cut_hook(at): shutil.rmtree(at / ".git"); self.git(at, "init", "-q", "-b", "main")
        def cut_commit(at): cut_hook(at); self.git(at, "config", "core.hooksPath", ".githooks"); self.git(at, "add", "-A")
        self.run_it("git", "init", "-q", self.top / "above"); above = sorted((p, p.read_bytes()) for p in (self.top / "above/.git").rglob("*") if p.is_file())
        for cut in (cut_files, cut_sync, cut_init, cut_hook, cut_commit):
            with self.subTest(cut.__name__):
                name = "above/" + cut.__name__.replace("_", "-"); self.create(name, "base"); at = self.top / name; cut(at)
                (at / "README.md").write_text("mine"); (at / "notes.txt").write_text("mine"); (at / "tests").rename(at / "checks"); kept = {k: v for k, v in self.state_files(at).items()}
                said = self.create(name, "base", "--dry-run").stdout; self.assertIn("Missing", said); self.assertEqual(self.state_files(at), kept)
                done = self.create(name, "base"); self.assertIn("is already there", done.stdout); self.assertIn("First commit made", done.stdout)
                now = self.state_files(at); now.pop("uv.lock"); kept.pop("uv.lock", None); self.assertEqual(now, kept)
                self.assertEqual(self.git(at, "status", "--porcelain").stdout, ""); self.assertEqual(self.git(at, "rev-list", "--count", "HEAD").stdout.strip(), "1"); self.assertEqual(self.git(at, "config", "--local", "core.hooksPath").stdout.strip(), ".githooks")
                self.run_it(at / ".venv/bin/python", "-c", "import pytest", cwd=at); was = self.state(at); self.assertIn("Nothing was changed", self.create(name, "base").stdout); self.assertEqual(self.state(at), was)
        self.assertEqual(sorted((p, p.read_bytes()) for p in (self.top / "above/.git").rglob("*") if p.is_file()), above)

    def state_files(self, at):
        return {k: v for k, v in self.files(at).items() if not k.startswith(".venv/")}

    def test_what_a_person_added_to_the_environment_and_the_lock_stays(self):
        self.create("b", "base"); at = self.top / "b"; self.run_it("uv", "pip", "install", "-q", "--python", at / ".venv/bin/python", "iniconfig", "six", cwd=at)
        text = (at / "pyproject.toml").read_text(); (at / "pyproject.toml").write_text(text.replace("dependencies = []", 'dependencies = ["six"]')); was = self.state(at)
        self.assertIn("Nothing was changed", self.create("b", "base").stdout); self.assertEqual(self.state(at), was)
        shutil.rmtree(at / ".venv"); lock = (at / "uv.lock").read_bytes(); self.assertIn("Environment ready", self.create("b", "base").stdout); self.assertEqual((at / "uv.lock").read_bytes(), lock)

    def test_a_clone_gets_its_environment_and_its_push_check(self):
        self.create("e", "base"); self.run_it("git", "clone", "-q", self.top / "e", self.top / "there/e"); at = self.top / "there/e"
        done = self.create("there/e", "base"); self.assertIn("Environment ready", done.stdout); self.assertEqual(self.git(at, "config", "--local", "core.hooksPath").stdout.strip(), ".githooks"); self.assertEqual(self.git(at, "rev-list", "--count", "HEAD").stdout.strip(), "1")

    def test_a_hook_folder_that_a_person_chose_stays(self):
        self.create("f", "base", "--no-install"); at = self.top / "f"; self.git(at, "config", "core.hooksPath", "mine"); done = self.create("f", "base", "--no-install")
        self.assertIn("mine", done.stdout); self.assertEqual(self.git(at, "config", "--local", "core.hooksPath").stdout.strip(), "mine")


class Repository(Base):
    def git(self, at, *words, **more):
        return self.run_it("git", *words, cwd=at, **more)

    def decide(self, at, words, status="accepted"):
        (at / "docs/adr/009-new.md").write_text(DECISION.format(title="New", status=status, words=words))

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

    def test_a_step_that_fails_is_said_and_the_next_is_tried(self):
        (self.bin / "uv").write_text("#!/bin/sh\necho 'no network' >&2\nexit 2\n"); (self.bin / "uv").chmod(0o755)
        done = self.create("i", "base", ok=False); self.assertEqual(done.returncode, 2); self.assertIn("uv sync failed: no network", done.stderr); self.assertIn("run the same command again", done.stderr)
        self.assertEqual(self.git(self.top / "i", "rev-list", "--count", "HEAD").stdout.strip(), "1")

    def test_a_new_decision_has_to_be_curated(self):
        for status, requests in (("accepted", 1), ("proposed", 0)):
            with self.subTest(status):
                self.model(changes=[{"old": 4, "how": "whole", "rest": "", "line": "", "open": ""}]); before = self.calls()
                self.create(f"j-{status}", "base", "--no-install"); at = self.top / f"j-{status}"
                self.decide(at, "Tests run with unittest.", status); self.assertEqual(self.curate(at, "--check", ok=False).returncode, 1); self.assertEqual(self.calls(), before)
                self.curate(at); self.assertEqual(self.calls(), before + requests); self.curate(at, "--check")
                page = (at / "docs/now.md").read_text(); self.assertEqual("- 004 " in page, status == "proposed"); self.assertEqual("## Only proposed" in page, status == "proposed")
                self.assertEqual("**Replaced by ADR-009.**" in (at / "docs/adr/004-tests-use-pytest.md").read_text(), status == "accepted")

    def test_the_hook(self):
        self.model(); self.create("k", "base", "--no-install"); at = self.top / "k"; self.run_it("git", "init", "-q", "--bare", self.top / "far.git"); self.git(at, "remote", "add", "origin", self.top / "far.git")
        self.env.update(HOME=str(self.top / "home"), PATH=f"{self.bin}:/usr/bin:/bin")
        done = self.git(at, "push", "-q", "origin", "main", ok=False); self.assertNotEqual(done.returncode, 0); self.assertIn(f'"{NAME}" is not installed', done.stderr)
        self.assertIn("ask whoever made this project", done.stderr.lower()); self.run_it(ROOT / "install")               # what it says, in a home folder of its own
        self.git(at, "push", "-q", "origin", "main")
        self.decide(at, "Tea."); self.git(at, "add", "-A"); self.git(at, "commit", "-qm", "x"); done = self.git(at, "push", "-q", "origin", "main", ok=False)
        self.assertNotEqual(done.returncode, 0); self.assertIn("009-new.md", done.stdout + done.stderr); self.assertIn(f"run: {NAME} curate", done.stderr); self.assertEqual(self.calls(), 0)
        self.curate(at); self.git(at, "add", "-A"); self.git(at, "commit", "-qm", "y"); self.git(at, "push", "-q", "origin", "main")


class Pushed(Base):
    """Review finding 1: the hook checks the commits that go out, not the folder as it happens to be."""

    git, decide = Repository.git, Repository.decide

    def setUp(self):
        super().setUp(); self.model(); self.create("p", "base", "--no-install"); self.at, self.far = self.top / "p", self.top / "far.git"
        self.run_it("git", "init", "-q", "--bare", self.far); self.git(self.at, "remote", "add", "origin", self.far)
        (self.bin / NAME).symlink_to(ROOT / "main"); (self.top / "tmp").mkdir(); self.env["TMPDIR"] = str(self.top / "tmp")

    def commit(self, words="x"):
        self.git(self.at, "add", "-A"); self.git(self.at, "commit", "-qm", words); return self.head()

    def head(self, ref="HEAD"):
        return self.git(self.at, "rev-parse", ref).stdout.strip()

    def push(self, *refs, ok=True):
        """Push, and see that it touched nothing here and left nothing behind."""
        was = self.files(self.at), self.git(self.at, "status", "--porcelain").stdout, self.git(self.at, "ls-files", "-s").stdout
        done = self.git(self.at, "push", "-q", "origin", *refs, ok=False); self.assertEqual(done.returncode == 0, ok, done.stdout + done.stderr)
        self.assertEqual((self.files(self.at), self.git(self.at, "status", "--porcelain").stdout, self.git(self.at, "ls-files", "-s").stdout), was)
        self.assertEqual(list((self.top / "tmp").iterdir()), []); self.assertEqual(self.calls(), 0)
        return done.stdout + done.stderr

    def there(self):
        """What the other side holds: ref -> commit."""
        return dict(reversed(l.split()) for l in self.run_it("git", "for-each-ref", "--format=%(objectname) %(refname)", cwd=self.far).stdout.splitlines())

    def test_moving_the_file_away_does_not_help(self):
        self.push("main"); first = self.head(); self.decide(self.at, "Tea."); self.commit()
        self.assertIn("009-new.md", self.push("main", ok=False)); self.assertEqual(self.there(), {"refs/heads/main": first})
        (self.at / "docs/adr/009-new.md").rename(self.top / "009-new.md")
        self.assertIn("009-new.md", self.push("main", ok=False)); self.assertEqual(self.there(), {"refs/heads/main": first})
        self.git(self.at, "rm", "-q", "--cached", "docs/adr/009-new.md"); self.push("main", ok=False); self.assertEqual(self.there(), {"refs/heads/main": first})

    def test_unfinished_work_does_not_stop_a_good_commit(self):
        self.decide(self.at, "Tea."); (self.at / "README.md").write_text("later"); (self.at / "docs/now.md").write_text("half"); self.git(self.at, "add", "README.md")
        self.push("main"); self.assertEqual(self.there(), {"refs/heads/main": self.head()})

    def test_a_branch_that_is_not_checked_out(self):
        good = self.head(); self.git(self.at, "checkout", "-qb", "side"); self.decide(self.at, "Tea."); self.commit(); self.git(self.at, "checkout", "-q", "main")
        self.assertIn("refs/heads/side", self.push("side", ok=False)); self.assertEqual(self.there(), {}); self.push("main:other"); self.assertEqual(self.there(), {"refs/heads/other": good})

    def test_several_refs_one_of_them_bad(self):
        good = self.head(); self.git(self.at, "tag", "-am", "t", "v1"); self.git(self.at, "branch", "same"); self.push("main", "same", "v1"); self.assertEqual(set(self.there()), {"refs/heads/main", "refs/heads/same", "refs/tags/v1"})
        self.git(self.at, "checkout", "-qb", "bad"); self.decide(self.at, "Tea."); self.commit(); self.git(self.at, "branch", "good2", good)
        self.push("good2", "bad", ok=False); self.assertNotIn("refs/heads/good2", self.there()); self.assertNotIn("refs/heads/bad", self.there())

    def test_only_deleting(self):
        self.push("main", "main:old"); self.decide(self.at, "Tea."); self.commit(); (self.at / "docs/now.md").write_text("x")
        self.push(":old"); self.assertEqual(set(self.there()), {"refs/heads/main"}); self.push(":main", "HEAD:refs/heads/new", ok=False); self.assertEqual(set(self.there()), {"refs/heads/main"})

    def test_from_another_worktree_and_a_folder_below(self):
        self.git(self.at, "worktree", "add", "-q", "-b", "wt", self.top / "wt"); self.decide(self.top / "wt", "Tea."); self.git(self.top / "wt", "add", "-A"); self.git(self.top / "wt", "commit", "-qm", "x")
        self.assertNotEqual(self.git(self.top / "wt/docs", "push", "-q", "origin", "wt", ok=False).returncode, 0); self.assertEqual(self.there(), {})
        self.git(self.at / "docs", "push", "-q", "origin", "main"); self.assertEqual(self.there(), {"refs/heads/main": self.head()})

    def test_a_branch_without_decisions(self):
        self.git(self.at, "checkout", "-q", "--orphan", "pages"); self.git(self.at, "rm", "-rqf", "docs", "src", "tests"); (self.at / "index.html").write_text("x"); self.commit(); self.push("pages"); self.assertEqual(set(self.there()), {"refs/heads/pages"})
        (self.at / "docs").mkdir(); (self.at / "docs/now.md").write_text("- 001 left over"); self.commit(); self.push("pages", ok=False)

    def test_links_are_not_followed(self):
        (self.top / "secret.md").write_text(DECISION.format(title="x", status="accepted", words="x")); (self.at / "docs/adr/008-l.md").symlink_to(self.top / "secret.md"); self.commit()
        self.assertIn("is a link", self.push("main", ok=False)); self.assertEqual(self.there(), {})

    def test_without_the_program_nothing_goes_out(self):
        (self.bin / NAME).unlink(); self.env.update(HOME=str(self.top / "home"), PATH=f"{self.bin}:/usr/bin:/bin"); self.assertIn("is not installed", self.push("main", ok=False)); self.assertEqual(self.there(), {})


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
        self.assertIn("Every accepted decision is checked", self.run_it(NAME, "curate", "--check", cwd=at).stdout); self.assertIn("Every accepted decision is checked", self.run_it(NAME, "curate", at, "--check").stdout)
        for part in ("create", "curate"):
            self.assertIn(f"usage: {NAME} {part}", self.run_it(NAME, part, "--help").stdout); self.assertIn(f"usage: {part}", self.run_it(ROOT / part, "--help").stdout)
            self.assertIn(f"\n    {NAME} {part} ", self.run_it(NAME, part, "--help").stdout)
        self.assertEqual(self.run_it(NAME, "wiki", ok=False).returncode, 2)


class Reviewed(Base):
    """Review finding 3: a template's decisions count as checked only when that exact set was reviewed."""

    def setUp(self):
        super().setUp(); self.model(); self.copy = self.top / "copy"
        shutil.copytree(ROOT, self.copy, ignore=shutil.ignore_patterns(".git", ".cache", "docs", "tests")); self.templates = self.copy / "src" / NAME / "generate/templates"

    def make(self, name, kind):
        done = self.run_it(sys.executable, self.copy / "create", name, "--type", kind, "--no-install", "--no-git")
        return done.stdout, json.loads(self.curate(self.top / name, "--check", "--json", ok=False).stdout)["to_check"]

    def test_a_contradiction_that_nobody_reviewed(self):
        (self.templates / "python-cli/decisions/3-no-pytest.md").write_text(DECISION.format(title="No pytest", status="accepted", words="Tests never use pytest.").replace("9.", "{{number}}."))
        said, due = self.make("r1", "python-cli"); self.assertEqual([d[:3] for d in due], ["006", "007", "008"]); self.assertIn("3 first decisions are not checked", said)
        self.assertEqual(self.make("r2", "base")[1], []); self.assertEqual(self.make("r3", "ml")[1], []); self.assertEqual(self.calls(), 0)
        self.curate(self.top / "r1"); self.assertEqual(self.calls(), 3); self.curate(self.top / "r1", "--check")

    def test_a_change_below_reaches_every_type(self):
        file = next((self.templates / "base/decisions").glob("4-*")); file.write_text(file.read_text().replace("pytest", "unittest"))
        for kind in KINDS:
            _, due = self.make(f"s-{kind}", kind); self.assertEqual(len(due), len(list((self.top / f"s-{kind}/docs/adr").glob("*.md"))), kind)

    def test_a_missing_or_damaged_review_counts_for_nothing(self):
        (self.templates / "ml/review.json").unlink(); self.assertEqual(len(self.make("u1", "ml")[1]), 3); (self.templates / "analysis/review.json").write_text("{"); self.assertEqual(len(self.make("u2", "analysis")[1]), 2)

    def test_the_six_types_were_reviewed_and_say_by_whom(self):
        from kp.generate import decide
        for kind in KINDS:
            review = json.loads((render.TEMPLATES / kind / "review.json").read_text()); texts = render.decisions(kind)
            self.assertEqual(review["digest"], decide.digest(texts), f"the decisions of {kind} changed: read all of them together, then write the new digest in its review.json")
            self.assertTrue(review["by"] and review["how"] and review["on"])
            record = json.loads(render.render("x", kind, "3.12")["docs/now/001-uv-manages-the-environment.json"]); self.assertIn(review["by"], record["review"]); self.assertEqual(record["by"], "template")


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
        self.curate(at, "--check")


for _kind in KINDS:
    setattr(Real, f"test_{_kind.replace('-', '_')}", lambda self, kind=_kind: self.real(kind))

if __name__ == "__main__":
    unittest.main()
