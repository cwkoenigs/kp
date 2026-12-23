# What is decided now

One line for each decision that holds. The details and the reason are in the file with that number in docs/adr. Made from docs/now: do not edit.

- 001 Every project says what is true now in its own files: the model answers about one decision at a time, code writes marks, records and `docs/now.md`.
- 002 The system creates, generates and curates one project and nothing else: no wiki, and nothing that works across projects.
- 003 Only `src/core/model.py` starts a model; every other part gives it a text and gets a text back.
- 004 The program lives in one place, not copied into projects; a project gets only its decisions, `docs/now.md` and a hook that checks them before a push.
- 005 A new project's first decisions count as checked: templates ship them accepted with "by": "template" records while a review fits that exact set; no model is asked.

## Only proposed, not agreed

- 006 The same create once more finishes, and never rewrites
- 007 Nothing is sent to a model without a yes
