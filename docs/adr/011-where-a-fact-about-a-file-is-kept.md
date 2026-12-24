---
status: proposed
---

# 11. Where a fact about a file is kept

## Context

Agents, people and kp all write facts about files. The owner asked whether front matter is used as well and as commonly as possible, and likes it.

## Decision

What a person or agent says about a file is in its front matter, such as the status of a decision and the project types of a skill. What kp finds out is in files, or marked blocks, that only kp writes. Settings of a project are in `pyproject.toml`. A status in the text is still read. When a decision has both and they disagree, kp stops and says so.

## Consequences

New decisions begin with `status:`. Older ones stay as they are.
