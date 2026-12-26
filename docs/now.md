# What is decided now

One line for each decision that holds. The details and the reason are in the file with that number in docs/adr. Written by kp, do not edit: what is new goes in a file there.

## Architecture

- 001 Every project says what is true now in its own files: the model notices changes, except between settings of the same name, and code keeps records, marks and pages. (in part; changed by ADR-005 and ADR-016)
- 002 The system creates, generates and curates one project; it has no wiki and, apart from skills for agents, nothing that works across projects. (in part; changed by ADR-010)
- 004 The program is installed once on each machine; projects get their type's files, decisions, pages, agent pointers and a pre-push hook, but no copy of it.
- 008 Edits by hand in files that kp makes, other than the pointers for agents, are shown by a seal and kept; `--set-aside` moves them. (in part; changed by ADR-009)
- 009 A made project has pointers for agents in `AGENTS.md`, `CLAUDE.md` and a Copilot file, and no skill; only `kp guidance --restore` changes them.
- 010 kp keeps one copy of the skills per machine, from the `ds-skills` repository, linked for each agent and checked for updates at most every 15 minutes.

## Choices

- 003 Only `src/kp/model.py` starts a model; every other part gives it a text and gets a text back.
- 005 A new project's first decisions count as checked through the template's records, without asking a model, only while a review of exactly that set fits.
- 006 Repeating `kp create` for a project of the same name and type does only the missing steps, never restores or rewrites files, and refuses other folders.
- 007 `kp curate` says what the model requests take and asks first; without a yes, given there or beforehand with `--yes`, nothing is sent.
- 011 Where a fact about a file is kept: people's and agents' statements in front matter, kp's findings in files or blocks it writes, settings in `pyproject.toml`.
- 012 Decisions are `kind: architecture` or `kind: choice` in front matter; architecture and choices in sentences have a section `## Decision`, and `docs/now.md` lists architecture first. (in part; changed by ADR-016)
- 013 Setting up: `src/kp/setup/` installs kp and its skills and updates the skills, apart from curate, as its own command `kp setup`; kp updates by pulling its repository.
- 014 History: `docs/history.md`, written by kp without a model, has a line for every decision so far, even deleted ones, with date, kind and outcome.
- 016 Small choices may be data: a `sets:` list of names and values in front matter instead of `## Decision`; code marks older values, architecture stays sentences.

## Only proposed, not agreed

- 015 A decision names the older ones that it changes
- 017 A project that exists already is adopted by adding only
- 018 One line installs and updates kp
- 019 kp alone opens a menu

<!-- seal 3 905cb526 -->
