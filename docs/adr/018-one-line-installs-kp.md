---
status: proposed
kind: choice
date: 2026-12-25
---

# 18. One line installs and updates kp

## Decision

`get.sh`, fetched with `curl` and given to `sh`, puts kp in `~/dev/kp` or updates the copy that is in use, runs `install`, and gets uv when it is missing. It adds a line to the profile of the shell only when `kp` would not be found, or when an agent is named. Without `KP_AGENT`, kp asks the first of Claude Code, Codex and Cortex Code that is on the machine, and says which before it asks.

## Why

The owner said that kp "should be way easier to install".
