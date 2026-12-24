---
status: accepted
---

# {{number}}. uv manages the environment

## Context

The packages have to be the same on every machine.

## Decision

uv makes the environment from `pyproject.toml` and `uv.lock`, and both files are committed.

## Consequences

Add a package with `uv add`, not with pip.
