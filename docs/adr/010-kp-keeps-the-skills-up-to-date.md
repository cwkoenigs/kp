---
status: accepted
kind: architecture
date: 2026-12-23
changes: [2]
---

# 10. kp keeps the skills up to date by itself

## Context

A skill that is copied into projects drifts. The owner wrote: "kp is a larger framework, so I'd rather have a specific repo for skills", and "Kp would have a marker at the top that says consult repo for skills first, and pull down, save git hash, it then just checks and self updates". And: "have a project to skill pointer or a database or front matter or something".

## Options considered

1. **One copy on each machine that kp fetches, with links to it from each agent** (chosen). One update serves every agent and every project.
2. **Each agent's own way to install a skill from Git.** Lost: that is three commands, three updates and three copies.
3. **A list of skills in each project.** Lost: a new skill would need a change in every project.

## Decision

The skills are in a repository of their own, `ds-skills`, and each machine has one copy that kp fetches and links for Claude Code, Codex and Cortex Code. A command first asks that repository for its latest commit, at most every 15 minutes and for at most 2 seconds, and switches to a newer one as a whole. The check before a push and `--check` never use the network. It only goes forward on one address and branch, and it never fails the command. A skill says in its header which project types it is for and which kp it needs. A project records only its type, and kp matches the two.

## Consequences

- **A new skill reaches every project of its type** without a change there.
- **Whoever can push to that repository changes what everybody's agents do.** So a change there needs a review.
- **kp itself does not update itself.** A skill that needs a newer kp is held back, and kp says so.

## Validation

`tests/test_skills.py` tries it with repositories in temporary folders: no network, a rewritten history, a broken skill, an edited copy.
