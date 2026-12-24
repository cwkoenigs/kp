---
status: accepted
kind: choice
date: 2026-12-23
---

# 6. The same create once more finishes, and never rewrites

## Decision

A project notes its type in `pyproject.toml`. `kp create` for a project of the same name and type does only the steps that are missing: the environment, the push check and the first commit. It never restores or rewrites a file. Any other folder is refused, also a project whose note was removed.

## Why

A first run can be cut short, and an unattended run may repeat a command. Claude recommended it, and the owner accepted when asking to move ahead. Open to change.
