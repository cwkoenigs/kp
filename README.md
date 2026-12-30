# kp

Makes a project, and keeps its rules and skills for agents up to date. It never asks a model: your agent does the rest, with the `kp` skill.

**This repository is its own example.** Its decisions are in [docs/adr](docs/adr).

## Install, or update

Paste this in a terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/cwkoenigs/kp/main/get.sh | sh
```

It puts kp in `~/dev/kp`, or uses the clone that you start it from, the command in `~/.local/bin`, and links its skills for Claude Code, Codex and Cortex Code. It gets `uv` when that is missing, and adds a line to the profile of your shell when `kp` would not be found. Nothing that it did not put there is replaced, and a second run only updates. You need Git, Python 3.9 or later (on a Mac, Apple's command line tools have both), and an agent to work with: Claude Code, Codex or Cortex Code.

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

It shows the project that you are in, and does everything below with the arrow keys or by typing a few letters: make a project or use kp in one you have, open it in your agent or editor, read what holds, put it on GitLab or GitHub, go to another project. It shows each command that it runs, so you can also type it. In a script or a pipe, `kp` prints its help.

## Start

From anywhere. The types are `base`, `analysis`, `ml`, `python-cli`, `python-package` and `streamlit-app`:

```bash
kp create ~/dev/my-tool --type python-cli
```

It makes the files, installs the packages and makes a first commit. It pushes nothing. Run it again whenever you like: it finishes what is missing and rewrites nothing.

## A project that you already have

In its Git repository, or from the `kp` menu there with **Use kp here**:

```bash
kp guidance --restore
```

It only adds kp's parts: its rules for agents at the end of `AGENTS.md`, a pointer for Copilot when there is none, and the check before a push, which it turns on in this clone. What is there stays as it is. It commits nothing and asks no model. Then ask your agent what is decided now: it reads `docs/adr/` and writes `docs/now.md`, and a push is refused until it has.

In another clone, turn the check on once: `git config core.hooksPath .githooks`. Git does not copy it.

## Build

Open the project in your agent and say what it should do. The agent reads `AGENTS.md`, which sends it to `docs/now.md` and to the `kp` skill.

```bash
cd ~/dev/my-tool && uv run pytest
```

## Decide

When something is settled, or an earlier decision changes, ask your agent to write it down. It writes a new file in `docs/adr/` with the next number and leaves the old ones as they are: a later decision wins where two disagree. The forms are in the skill: `choice` for a tool or a default, `architecture` for what would mean rethinking the project.

Then it reads every file in `docs/adr/` and writes `docs/now.md` again from nothing. Its first line says the newest decision it was written from, `up to ADR 008`. Read the diff and commit both.

## Push

`git push` as always. The check before a push compares that number with the newest file in `docs/adr/`, in each commit that goes out, and refuses while `docs/now.md` is behind. It is plain shell: no kp, no model, no network. Ask your agent to write `docs/now.md` again, commit, and push. To push all the same: `git push --no-verify`.

## More

```text
kp create ~/dev/my-tool --dry-run   list the files. Writes nothing
kp guidance                         where a project's rules for agents differ from this kp. Changes nothing
kp guidance --restore               write them anew; in a project made some other way, add them
kp skills                           what an agent can do in this project, and which version of the skills is here
kp skills --now                     look for newer skills now
kp setup                            the same as install: mend the links, fetch the skills
```

## The skills

They are in a repository of their own, `ds-skills`, and a project only points to them. Its `AGENTS.md` tells every agent to run `kp skills` first. One skill, `kp`, does the work in a project: what is decided now, what changed, the changelog, an announcement, a release, a note.

**They update themselves.** A command first asks that repository for its latest commit, at most every 15 minutes and for at most 2 seconds. When there is a newer one it switches to it and says from what to what. Without a network, or when the newer one is broken or needs a newer kp, it keeps what is there, says so in one line and goes on. The check before a push never uses the network. A copy that you edited is kept aside, in `~/.local/share/kp/skills/kept`.

**Whoever can push to that repository changes what your agents do.** When others work on it, let changes in only after a review, and forbid force pushes.

To update kp itself, run `git -C ~/dev/kp pull`, or paste the line under "Install, or update" again.

## A project that an earlier kp made

Once, in the project: `kp guidance --restore`. It replaces kp's part of `AGENTS.md`, the Copilot pointer and the check before a push. Then ask your agent to write `docs/now.md` again, and take out what curate wrote: `docs/now/`, `docs/history.md` and the marked blocks in older decisions. Commit it all.

## Where it runs, and what it needs from the network

- **Tested:** macOS 27 on Apple silicon. **Not tested:** older macOS, Intel Macs and Linux. **Windows: not tested and not supported.**
- `kp create` lets uv download Python from `releases.astral.sh` or `github.com`, and packages from `pypi.org` and `files.pythonhosted.org`. What was downloaded once is used again.
- On a network with its own package server, set `UV_DEFAULT_INDEX` to it, and `UV_PYTHON_INSTALL_MIRROR` when Python has a mirror too. Where the network checks traffic with its own certificate, set `UV_SYSTEM_CERTS=true`. kp passes these on to uv. None of them has been tried on such a network.
- kp sends nothing else anywhere.

To work on kp itself, begin with `HANDOFF.md`.
