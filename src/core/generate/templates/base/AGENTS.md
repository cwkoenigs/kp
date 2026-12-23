# Agent guidance for {{name}}

- Read `docs/now.md` first: one line for each decision that holds now, and what is not decided. The details are in the file with that number in `docs/adr/`.
- Write a new decision as a new file in `docs/adr/`, with the next number, in the form of the others. Then run `{{command}} curate`. Never edit `docs/now.md`, `docs/now/` or a block between `<!-- now: ... -->` and `<!-- /now -->`.
- Run `uv run pytest` before proposing a change.
