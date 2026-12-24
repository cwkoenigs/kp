---
status: accepted
kind: choice
date: 2026-12-23
---

# 3. One place asks the model

## Decision

Only `src/kp/model.py` starts a model. Every other part gives it a text and gets a text back.

## Why

Agents change their command lines, and at work another agent is used than at home. Claude recommended it, and the owner accepted when asking to move ahead. Open to change.
