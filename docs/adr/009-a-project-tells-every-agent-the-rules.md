# 9. A project tells every agent the rules

## Status

proposed

## Context

Teammates use Claude Code, Codex, Cortex Code or Copilot, and some machines have no kp.

## Decision

`AGENTS.md` in a made project has the rules, and thin pointers lead there for a program that does not read it. A skill, `kp-changes`, finds choices that nobody wrote down and runs the installed kp. It is one file in `.claude/skills/`, with a link in `.agents/skills/`. Neither has any part of the program. An agent without kp writes the decision, says that it is unchecked, and leaves the files that kp makes alone. `kp create PROJECT --guidance` adds what an older project lacks, and never changes a file that is there.

## Consequences

New rules reach an older project only when somebody runs that command and takes over what it shows.
