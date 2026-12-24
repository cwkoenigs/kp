---
status: accepted
---

# {{number}}. Secrets stay out of the repository

## Context

A secret that was committed once stays in the history.

## Decision

Secrets go in `.env`, which Git ignores.

## Consequences

A new clone needs its own `.env` when the project uses secrets.
