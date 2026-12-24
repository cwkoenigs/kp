# Rules for working here

Read `docs/now.md` first: one line for each decision that holds. Until 2026-12-23 the system was called `core`: decisions 003, 006 and 007 and `docs/trials/` still say so, and mean `kp`. The details are in the file with that number in `docs/adr/`.

- Every project says what is true now, in its own files. The model notices; the code keeps the record.
- `main` is the one command, `kp`, with `create` and `curate` below it. `./install` links it into `~/.local/bin`, and the skills to each agent that is there.
- The three parts, in order: `create/` puts a project in place, `generate/` makes its files from `templates/`, `curate/` keeps its decisions true. Each uses only the ones after it.
- The four steps of curate, in order: `gather.py`, `notice.py`, `mark.py`, `list.py`, in `src/kp/curate/`. `command.py` runs them, and `pushed.py` lets the check see what a push sends out. `seal.py` shows an edit by hand, `byhand.py` says what would be lost, `past.py` asks Git, and `changed.py` lists what changed.
- A template is a folder in `src/kp/generate/templates/`. What it chooses is in its `decisions/`, one short file each. They ship as already checked only while `review.json` fits: after changing one, read all decisions of each type that uses it together, then write a new review. Never write one without reading.
- Only `src/kp/model.py` starts a model. Tests use a stand-in; never call the real one in a test.
- The system's name is the folder `src/kp`. Nothing else in `src/` may spell it out. `HANDOFF.md` says what else a new name touches, what is not proven, and what comes next.
- Every command ends with 0 for yes, 1 for no, 2 for could not tell. A second run changes nothing. When something gets through, add a test and an entry in `skills/kp/DECISIONS.md`.
- Standard library only, and Python 3.9 or later.
- Write a decision as a new file in `docs/adr/`, then run `./curate --yes`. Do not edit `docs/now.md`, `docs/now/` or the marked blocks.
- The files of a made project change its format when an older kp would misread them: then `FORMAT` in `seal.py` goes up by one.
- `docs/trials/` has what happened when new agents used kp for real. Read it only when you plan another trial.
- Run `tests/run_all.sh` before a commit. After one that touches install, create, a template, curate or the push check, also run the pattern in `skills/kp-from-scratch/SKILL.md`: it tests the last commit in a clean space.
