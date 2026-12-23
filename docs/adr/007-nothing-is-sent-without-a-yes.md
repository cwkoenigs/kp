# 7. Nothing is sent to a model without a yes

## Status

accepted

Accepted on 2026-12-23 by Claude's recommendation, when the owner asked to move ahead. Open to change.

## Context

A command that spends money when it is run plainly surprises people and schedules.

## Decision

`core curate` says what the requests take and asks. `--yes` answers beforehand. When nobody is there and `--yes` was not given, nothing is sent.

## Consequences

Agents and schedules run `core curate --yes`.
