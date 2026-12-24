---
status: accepted
---

# {{number}}. The command line uses argparse

## Context

A small command should start fast and need little.

## Decision

The command line is built with argparse from the standard library.

## Consequences

Each action is a subcommand in `src/{{pkg}}/cli.py`.
