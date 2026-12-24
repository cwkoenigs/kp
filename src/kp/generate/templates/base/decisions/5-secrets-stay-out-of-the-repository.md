---
status: accepted
kind: choice
date: {{today}}
---

# {{number}}. Secrets stay out of the repository

## Decision

Secrets go in `.env`, which Git ignores.

## Why

A secret that was committed once stays in the history.
