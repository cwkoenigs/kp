# kp

Creates a project, generates what goes in it, and curates its decisions so they stay true.

**This repository is its own example.** Its decisions are in [docs/adr](docs/adr), what holds today is in [docs/now.md](docs/now.md), and every decision so far is in [docs/history.md](docs/history.md). kp wrote the last two.

## Install, or update

Paste this in a terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/cwkoenigs/kp/main/get.sh | sh
```

It puts kp in `~/dev/kp`, or uses the clone that you start it from, the command in `~/.local/bin`, and links its skills for Claude Code, Codex and Cortex Code. It gets `uv` when that is missing, and adds a line to the profile of your shell when `kp` would not be found. Nothing that it did not put there is replaced, and a second run only updates. You need Git, Python 3.9 or later (on a Mac, Apple's command line tools have both), and one signed-in program that asks a model: Claude Code, Codex or Cortex Code.

Where that address cannot be reached: clone this repository, or `kp.bundle`, to `~/dev/kp`, and run `~/dev/kp/install`. `~/dev/kp/install --uninstall` takes the command and its skills away.

## Move it to your own Git server

Make an empty repository for kp and one for ds-skills on your server, and clone each to a folder, as you would for any project. Then paste this:

```bash
new=$(mktemp -d) && git clone -q https://github.com/cwkoenigs/kp.git "$new/kp" && "$new/kp/take-over"
```

It asks for those folders and reads the addresses from them. It copies the files in without their history, replaces the old addresses by yours, commits, pushes, and installs the kp in your folder. `ideas` can go along or be left out.

Later, this brings what is new here into your kp. Your own commits stay:

```bash
new=$(mktemp -d) && git clone -q https://github.com/cwkoenigs/kp.git "$new/kp" && "$new/kp/take-over" --update
```

## The menu

```bash
kp
```

It shows the project that you are in and how it stands, and does everything below with the arrow keys or by typing a few letters: make a project and put it on GitLab, open one in your agent, read what holds, check decisions, go to another project. It shows each command that it runs, so you can also type it. In a script or a pipe, `kp` prints its help.

## Choose who answers

kp asks the first of Claude Code, Codex and Cortex Code that is on your machine, and says which before it asks. To always ask the same one, name it when you install, or put `export KP_AGENT=cortex` in the profile of your shell:

```bash
curl -fsSL https://raw.githubusercontent.com/cwkoenigs/kp/main/get.sh | KP_AGENT=cortex sh
```

`KP_MODEL`, `KP_EFFORT` and `KP_SECONDS` change the model, how hard it thinks and how long it may take.

Curate asks without a person in between: `claude -p`, `codex exec` or `cortex exec`. An account can refuse that. Then curate says so and what to do, checks nothing, and ends with 2.

## Start

From anywhere. The types are `base`, `analysis`, `ml`, `python-cli`, `python-package` and `streamlit-app`:

```bash
kp create ~/dev/my-tool --type python-cli
```

It makes the files, installs the packages and makes a first commit. It pushes nothing. Run it again whenever you like: it finishes what is missing and rewrites nothing.

## A project that you already have

In its top folder:

```bash
kp adopt
```

It only adds: the rules for agents at the end of `AGENTS.md`, a pointer in `CLAUDE.md` and for Copilot, a first decision in `docs/adr/`, `docs/now.md`, and the check before a push. What is there stays as it is, your own hooks too. `kp adopt --dry-run` lists the files and writes nothing. It commits nothing and asks no model. Decisions that are there already are used, and `kp curate` then says what checking them costs.

To write down what was decided before, ask your agent with the words that `kp adopt` prints. Read what it wrote, set the ones that you agree with to `accepted`, and run `kp curate`.

In another clone, run `kp adopt` once more: Git does not copy the check before a push.

## Build

Open the project in your agent and say what it should do. The agent reads `AGENTS.md`, which sends it to `docs/now.md`: one line for each decision that holds.

```bash
cd ~/dev/my-tool && uv run pytest
```

## Decide

When something is settled, or an earlier decision changes, write it as a new file in `docs/adr/` with the next number, or have the agent do it. Leave the old one as it is. A short one is enough:

```bash
cat > ~/dev/my-tool/docs/adr/008-tests-use-unittest.md <<'END'
---
status: accepted
kind: choice
date: 2026-12-23
---

# 8. Tests use unittest

## Decision

Tests run with unittest from the standard library.

## Why

The project then needs no test package.
END
```

There are two kinds. Ask: **would undoing this mean rethinking the project?**

| | `kind: choice` | `kind: architecture` |
|---|---|---|
| For | a tool, a default, a name | what the project believes, how it is built, what is hard to undo |
| Has | the decision in a sentence or as settings, and one line of why | context, options considered, decision, consequences, as long as it needs |
| Example here | [003](docs/adr/003-one-place-asks-the-model.md) | [010](docs/adr/010-kp-keeps-the-skills-up-to-date.md) |

The forms for both are in `ds-skills`, and the skill `kp-changes` uses them. The model reads the whole text of either, so a longer one costs a little more. `kind` and `date` cost nothing to add later. A decision without a kind stays valid, and `docs/now.md` says how many there are.

A choice can also be data, without a sentence: names and values under `sets:`.

```yaml
---
status: accepted
kind: choice
date: 2026-12-23
sets:
  tables: pandas
  charts: matplotlib
