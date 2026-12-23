# 1. Every project says what is true now, in its own files

## Status

accepted

## Context

An AI session has to see cheaply which decisions hold and what is undecided. Reading every old decision is slow, and an old one does not say that a later one changed it.

## Decision

Every project says what is true now, in its own files. The model notices; the code keeps the record. The model only answers questions about one decision at a time. Code writes the marks, the records and `docs/now.md`, and can always make them again without a model.

## Consequences

Undoing a decision undoes its marks. A wrong answer is corrected in one small file.
