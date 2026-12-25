"""take-over, with clones of small repositories and a server that is a folder. No network and no model.

    python3 tests/test_take_over.py
"""
import shutil
import subprocess
import unittest

import test_get
from test_get import ROOT

OLD = "https://github.com/cwkoenigs"
PAGE = f"---\nkind: project\nrepo: {OLD}/{{}}\n---\n\nText. Run 3.12 `{OLD}/{{}}/raw`, then stop. More.\n\nSee {OLD}/{{}} and `{OLD}/{{}}.git`.\n"


class TakeOver(test_get.Get):
    def setUp(self):
        super().setUp(); self.at = self.top / "clones"; self.at.mkdir(); self.new = self.top / "srv/team"; self.new.mkdir(parents=True); self.tool("cortex", "exit 0"); (self.home / ".gitconfig").write_text("[user]\nname = me\nemail = me@work.invalid\n"); self.env.pop("KP_SKILLS_FROM")
        shutil.copytree(self.work, self.at / "kp", ignore=shutil.ignore_patterns(".git"))
        skill = self.at / "ds-skills/skills/kp-changes/SKILL.md"; skill.parent.mkdir(parents=True); skill.write_text('---\nname: kp-changes\ndescription: "Use it."\nmetadata:\n  project-types: "all"\n  needs-kp: "2"\n---\n\n# x\n')
        for name in ("kp", "miki"):
            page = self.at / f"ideas/wiki/{name}.md"; page.parent.mkdir(parents=True, exist_ok=True); page.write_text(PAGE.format(name, name, name, name))
        for name in ("kp", "ds-skills", "ideas"):
            at = self.at / name; self.git("init", "-q", "-b", "main", at=at); self.git("add", "-A", at=at); self.git("commit", "-qm", "old", at=at); self.git("remote", "add", "origin", f"{OLD}/{name}.git", at=at)
            self.git("update-ref", "refs/remotes/origin/main", "HEAD", at=at); self.git("init", "-q", "--bare", "-b", "main", str(self.new / f"{name}.git"))

    def take(self, code=0, words=(), typed=None):
        done = subprocess.run([str(self.at / "kp/take-over"), *words], input=(typed if typed is not None else f"{self.new}\n"), cwd=self.top, env=self.env, capture_output=True, text=True); self.assertEqual(done.returncode, code, done.stdout + done.stderr); return done.stdout + done.stderr

    def state(self):
        return {str(f.relative_to(self.at)): f.read_bytes() for f in self.at.rglob("*") if f.is_file() and ".git" not in f.relative_to(self.at).parts} | {n: self.git("rev-parse", "HEAD", at=self.at / n) for n in ("kp", "ds-skills", "ideas")}

    def test_all_three_are_moved_and_nothing_names_the_old_owner(self):
        self.take()
        for name in ("kp", "ds-skills", "ideas"):
            at = self.at / name; self.assertEqual(self.git("log", "--format=%an", at=at), "t@example.invalid"); self.assertEqual(self.git("rev-parse", "HEAD", at=at), self.git("rev-parse", "main", at=self.new / f"{name}.git")); self.assertEqual(self.git("status", "--porcelain", at=at), "")
            self.assertEqual(self.git("remote", "-v", at=at).count(str(self.new)), 2); self.assertFalse((at / ".git-before").exists())
        self.assertFalse((self.at / "kp/take-over").exists()); self.assertNotIn("take", (self.at / "kp/tests/run_all.sh").read_text()); self.assertNotIn("take-over", (self.at / "kp/README.md").read_text() + (self.at / "kp/HANDOFF.md").read_text())
        for file in self.at.rglob("*"):
            if file.is_file() and ".git" not in file.relative_to(self.at).parts:
                self.assertNotIn(b"cwkoenigs", file.read_bytes(), file)
        self.assertIn(f"repo: {self.new}/kp\n", (self.at / "ideas/wiki/kp.md").read_text()); self.assertNotIn("repo:", (self.at / "ideas/wiki/miki.md").read_text()); self.assertIn("Text. More.", (self.at / "ideas/wiki/miki.md").read_text())
        self.assertEqual(self.link.resolve(), self.at / "kp/main"); self.assertIn("kp-changes", [p.name for p in (self.home / ".snowflake/cortex/skills").iterdir()]); self.assertFalse(self.kp.exists())

    def test_with_the_history(self):
        was = self.git("rev-parse", "HEAD", at=self.at / "ds-skills"); self.take(words=("--keep-history",)); self.assertEqual(self.git("rev-parse", "HEAD", at=self.at / "ds-skills"), was); self.assertEqual(self.git("rev-list", "--count", "HEAD", at=self.at / "kp"), "2")

    def test_over_a_kp_that_is_installed_already(self):
        self.get(KP_SKILLS_FROM=str(self.at / "ds-skills")); self.assertIn("Now it leads to", self.take()); self.assertEqual(self.link.resolve(), self.at / "kp/main"); self.assertTrue(self.kp.exists())

    def test_what_is_not_safe_changes_nothing(self):
        was = self.state(); self.assertIn("no new Git address", self.take(1, typed="hello\n")); self.assertIn("no new Git address", self.take(1, typed="")); self.assertIn("could not be reached", self.take(1, typed=f"{self.top}/none\n")); self.assertEqual(self.state(), was)
        self.git("push", "-q", str(self.new / "ideas.git"), "main", at=self.at / "ideas"); self.assertIn("is not empty", self.take(1)); self.assertEqual(self.state(), was)
        (self.at / "ideas/mine").write_text("x"); self.assertIn("not committed", self.take(1)); self.git("add", "-A", at=self.at / "ideas"); self.git("commit", "-qm", "mine", at=self.at / "ideas"); self.assertIn("this machine only", self.take(1))
        shutil.move(self.at / "ds-skills", self.top / "away"); self.assertIn("Clone it there first", self.take(1))

    def test_the_line_in_the_readme_updates_the_clone(self):
        self.take(); other = self.top / "other"; self.git("clone", "-q", str(self.new / "kp.git"), str(other)); (other / "new.txt").write_text("x"); self.git("add", "-A", at=other); self.git("commit", "-qm", "x", at=other); self.git("push", "-q", at=other)
        line = next(l for l in (self.at / "kp/README.md").read_text().splitlines() if l.startswith("[ -d kp ]")); done = subprocess.run(["sh", "-c", line], cwd=self.at, env=self.env, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr); self.assertTrue((self.at / "kp/new.txt").exists())

    def test_git_has_to_know_who_you_are(self):
        (self.home / ".gitconfig").unlink(); was = self.state(); self.assertIn("does not know who you are", self.take(1)); self.assertEqual(self.state(), was)

    def test_ideas_can_be_left_out(self):
        shutil.rmtree(self.at / "ideas"); self.take(); self.assertEqual(self.git("for-each-ref", at=self.new / "ideas.git"), "")


for name in [n for n in dir(test_get.Get) if n.startswith("test_")]:
    setattr(TakeOver, name, None)                            # those run in their own file


if __name__ == "__main__":
    unittest.main(argv=["x", "TakeOver"])
