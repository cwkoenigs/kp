# kp

Creates a project, generates what goes in it, and curates its decisions so they stay true.

## On a new Mac

You need four things. Skip what you have.

1. **Git and Python 3.9 or later.** Apple's command line tools have both:

   ```bash
   xcode-select --install
   ```

2. **uv**, which gets Python and the packages for each project, and **gh**, which signs you in to GitHub:

   ```bash
   brew install uv gh
   ```

   Without Homebrew: https://docs.astral.sh/uv/getting-started/installation/ and https://cli.github.com

3. **One program that asks a model**, signed in: Claude Code, Codex or Cortex Code.

4. **Your name for Git**, once:

   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   ```

Then get kp and install it. The repository is private, so sign in to GitHub first, with HTTPS, as somebody who may read it:

```bash
gh auth login
```

```bash
git clone https://github.com/cwkoenigs/kp.git ~/dev/kp
```

Where GitHub cannot be reached, clone the single-file copy instead: `git clone kp.bundle ~/dev/kp`.

```bash
~/dev/kp/install
```

This puts the command `kp` in `~/.local/bin` and its skills where your agents look for them. It replaces nothing that it did not put there. `install --uninstall` takes them away. If it says that `~/.local/bin` is not on your PATH, add it and open a new terminal:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
```

## Choose who answers

Claude Code is asked unless you say otherwise. For another, put one of these lines in `~/.zshrc` and open a new terminal:

```text
export KP_AGENT=codex
export KP_AGENT=cortex
```

`KP_MODEL`, `KP_EFFORT` and `KP_SECONDS` change the model, how hard it thinks and how long it may take.

Curate asks without a person in between: `claude -p`, `codex exec` or `cortex exec`. An account can refuse that. Then curate says so and what to do, checks nothing, and ends with 2.

## Start

From anywhere. The types are `base`, `analysis`, `ml`, `python-cli`, `python-package` and `streamlit-app`:

```bash
kp create ~/dev/my-tool --type python-cli
```

It makes the files, installs the packages and makes a first commit. It pushes nothing. Run it again whenever you like: it finishes what is missing and rewrites nothing.

## Build

Open the project in your agent and say what it should do. The agent reads `AGENTS.md`, which sends it to `docs/now.md`: one line for each decision that holds.

```bash
cd ~/dev/my-tool && uv run pytest
```

## Decide

When something is settled, or an earlier decision changes, write it as a new file in `docs/adr/` with the next number, or have the agent do it. Leave the old one as it is. A short one is enough:

```bash
cat > ~/dev/my-tool/docs/adr/008-tests-use-unittest.md <<'END'
# 8. Tests use unittest

## Status

accepted

## Decision

Tests run with unittest from the standard library.
END
```

Then, in the project:

```bash
kp curate
```

It says what asking the model takes, with Claude about two cents for each new decision, and waits for a yes. Then it marks the older decisions that changed and writes `docs/now.md`. Commit what it wrote.

## Push

`git push` as always. When a decision was not checked, the push is refused and says what to run.

## More

```text
kp create ~/dev/my-tool --dry-run   list the files. Writes nothing
kp curate --dry-run                 how many requests, and about what they cost. Sends nothing
kp curate --yes                     without asking first, for an agent or a schedule
kp curate --check                   what is unchecked or out of date. Exit 1 when there is something. Asks nothing
kp curate --rebuild                 make the marks and docs/now.md again. Asks nothing
kp curate --changed                 what changed in the project since the last curate that was committed. Asks nothing
kp curate --set-aside               move what somebody wrote in docs/now.md to docs/set-aside.md, and go on
```

Curate writes `docs/now.md`, a marked block under the title of a decision that a later one changed, and one record for each decision in `docs/now/`. Commit all of it. To correct a wrong mark, edit `changes` or `line` in its record in `docs/now/` and run `--rebuild`: the page then says that a person did.

## When agents edit the files

They will, and some have no kp. Decisions in `docs/adr/` are theirs to write. The rest is noticed:

- **Written by hand in `docs/now.md`, a marked block or a record:** `kp curate` changes nothing, shows the lines, and says where they belong. `kp curate --set-aside` keeps them in `docs/set-aside.md` and goes on.
- **A merge conflict in these files:** run `kp curate` once. It asks the model only when two decisions never met.
- **A file in `docs/adr/` that cannot be read as a decision:** it is named, and nothing is called checked until it is mended.
- **No kp on that machine:** the agent writes the decision and says that it is unchecked. The next one with kp checks it.

Each file that kp makes ends with a seal, so an edit is seen. It is no lock: somebody who makes a seal on purpose can pass off a decision as checked. Words under `## Status`, in the header of a file or in an HTML comment are not sent to the model, so nothing that matters belongs there.

In a project, ask your agent for `kp-changes`: it looks at what changed, writes down choices that nobody recorded, has them checked after your yes, and says what is true now.

## A project that an earlier kp made

Update kp for everybody at the same time: the first version does not know seals, and the two would undo each other's `docs/now.md`. Then once, in the project:

```bash
kp create . --guidance
```

```bash
kp curate
```

The first adds the skill and the other files for agents that are missing. It leaves yours alone, and shows what a new `AGENTS.md` and push check would say, so you or your agent can take that over. The second adds the seals and asks no model for what was checked before. Commit both.

## Where it runs, and what it needs from the network

- **Tested:** macOS 27 on Apple silicon. **Not tested:** older macOS, Intel Macs and Linux. **Windows: not tested and not supported.**
- `kp create` lets uv download Python from `releases.astral.sh` or `github.com`, and packages from `pypi.org` and `files.pythonhosted.org`. What was downloaded once is used again.
- On a network with its own package server, set `UV_DEFAULT_INDEX` to it, and `UV_PYTHON_INSTALL_MIRROR` when Python has a mirror too. Where the network checks traffic with its own certificate, set `UV_SYSTEM_CERTS=true`. kp passes these on to uv. None of them has been tried on such a network.
- `kp curate` needs whatever your model program needs. Nothing else goes out.

To work on kp itself, begin with `HANDOFF.md`.
