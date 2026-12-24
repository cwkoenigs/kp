---
status: accepted
kind: architecture
date: 2026-12-23
changes: [8]
---

# 9. A project has pointers for agents, and no skill

## Context

Teammates use Claude Code, Codex, Cortex Code or Copilot, and some machines have no kp. What is copied into many projects goes out of date there. The owner named the problem, "skill drift", and then the way out: "So then the generates should be setup with a series of pointers?"

## Options considered

1. **Pointers in the project, and the skill elsewhere** (chosen). There is little in a project that can go out of date.
2. **The skill is written into each project.** It was built first. Lost: every copy drifts, and somebody has to update each project.

## Decision

A made project has pointers and no skill. A marked part of `AGENTS.md` says to run `kp skills` first, which files not to edit, and what to do without kp: write the decision and say that it is unchecked. `CLAUDE.md` and a file for Copilot lead there. When these differ from what the installed kp writes, kp says so in one line, and `kp guidance` shows how. Only `kp guidance --restore` changes them, and a difference never refuses a push.

## Consequences

- **New pointers reach an older project only when somebody runs that command.** An older kp does not undo those of a newer one.
- **An agent without kp has only the short rules in `AGENTS.md`.** They are enough to write a decision, and not to check it.

## Validation

One new agent with kp and one without it were given a plain request and no hints, on a made-up project. The first found the skill through `AGENTS.md`. The second wrote the decisions and said that they were unchecked.
