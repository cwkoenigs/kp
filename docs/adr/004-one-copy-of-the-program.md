# 4. Projects do not get a copy of the program

## Status

accepted

Accepted on 2026-12-23 by Claude's recommendation, when the owner asked to move ahead. Open to change.

## Context

A copy in every project would go out of date in each of them.

## Decision

The program is in one place. A project gets the files of its type, such as code, tests and settings, together with its decisions, `docs/now.md` and a hook that checks the decisions before a push. It gets no part of the program.

## Consequences

Everyone who pushes has to install the program. The hook says how when it is missing.
