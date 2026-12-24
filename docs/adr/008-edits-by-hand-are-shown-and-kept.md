---
status: proposed
---

# 8. Edits by hand are shown and kept

## Context

A team uses kp, and each person's own agent edits the project. They write in the files that kp makes, and merge branches.

## Decision

Each file that kp makes carries a seal. When somebody wrote in one, curate changes nothing, shows the lines and says where they belong; `--set-aside` moves them to `docs/set-aside.md` and goes on. A record counts only when its seal shows which words the model saw. A person may still correct an answer in a record, and the page then says so. When two branches have an answer about the same words, one of them is kept without a request. A file among the decisions that cannot be read is named, and nothing is called checked until it is mended.

## Consequences

A seal shows an edit but does not prevent a forged one. Everybody who curates a project needs a kp that knows seals.
