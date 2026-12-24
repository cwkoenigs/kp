"""A good kp passes, and one broken on purpose does not. No model is called and nothing leaves this Mac, but uv may
download packages. Each test takes this checkout at its last commit, so commit a fix before you test it here."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/from_scratch.py"
KP = SCRIPT.parents[3]


class FromScratch(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.top = Path(hold.name).resolve()
        self.kit = self.top / "kit"
        self.env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        subprocess.run(["git", "clone", "-q", KP, self.kit], check=True)

    def broken(self, file: str, old: str, new: str):
        """A copy of kp with one thing changed, and committed."""
        path = self.kit / file
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1, f"{file} has changed: break it in another way")
        path.write_text(text.replace(old, new), encoding="utf-8")
        subprocess.run(["git", "-C", self.kit, "commit", "-qam", "Break it"], check=True, env=self.env)

    def try_it(self, code: int, *words: str) -> str:
        done = subprocess.run([sys.executable, SCRIPT, "--kp", self.kit, *(words or ("--types", "base"))], text=True, capture_output=True, env=self.env)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        self.assertEqual("\nREPEATABLE" in done.stdout, code == 0)
        return done.stdout + done.stderr

    def test_with_no_options_it_sends_nothing(self):
        """Every type. Real agents, were they called, would leave a note. The copy it tests stays as it was, and so does the temporary folder."""
        for folder in ("bin", "tmp"):
            (self.top / folder).mkdir()
        for agent in ("claude", "codex", "cortex"):
            (self.top / "bin" / agent).write_text(f"#!/bin/sh\necho called >> '{self.top}/called'\nexit 1\n")
            (self.top / "bin" / agent).chmod(0o755)
        self.env.update(PATH=f"{self.top}/bin:{self.env['PATH']}", KP_AGENT="codex", TMPDIR=str(self.top / "tmp"))
        done = subprocess.run([sys.executable, SCRIPT], text=True, capture_output=True, env=self.env)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("\nREPEATABLE", done.stdout)
        self.assertIn("6 of 6 types", done.stdout)
        self.assertFalse((self.top / "called").exists())
        self.assertEqual(list((self.top / "tmp").iterdir()), [])

    def test_a_file_written_again_with_the_same_words_is_caught(self):
        self.broken("src/kp/curate/command.py", "            write(file, text)\n    return project\n", "            write(file, text)\n        (root / PAGE).write_bytes((root / PAGE).read_bytes())\n    return project\n")
        self.assertIn("changed: work/try-base/docs/now.md (written again, with the same words)", self.try_it(1))

    def test_an_unchecked_push_that_goes_through_is_caught(self):
        self.broken("src/kp/curate/command.py", "            wrong = max(wrong, 1)\n", "")
        self.assertIn("the push of an unchecked decision went through", self.try_it(1))

    def test_a_push_check_that_is_not_turned_on_is_caught(self):
        self.broken("src/kp/create/command.py", '        run(dest, "git", "config", "core.hooksPath", HOOKS)\n', "")
        self.assertIn("the push of an unchecked decision went through", self.try_it(1))

    def test_a_question_that_is_asked_again_is_caught(self):
        self.broken("src/kp/curate/command.py", "    project, failed, costs, told = rebuild(root, how.set_aside)",
                    '    if (root / RECORDS / "090-tests-use-unittest.json").exists():\n        model.ask("### 1 Tests use pytest")\n    project, failed, costs, told = rebuild(root, how.set_aside)')
        self.assertIn("the second pass made 2 requests", self.try_it(1))

    def test_a_second_create_that_restores_a_file_is_caught(self):
        self.broken("src/kp/create/command.py", "    lacks = [what for what", '    (dest / "README.md").write_text(render(name, was["type"], "3.12")["README.md"])\n    lacks = [what for what')
        self.assertIn("changed: work/try-base/README.md", self.try_it(1))

    def test_a_plain_curate_that_sends_is_caught(self):
        self.broken("src/kp/curate/command.py", "stopped = bool(due) and not how.yes and", "stopped = False and")
        self.assertIn("kp curate without --yes ended with 0", self.try_it(1))

    def test_an_install_that_makes_its_link_again_is_caught(self):
        self.broken("src/kp/setup/install.py", "    if ours(link):\n        print(f\"{NAME} is installed", "    if ours(link):\n        link.unlink(); link.symlink_to(TARGET)\n        print(f\"{NAME} is installed")
        self.assertIn("changed: home/.local/bin/kp (written again, with the same words)", self.try_it(1))

    def test_an_install_that_adds_no_skills_is_caught(self):
        self.broken("src/kp/setup/install.py", "return install(link) or add_skills()", "return install(link)")
        self.assertIn("is not the copy that was installed", self.try_it(1))

    def test_a_step_that_fails_proves_nothing(self):
        self.broken("src/kp/create/command.py", '    run(dest, "uv", "sync", *(', '    run(dest, "uv", "no-such-command", *(')
        self.assertIn("NOTHING PROVEN", self.try_it(2))

    def test_a_folder_in_use_is_left_alone(self):
        (self.top / "space").mkdir()
        (self.top / "space/mine.txt").write_text("mine")
        self.assertIn("is in use", self.try_it(2, "--space", str(self.top / "space")))
        self.assertEqual([p.name for p in (self.top / "space").iterdir()], ["mine.txt"])

    def test_a_space_that_was_asked_for_is_kept(self):
        self.try_it(0, "--types", "base", "--space", str(self.top / "space"))
        self.assertTrue((self.top / "space/work/try-base/docs/now.md").exists())
        self.assertTrue((self.top / "space/log.txt").exists())


if __name__ == "__main__":
    unittest.main()
