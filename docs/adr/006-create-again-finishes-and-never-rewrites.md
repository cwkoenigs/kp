# 6. The same create once more finishes, and never rewrites

## Status

accepted

Accepted on 2026-12-23 by Claude's recommendation, when the owner asked to move ahead. Open to change.

## Context

A first run can be cut short, and an unattended run may repeat a command.

## Decision

A project notes its type in `pyproject.toml`. `core create` for a project of the same name and type does only the steps that are missing: the environment, the push check and the first commit. It never restores or rewrites a file. Any other folder is refused.

## Consequences

A project whose note was removed is refused like any other folder.
