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
        super().setUp(); self.at = self.top / "clones"; self.at.mkdir(); self.tool("cortex", "exit 0"); (self.home / ".gitconfig").write_text("[user]\nname = me\nemail = me@work.invalid\n"); self.env.pop("KP_SKILLS_FROM")
        shutil.copytree(self.work, self.at / "kp", ignore=shutil.ignore_patterns(".git"))
        skill = self.at / "ds-skills/skills/kp-changes/SKILL.md"; skill.parent.mkdir(parents=True); skill.write_text('---\nname: kp-changes\ndescription: "Use it."\nmetadata:\n  project-types: "all"\n  needs-kp: "2"\n---\n\n# x\n')
        for name in ("kp", "miki"):
            page = self.at / f"ideas/wiki/{name}.md"; page.parent.mkdir(parents=True, exist_ok=True); page.write_text(PAGE.format(name, name, name, name))
        self.mine = {}
        for name in ("kp", "ds-skills", "ideas"):
            at = self.at / name; self.git("init", "-q", "-b", "main", at=at); self.git("add", "-A", at=at); self.git("commit", "-qm", "old", at=at); self.git("remote", "add", "origin", f"{OLD}/{name}.git", at=at)
            bare = self.top / f"srv/team/our-{name}.git"; self.git("init", "-q", "--bare", "-b", "main", str(bare)); self.mine[name] = self.top / f"my work/{name}-here"; self.git("clone", "-q", str(bare), str(self.mine[name]))

    def take(self, code=0, folders=None, typed=""):
        words = [str(f) for f in (self.mine.values() if folders is None else folders)]; done = subprocess.run([str(self.at / "kp/take-over"), *words], input=typed, cwd=self.top, env=self.env, capture_output=True, text=True); self.assertEqual(done.returncode, code, done.stdout + done.stderr); return done.stdout + done.stderr

    def state(self):
        return {str(f): f.read_bytes() for at in (self.at, self.top / "my work") for f in at.rglob("*") if f.is_file()}

    def test_the_files_are_in_my_folders_and_nothing_names_the_old_owner(self):
        self.take()
        for name, at in self.mine.items():
            self.assertEqual(self.git("rev-list", "--count", "HEAD", at=at), "1"); self.assertEqual(self.git("rev-parse", "HEAD", at=at), self.git("rev-parse", "main", at=self.top / f"srv/team/our-{name}.git")); self.assertEqual(self.git("status", "--porcelain", at=at), "")
            for file in at.rglob("*"):
                if file.is_file():
                    self.assertNotIn(b"cwkoenigs", file.read_bytes(), file)
        kp = self.mine["kp"]; self.assertFalse((kp / "take-over").exists()); self.assertNotIn("take", (kp / "tests/run_all.sh").read_text()); self.assertNotIn("take-over", (kp / "README.md").read_text() + (kp / "HANDOFF.md").read_text())
        self.assertIn(f"{self.top}/srv/team/our-ds-skills.git", (kp / "src/kp/__init__.py").read_text()); self.assertIn(f"repo: {self.top}/srv/team/our-kp\n", (self.mine["ideas"] / "wiki/kp.md").read_text())
        miki = (self.mine["ideas"] / "wiki/miki.md").read_text(); self.assertNotIn("repo:", miki); self.assertIn("Text. More.", miki)
        self.assertEqual(self.link.resolve(), kp / "main"); self.assertIn("kp-changes", [p.name for p in (self.home / ".snowflake/cortex/skills").iterdir()]); self.assertTrue((self.at / "kp/take-over").exists())

    def test_the_folders_are_asked_for(self):
        self.take(folders=[], typed=f"'{self.mine['kp']}'\n{str(self.mine['ds-skills']).replace(' ', chr(92) + ' ')}\n\n"); self.assertEqual(self.link.resolve(), self.mine["kp"] / "main"); self.assertEqual([p.name for p in self.mine["ideas"].iterdir()], [".git"])

    def test_a_repository_that_began_with_a_readme(self):
        at = self.mine["kp"]; (at / "README.md").write_text("template"); self.git("add", "-A", at=at); self.git("commit", "-qm", "first", at=at); self.git("push", "-q", "origin", "main", at=at); self.take(); self.assertEqual(self.git("rev-list", "--count", "HEAD", at=at), "2"); self.assertIn("# kp", (at / "README.md").read_text())

    def test_a_repository_that_began_on_another_branch(self):
        at = self.mine["kp"]; self.git("checkout", "-q", "-b", "master", at=at); (at / "README.md").write_text("x"); self.git("add", "-A", at=at); self.git("commit", "-qm", "first", at=at); self.git("push", "-q", "origin", "master", at=at)
        said = self.take(1); self.assertIn("on the branch master, and kp needs main", said); line = next(l for l in said.splitlines() if l.startswith("  git -C")); self.assertEqual(subprocess.run(["sh", "-c", line], env=self.env, capture_output=True).returncode, 0); self.take(); self.assertEqual(self.git("rev-list", "--count", "HEAD", at=at), "2")

    def test_over_a_kp_that_is_installed_already(self):
        self.get(KP_SKILLS_FROM=str(self.at / "ds-skills")); self.assertIn("Now it leads to", self.take()); self.assertEqual(self.link.resolve(), self.mine["kp"] / "main"); self.assertTrue(self.kp.exists())

    def test_the_line_in_the_readme_updates_the_folder(self):
        self.take(); other = self.top / "other"; self.git("clone", "-q", str(self.top / "srv/team/our-kp.git"), str(other)); (other / "new.txt").write_text("x"); self.git("add", "-A", at=other); self.git("commit", "-qm", "x", at=other); self.git("push", "-q", at=other)
        done = subprocess.run(["sh", str(self.mine["kp"] / "get.sh")], env=self.env, capture_output=True, text=True); self.assertEqual(done.returncode, 0, done.stderr); self.assertTrue((self.mine["kp"] / "new.txt").exists())
        line = next(l for l in (other / "README.md").read_text().splitlines() if l.startswith("[ -d kp ]")); self.assertIn("our-kp.git kp; sh kp/get.sh", line)

    def test_later_changes_come_in_beside_my_own(self):
        self.take(); mine, here = self.mine["kp"], self.at / "kp"
        def update(code=0):
            done = subprocess.run([str(here / "take-over"), "--update"], cwd=self.top, env=self.env, capture_output=True, text=True); self.assertEqual(done.returncode, code, done.stdout + done.stderr); return done.stdout + done.stderr
        self.assertIn("has everything already", update()); self.git("commit", "-q", "--amend", "-m", "Start of kp on our own server", at=mine); self.git("push", "-qf", "origin", "main", at=mine)      # as the first version of this script wrote it
        (mine / "mine.txt").write_text("m"); self.git("add", "-A", at=mine); self.git("commit", "-qm", "mine", at=mine); self.git("push", "-q", "origin", "main", at=mine)
        (here / "new.txt").write_text(f"{OLD}/kp"); (here / "old.txt").write_text("x"); self.git("add", "-A", at=here); self.git("commit", "-qm", "new", at=here); self.assertIn("Pushed to", update())
        self.assertEqual((mine / "new.txt").read_text(), f"{self.top}/srv/team/our-kp"); self.assertTrue((mine / "mine.txt").exists()); self.assertFalse((mine / "take-over").exists()); self.assertEqual(self.git("status", "--porcelain", at=mine), ""); self.assertEqual(self.git("rev-parse", "HEAD", at=mine), self.git("rev-parse", "main", at=self.top / "srv/team/our-kp.git")); self.assertIn("has everything already", update())
        self.git("rm", "-q", "old.txt", at=here); self.git("commit", "-qm", "less", at=here); update(); self.assertFalse((mine / "old.txt").exists())
        (mine / "new.txt").write_text("mine"); self.assertIn("not committed", update(1)); self.git("commit", "-qam", "m", at=mine); self.git("push", "-q", "origin", "main", at=mine); was = self.git("rev-parse", "HEAD", at=mine); (here / "new.txt").write_text("other"); self.git("commit", "-qam", "o", at=here); self.assertIn("touch the same lines", update(1)); self.assertEqual(self.git("rev-parse", "HEAD", at=mine), was); self.assertEqual(self.git("status", "--porcelain", at=mine), "")

    def test_what_is_not_safe_changes_nothing(self):
        kp, skills, _ = self.mine.values(); plain = self.top / "plain"; plain.mkdir(); bare = self.top / "bare"; self.git("init", "-q", "-b", "main", str(bare)); full = self.top / "full"; shutil.copytree(kp, full); (full / "mine.py").write_text("x"); gone = self.top / "gone"; self.git("init", "-q", str(gone)); self.git("remote", "add", "origin", str(self.top / "none.git"), at=gone)
        was = self.state()
        for folder, why in ((self.top / "nope", "is not a folder"), (plain, "is not a Git repository itself"), (bare, "does not lead to a server"), (full, "is not empty: it has mine.py"), (gone, "could not be reached"), (self.at / "ds-skills", "not to your server"), (kp, "same repository")):
            self.assertIn(why, self.take(1, [kp, folder]))
        self.assertIn("no folder for ds-skills", self.take(1, [], f"{kp}\n")); (self.home / ".gitconfig").unlink(); self.assertIn("does not know who you are", self.take(1)); self.assertEqual(self.state(), was)


for name in [n for n in dir(test_get.Get) if n.startswith("test_")]:
    setattr(TakeOver, name, None)                            # those run in their own file


if __name__ == "__main__":
    unittest.main(argv=["x", "TakeOver"])
