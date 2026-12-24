"""adopt, on projects that were there before, in temporary folders. No model is called and nothing is installed.

    python3 tests/test_adopt.py
"""
import json
import os
import sys
import unittest

from test_create import NAME, ROOT, Base

HOOK = "#!/bin/sh\necho mine >> {}\n"
OLD = "# {n}. {title}\n\nDate: 2024-01-0{n}\n\n## Status\n\nAccepted\n\n## Decision\n\n{words}\n"


class Adopt(Base):
    def setUp(self):
        super().setUp(); self.at = self.top / "p"; self.at.mkdir(); self.git("init", "-q", "-b", "main"); self.put("app.py", "print(1)\n"); self.commit()
        (self.bin / NAME).symlink_to(ROOT / "main")

    def git(self, *words, **more):
        return self.run_it("git", *words, cwd=self.at, **more)

    def commit(self):
        self.git("add", "-A"); self.git("commit", "-qm", "x")

    def put(self, path, words, mode=0o644):
        file = self.at / path; file.parent.mkdir(parents=True, exist_ok=True); file.write_bytes(words if isinstance(words, bytes) else words.encode()); file.chmod(mode); return file

    def kp(self, *words, code=0, at=None):
        done = self.run_it(sys.executable, ROOT / "main", *words, cwd=at or self.at, ok=False); self.assertEqual(done.returncode, code, done.stdout + done.stderr); return done.stdout + done.stderr

    def refused(self, why, at=None):
        was = self.files(self.top); self.assertIn(why, self.kp("adopt", code=1, at=at)); self.assertEqual(self.files(self.top), was)

    def test_a_plain_project_gets_all_of_it_and_a_second_run_changes_nothing(self):
        self.model(); was = self.files(self.at); listed = [l.strip() for l in self.kp("adopt", "--dry-run").splitlines() if l.startswith("  ")]
        self.assertEqual(self.files(self.at), was); self.assertFalse((self.at / ".git/hooks/pre-push").exists())
        self.kp("adopt"); now = self.files(self.at); self.assertEqual(sorted(set(now) - set(was)), listed); self.assertEqual({k: now[k] for k in was}, was)
        self.assertEqual((self.at / "CLAUDE.md").read_text(), "@AGENTS.md\n"); self.assertIn("up to date", self.kp("curate", "--check")); self.assertIn("as this program", self.kp("guidance"))
        self.kp("curate"); self.assertEqual((self.calls(), self.files(self.at)), (0, now)); self.assertEqual(self.git("rev-list", "--count", "HEAD").stdout.strip(), "1")
        self.assertIn("No file was missing", self.kp("adopt")); self.assertEqual(self.files(self.at), now); self.commit(); self.put("b.py", ""); self.assertIn("b.py", self.kp("changes"))

    def test_what_somebody_wrote_stays_and_lines_go_at_the_end(self):
        mine = {"AGENTS.md": b"# Mine\r\n\r\n- one\r\n", "CLAUDE.md": b"# For Claude\n", ".github/copilot-instructions.md": b"my own\n"}
        for path, words in mine.items():
            self.put(path, words)
        self.kp("adopt"); now = self.files(self.at)
        self.assertTrue(now["AGENTS.md"][0].startswith(b"# Mine\r\n\r\n- one\r\n\r\n<!-- ")); self.assertNotIn(b"\n", now["AGENTS.md"][0].replace(b"\r\n", b""))
        self.assertEqual(now["CLAUDE.md"][0], b"# For Claude\n\n@AGENTS.md\n"); self.assertEqual(now[".github/copilot-instructions.md"][0], b"my own\n")
        self.assertIn("as this program", self.kp("guidance", "--restore")); self.assertEqual(self.files(self.at), now); self.kp("adopt"); self.assertEqual(self.files(self.at), now)

    def test_one_file_for_two_agents_gets_the_lines_once(self):
        self.put("AGENTS.md", "# Mine\n"); (self.at / "CLAUDE.md").symlink_to("AGENTS.md"); self.kp("adopt")
        self.assertTrue((self.at / "CLAUDE.md").is_symlink()); self.assertEqual((self.at / "AGENTS.md").read_text().count("start -->"), 1); self.assertNotIn("@AGENTS.md", (self.at / "AGENTS.md").read_text())

    def test_decisions_that_are_there_are_used_where_they_are(self):
        for place in ("docs/adr", "docs/decisions", "doc/adr"):
            with self.subTest(place):
                for n, title in ((1, "Use Postgres"), (2, "Use Redis")):
                    self.put(f"{place}/000{n}-x{n}.md", OLD.format(n=n, title=title, words=f"{title}."))
                was = self.files(self.at / place); said = self.kp("adopt"); self.assertEqual(self.files(self.at / place), was); self.assertIn(f"2 decisions are in {place}", said)
                self.assertFalse((self.at / "docs/now.md").exists()); self.assertEqual((f"in `{place}/`, also" in (self.at / "AGENTS.md").read_text()), place != "docs/adr")
                self.assertEqual(json.loads(self.kp("curate", "--dry-run", "--json"))["requests"], 2); self.model(); self.kp("curate", "--yes"); self.kp("curate", "--check")
                self.git("reset", "-q", "--hard"); self.git("clean", "-qfdx")

    def test_the_check_before_a_push_works_beside_other_hooks(self):
        self.run_it("git", "init", "-q", "--bare", self.top / "far"); self.git("remote", "add", "origin", self.top / "far"); self.git("branch", "old")
        ran = self.top / "ran"; self.put(".git/hooks/pre-commit", HOOK.format(ran), 0o755); self.kp("adopt"); self.commit(); self.assertEqual(ran.read_text(), "mine\n")
        self.git("push", "-q", "origin", "main"); self.put("docs/adr/002-x.md", "---\nstatus: accepted\nkind: choice\n---\n\n# 2. X\n\n## Decision\n\nWe use X.\n"); self.commit()
        done = self.git("push", "-q", "origin", "main", ok=False); self.assertNotEqual(done.returncode, 0); self.assertIn("002", done.stderr)
        self.git("push", "-q", "origin", "old")                              # from before it was adopted
        self.git("checkout", "-q", "old"); self.git("push", "-q", "origin", "old:again")

    def test_a_clone_gets_its_check_with_the_same_command(self):
        self.kp("adopt"); self.commit(); self.run_it("git", "clone", "-q", self.at, self.top / "c"); was = self.files(self.top / "c")
        self.assertIn("No file was missing", self.kp("adopt", at=self.top / "c")); self.assertEqual(self.files(self.top / "c"), was); self.assertTrue((self.top / "c/.git/hooks/pre-push").exists())

    def test_a_hook_of_your_own_before_a_push_stays(self):
        hook = self.put(".git/hooks/pre-push", HOOK.format("x"), 0o755); said = self.kp("adopt"); self.assertEqual(hook.read_text(), HOOK.format("x")); self.assertIn("not on", said); self.assertIn(f"{NAME} curate --check || exit 1", said)

    def test_a_folder_of_hooks_in_the_project_stays(self):
        for path in (".husky/pre-commit", ".githooks/pre-push"):
            with self.subTest(path):
                self.put(path, HOOK.format("x"), 0o755); folder = path.split("/")[0]; self.git("config", "core.hooksPath", folder); was = self.files(self.at / folder); self.assertIn("not on", self.kp("adopt"))
                self.assertEqual(self.files(self.at / folder), was); self.assertEqual(self.git("config", "core.hooksPath").stdout.strip(), folder); self.assertFalse((self.at / ".git/hooks/pre-push").exists())
                self.assertIn("as this program", self.kp("guidance")); self.git("reset", "-q", "--hard"); self.git("clean", "-qfdx")

    def test_a_folder_of_hooks_that_lacks_only_this_one_gets_it(self):
        mine = self.put(".githooks/pre-commit", HOOK.format("/dev/null"), 0o755); self.git("config", "core.hooksPath", ".githooks"); self.commit()
        self.assertIn("push is on", self.kp("adopt", "--dry-run")); self.assertIn("push is on", self.kp("adopt")); self.assertIn("push is on", self.kp("adopt")); self.assertEqual(mine.read_text(), HOOK.format("/dev/null"))
        self.assertTrue(os.access(self.at / ".githooks/pre-push", os.X_OK)); self.assertFalse((self.at / ".git/hooks/pre-push").exists())

    def test_what_cannot_be_adopted_is_left_alone(self):
        self.put("sub/x", "x"); self.refused("not the top folder", at=self.at / "sub"); (self.top / "plain").mkdir(); self.refused("not the top folder", at=self.top / "plain")
        self.put("docs/now.md", "mine"); self.refused("docs/now.md is there already"); os.remove(self.at / "docs/now.md")
        self.put("AGENTS.md", b"\xff\xfe"); self.refused("not in UTF-8"); os.remove(self.at / "AGENTS.md")
        (self.top / "shared.md").write_text("ours"); (self.at / "AGENTS.md").symlink_to(self.top / "shared.md"); self.refused("leads out of the project")
        self.create("made", "base", "--no-install"); self.refused("was made by", at=self.top / "made")

    def test_what_git_ignores_is_said(self):
        self.put(".gitignore", "CLAUDE.md\n"); self.assertIn("Git ignores CLAUDE.md,", self.kp("adopt"))


if __name__ == "__main__":
    unittest.main()
