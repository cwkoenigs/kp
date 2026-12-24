---
status: accepted
kind: architecture
date: 2026-12-23
---

# 2. The system creates, generates and curates one project, and nothing else

<!-- now: made from docs/now, do not edit -->

**Changed in part by ADR-010.**

This still holds: For one project, the system does three things: it creates it, generates what goes in it, and curates it so it stays true. It has no wiki. Apart from the skills for agents, it has nothing that works across projects. Guidance from outside other than skills, for example a team's standards, can come later and needs a new decision first. Several projects are several runs, and nothing compares them.

<!-- seal 3 d2748846 -->

<!-- /now -->

## Context

Earlier versions grew a team wiki and checks across projects before the core was right. The owner asked to think of project creation, generation and curation only, and to stay fully focused on that.

## Decision

The system does three things for one project: it creates it, generates what goes in it, and curates it so it stays true. It has no wiki and nothing that works across projects.

## Consequences

- **Guidance from outside can come later.** A team's standards, for example, need a new decision first.
- **Several projects are several runs.** Nothing compares them.
