---
status: accepted
kind: choice
date: {{today}}
sets:
  environment: uv
---

# {{number}}. uv manages the environment

## Decision

`pyproject.toml` and `uv.lock` are both committed. Add a package with `uv add`, not with pip.

## Why

The packages are the same on every machine.
