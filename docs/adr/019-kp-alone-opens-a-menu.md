---
status: proposed
kind: choice
date: 2026-12-26
---

# 19. kp alone opens a menu

## Decision

In a terminal, `kp` without words opens a menu. Each choice starts a command that a person could type, and shows it. Without a terminal it prints the help. The menu is made with the standard library. kp notes the folders of the projects that a person used, in `~/.local/share/kp/projects`, only to offer them again.

## Why

The owner found the command "totall bare bones", and chose a menu like the one that the earlier program had.
