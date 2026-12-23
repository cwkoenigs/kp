---
name: core-from-scratch
description: "Prove that core can be installed from nothing, that it makes and curates a project of every type, and that doing it all again changes nothing. One command, in an empty temporary space with its own home folder. Use when someone says test core from scratch, is core idempotent, is the setup repeatable, try core in a clean place, does core still work on a new Mac, or after a change to core's install, create, templates, curate or push check."
---

# core-from-scratch

Run the script that is beside this file. Do not redo its steps by hand.

```bash
python3 scripts/from_scratch.py
```

It takes about 20 seconds and tests core at its **last commit**, so commit first. A stand-in answers for the model, always.

- **`--cold`** begins without saved packages or a Python, as on a new Mac. It downloads several hundred megabytes.
- **`--space DIR`** keeps the result in a new folder, with every step in `log.txt`.
- **`--types a,b`** tests only those types. **`--core DIR`** tests another checkout.

## What it does

1. Clones core into an empty space with its own home folder, runs `./install`, and checks that `core` and the skills are that copy.
2. For every type: creates a project, commits, pushes to a local repository, adds a decision, sees the push refused, sees that a plain `core curate` sends nothing, curates with `--yes`, and pushes again.
3. Notes every file, folder and link with its contents, mode and time, and what Git holds.
4. Does every step again. A second create has to leave the project as it is. There is no new decision, so nothing is left to refuse at the push.
5. Compares, counts the requests, and checks that this Mac's own `core` is as it was.

## Read the result

| Exit | Last line | Meaning |
|---|---|---|
| 0 | `REPEATABLE` | Every step worked, and the second pass changed nothing and asked nothing |
| 1 | `NOT REPEATABLE` or `WRONG ON THE FIRST PASS` | It names what changed, or what core did wrong |
| 2 | `NOTHING PROVEN` | A step failed. It says which |

A pass says nothing about what a real model answers. Fix a failure in core with a test there, never by loosening the comparison.

If it fails or lets something through, read `DECISIONS.md` beside this file before you change it. Otherwise leave it closed.
