---
status: accepted
kind: choice
date: {{today}}
---

# {{number}}. The command line uses argparse

## Decision

The command line is built with argparse from the standard library, and each action is a subcommand in `src/{{pkg}}/cli.py`.

## Why

A small command should start fast and need little.
