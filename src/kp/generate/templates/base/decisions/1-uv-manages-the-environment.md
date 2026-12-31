# ADR-{{number}}: uv manages the environment

## Status

accepted

## Date

{{today}}

## Context

The packages are the same on every machine.

## Decision

`pyproject.toml` and `uv.lock` are both committed. Add a package with `uv add`, not with pip.
