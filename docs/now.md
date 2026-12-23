# What is decided now

One line for each decision that holds. The details and the reason are in the file with that number in docs/adr. Made from docs/now: do not edit.

- 001 Every project says what is true now, in its own files: Every project says what is true now, in its own files.
- 002 The system creates, generates and curates one project, and nothing else: The system does three things for one project: it creates it, generates what goes in it, and curates it so it stays true.
- 003 One place asks the model: Only `src/core/model.py` starts a model.
- 004 Projects do not get a copy of the program: The program is in one place.
- 005 The first decisions of a new project count as checked: A template ships its choices as accepted decisions with records that say `"by": "template"`. They count only while a review of exactly that set of decisions fits; …

## Only proposed, not agreed

- 006 The same create once more finishes, and never rewrites
- 007 Nothing is sent to a model without a yes

## To look at

- ADR-001 has to be checked: it is new or was reworded. Until then this page may be wrong about it.
- ADR-002 has to be checked: it is new or was reworded. Until then this page may be wrong about it.
- ADR-003 has to be checked: it is new or was reworded. Until then this page may be wrong about it.
- ADR-004 has to be checked: it is new or was reworded. Until then this page may be wrong about it.
- ADR-005 has to be checked: it is new or was reworded. Until then this page may be wrong about it.
