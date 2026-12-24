# Agent guidance for {{name}}

These rules hold for every agent and every person. Read `docs/now.md` first: one line for each decision that holds now, and what is not decided. The details are in the file with that number in `docs/adr/`.

- **Write a decision** as a new file in `docs/adr/` with the next free number, such as `docs/adr/012-pay-by-card.md`, in the form of the others. Under `## Status` goes one word and nothing else: `accepted` when the person decided it, `proposed` when nobody has agreed yet. To change an older decision, write a new one that says what holds now, and leave the older file alone.
- **Never edit by hand** what `{{command}}` makes: `docs/now.md`, everything in `docs/now/`, and the lines between `<!-- now: ... -->` and `<!-- /now -->` in a decision. A new fact goes in a decision, not there. In a merge conflict in these files, run `{{command}} curate`.
- **Then check it:** `{{command}} curate --dry-run` says what that costs, about two cents for each new or reworded decision. Tell the person, and after their yes run `{{command}} curate --yes`. Commit what it wrote together with the decision.
- **When `{{command}}` is not installed:** write the decision all the same, leave the files that it makes as they are, and say in your answer and in the commit message that the decision is unchecked. Somebody with `{{command}}` checks it later.
- **To find choices that were made and not written down,** use the skill `{{command}}-changes`, in `.claude/skills/{{command}}-changes/SKILL.md`.
- Run `uv run pytest` before proposing a change.
