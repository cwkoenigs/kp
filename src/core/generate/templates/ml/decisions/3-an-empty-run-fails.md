# {{number}}. An empty run fails

## Status

accepted

## Context

A run on no data looks like success.

## Decision

A run without input records stops with an error.

## Consequences

The job never reports an empty run as complete.
