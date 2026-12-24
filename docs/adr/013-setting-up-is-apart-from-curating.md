---
status: accepted
kind: choice
date: 2026-12-23
---

# 13. Setting up is apart from curating

## Decision

`src/kp/setup/` puts kp and its skills on a machine and keeps the skills up to date. kp itself is updated by pulling its repository. `command.py` calls it in one place, before it hands over. Curate has no part in it, and `kp setup` is a command of its own.

## Why

The owner: "the install and curation should be different anyways".
