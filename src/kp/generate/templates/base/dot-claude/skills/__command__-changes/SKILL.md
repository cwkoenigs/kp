---
name: {{command}}-changes
description: "Look at what changed in this project since its decisions were last curated, write down the design choices that nobody recorded, check them with `{{command}} curate`, and say what is true now. Use when someone says {{command}} changes, what changed, what did we decide, record this decision, write that down, write an ADR, update the decisions, are the decisions up to date, or at the end of a piece of work that chose a library, a tool, a format, a limit or a structure."
---

# {{command}}-changes

You notice, and `{{command}}` keeps the record. Never edit `docs/now.md`, `docs/now/` or a marked block yourself.

## 1. Look

Read `docs/now.md`. Then, for free:

```bash
{{command}} curate --changed
```

It names the last curated commit, the commits since, and the files that differ. Read the lines with the `git diff` that it prints, and read the new files. If `{{command}}` is not found, go on with `git status`, `git diff` and `git log`, and see "Without {{command}}" below.

## 2. Notice

A choice is worth a decision when somebody would have to know it to work here: a dependency, a tool, a format, a place where things live, a limit, a rule, something that was dropped. A bug fix, a rename or more of the same is none. Leave out what `docs/now.md` already says.

**Do not invent.** Take only what the diff shows or the person said. When the reason is not known, write "The reason was not recorded". When there is nothing to write down, say so and go to step 4.

## 3. Write

One decision for each file, `docs/adr/<next number>-<short-title>.md`:

```markdown
# <number>. <What was chosen>

## Status

proposed

## Context

<Why it came up. Where you saw it: the commit or the file.>

## Decision

<What holds now, in one or two sentences, with its numbers and names.>

## Consequences

<What somebody has to do differently. What an older decision loses, when it does.>
```

The status is `accepted` only when the person decided it, in this conversation or in words that you can point to. Otherwise it is `proposed`: that it is in the code does not mean that anybody agreed. One word, and nothing beside it.

## 4. Check

```bash
{{command}} curate --dry-run
```

It says how many requests are due and about what they cost. A proposed decision costs nothing.

- Nothing due: run `{{command}} curate`.
- Something due: tell the person the number and the price, and wait for their yes. Then run `{{command}} curate --yes`. A yes that they already gave for this counts.
- It says that somebody wrote by hand in a file: show the person those lines, put what is a decision in `docs/adr/`, and do what it says.
- It fails: say what it said, and that the decision is unchecked. Do not try another way.

## 5. Tell

Read `docs/now.md` again and say in a few plain sentences: what is new, which older decision changed and what is left of it, what is only proposed and needs their word, and what is not decided. Commit only when they ask.

## Without {{command}}

Write the decision all the same. Leave `docs/now.md`, `docs/now/` and the marked blocks as they are. Say that the decision is **unchecked**: nobody compared it with the others. To install it, the person who made this project has `{{command}}` in a folder with a command `install`.
