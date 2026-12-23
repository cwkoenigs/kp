# 4. Projects do not get a copy of the program

## Status

proposed

## Context

A copy in every project would go out of date in each of them.

## Decision

The program is in one place. A project gets its decisions, `docs/now.md` and a hook that runs `curate --check` before a push.

## Consequences

Everyone who pushes has to install the program. The hook says how when it is missing.
