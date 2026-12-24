---
status: proposed
---

# 9. A project tells every agent the rules

## Context

Teammates use Claude Code, Codex, Cortex Code or Copilot, and some machines have no kp. What is copied into many projects goes out of date there.

## Decision

A made project has pointers and no skill. A marked part of `AGENTS.md` says to run `kp skills` first, which files not to edit, and what to do without kp: write the decision and say that it is unchecked. `CLAUDE.md` and a file for Copilot lead there. When these differ from what the installed kp writes, kp says so in one line, and `kp guidance` shows how. Only `kp guidance --restore` changes them, and it never refuses a push.

## Consequences

New pointers reach an older project only when somebody runs that command. An older kp does not undo those of a newer one.
