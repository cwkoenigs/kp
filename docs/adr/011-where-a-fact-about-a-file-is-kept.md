---
status: accepted
kind: choice
date: 2026-12-23
---

# 11. Where a fact about a file is kept

## Decision

What a person or agent says about a file is in its front matter, such as the status of a decision and the project types of a skill. What kp finds out is in files, or marked blocks, that kp writes. The one thing that a person may correct there is an answer in a record. Settings of a project are in `pyproject.toml`. A status in the text is still read. When a decision has both and they disagree, kp stops and says so.

## Why

Agents, people and kp all write facts about files, and each fact needs one place. The owner: "I like front matter".
