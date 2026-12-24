---
status: accepted
kind: choice
date: 2026-12-23
changes: [1, 12]
---

# 16. Small choices are data

## Decision

A decision of the kind choice may have settings in its front matter instead of a section `## Decision`: a line `sets:`, and below it one flat name and one plain value on each line, such as `tables: pandas`. It then has a title and one line of why. Architecture is always written in sentences, and a choice in sentences stays valid. The settings are part of the words that are checked. When a later decision gives a name another value, code marks the older one for that name alone, and its other names hold. The model reads the settings as sentences and still looks for every other clash. Where it disagrees about a name that both set, the values count, and `docs/now.md` says so. `kp settings` lists the names in use.

## Why

The owner asked "does that decision even need to be English?" and agreed that small choices are data and architecture stays English.