---
```

Below it come the title and `## Why`. When a later decision sets `tables: polars`, kp marks the older one for that name alone, and `charts` still holds. That needs no model; the model still looks for clashes that no name shows. `kp settings` lists the names in use, so that nobody calls the same thing `dataframes`. Names are flat and in lower case.

When you know that a decision changes an older one, say so at its top: `changes: [6]`. It is a help and no proof: kp checks as always, makes the marks from what the check found, and says in `docs/now.md` when the two differ. `docs/history.md` shows for each decision what it changed and what changed it.

Then, in the project:

```bash
kp curate
```

It says what asking the model takes, with Claude about two cents for each new decision, and waits for a yes. Then it marks the older decisions that changed and writes `docs/now.md`, with what holds today, and `docs/history.md`, with every decision so far. Commit what it wrote.

## Push

`git push` as always. When a decision was not checked, the push is refused and says what to run.

## More

```text
kp create ~/dev/my-tool --dry-run   list the files. Writes nothing
kp adopt --dry-run                  what it would add to a project that exists already. Writes nothing
kp curate --dry-run                 how many requests, and about what they cost. Sends nothing
kp curate --yes                     without asking first, for an agent or a schedule
kp curate --check                   what is unchecked or out of date. Exit 1 when there is something. Asks nothing
kp curate --rebuild                 make the marks and docs/now.md again. Asks nothing
kp changes                          what changed in the project since the last curate that was committed. Asks nothing
kp skills                           what an agent can do in this project, and which version of the skills is here
kp skills --now                     look for newer skills now
kp guidance                         how the rules for agents in this project differ from what this kp writes
kp setup                            the same as install: mend the links, fetch the skills
kp curate --set-aside               move what somebody wrote in docs/now.md to docs/set-aside.md, and go on
```

Curate writes `docs/now.md`, `docs/history.md`, a marked block under the title of a decision that a later one changed, and one record for each decision in `docs/now/`. Commit all of it. To correct a wrong mark, edit `changes` or `line` in its record in `docs/now/` and run `--rebuild`: the page then says that a person did.

## When agents edit the files

They will, and some have no kp. Decisions in `docs/adr/` are theirs to write. The rest is noticed:

- **Written by hand in `docs/now.md`, `docs/history.md`, a marked block or a record:** `kp curate` changes nothing, shows the lines, and says where they belong. `kp curate --set-aside` keeps them in `docs/set-aside.md` and goes on.
- **A merge conflict in these files:** run `kp curate` once. It asks the model only when two decisions never met.
- **A file in `docs/adr/` that cannot be read as a decision:** it is named, and nothing is called checked until it is mended.
- **No kp on that machine:** the agent writes the decision and says that it is unchecked. The next one with kp checks it.

Each file that kp makes ends with a seal, so an edit is seen. It is no lock: somebody who makes a seal on purpose can pass off a decision as checked. Words under `## Status`, in the header of a file or in an HTML comment are not sent to the model, so nothing that matters belongs there.

A decision says its status at the top, between two lines of `---`. The older style, a section `## Status`, is read too. When a file has both and they disagree, kp stops and says so.

## The skills

They are in a repository of their own, `ds-skills`, and a project only points to them. Its `AGENTS.md` tells every agent to run `kp skills` first, which lists the skills for that type of project. In a project, ask your agent for `kp-changes`: it looks at what changed, writes down choices that nobody recorded, has them checked after your yes, and says what is true now.

**They update themselves.** A command first asks that repository for its latest commit, at most every 15 minutes and for at most 2 seconds. When there is a newer one it switches to it and says from what to what. Without a network, or when the newer one is broken or needs a newer kp, it keeps what is there, says so in one line and goes on. `kp curate --check` and the check before a push never use the network. A copy that you edited is kept aside, in `~/.local/share/kp/skills/kept`.

**Whoever can push to that repository changes what your agents do.** When others work on it, let changes in only after a review, and forbid force pushes.

To update kp itself, run `sh get.sh` in its folder, or paste the line under "Install, or update" again.

## A project that an earlier kp made

Update kp on each of your Macs first: the first version does not know seals, and the two would undo each other's `docs/now.md`. Then once, in the project:

```bash
kp guidance
```

```bash
kp guidance --restore
```

```bash
kp curate
```

The first shows which rules for agents are missing or differ. The second writes them. In `AGENTS.md` it changes only its own marked part, so take out older lines there that say the same. In the check before a push it replaces the whole file. The third adds the seals and the history, and asks no model for what was checked before. Commit it all.

## Where it runs, and what it needs from the network

- **Tested:** macOS 27 on Apple silicon. **Not tested:** older macOS, Intel Macs and Linux. **Windows: not tested and not supported.**
- `kp create` lets uv download Python from `releases.astral.sh` or `github.com`, and packages from `pypi.org` and `files.pythonhosted.org`. What was downloaded once is used again.
- On a network with its own package server, set `UV_DEFAULT_INDEX` to it, and `UV_PYTHON_INSTALL_MIRROR` when Python has a mirror too. Where the network checks traffic with its own certificate, set `UV_SYSTEM_CERTS=true`. kp passes these on to uv. None of them has been tried on such a network.
- `kp curate` needs whatever your model program needs. Nothing else goes out.

To work on kp itself, begin with `HANDOFF.md`.
