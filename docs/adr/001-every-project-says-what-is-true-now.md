---
status: accepted
kind: architecture
date: 2026-12-23
---

# 1. Every project says what is true now, in its own files

<!-- now: made from docs/now, do not edit -->

**Changed in part by ADR-005 and ADR-016.**

This still holds: Every project says what is true now, in its own files. For every decision other than the first decisions that a new project gets from its template, the model notices what the decision changes, except where two decisions set the same name in their settings, and the code keeps the record. Wherever the model is asked, it only answers questions about one decision at a time. Code writes the marks, the records of the decisions the model was asked about, and the pages made from the marks and records, and can always make them again without a model. When a decision is undone, its marks go too. Except about a name that two decisions both set, a wrong answer is corrected in one small file, the record of that decision, and what the model did not notice is not on the page; there the page is as good as the model's answers.

<!-- seal 3 c16f180d -->

<!-- /now -->

## Context

An AI session has to see cheaply which decisions hold and what is undecided. Reading every old decision is slow, and an old one does not say that a later one changed it.

A new decision often changes an older one without naming it. Seeing that takes judgment. Keeping a record of it does not.

## Decision

Every project says what is true now, in its own files. The model notices; the code keeps the record. The model only answers questions about one decision at a time. Code writes the marks, the records and the pages made from them, and can always make them again without a model.

## Consequences

- **Undoing is simple.** When a decision is undone, its marks go too.
- **A wrong answer is corrected in one small file**, the record of that decision.
- **What the model did not notice is not on the page.** The page is as good as its answers.
