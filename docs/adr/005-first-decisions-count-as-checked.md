---
status: accepted
kind: choice
date: 2026-12-23
changes: [1]
---

# 5. The first decisions of a new project count as checked

## Decision

A template ships its choices as accepted decisions with records that say `"by": "template"`. They count only while a review of exactly that set of decisions fits; after a change they ship unchecked. Making a project asks no model. Whoever changes a template reads its decisions together again and writes a new review.

## Why

A template's own choices do not change one another, so asking a model about them would only cost time. Claude recommended it, and the owner accepted when asking to move ahead. Open to change.
