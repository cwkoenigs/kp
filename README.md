# core (the name is not decided)

Creates a project, generates what goes in it, and curates it so it stays true.

```bash
./install                             # once on each Mac: puts the command core on the PATH. --uninstall takes it away
```

```bash
core create ~/dev/my-tool             # files, uv sync, first commit, first decisions, and a check before each push
core create ~/dev/my-tool             # once more: finishes what is missing, rewrites nothing
core create ~/dev/my-tool --dry-run   # list the files. Writes nothing
```

In a project, after adding or changing a decision in `docs/adr/`:

```bash
core curate                           # say what checking the new or reworded decisions costs, and ask for a yes. Then mark and list
core curate --yes                     # the same without asking first, for an agent or a schedule
core curate --dry-run                 # how many requests that takes, and about what they cost. Sends nothing
core curate --check                   # what is unchecked or out of date. Exit 1 when there is something. Asks nothing
core curate --rebuild                 # after a merge: make the marks and docs/now.md again. Asks nothing
```

In this folder `./create` and `./curate` do the same without installing.

Curate writes `docs/now.md`, a marked block under the title of a decision that a later one changed, and one record for each decision in `docs/now/`. Commit all of it. To correct a wrong mark, edit or delete its entry in `docs/now/` and run `--rebuild`.

`CORE_AGENT` is `claude` (default, Opus at medium effort), `codex` or `cortex`. `CORE_MODEL`, `CORE_EFFORT` and `CORE_SECONDS` change the rest.

```bash
python3 skills/core-from-scratch/scripts/from_scratch.py   # everything from nothing in a clean space, twice. Says REPEATABLE, or what differed
tests/run_all.sh                       # every test, with a stand-in model. Installs each type in a temporary folder
python3 tests/replay.py ~/dev/adr-now  # the same files as the program this came from, on its saved runs
```
