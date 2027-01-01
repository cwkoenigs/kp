# kp

`kp` creates a Python project and keeps its agent instructions and skills up to date. It writes the first decision records in `docs/adr/` and a summary in `docs/now.md`. After that, ask your agent to **“write up my changes”**. It updates the decisions, log and summary using the [kp skill](https://github.com/cwkoenigs/ds-skills/blob/main/skills/kp/SKILL.md). No kp 5 command calls a model.

## Install or update

You need Git and Python 3.9 or later to run kp. For a first commit, Git needs your name and email. To use the skill, install Claude Code, Codex or Cortex Code.

```sh
curl -fsSL https://raw.githubusercontent.com/cwkoenigs/kp/main/get.sh | sh
```

The installer uses `~/dev/kp` by default, links `~/.local/bin/kp` to that checkout, links skills for detected agents and tries to install `uv` if missing. It may add a PATH entry to your shell profile. Open a new terminal if prompted.

```sh
kp version
kp skills
```

Look for `kp 5` and the `kp` skill. Run `kp` to open the menu. Already have a project? See [Use kp in an existing repository](#use-kp-in-an-existing-repository).

Rerun the installer to update kp or use the pull command printed by `kp version`. From a checkout, `./install` sets up the links without editing your profile. Keep the checkout in place.

## Start a project

Run `kp` in a terminal and choose **New project**, or try the CLI example below. Choose a new directory with a name starting with a lowercase letter. Use lowercase letters, digits and single hyphens.

```sh
kp create ~/dev/my-tool --type python-cli --dry-run
kp create ~/dev/my-tool --type python-cli
cd ~/dev/my-tool
uv run pytest -q
uv run my-tool hello --name Team
```

The last command prints `Hello, Team.` Omit `--type` to choose interactively from `base`, `analysis`, `ml`, `python-cli`, `python-package` and `streamlit-app`.

By default, kp writes the files, runs `uv sync`, initializes Git on `main`, enables the pre-push hook and makes the first commit. Creation is local. To publish from the menu, supply the address of an empty GitHub or GitLab repository when prompted.

| Creation option | Effect |
| --- | --- |
| `--dry-run` | Preview the project files or missing setup steps without writing the project. |
| `--python 3.12` | Choose the project's Python minor version. The default is 3.12. |
| `--no-install` | Skip `uv sync`. |
| `--no-git` | Skip Git initialization, hook activation and the first commit. The hook file is still generated. |

If a step fails, fix the cause and repeat the command. For the same name, type and Python version, kp completes missing environment or Git steps without regenerating source files. Check `git status` afterward. If the initial commit succeeded before the environment was ready, you may need to commit `uv.lock` separately.

## Use kp in an existing repository

At the repository root, run `kp` and choose **Use kp here**, or run this command directly.

```sh
kp guidance --restore
```

Read the output. In a repository created another way, kp appends its rules to `AGENTS.md` and adds `.github/copilot-instructions.md` and `.githooks/pre-push` where missing. It preserves existing nonempty, unmarked Copilot and hook files. It normally enables `.githooks` in this clone. It creates no ADR, summary, environment or commit.

Selecting a repository under **Another project → Not using kp yet** also runs restore. For a first write-up, tell your agent **“Set up this repo.”** It looks for undocumented choices in the files and history, cites its evidence, writes up to twelve ADRs, adds one log entry for the batch and summarizes the decisions. Review any proposals. If the ADRs are already complete and only the summary needs rebuilding, ask the agent to **“check the decisions.”**

### Upgrading an older project

Update kp and run `kp skills --now`. Existing projects need the revision 7 rules to get the stronger push check. Use `kp guidance` to review differences before `kp guidance --restore`. Restore manages only its marked section of `AGENTS.md`, but can replace the entire Copilot file and hook in a kp-created project. Save customizations first.

Check custom hooks for calls to the retired `kp curate` command. Locate any ADRs outside `docs/adr/` before rebuilding the summary. Preserve the original decisions. Review any cleanup of legacy `docs/now/` records, `docs/history.md` or generated marks separately.

### Enabling the hook in another clone

Git doesn't copy local configuration. Inspect `git config --get core.hooksPath` and the hook file. If the project uses the supplied hook and has no competing hooks, enable it once per clone.

```sh
git config --local core.hooksPath .githooks
```

If another hook directory is in use, integrate the check there. A clean `kp guidance` result alone doesn't prove the hook runs.

## Write up a change

The project rules tell your agent to write up changes before the last commit. You can also ask **“write up my changes”**. The [kp skill](https://github.com/cwkoenigs/ds-skills/blob/main/skills/kp/SKILL.md) handles the full write-up.

1. Review the commits, diffs and new files since the last update to `docs/now.md`. Include decisions from the conversation and skip anything already recorded.
2. Identify lasting choices someone needs to know to work here. A visible feature can need just a log entry. Choosing how to store its data can warrant an architecture decision record (ADR).
3. Add one file per decision, using the next free number, such as `docs/adr/008-test-folder.md`. Follow the skill's ADR template. The status is `accepted`, and the decision holds until a later one replaces it. Use `proposed` when nothing uses it yet and nobody decided it, or when an agent's own choice would replace an older decision. Say under Context who chose it. Name any replaced decision with `Supersedes: ADR-004`, explain what survives and change only the old status if it is fully superseded.
4. Append a line to `docs/log.md` for each new ADR and other user-visible change. Projects with a changelog or version tags also get an entry under `[Unreleased]`.
5. When an ADR changes, read **all** the records in order and rewrite `docs/now.md` from scratch. Later decisions win where they conflict. Group surviving rules by topic. Keep proposals under **Not confirmed yet** and open questions under **Not decided**.
6. Check that the log and page cover every new decision. Compare each claim, exception and number to its sources. Look for omissions and proposals presented as settled. Review the diff. The report marks the agent's own choices, so that you can change one. Keep the write-up in the same commit as the work.

**“Where are we?”** and **“What is decided now?”** give read-only answers. The menu's **What holds now** displays the saved page. To rebuild it, ask the agent to **“check the decisions.”**

The `python-cli` template starts with seven ADRs. Suppose ADR 008 moves the tests to `checks/` but keeps pytest from 004. The summary would include these lines.

```markdown
Rewritten whole from docs/adr up to ADR 008 on 2026-12-31.

## Code and tests

- Run pytest in `checks/`. (008, partly 004)
```

Put the actual date and highest ADR number read, including proposals, in the opening sentence. The same skill can also draft an announcement, prepare a release or keep a note.

## When Git refuses a push

The local shell hook checks the committed tip of each ref you push. With numbered ADRs in `docs/adr/`, it checks the following.

- The opening sentence contains one `up to ADR NNN` marker matching the highest number exactly. Each ADR number is unique.
- Every accepted or proposed ADR in the current format is named as a source, in brackets at the end of a line, such as `(008, partly 004)`. A number that stands alone there has to be a real ADR. The first one cannot be superseded.
- Proposals are under `## Not confirmed yet`, for example `- Try SQLite. (009)`, and not told as settled.
- It refuses what is wrong, not how a line is worded: `(006, partly replaced by 009)` and a source written as a link both pass.
- The decisions match the version present when `docs/now.md` was last updated. An edit to an earlier decision can leave the number unchanged and still make the page stale.

Ask your agent to **“check the decisions”** and rewrite the page. Check `git diff -- docs/now.md` and `git status --short`, commit the reviewed page and retry. If a source edit left every conclusion unchanged, update the opening review date or include the time after checking the page. An uncommitted edit won't help.

The hook runs without kp, a network connection or a model. It skips deletions and tips without matching ADRs. **Check the meaning of each claim against the cited text.** An existing citation can still be wrong.

## Command reference

| Command | Use |
| --- | --- |
| `kp` | Open the menu in an interactive terminal. In a project it begins with what fits now, such as **Write up my changes**, and Enter starts your agent with that request. Otherwise print help. |
| `kp create PROJECT --type TYPE` | Create a project. See `kp create --help` for options. |
| `kp guidance [PROJECT]` | Show missing or changed guidance in a kp project. Add `--restore` to write the managed parts. |
| `kp skills [PROJECT]` | List applicable skills, their paths, when to use them and the installed revision. Generated projects ask agents to run this first. |
| `kp skills --now` | Check for an update immediately. |
| `kp setup` | Repair links and fetch skills, including after installing another agent. |
| `kp setup --uninstall` | Remove kp's links, managed skills copy and recent-project list. Projects and the checkout stay. |
| `kp version` | Show the program version and how to update this checkout. |

After setup, `create`, `guidance` and `skills` normally check [ds-skills](https://github.com/cwkoenigs/ds-skills) at most once every 15 minutes. A failed fetch or incompatible update leaves the previous copy in use. The current skill requires kp 5. Review changes to the skills repository because its instructions reach every linked agent.

## Move it to your own Git server

Create empty repositories for kp and ds-skills on your server and clone both. Optionally do the same for `ideas`. This script asks for those folders, copies tracked files without upstream history, rewrites addresses, **commits and pushes** to your repositories and installs your copy of kp.

```sh
new=$(mktemp -d) && git clone -q https://github.com/cwkoenigs/kp.git "$new/kp" && "$new/kp/take-over"
```

Later, use this to merge upstream kp changes with your own commits and push the result.

```sh
new=$(mktemp -d) && git clone -q https://github.com/cwkoenigs/kp.git "$new/kp" && "$new/kp/take-over" --update
```

## Platform and network

The project's documented test platform is macOS 27 on Apple silicon. The [handoff](HANDOFF.md#evidence-for-kp-5) explains how the Linux test copied the package cache. Older macOS and Intel Macs remain unverified. Windows is unsupported.

Installation and skill updates need access to their Git sources. The installer can fetch uv from Astral. Project setup can download Python and packages through uv. For a managed network, kp passes through `UV_DEFAULT_INDEX`, `UV_PYTHON_INSTALL_MIRROR` and `UV_SYSTEM_CERTS=true`. Verify these settings on your network.

Working on kp itself? Start with the [maintainer handoff](HANDOFF.md). Read the [current decisions](docs/now.md) and [ADR 020](docs/adr/020-the-agent-maintains-the-decision-summary.md) for the change from the earlier system.
