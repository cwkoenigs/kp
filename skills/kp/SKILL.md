---
name: kp
description: "Create a new Python project from a template and keep its decisions (ADRs) true, with the one command `kp`. Use when someone says make a new project with kp, start a project, kp create, set up an analysis, ml, command-line, package or streamlit project with kp, check my decisions, curate this project, which decisions still hold, or when a push is refused because a decision is not checked. For testing kp itself, use kp-from-scratch."
---

# kp

Two commands do the work. Do not make the files or `docs/now.md` by hand.

```bash
kp create ~/dev/my-tool --type python-cli
```

Types: `base`, `analysis`, `ml`, `python-cli`, `python-package`, `streamlit-app`. It makes the files, the environment, a local repository
and a check before each push. It asks no model and pushes nothing. **Run again, it finishes what is missing and rewrites nothing.**

In a project, after a decision in `docs/adr/` is new or reworded:

```bash
kp curate --yes
```

It asks a model once about each such decision, about two cents each, then marks the older ones and writes `docs/now.md`. Commit what it wrote.
Without `--yes` it says what that takes and asks; with nobody there it sends nothing. `kp curate --check` asks nothing and names what is unchecked.

If curate says that somebody wrote by hand in a file, show the person those lines, put what is a decision in `docs/adr/`, then run `kp curate --set-aside`.
`kp create . --guidance` gives an older project the rules and the skill `kp-changes`, and leaves its own files alone.

If `kp` is not found, run `install` in the folder that this skill is linked from, two above the real place of this file.
If curate says that the model program is missing, not signed in or not allowed, tell the person what it said and stop: nothing was checked.

## Read the result

| Exit | `kp create` | `kp curate` |
|---|---|---|
| 0 | the project is whole | every decision is checked |
| 1 | it cannot be made like this, and nothing was changed | something is unchecked, or nobody said yes |
| 2 | a step failed. Solve what it says and run the same command again | it could not tell: a request failed, or a file needs a person |

If it fails or lets something through, read `DECISIONS.md` beside this file before you change it. Otherwise leave it closed.
