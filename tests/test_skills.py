"""The skills update themselves, from repositories in temporary folders and in a home folder of their own. No model and no network.

    python3 tests/test_skills.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.dont_write_bytecode = True
from kp import NAME, VERSION  # noqa: E402

HEAD = "---\nname: {name}\ndescription: \"Use when {name} fits.\"\nmetadata:\n  project-types: \"{types}\"\n  needs-kp: \"{needs}\"\n---\n\n# {name}\n\n{words}\n"
MAIN = f"{NAME}-changes"


class Updates(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory(); self.addCleanup(hold.cleanup); self.top = Path(hold.name).resolve(); self.home = self.top / "home"; self.far = self.top / "far.git"; self.work = self.top / "work"
        for agent in (".claude", ".codex"):
            (self.home / agent).mkdir(parents=True)
        (self.top / "bin").mkdir(); os.symlink(shutil.which("uv"), self.top / "bin/uv"); self.asked = self.top / "asked"; real = shutil.which("git")               # a git that notes when it asks another repository
        (self.top / "bin/git").write_text(f'#!/bin/sh\ncase "$1" in ls-remote) echo x >> {self.asked}; [ -z "$SLOW" ] || sleep 30;; esac\nexec {real} "$@"\n'); (self.top / "bin/git").chmod(0o755)
        self.env = {"HOME": str(self.home), "PATH": f"{self.top}/bin:/usr/bin:/bin", "KP_SKILLS_FROM": str(self.far), "GIT_CONFIG_NOSYSTEM": "1",
                    **{f"GIT_{who}_{what}": "t@example.invalid" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}}
        self.data = self.home / f".local/share/{NAME}/skills"; self.current = self.data / "current/skills"
        self.git("init", "-q", "--bare", "-b", "main", self.far); self.git("clone", "-q", self.far, self.work); self.git("-C", self.work, "checkout", "-qB", "main"); self.skill(); self.one = self.push()

    def git(self, *words):
        done = subprocess.run(["git", *map(str, words)], env=self.env, capture_output=True, text=True); self.assertEqual(done.returncode, 0, done.stderr); return done.stdout.strip()

    def skill(self, name=MAIN, types="all", needs=VERSION, words="First."):
        file = self.work / "skills" / name / "SKILL.md"; file.parent.mkdir(parents=True, exist_ok=True); file.write_text(HEAD.format(name=name, types=types, needs=needs, words=words))

    def push(self, *how):
        self.git("-C", self.work, "add", "-A"); self.git("-C", self.work, "commit", "-qm", "x"); self.git("-C", self.work, "push", "-q", *how, "origin", "main"); return self.git("-C", self.work, "rev-parse", "HEAD")

    def kp(self, *words, code=0, at=None, **env):
        done = subprocess.run([sys.executable, ROOT / "main", *map(str, words)], cwd=at or self.top, env={**self.env, **env}, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr); return done

    def setup(self, *words, **how):
        return self.kp("setup", *words, **how)

    def here(self):
        return Path(os.readlink(self.data / "current")).name

    def words(self, name=MAIN):
        return (self.home / ".claude/skills" / name / "SKILL.md").read_text()

    def questions(self):
        return len(self.asked.read_text().split()) if self.asked.exists() else 0

    def make(self, name, kind):
        self.kp("create", name, "--type", kind, "--no-install", "--no-git", KP_SKILLS_FROM=""); return self.top / name

    # the first copy

    def test_setup_fetches_and_links_and_a_second_one_changes_nothing(self):
        self.setup(); self.assertEqual(self.here(), self.one); links = {p: os.readlink(p) for a in (".claude", ".codex") for p in (self.home / a / "skills").iterdir()}
        self.assertEqual({p.name for p in links}, {MAIN, f"{NAME}-from-scratch"}); self.assertIn("First.", self.words()); self.assertIn("First.", (self.home / ".codex/skills" / MAIN / "SKILL.md").read_text())
        self.assertNotIn("Skill added", self.setup().stderr); self.assertEqual({p: os.readlink(p) for p in links}, links)
        self.setup("--uninstall"); self.assertFalse(self.data.exists()); self.assertEqual([p for p in links if p.is_symlink()], [])

    def test_setup_without_access_still_gives_the_command(self):
        self.far.rename(self.top / "gone"); done = self.setup(); self.assertIn("works without them", done.stdout); self.assertTrue((self.home / ".local/bin" / NAME).is_symlink()); at = self.make("p", "base"); self.kp("curate", at=at)
        (self.top / "gone").rename(self.far); self.setup(); self.assertIn("First.", self.words())

    def test_a_skill_of_somebody_else_stays(self):
        mine = self.home / ".claude/skills" / MAIN; mine.mkdir(parents=True); (mine / "SKILL.md").write_text("mine"); self.assertIn(str(mine), self.setup(code=1).stderr); self.assertEqual((mine / "SKILL.md").read_text(), "mine")
        self.setup("--uninstall"); self.assertEqual((mine / "SKILL.md").read_text(), "mine")

    def test_the_old_link_goes_also_when_a_folder_was_left_there(self):
        kit = self.top / "kit"; shutil.copytree(ROOT, kit, ignore=shutil.ignore_patterns(".git", ".cache", "tests")); (kit / "skills" / MAIN / "tests").mkdir(parents=True); old = self.home / ".claude/skills" / MAIN; old.parent.mkdir(); old.symlink_to(kit / "skills" / MAIN)
        done = subprocess.run([kit / "install"], env=self.env, capture_output=True, text=True); self.assertEqual(done.returncode, 0, done.stderr); self.assertIn("First.", self.words())

    def test_nothing_happens_before_setup_or_without_an_address(self):
        at = self.make("p", "base"); self.kp("curate", at=at); self.assertEqual((self.data.exists(), self.questions()), (False, 0)); self.assertEqual(self.setup(KP_SKILLS_FROM="").stderr.count("not updated"), 0); self.assertEqual(self.questions(), 0)

    def test_curate_knows_nothing_of_the_skills(self):
        for file in (ROOT / "src" / NAME / "curate").glob("*.py"):
            self.assertNotRegex(file.read_text(), r"import.*(setup|skills|rules)|from.*(setup|skills|rules)", file)

    # newer ones

    def test_a_command_takes_over_a_newer_one_and_says_so(self):
        self.setup(); at = self.make("p", "base"); self.skill(words="Second."); self.skill(f"{NAME}-new"); two = self.push(); self.later()
        done = self.kp("curate", at=at); self.assertIn(f"updated from {self.one[:7]} to {two[:7]}", done.stderr); self.assertIn(f"Changed: {MAIN}, {NAME}-new", done.stderr); self.assertIn("read it again", done.stderr)
        self.assertIn("docs/now.md", done.stdout); self.assertNotIn("Skills:", done.stdout); self.assertIn("Second.", self.words()); self.assertIn("First.", self.words(f"{NAME}-new"))
        shutil.rmtree(self.work / "skills" / f"{NAME}-new"); self.push(); self.kp("skills", "--now", at=at); self.assertFalse((self.home / ".claude/skills" / f"{NAME}-new").is_symlink())
        self.assertLessEqual(len([p for p in (self.data / "versions").iterdir() if p.is_dir()]), 2)

    def later(self, seconds=16 * 60):
        got = json.loads((self.data / "times.json").read_text()); (self.data / "times.json").write_text(json.dumps({k: v - seconds for k, v in got.items()}))

    def test_it_asks_only_every_15_minutes_unless_told(self):
        self.setup(); at = self.make("p", "base"); was = self.questions(); self.skill(words="Second."); two = self.push(); self.kp("curate", at=at); self.assertEqual((self.questions(), self.here()), (was, self.one))
        self.kp("skills", "--now"); self.assertEqual((self.questions(), self.here()), (was + 1, two)); self.later(); self.kp("changes", at=at, code=2); self.kp("changes", at=at, code=2); self.assertEqual(self.questions(), was + 2)

    def test_a_check_never_asks(self):
        self.setup(); at = self.make("p", "base"); self.later(); was = self.questions(); self.kp("curate", "--check", at=at); self.kp("curate", "--help"); self.kp("version"); self.git("init", "-q", at); self.kp("curate", "--pushed", at=at); self.assertEqual(self.questions(), was)

    # when it does not work

    def test_no_answer_fails_nothing(self):
        self.setup(); at = self.make("p", "base"); self.far.rename(self.top / "gone"); self.later(3 * 3600); said = self.kp("curate", at=at).stderr
        self.assertIn("not updated", said); self.assertIn(f"Using {self.one[:7]}, compared 3 hours ago", said); self.assertEqual(said.count("Skills:"), 1); self.assertEqual(self.kp("curate", at=at).stderr, ""); self.assertIn("First.", self.words())

    def test_a_slow_answer_is_not_waited_for(self):
        self.setup(); at = self.make("p", "base"); self.later(); start = time.time(); said = self.kp("curate", at=at, SLOW="1").stderr; self.assertIn("no answer in 2 seconds", said); self.assertLess(time.time() - start, 5)

    def test_what_is_broken_is_not_taken_over(self):
        self.setup(); file = self.work / "skills" / MAIN / "SKILL.md"
        for spoil, why in ((lambda: file.write_text("no header"), "no header"), (lambda: self.skill(needs=VERSION + 1), f"needs {NAME} {VERSION + 1}"), (lambda: self.skill("other"), "not a name"), (lambda: (self.work / "skills" / MAIN / "x").symlink_to("/etc/hosts"), "not a plain file"), (lambda: shutil.rmtree(self.work / "skills"), "not updated")):
            shutil.rmtree(self.work / "skills"); self.skill(words="Next."); spoil(); (self.work / "note").write_text(why); self.push(); said = self.kp("skills", "--now", code=1).stderr
            self.assertIn(why, said); self.assertEqual(self.here(), self.one); self.assertIn("First.", self.words()); self.assertEqual(list(self.data.glob("new-*")), []); (self.work / "skills").mkdir(exist_ok=True)
        self.skill(needs=VERSION + 1); self.push(); self.assertIn("pull", self.kp("skills", "--now", code=1).stderr)

    def test_an_edit_is_kept_aside(self):
        self.setup(); file = self.current / MAIN / "SKILL.md"; file.write_text(file.read_text() + "Mine.\n"); (self.current / MAIN / ".DS_Store").write_text("x"); self.assertIn("Somebody edited it", self.kp("skills").stdout)
        self.skill(words="Second."); self.push(); said = self.kp("skills", "--now").stderr; kept = list((self.data / "kept").iterdir()); self.assertEqual(len(kept), 1); self.assertIn(str(kept[0]), said)
        self.assertIn("Mine.", (kept[0] / "skills" / MAIN / "SKILL.md").read_text()); self.assertNotIn("Mine.", self.words()); self.setup("--uninstall"); self.assertTrue(kept[0].is_dir())

    def test_a_rewritten_history_is_not_followed(self):
        self.setup(); self.git("-C", self.work, "checkout", "-q", "--orphan", "again"); self.skill(words="Other."); self.git("-C", self.work, "branch", "-D", "main"); self.git("-C", self.work, "branch", "-m", "main"); two = self.push("--force")
        self.assertIn("was rewritten", self.kp("skills", "--now", code=1).stderr); self.assertEqual(self.here(), self.one); self.kp("skills", "--follow"); self.assertEqual(self.here(), two)

    def test_many_at_once(self):
        self.setup(); self.skill(words="Second."); two = self.push()
        runs = [subprocess.Popen([sys.executable, ROOT / "main", "skills", "--now"], cwd=self.top, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(8)]
        said = [run.communicate()[1] for run in runs]; self.assertEqual([run.returncode for run in runs], [0] * 8, said); self.assertEqual("".join(said).count("updated from"), 1); self.assertEqual(self.here(), two)
        self.assertIn("Second.", self.words()); self.assertEqual(list(self.data.glob("new-*")), []); self.assertFalse((self.data / "kept").exists())

    def test_a_run_that_was_cut_short(self):
        self.setup(); (self.data / "new-1/skills").mkdir(parents=True); (self.data / "current.new").symlink_to("nowhere"); self.skill(words="Second."); two = self.push(); (self.data / "versions" / two / "skills").mkdir(parents=True)
        self.kp("skills", "--now"); self.assertEqual(self.here(), two); self.assertIn("Second.", self.words()); self.assertFalse((self.data / "new-1").exists())

    # which skill for which project

    def test_a_new_skill_reaches_the_projects_of_its_type(self):
        self.setup(); ml, base = self.make("m", "ml"), self.make("b", "base"); was = {p: p.read_bytes() for p in ml.rglob("*") if p.is_file()}
        self.assertNotIn(f"{NAME}-train", self.kp("skills", at=ml).stdout); self.skill(f"{NAME}-train", types="ml, analysis"); self.push(); self.later()
        said = self.kp("skills", at=ml).stdout; self.assertIn(f"{NAME}-train: Use when {NAME}-train fits.\n    {self.current}/{NAME}-train/SKILL.md", said); self.assertIn(MAIN, said)
        self.assertNotIn(f"{NAME}-train", self.kp("skills", base).stdout); self.assertIn(MAIN, self.kp("skills", base).stdout); (self.top / "plain").mkdir(); self.assertNotIn("train", self.kp("skills", at=self.top / "plain").stdout)
        self.assertEqual({p: p.read_bytes() for p in ml.rglob("*") if p.is_file()}, was)

    def test_a_mistyped_type_is_left_out_and_said(self):
        self.setup(); ml = self.make("m", "ml"); self.skill(f"{NAME}-train", types="mll"); self.push(); said = self.kp("skills", "--now", at=ml).stdout
        self.assertIn(f"Left out: {NAME}-train is for mll, which is not a type", said); self.assertIn(f"{MAIN}: ", said); self.assertIn("mll", self.kp("skills", "--check", self.work / "skills", code=1).stdout)


if __name__ == "__main__":
    unittest.main()
