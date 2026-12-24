---
status: accepted
---

# {{number}}. The pipeline has four steps

## Context

Each step should be readable and testable alone.

## Decision

The pipeline makes features, trains, predicts and then checks the run, with one module for each step.

## Consequences

`pipeline.py` is the only module that knows the order.
