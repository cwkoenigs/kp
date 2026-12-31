# Rules for working here

Read `docs/now.md` first: what is decided now, rewritten whole from `docs/adr/` by an agent with the `kp` skill. From 2026-12-28 kp no longer curates; the files in `docs/now/` and `docs/history.md` are from before. Until 2026-12-23 the system was called `core`: `docs/trials/` still says so, and means `kp`. The details are in the file with that number in `docs/adr/`.

- kp makes projects and keeps their skills and rules for agents up to date. It never asks a model. Keeping the decisions is the skill's work: an agent reads every ADR and writes `docs/now.md` again, whole. The push check in `generate/rules/pre-push` is plain shell: it checks the exact opening number, citations, proposal placement and freshness against committed ADRs. Review each claim against its sources and check for omitted decisions before committing.
- `main` is the one command, `kp`. `command.py` first looks whether the skills and a project's rules for agents are up to date, then hands over. Nothing else does that.
- `setup/` puts kp and its skills on a machine and updates them: `install.py`, `skills.py`, `guidance.py`.
- The skills are in the repository `ds-skills`, except `kp-from-scratch`, which tests this one. When a skill may rely on something new here, raise `VERSION` in `src/kp/__init__.py`.
- The two parts, in order: `create/` puts a project in place, `generate/` makes its files from `templates/`. Each uses only the one after it. The pointers for agents are in `generate/rules/`: after a change to one, raise `REVISION` there, and the test says which line to update.
- `menu/` is what a person sees when the command has no words. It starts the same commands, so it decides nothing: `screen.py` draws, `projects.py` finds projects, `command.py` has the choices. Without a terminal the help is printed.
- A template is a folder in `src/kp/generate/templates/`. What it chooses is in its `decisions/`, one short file each. They become `docs/adr/001-...` in a new project, numbered in order.
- `src/kp/model.py` only knows the agents on a machine: the menu opens one for a person, and gives it nothing. Never call a real model in a test.
- The system's name is the folder `src/kp`. Nothing else in `src/` may spell it out. `HANDOFF.md` says what else a new name touches, what is not proven, and what comes next.
- Every command ends with 0 for yes, 1 for no, 2 for could not tell. A second run changes nothing. When something gets through, add a test and an entry in `docs/what-got-through.md`.
- Standard library only, and Python 3.9 or later.
- Before the last commit, write up the changes with the `kp` skill. Use its current ADR template for each lasting decision and append user-visible changes and decisions to `docs/log.md`. When an ADR changes, reread every record and rewrite `docs/now.md`. Check the sources, omissions and proposal status before committing.
- `docs/trials/` has what happened when new agents used kp for real. Read it only when you plan another trial.
- Run `tests/run_all.sh` before a commit. After one that touches install, create, a template or the push check, also run the pattern in `skills/kp-from-scratch/SKILL.md`: it tests the last commit in a clean space.
