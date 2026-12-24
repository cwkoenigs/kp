---
status: accepted
kind: choice
date: 2026-12-23
---

# 14. The history has a page of its own

## Decision

`docs/history.md` has a line for every decision so far, with its date, its kind and what became of it. kp writes it without a model and protects it like `docs/now.md`, which has only what holds today. A decision without a date gets the day on which Git got its file, and the page keeps that day. A decision whose file was committed and later deleted keeps its line.

## Why

Somebody who asks how things came to be needs the old ones too, and everybody else should not have to read them.
