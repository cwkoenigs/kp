# core (the name is not decided)

Creates a project, generates what goes in it, and curates its decisions so they stay true.

## Start

Once on each Mac, in this folder. It puts the command `core` in `~/.local/bin`, and `--uninstall` takes it away:

```bash
./install
```

Then, from anywhere:

```bash
core create ~/dev/my-tool
```

It asks for the type of project, makes the files, installs the packages and makes a first commit. It pushes nothing. Run it again whenever you like: it finishes what is missing and rewrites nothing.

## Build

Open the project in your agent and say what it should do. The agent reads `AGENTS.md`, which sends it to `docs/now.md`: one line for each decision that holds.

```bash
cd ~/dev/my-tool && uv run pytest
```

## Decide

When something is settled, or an earlier decision changes, write it as a new file in `docs/adr/` with the next number, or have the agent do it. Leave the old one as it is. Then, in the project:

```bash
core curate
```

It says what asking the model costs, about two cents for each new decision, and waits for a yes. Then it marks the older decisions that changed and writes `docs/now.md`. Commit what it wrote.

## Push

`git push` as always. When a decision was not checked, the push is refused and says what to run.

## More

```bash
core create ~/dev/my-tool --dry-run   # list the files. Writes nothing
core curate --dry-run                 # how many requests, and about what they cost. Sends nothing
core curate --yes                     # without asking first, for an agent or a schedule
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
