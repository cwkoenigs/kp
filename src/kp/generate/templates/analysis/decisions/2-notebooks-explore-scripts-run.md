# ADR-{{number}}: Notebooks explore, scripts run

## Status

accepted

## Date

{{today}}

## Context

Code in a notebook is hard to test and to use again.

## Decision

Exploration is in `notebooks/`, what is run again is in `scripts/`, and code that both use is in the package.
