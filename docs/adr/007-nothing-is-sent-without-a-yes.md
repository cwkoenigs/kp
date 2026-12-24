---
status: accepted
kind: choice
date: 2026-12-23
---

# 7. Nothing is sent to a model without a yes

## Decision

`kp curate` says what the requests take and asks. `--yes` answers beforehand, as agents and schedules do. When nobody is there and `--yes` was not given, nothing is sent.

## Why

A command that spends money when it is run plainly surprises people and schedules. Claude recommended it, and the owner accepted when asking to move ahead. Open to change.
