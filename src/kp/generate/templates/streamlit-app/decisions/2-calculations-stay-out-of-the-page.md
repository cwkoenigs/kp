---
status: accepted
---

# {{number}}. Calculations stay out of the page

## Context

Code inside a page can only be tested by running the app.

## Decision

`app.py` only shows results, and every calculation is in the package.

## Consequences

The calculations are tested without starting the app.
