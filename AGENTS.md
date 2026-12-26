# Rules for working here

Read `docs/now.md` first: one line for each decision that holds. Until 2026-12-23 the system was called `core`: `docs/trials/` still says so, and means `kp`. The details are in the file with that number in `docs/adr/`.

- Every project says what is true now, in its own files. The model notices; the code keeps the record.
- `main` is the one command, `kp`. `command.py` first looks whether the skills and a project's rules for agents are up to date, then hands over. Nothing else does that.
- Setting up and curating are apart. `setup/` puts kp and its skills on a machine and updates them: `install.py`, `skills.py`, `guidance.py`. `curate/` knows nothing of it.
- The skills are in the repository `ds-skills`, except `kp-from-scratch`, which tests this one. When a skill may rely on something new here, raise `VERSION` in `src/kp/__init__.py`.
- The three parts, in order: `create/` puts a project in place, or adds to one that exists already (`adopt.py`), `generate/` makes its files from `templates/`, `curate/` keeps its decisions true. Each uses only the ones after it. The pointers for agents are in `generate/rules/`: after a change to one, raise `REVISION` there, and the test says which line to update.
- `menu/` is what a person sees when the command has no words. It starts the same commands, so it decides nothing: `screen.py` draws, `projects.py` finds projects, `command.py` has the choices. Without a terminal the help is printed.
- The four steps of curate, in order: `gather.py`, `notice.py`, `mark.py`, `list.py`, in `src/kp/curate/`. `command.py` runs them, and `pushed.py` lets the check see what a push sends out. `seal.py` shows an edit by hand, `byhand.py` says what would be lost, `history.py` writes the page with every decision so far, `past.py` asks Git, and `changed.py` lists what changed.
- A template is a folder in `src/kp/generate/templates/`. What it chooses is in its `decisions/`, one short file each. They ship as already checked only while `review.json` fits: after changing one, read all decisions of each type that uses it together, then write a new review. Never write one without reading.
- Only `src/kp/model.py` asks a model. The menu opens an agent for a person, and gives it nothing. Tests use a stand-in; never call the real one in a test.
- The system's name is the folder `src/kp`. Nothing else in `src/` may spell it out. `HANDOFF.md` says what else a new name touches, what is not proven, and what comes next.
- Every command ends with 0 for yes, 1 for no, 2 for could not tell. A second run changes nothing. When something gets through, add a test and an entry in `docs/what-got-through.md`.
- Standard library only, and Python 3.9 or later.
- Write a decision as a new file in `docs/adr/`, with `status`, `kind`, `date` and `changes` at the top, in one of the two forms of the skill `kp-changes`, then run `./curate`. Do not edit `docs/now.md`, `docs/history.md`, `docs/now/` or the marked blocks.
- The files of a made project change its format when an older kp would misread them: then `FORMAT` in `seal.py` goes up by one.
- `docs/trials/` has what happened when new agents used kp for real. Read it only when you plan another trial.
- Run `tests/run_all.sh` before a commit. After one that touches install, create, a template, curate or the push check, also run the pattern in `skills/kp-from-scratch/SKILL.md`: it tests the last commit in a clean space.
