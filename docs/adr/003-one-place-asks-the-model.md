# 3. One place asks the model

## Status

accepted

Accepted on 2026-12-23 by Claude's recommendation, when the owner asked to move ahead. Open to change.

## Context

Agents change their command lines, and at work another agent is used than at home.

## Decision

Only `src/core/model.py` starts a model. Every other part gives it a text and gets a text back.

## Consequences

Another agent is one more branch in that file. A test fails when a second file starts one.
