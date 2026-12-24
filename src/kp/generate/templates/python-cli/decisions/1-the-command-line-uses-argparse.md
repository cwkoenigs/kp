---
status: accepted
kind: choice
date: {{today}}
sets:
  command-line: argparse
---

# {{number}}. The command line uses argparse

## Decision

Each action is a subcommand in `src/{{pkg}}/cli.py`.

## Why

A small command should start fast and need little.
