---
status: accepted
kind: architecture
date: 2026-12-23
---

# 4. Projects do not get a copy of the program

## Context

The owner asked whether these functions should be put into each project when it is generated, so that somebody else could run them with their own agent, or whether everybody should have the package installed. The answer was one command line that the team uses.

## Options considered

1. **The program is installed once on each machine** (chosen). One update reaches every project there.
2. **A copy in every project.** Lost: it would go out of date in each of them.

## Decision

The program is in one place on a machine. A project gets the files of its type, such as code, tests and settings, together with its decisions, the pages made from them, pointers for agents, and a hook that checks the decisions before a push. It gets no part of the program.

Claude recommended it, and the owner accepted when asking to move ahead. Open to change.

## Consequences

- **Everyone who pushes has to install the program.** The hook says how when it is missing.
- **Whoever does not have it can still write a decision.** It is unchecked until somebody with the program curates.
