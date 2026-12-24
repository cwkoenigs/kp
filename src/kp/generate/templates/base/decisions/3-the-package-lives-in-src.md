---
status: accepted
kind: choice
date: {{today}}
---

# {{number}}. The package lives in src

## Decision

The importable package is in `src/{{pkg}}/`, and its folder name is the import name.

## Why

Tests then run against the package as it is installed.
