---
status: proposed
kind: choice
date: 2026-12-23
changes: []
---

# 15. A decision names the older ones that it changes

## Decision

Whoever writes a decision puts the numbers of the older ones that it changes at its top, such as `changes: [6]`. kp does not show this to the model, and checks as if it were not there. The marks come from the check alone. Where the two differ, `docs/now.md` says so in one line. `docs/history.md` shows for each decision what it changed and what changed it.

## Why

The owner expected "some very specific words or lineage that helps keep this straight".
