# Handoff

For whoever continues this, a person or a new agent session. Read this, then `docs/now.md`, then `AGENTS.md`. Nothing else is needed to begin.

## What it is

One system for one project: create it, generate what goes in it, and curate its decisions so they stay true. The belief: **every project says what is true now, in its own files. The model notices; the code keeps the record.**

A decision is a file in `docs/adr/`: a short one for a choice, a longer one for architecture. When a new one is written, a model is asked once which older ones it changes and what of them still holds. Code writes the answer down in `docs/now/`, puts a mark in the older file, and makes `docs/now.md`, which every agent reads first, and `docs/history.md`, with every decision so far. A push with an unchecked decision is refused.

## What works, and how we know

| What | Evidence |
|---|---|
| Install, create all six types, curate, push, and all of it again without a change | `skills/kp-from-scratch`, with a stand-in for the model |
| A new agent finds kp from a plain request, builds, records a decision, changes one in part, and the next one follows it | `docs/trials/`, with the real Claude, one project |
| `kp` alone opens a menu: every choice, every way out, a push that fails, a small window | `tests/test_menu.py`, in a terminal that the test makes |
| One line installs kp from nothing, finds the agent, and a second run changes nothing | `tests/test_get.py`, with a home folder of its own and no network |
| The three repositories go into folders of your own, each with its own Git server, with one script | `tests/test_take_over.py`, with folders as the server |
| A project that exists already is adopted: only files are added, and other rules, hooks and decisions stay | `tests/test_adopt.py`, on made-up projects |
| The skills update themselves, and stay as they are when anything is wrong | `tests/test_skills.py`, with repositories in temporary folders |
| Agents and people edit the files that kp makes, on several branches, with an older kp or none | the class `ByHand` in `tests/test_curate.py` |
| The 15 accepted decisions of kp itself, in two kinds | checked by the real Claude on 2026-12-23: 19 requests, $0.82. It found two texts here that were wrong, 011 and 013. They were corrected and checked again. Five marks are left, and each was read against the texts |
| Small choices are settings, and the later value of a name counts without a model | the class `Kinds` in `tests/test_curate.py`. Two changed settings were found by the real model in the trial of long decisions |
| Long architecture decisions | 20 made-up ones: 25 of 25 changes found, 5 false alarms where 1 was allowed, so it did not pass. `docs/trials/2026-12-23-long-decisions.md` |
| One line for each decision instead of its text | nothing lost in 60, but dearer below about 16 standing decisions, and about 60 when the new one is long. kp does not do it. `docs/trials/2026-12-23-one-line.md` |
| A request without the cache of Claude Code has the same text and settings, and costs $4 for a million tokens that go in, not $8 | the two requests caught on this machine by a server with a fixed answer on 2026-12-23, and one real request |
| What the model is sent is what was sent when the program that kp came from was scored: 162 of 165 changes caught, 4 of 278 false alarms | the 443 requests of that score rebuilt on 2026-12-23, each the same to the byte, and its scorer run on kp with the recorded answers |
| Curate writes the same as the program it came from | 565 saved decisions, no difference, on 2026-12-23. That comparison is not in this folder any more |
| A refusal by Claude Code, Codex or Cortex Code is told in plain words, and nothing counts as checked | tests with stand-ins that use the programs' own words |
| A new agent, with one plain request and no hints, finds the skill through `AGENTS.md`, writes what was decided, asks before it spends, and leaves the rest proposed. Without kp it writes the same and says that it is unchecked | one trial each on 2026-12-23, on a made-up project with a stand-in for the check |

## What is not proven

- Curate with the real Cortex Code or the real Codex. The one real `cortex exec` so far was refused: "--print mode is not available for subscription/trial accounts".
- Long architecture decisions of a real project, and with Cortex. The 20 made-up ones have about 800 words each. `KP_AGENT=cortex python3 tests/trials/long_decisions.py --yes` asks Cortex about them, with 20 requests.
- One line for each decision in a list of more than 23.
- The score with any other agent or model than Claude Code with Opus.
- A work network, another Mac, an older macOS, Linux.
- `kp adopt` on a real project.
- A real project with many decisions. The program this came from was scored on made-up projects.
- A branch without the push check: then nothing is checked when you push it.
- That a person or agent did not forge a seal on purpose. It is only visible in the diff.
- `kp-changes` carried out by the real Codex or Cortex Code. Both list a skill with such a header, which was seen without asking a model.
- The words under `## Status`, a file's header and HTML comments are not sent to the model, so curate cannot notice a change there.

## What comes next

1. The first real curate on the work machine, with its own agent.
2. If that account refuses unattended requests: let curate hand its question to the agent session that is open, and take the answer back through the same checks. Not built, and not decided.
3. Generators for projects that exist already, such as one that adds a command or a pipeline step. An open question with the owner. Do not build them before it is answered.

## What was left out of ds-preview

kp makes projects from nearly the same templates as an earlier program, ds-preview. It does not have its Snowflake deploy and promote, the Snowflake files of the `ml` type, its deployment history or saved runs, or its Python generators (`ds dev new`), which add a command, template or deploy step to ds-preview itself.

## Another name

The command, the settings (`KP_AGENT`), the note in `pyproject.toml` and the texts in made projects follow from the folder `src/kp`: rename it, and they change. By hand: the imports in `main`, `install`, `create`, `curate` and `tests/`; the folder in `skills/` and its text; the skills in `ds-skills`; `skills/kp-from-scratch/scripts` and `tests`; `README.md`, `AGENTS.md`, this file; and this folder. Before that, run `./install --uninstall`. In `docs/adr/`, a new title or text has to be checked again, which costs about two cents for each. Projects made before the change keep the old name in their push check and in `pyproject.toml`, so choose before making many.

## Tests

```bash
tests/run_all.sh
```

Every test, with a stand-in for the model, in about a minute. The first run downloads packages. It tests the last commit in part, so commit first, and commit again when it finds something. After a change to install, create, a template, curate or the push check, also:

```bash
python3 skills/kp-from-scratch/scripts/from_scratch.py --cold
```

## Working rules

- Nothing is spent without a price first and a yes. Tests never ask a real model.
- Scope: create, generate, curate, for one project. No wiki, nothing across projects, no Snowflake deploy.
- Derp: code fixes the order, a model only judges, code checks what it says, a second run changes nothing. What got through gets a test and an entry in `docs/what-got-through.md`.
- Never correct a model's answer by hand to make a result look better.
- Say what was seen, and what was not.

The rules above come from two skills of the owner, `derp` and `code-philosophy`. They live elsewhere and are not included. kp runs and can be continued without them.
