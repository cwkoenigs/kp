---
status: accepted
kind: architecture
date: 2026-12-23
---

# 8. Edits by hand are shown and kept

<!-- now: made from docs/now, do not edit -->

**Changed in part by ADR-009.**

This still holds: Each file that kp makes, other than the pointers for agents, carries a seal. When somebody wrote in one of these sealed files, curate changes nothing, shows the lines and says where they belong; `--set-aside` moves them to `docs/set-aside.md` and goes on. A record counts only when its seal shows which words the model saw. A person may still correct an answer in a record, and the page then says so. When two branches have an answer about the same words, one of them is kept without a request. A file among the decisions that cannot be read is named, and nothing is called checked until it is mended. A seal is no lock: it shows an edit, but somebody can forge one on purpose, and only the diff shows that. Everybody who curates a project needs a kp that knows its seals: an older one stops, says how to update, and changes nothing, except the very first version, which had no seals and does not stop. A merge conflict in these files takes one command, and costs something only when two decisions never met. The class `ByHand` in `tests/test_curate.py` has one test for each way that was tried. The decision was accepted on Claude's recommendation and is open to change.

<!-- seal 3 1cbcd661 -->

<!-- /now -->

## Context

The owner said that curate and the other functions will often meet files that a user's own agent edited. Each person's agent writes in the files that kp makes, and branches are merged.

Each way was tried on 2026-12-23. A fact written in `docs/now.md` was gone after the next curate, without a word. A record with an edited fingerprint counted as checked. So did a decision in a file that kp never read.

## Decision

Each file that kp makes carries a seal. When somebody wrote in one, curate changes nothing, shows the lines and says where they belong; `--set-aside` moves them to `docs/set-aside.md` and goes on. A record counts only when its seal shows which words the model saw. A person may still correct an answer in a record, and the page then says so. When two branches have an answer about the same words, one of them is kept without a request. A file among the decisions that cannot be read is named, and nothing is called checked until it is mended.

Accepted on Claude's recommendation. Open to change.

## Consequences

- **A seal is no lock.** It shows an edit, but somebody can forge one on purpose. Only the diff shows that.
- **Everybody who curates a project needs a kp that knows its seals.** An older one stops, says how to update, and changes nothing. The very first version had no seals and does not stop.
- **A merge conflict in these files takes one command.** It costs something only when two decisions never met.

## Validation

The class `ByHand` in `tests/test_curate.py` has one test for each way that was tried.
