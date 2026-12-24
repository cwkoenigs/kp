---
status: accepted
---

# {{number}}. An empty run fails

## Context

A run on no data looks like success.

## Decision

A run without input records stops with an error.

## Consequences

The job never reports an empty run as complete.
