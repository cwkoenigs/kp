---
status: proposed
kind: choice
date: 2026-12-24
---

# 17. A project that exists already is adopted by adding only

## Decision

`kp adopt` makes a project that kp did not make ready for curate. It adds the pointers for agents, a first decision when there is none, and the check before a push. It writes at the end of `AGENTS.md` and `CLAUDE.md`, and changes no other file or hook that is there. Where another hook runs before a push, it says which line to add. Decisions that are there already are used where they are. It commits nothing and asks no model. `kp create` still refuses such a folder.

## Why

The owner wants to use kp on a project at work that exists already.
