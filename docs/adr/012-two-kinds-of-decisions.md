---
status: accepted
kind: choice
date: 2026-12-23
---

# 12. There are two kinds of decisions

<!-- now: made from docs/now, do not edit -->

**Changed in part by ADR-016.**

This still holds: A decision says `kind: architecture` or `kind: choice` in its front matter, beside its status and its date. It is architecture when undoing it would mean rethinking the project, and then it is as long as it needs: context, options considered, consequences. Otherwise it is a choice. A choice written in sentences has the decision and one line of why. Architecture and a choice written in sentences have the same short section `## Decision`. `docs/now.md` lists architecture first. The forms for writing architecture and a choice in sentences are in `ds-skills`, once. Kind and date are not part of the words that are checked, so adding them costs nothing. kp never guesses a kind; it says how many decisions have none.

<!-- seal 3 dd9fd864 -->

<!-- /now -->

## Decision

A decision says `kind: architecture` or `kind: choice` in its front matter, beside its status and its date. It is architecture when undoing it would mean rethinking the project, and then it is as long as it needs: context, options considered, consequences. Otherwise it is a choice: the decision and one line of why. Both have the same short section `## Decision`. `docs/now.md` lists architecture first. The two forms for writing are in `ds-skills`, once. Kind and date are not part of the words that are checked, so adding them costs nothing. kp never guesses a kind; it says how many have none.

## Why

The owner writes long decisions, and wanted one style for "a certain of large decision almost a philosophical choice or real architecture" and another "for things like pandas".
