"""The one line that installs kp, from a repository in a temporary folder and with a home folder of its own. No network and no model.

    python3 tests/test_get.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Get(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory(); self.addCleanup(hold.cleanup); self.top = Path(hold.name).resolve(); self.home = self.top / "home"; self.home.mkdir(); self.bin = self.top / "bin"; self.bin.mkdir()
        work = self.top / "work"; shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", ".cache", ".venv", "__pycache__")); self.work = work
        (self.bin / "python3").symlink_to(sys.executable); self.tool("uv", "exit 0")
        self.env = {"HOME": str(self.home), "SHELL": "/bin/zsh", "PATH": f"{self.bin}:/usr/bin:/bin", "KP_FROM": str(work), "KP_SKILLS_FROM": "", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "gc.auto", "GIT_CONFIG_VALUE_0": "0", "GIT_CONFIG_KEY_1": "maintenance.auto", "GIT_CONFIG_VALUE_1": "false",      # Git tidies up beside a clone that copies
                    **{f"GIT_{who}_{what}": "t@example.invalid" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}}
        self.git("init", "-q", "-b", "main"); self.commit(); self.kp = self.home / "dev/kp"; self.link = self.home / ".local/bin/kp"; self.profile = self.home / ".zshrc"

    def tool(self, name, does):
        file = self.bin / name; file.write_text(f"#!/bin/sh\n{does}\n"); file.chmod(0o755)

    def git(self, *words, at=None):
        done = subprocess.run(["git", *words], cwd=at or self.work, env=self.env, capture_output=True, text=True); self.assertEqual(done.returncode, 0, done.stderr); return done.stdout.strip()

    def commit(self):
        self.git("add", "-A"); self.git("commit", "-qm", "x")

    def get(self, code=0, text=None, **env):
        done = subprocess.run(["sh"], input=text or (ROOT / "get.sh").read_text(), cwd=self.top, env={**self.env, **env}, capture_output=True, text=True)      # as the one line does it
        self.assertEqual(done.returncode, code, done.stdout + done.stderr); return done.stdout + done.stderr

    def test_from_nothing_and_once_more(self):
        said = self.get(); self.assertIn("is ready.", said); self.assertIn("open a new terminal", said); self.assertIn("type:  kp ", said); self.assertNotIn("kp adopt", said); self.assertEqual(self.link.resolve(), self.kp / "main"); self.assertEqual(self.profile.read_text().count(".local/bin"), 1)
        was = self.profile.read_text(); self.get(); self.assertEqual(self.profile.read_text(), was)
        found = subprocess.run(["sh", "-c", f". {self.profile}; kp version"], env=self.env, capture_output=True, text=True); self.assertEqual(found.returncode, 0, found.stderr)
        self.assertNotIn("new terminal", self.get(PATH=f"{self.env['PATH']}:{self.home}/.local/bin"))

    def test_installer_recommends_the_menu(self):
        for _ in range(2):
            said = self.get()
            self.assertIn("type:  kp ", said)
            self.assertNotIn("kp adopt", said)

    def test_it_updates(self):
        self.get(); (self.work / "new.txt").write_text("x"); self.commit(); self.get(); self.assertTrue((self.kp / "new.txt").exists())

    def test_a_copy_that_is_elsewhere_is_the_one_that_is_updated(self):
        at = self.home / "mine/kp"; at.parent.mkdir(); self.git("clone", "-q", str(self.work), str(at)); self.link.parent.mkdir(parents=True); self.link.symlink_to(at / "main")
        (self.work / "new.txt").write_text("x"); self.commit(); self.get(); self.assertTrue((at / "new.txt").exists()); self.assertFalse(self.kp.exists())

    def test_a_comment_in_the_profile_does_not_count(self):
        self.profile.write_text("# once: ~/.local/bin\n"); self.get(); self.assertIn("\nexport PATH=", self.profile.read_text())

    def test_skills_that_cannot_be_read_are_no_alarm(self):
        said = self.get(KP_SKILLS_FROM=str(self.top / "none")); self.assertIn("kp works without them", said); self.assertNotIn("fatal", said); self.assertIn("is ready", said)

    def test_what_a_person_has_stays(self):
        self.profile.write_text("mine"); self.get(); self.assertTrue(self.profile.read_text().startswith("mine\n"))
        self.git("switch", "-qc", "try", at=self.kp); self.assertIn("not on main", self.get(code=2)); self.git("switch", "-q", "main", at=self.kp)
        shutil.rmtree(self.kp); self.link.unlink(); self.kp.mkdir(); (self.kp / "a").write_text("x"); self.assertIn("is something else", self.get(code=2)); self.assertEqual([p.name for p in self.kp.iterdir()], ["a"])

    def test_the_agent_is_found_or_named(self):
        self.tool("cortex", "exit 0"); self.get(); self.assertNotIn("KP_AGENT", self.profile.read_text())
        ask = lambda **env: subprocess.run([sys.executable, "-c", "from kp import model; print(model.AGENT)"], env={**self.env, "PYTHONPATH": str(ROOT / "src"), **env}, capture_output=True, text=True).stdout.strip()
        self.assertEqual(ask(), "cortex"); self.tool("claude", "exit 0"); self.assertEqual((ask(), ask(KP_AGENT="cortex")), ("claude", "cortex"))
        self.get(KP_AGENT="cortex"); self.get(KP_AGENT="cortex"); self.assertEqual(self.profile.read_text().count("export KP_AGENT=cortex"), 1); self.assertIn("It can be", self.get(code=2, KP_AGENT="gpt"))

    def test_half_a_download_does_nothing(self):
        whole = (ROOT / "get.sh").read_text(); subprocess.run(["sh"], input=whole[:whole.rindex("\nmain")], env=self.env, text=True, capture_output=True)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_no_uv_and_no_network_still_gives_kp(self):
        (self.bin / "uv").unlink(); self.tool("curl", "exit 6"); self.assertIn("Only kp create needs it", self.get()); self.assertTrue(self.link.exists())


if __name__ == "__main__":
    unittest.main()
