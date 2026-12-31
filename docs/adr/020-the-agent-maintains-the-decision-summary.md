# ADR-020: The session agent maintains the decision summary

## Status

accepted

Supersedes: ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-007, ADR-008, ADR-009, ADR-011, ADR-012, ADR-014, ADR-016

## Date

2026-12-31

## Context

The owner asked to bring this project's record into line with the merged kp 5 design and strengthen the check on summaries. [kp #10](https://github.com/cwkoenigs/kp/pull/10) and [ds-skills #4](https://github.com/cwkoenigs/ds-skills/pull/4) changed who reads the decisions. [kp #18](https://github.com/cwkoenigs/kp/pull/18) and [ds-skills #6](https://github.com/cwkoenigs/ds-skills/pull/6) combined the ADR, log and summary in a single write-up. The old summary still directed agents to a removed curator. A page with just a high enough number could pass the push check even if it said nothing about the new decision.

## Options considered

1. Keep the summary in the project. Let the session agent judge what holds and use local Git checks for the facts a program can verify. This keeps the workflow chosen in kp 5.
2. Restore per-decision model requests and generated records. That would reintroduce the costs and maintenance removed in kp 5. The two original PRs report one comparison on 60 ADRs. The result has limited scope.

## Decision

The owner requested that this project follow the merged kp 5 workflow and that its installer, summary and push check be corrected on December 31, 2026.

- kp creates a project and keeps its skills and guidance up to date. It has five commands, `create`, `guidance`, `skills`, `setup` and `version`, and an interactive menu. It makes no model requests.
- Creation writes plain accepted template ADRs and a first `docs/now.md` from their titles. There is no template review file. For an existing Git repository, `kp guidance --restore` installs the managed instructions and hook. The agent identifies undocumented decisions from the evidence and builds the summary. The installer points people to the menu.
- The numbered files in `docs/adr/` are the record. Before the last commit, use the skill’s single ADR form for each lasting decision. Only a human decision is accepted. A proposal cannot replace it. Name earlier records with `Supersedes: ADR-NNN` and say what survives. For a wholly replaced record in the new form, change only the old Status word to `superseded`. Leave the historical front matter and marked blocks as evidence.
- Append a line to `docs/log.md` for each new decision and other user-visible change. A first write-up in an existing repository uses one line for the batch. Update the changelog too where versions ship.
- When an ADR changes or someone asks to check the decisions, the agent reads every ADR in full, oldest first, then writes `docs/now.md` from scratch. Later decisions win where they conflict. Cite the sources of each current statement by topic, retain surviving parts, omit fully replaced rules and separate unresolved questions and proposals. Reread the cited sources to check meaning and omissions before reporting the result. A request for the current state is read-only.
- A local shell hook checks the committed summary against the decision files at each pushed tip. Require an exact highest number, real sources, a line for every active or proposed record in the new format, and a page updated against the current decisions. Refuse a proposal told as settled and a superseded record told as current. Refuse nothing for its wording: a check that stops true pages teaches people to go around it. No installed kp, network access or model is needed to check a push.
- Keep one installation per machine, one project at a time, settings in `pyproject.toml`, shared skills and pointers in the project. The project keeps its own decisions and local check. These parts of the earlier decisions still apply.
- The old JSON records, marked blocks, sealed pages and trial results are historical evidence. The former curation, adoption, changes and settings commands are retired. kp no longer generates a history page.

## Consequences

The CLI and the installed skill can move independently. Keep the compatibility check on skill updates. Existing projects pick up new rules with `kp guidance --restore` and each clone must enable its hooks. A successful check cannot determine whether a sentence accurately states a decision. The agent and reviewer do that by comparing it with the cited text.

## Validation

Create each template twice without model requests. Try a local push after adding a decision, changing only the marker, editing an older file, or treating a proposal as settled. Check that a rewritten and correctly sourced summary passes. Review the examples and results in [the handoff](../../HANDOFF.md).

## Review date

None set.
