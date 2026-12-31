# ADR-{{number}}: The command line uses argparse

## Status

accepted

## Date

{{today}}

## Context

A small command should start fast and need little.

## Decision

Each action is a subcommand in `src/{{pkg}}/cli.py`.
