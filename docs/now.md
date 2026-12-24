# What is decided now

One line for each decision that holds. The details and the reason are in the file with that number in docs/adr. Written by kp, do not edit: what is new goes in a file there.

- 001 Every project says what is true now in its own files: the model answers about one decision at a time, code writes marks, records and `docs/now.md`.
- 002 The system creates, generates and curates one project and nothing else: no wiki, and nothing that works across projects.
- 003 Only `src/core/model.py` starts a model; every other part gives it a text and gets a text back.
- 004 The program stays in one place; projects get only their type's files, decisions, `docs/now.md` and a pre-push hook that checks decisions, no program copy.
- 005 A new project's first decisions count as checked: templates ship them accepted with "by": "template" records while a review fits that exact set; no model is asked.
- 006 Repeating `core create` with the same name and type does only missing steps (environment, push check, first commit), never rewrites files, and refuses other folders.
- 007 Nothing is sent to a model without a yes: `core curate` states what the requests take and asks; `--yes` answers beforehand; unattended without it, nothing is sent.
- 010 kp keeps the skills up to date by itself: The skills are in a repository of their own, and each machine has one copy that kp fetches and links for Claude Code, Codex and Cortex Code.

## Only proposed, not agreed

- 008 Edits by hand are shown and kept
- 009 A project tells every agent the rules
- 011 Where a fact about a file is kept

## To look at

- ADR-010 has to be checked: it is new or was reworded. Until then this page may be wrong about it.

<!-- seal 2 057bf0ba -->
