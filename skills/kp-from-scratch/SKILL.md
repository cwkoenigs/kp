---
name: kp-from-scratch
description: "Prove that kp can be installed from nothing, that it makes a project of every type and asks no model, and that doing it all again changes nothing. One command, in an empty temporary space with its own home folder. Use when someone says test kp from scratch, is kp idempotent, is the setup repeatable, try kp in a clean place, does kp still work on a new Mac, or after a change to kp's install, create, templates or push check."
---

# kp-from-scratch

Run the script that is beside this file. Do not redo its steps by hand.

```bash
python3 scripts/from_scratch.py
```

It takes about 20 seconds and tests kp at its **last commit**, so commit first. A stand-in stands where the model would be, and counts any call: kp should make none.

- **`--cold`** begins without saved packages or a Python, as on a new Mac. It downloads several hundred megabytes.
- **`--space DIR`** keeps the result in a new folder, with every step in `log.txt`.
- **`--types a,b`** tests only those types. **`--kp DIR`** tests another checkout.

## What it does

1. Clones kp into an empty space with its own home folder, runs `./install`, and checks that `kp` and the skills are that copy.
2. For every type: creates a project, commits, pushes to a local repository, adds a decision, sees the push refused because `docs/now.md` is behind, checks that changing only the number still fails, then cites the new decision and pushes again.
3. Notes every file, folder and link with its contents, mode and time, and what Git holds.
4. Does every step again. A second create has to leave the project as it is. There is no new decision.
5. Compares, counts the requests, and checks that this Mac's own `kp` is as it was.

## Read the result

| Exit | Last line | Meaning |
|---|---|---|
| 0 | `REPEATABLE` | Every step worked, and the second pass changed nothing and asked nothing |
| 1 | `NOT REPEATABLE` or `WRONG ON THE FIRST PASS` | It names what changed, or what kp did wrong |
| 2 | `NOTHING PROVEN` | A step failed. It says which |

A pass says nothing about what a real model answers. Fix a failure in kp with a test there, never by loosening the comparison.

If it fails or lets something through, read `DECISIONS.md` beside this file before you change it. Otherwise leave it closed.
