# 5. The first decisions of a new project count as checked

## Status

proposed

## Context

A template's own choices do not change one another, so asking a model about them would only cost time.

## Decision

A template ships its choices as accepted decisions with records that say `"by": "template"`. Making a project asks no model.

## Consequences

Whoever changes a template has to see to it that its decisions still agree.
