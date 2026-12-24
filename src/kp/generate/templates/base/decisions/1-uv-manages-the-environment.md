---
status: accepted
kind: choice
date: {{today}}
---

# {{number}}. uv manages the environment

## Decision

uv makes the environment from `pyproject.toml` and `uv.lock`, and both files are committed. Add a package with `uv add`, not with pip.

## Why

The packages are the same on every machine.
