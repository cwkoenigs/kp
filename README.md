# core (the name is not decided)

Creates a project, generates what goes in it, and curates it so it stays true.

```bash
./create ~/dev/my-tool --type python-cli    # files, uv sync, first commit, first decisions, and a check before each push
./create ~/dev/my-tool --dry-run            # list the files. Without --type it asks for one
```

```bash
./curate PROJECT              # ask the model once about each new or reworded decision, then mark and list
./curate PROJECT --dry-run    # how many requests that takes, and about what they cost. Sends nothing
./curate PROJECT --check      # what is unchecked or out of date. Exit 1 when there is something. Asks nothing
./curate PROJECT --rebuild    # after a merge: make the marks and docs/now.md again. Asks nothing
```

Curate writes `docs/now.md`, a marked block under the title of a decision that a later one changed, and one record for each decision in `docs/now/`. Commit all of it. To correct a wrong mark, edit or delete its entry in `docs/now/` and run `--rebuild`.

`CORE_AGENT` is `claude` (default, Opus at medium effort), `codex` or `cortex`. `CORE_MODEL`, `CORE_EFFORT` and `CORE_SECONDS` change the rest.

```bash
tests/run_all.sh                       # every test, with a stand-in model. Installs each type in a temporary folder
python3 tests/replay.py ~/dev/adr-now  # the same files as the program this came from, on its saved runs
```
