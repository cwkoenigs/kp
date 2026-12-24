---
status: accepted
---

# {{number}}. Notebooks explore, scripts run

## Context

Code in a notebook is hard to test and to use again.

## Decision

Exploration is in `notebooks/`, what is run again is in `scripts/`, and code that both use is in the package.

## Consequences

Code moves from a notebook to the package when a second place needs it.
