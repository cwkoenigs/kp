---
status: accepted
---

# 10. kp keeps the skills up to date by itself

## Context

A skill that is copied into projects drifts. The owner wrote on 2026-12-24: "kp is a larger framework, so I'd rather have a specific repo for skills", and "Kp would have a marker at the top that says consult repo for skills first, and pull down, save git hash, it then just checks and self updates". And: "have a project to skill pointer or a database or front matter or something".

## Decision

The skills are in a repository of their own, and each machine has one copy that kp fetches and links for Claude Code, Codex and Cortex Code. A command first asks that repository for its latest commit, at most every 15 minutes and for at most 2 seconds, and switches to a newer one as a whole. The check before a push and `--check` never use the network. It only goes forward on one address and branch, and it never fails the command. A skill says in its header which project types it is for and which kp it needs. A project records only its type, and kp matches the two.

## Consequences

A new skill reaches every project of its type without a change there. Whoever can push to the repository of the skills changes what everybody's agents do, so a change there needs a review.
