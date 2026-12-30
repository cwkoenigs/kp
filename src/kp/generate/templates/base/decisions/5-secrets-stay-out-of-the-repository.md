# ADR-{{number}}: Secrets stay out of the repository

## Status

accepted

## Date

{{today}}

## Context

A secret that was committed once stays in the history.

## Decision

Secrets go in `.env`, which Git ignores.
