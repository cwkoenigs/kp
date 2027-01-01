# Maintaining kp 5

**kp creates the project. The agent in the user's session maintains its decisions.** The CLI sets up skills and guidance, writes the initial ADRs and summary, and installs a local Git check. No command asks a model. The [kp skill](https://github.com/cwkoenigs/ds-skills/blob/main/skills/kp/SKILL.md) tells the agent how to update the summary.

Read [what holds now](docs/now.md), [AGENTS.md](AGENTS.md) and [ADR 020](docs/adr/020-the-agent-maintains-the-decision-summary.md). The new ADR records the shift to kp 5. Earlier decisions stay intact, including proposals 015, 017, 018 and 019. Use the [README](README.md) for day-to-day commands.

## What merged

| Merged | Change |
| --- | --- |
| 2026-12-29 · [kp #10](https://github.com/cwkoenigs/kp/pull/10) · `bf23651` | Set `VERSION = 5` and rules `REVISION = 4`. Removed `curate`, `adopt`, `changes`, `settings`, the curation engine and template `review.json` files. kp no longer writes marks, seals, JSON records or a history page. |
| 2026-12-29 · [ds-skills #4](https://github.com/cwkoenigs/ds-skills/pull/4) · `6933714` | The single project skill requires `needs-kp: "5"`. The agent rereads every ADR and replaces the summary. An older kp keeps its previous compatible skills copy and reports why. |
| 2026-12-30 · [kp #11](https://github.com/cwkoenigs/kp/pull/11) and [ds-skills #5](https://github.com/cwkoenigs/ds-skills/pull/5) | Added support for existing repositories through `kp guidance --restore`, then the skill's **Now** step. |
| 2026-12-30 · [kp #12–16](https://github.com/cwkoenigs/kp/compare/cde560a2b38452b7d063684ecac50225f90fbae7...fcc61d82585fd324eb06ee2e6d1c138769a00523) | Shorter restore and skills output, discovery of other repositories, more flexible menu search and improved editor detection. |
| 2026-12-31 · [kp #18](https://github.com/cwkoenigs/kp/pull/18) · `9f8cf48` | Set rules `REVISION = 5`. New projects use ADR headings and point agents to the full write-up before the last commit. `kp skills` again shows each file and when to use it. |
| 2026-12-31 · [ds-skills #6](https://github.com/cwkoenigs/ds-skills/pull/6) · `70c9e9b` | Combined decisions, log, changelog and summary in one write-up. Replaced the separate choice and architecture forms with one inline template. Status questions are read-only. |
| 2026-12-31 · [kp #20](https://github.com/cwkoenigs/kp/pull/20) and [ds-skills #7](https://github.com/cwkoenigs/ds-skills/pull/7) | Set rules `REVISION = 6`. The menu of a project begins with what fits it as it stands, and starts the agent with that request. The skill has a Suggest part for somebody who does not know what to ask. The installer and `kp create` end with: type kp. |

**This revision keeps kp 5 and raises the project rules to 7.** The stronger hook and agent review instructions reach existing projects through `kp guidance --restore`. Inspect `kp guidance` first and preserve custom hooks.

## Where to change behavior

| Entry point | Responsibility |
| --- | --- |
| [main](main) → [command.py](src/kp/command.py) | Dispatch `create`, `guidance`, `skills`, `setup` and `version`. With no arguments, open the [menu](src/kp/menu/) on an interactive terminal or print help. Unknown commands return 2. |
| [create/command.py](src/kp/create/command.py) | Write files, then attempt uv and Git setup. On a repeat, check the name, type and Python version in `pyproject.toml` and finish missing setup. The first commit stages all files. |
| [generate/render.py](src/kp/generate/render.py) | Layer [templates](src/kp/generate/templates/) over `base`. `numbered()` turns their ordered `decisions/` files into plain ADRs and builds the **First choices** page from titles, highest number and date. |
| [setup/guidance.py](src/kp/setup/guidance.py) and [rules](src/kp/generate/rules/) | Compare or restore the marked `AGENTS.md` block, Copilot pointer and hook. Only creation writes `CLAUDE.md`. Plain `kp guidance` returns 0 for a match, 1 for differences and 2 if it cannot compare. |
| [get.sh](get.sh), [install](install) and [setup/](src/kp/setup/) | `get.sh` bootstraps the checkout and uv. `./install` and `kp setup` link the command and skills. `kp version` shows how to update the checkout. |
| [menu/command.py](src/kp/menu/command.py) and [model.py](src/kp/model.py) | The menu uses agent names and `KP_AGENT` preference, starts the agent with the request that was chosen, or with none, and displays the saved summary. The old `ask()` helper still exists but no live command calls it. |

Use Python 3.9+ and the standard library for kp itself. Keep the dependency direction `create` → `generate`. Return 0 for success, 1 for a negative result and 2 for an error or indeterminate result. Test repeat runs.

### Two independent version numbers

- Raise [VERSION](src/kp/__init__.py) when a skill can depend on new behavior. Merge kp first, then raise the skill's `needs-kp` in ds-skills. Its `project-types` is `all`. The local [kp-from-scratch](skills/kp-from-scratch/SKILL.md) skill tests kp itself.
- Raise [REVISION](src/kp/generate/rules/__init__.py) when the instructions or hook carried by projects change. Update the expected fingerprint in `Rules.test_a_change_to_what_a_project_carries_gets_a_new_number`. Older kp refuses to restore over newer marked rules.

After setup, `create`, `guidance` and `skills` can refresh skills every 15 minutes, even on `create --dry-run`. The query times out after two seconds and the fetch after 20 seconds. `kp skills --now` skips the wait. Use `kp skills --follow` only after verifying a source change or rewritten history. `kp skills --check FOLDER` validates local skills offline.

`KP_SKILLS_FROM` overrides the source with `ADDRESS` or `ADDRESS#BRANCH`. An empty value disables updates. The machine's shared copy is under `~/.local/share/kp/skills/current`. Edited copies go to `kept/` when retired.

## Review a decision change

Use **“write up my changes”** before the last commit. The [skill at #6](https://github.com/cwkoenigs/ds-skills/blob/70c9e9b2728aac54a966a57b74f800ecf15f6f78/skills/kp/SKILL.md) defines the steps and the final report.

1. **Read the changes.** Inspect the history, diffs and new files since the last commit of `docs/now.md`. Include decisions made in the session. Look for unreviewed work before a summary-only update. Avoid duplicates in [the log](docs/log.md) and summary.
2. **Separate decisions from changes.** Keep choices people need to follow, including dropped tools or limits. Group choices made together for one reason. A feature request alone goes in the log. Skip routine maintenance.
3. **Write the record.** Use `docs/adr/NNN-short-title.md` with a declarative `# ADR-NNN: …` title, then Status, Date, Context, Options considered, Decision, Consequences, Validation and Review date. Use `accepted`: a written decision holds until a later one replaces it. Use `proposed` when nothing uses it yet and the person did not decide it, or when the agent's own choice would replace an older decision. Say under Context who chose it. If the reason is unknown, write “The reason was not recorded.” Include `Supersedes: ADR-NNN` under Status for any replacement. Explain surviving parts. For a full replacement, change just the old Status word to `superseded`. Preserve the earlier evidence.
4. **Log the work.** Append one line per ADR and other user-visible change to `docs/log.md`, newest last. When there are version tags or a changelog, update `CHANGELOG.md` under `[Unreleased]` too.
5. **Refresh the summary when an ADR changes.** Read every ADR in full, oldest first. Rewrite the page from scratch. Later decisions win where they conflict. Put `up to ADR NNN` with the highest number in the opening sentence. Group current decisions by topic, one bullet each, with limits and sources such as `(012, partly 004)`. Omit fully superseded rules. Separate **Not confirmed yet** and **Not decided**.
6. **Review and report.** Check that new decisions appear in both log and summary. Compare each claim with the cited text, including conditions, units and exceptions. Account for omissions. Check that proposals haven't displaced accepted rules, a risk raised in the [skill review](https://github.com/cwkoenigs/ds-skills/pull/4#discussion_r5086445577). Show the results, mark the agent's own choices and ask for confirmation only on proposals. On approval change the status and page. Commit with the work or on request. Push only when asked.

For a first write-up in an existing repository, run `kp guidance --restore` and have the agent follow **Set up**. It looks for evidence of up to seven core decisions and five costly rules, then uses one log line for the batch. **Where are we** reads the summary, optional status page, log tail and Git status without writing. **Check the decisions** or a refused push triggers step 5.

Save announcements in `docs/communications/` without sending. Get approval before writing a note in `docs/notes/`. The person chooses the release version. Tag only on request.

### What the hook checks

[pre-push](src/kp/generate/rules/pre-push) checks the committed tip of each pushed ref. A corrected tip can follow a stale intermediate commit. The hook reads Git objects directly, skips deletions, non-commit tags and tips with no numbered decisions, and requires no installed kp or model.

1. List direct `docs/adr/<digits>-<title>.md` blobs by object ID, including names Git quotes. Reject repeated numbers. Alternate layouts like `doc/adr/` and `docs/decisions/` are outside this check.
2. Require a single opening `up to ADR NNN` matching the highest number exactly. Read the sources in the last brackets of each line, the main one first. A number that stands alone has to be a real ADR; one among other words counts when it is. Require coverage of every accepted or proposed record in the current `# ADR-NNN: …` form. Legacy records can be replaced without a status change, so review their coverage manually. Reject a superseded record as the main source, and a proposal as the main source of a settled line. Lines under **Not decided** can cite any record or none. A line without a source, or with other words, is no reason to refuse. The hook also reads legacy front matter and **Only proposed** sections with leading numbers.
3. Compare the `docs/adr` tree at the last commit that changed `docs/now.md` with the tree at the tip. This catches older edits, removals and renames even if the highest number stays unchanged. The comparison covers the entire directory, including other files. It relies on available Git history.

For a refusal on the current branch, inspect `git ls-tree --name-only HEAD docs/adr/` and `git show HEAD:docs/now.md`. Rebuild, review, commit and retry. If a stale page passes, check the executable bit, `git config --get core.hooksPath` and custom hooks. Restore preserves a different local hooks path. If the files already match, restore won't activate the hook in a fresh clone.

The hook cannot judge whether a claim follows from its citation or whether every omitted decision was superseded. Changing only a date can satisfy the tree comparison without a real review. A shallow checkout can hide earlier changes and `git push --no-verify` skips local checks.

## How to test

Run from the kp root before a commit. Use a terminal and a machine where uv can obtain Python and the project packages.

```sh
tests/run_all.sh
```

| Test | What it exercises |
| --- | --- |
| [test_create.py](tests/test_create.py) | Templates, rules, installation, reruns, environments, Git, stale or missing pages and existing repositories. `Real` installs each type, runs pytest and checks its example. |
| [test_get.py](tests/test_get.py) and [test_skills.py](tests/test_skills.py) | Installer, local links, skill updates, compatibility and fallback in temporary homes. |
| [test_take_over.py](tests/test_take_over.py) | Moving to another Git server and updating, using local repositories. The copy script rewrites the README install line and removes the section headed “Move it to your own Git server”. Keep that heading and a following level-two heading. |
| [test_menu.py](tests/test_menu.py) | Drawing, search, project discovery, editors and interaction through a pseudo-terminal. |
| [test_from_scratch.py](skills/kp-from-scratch/tests/test_from_scratch.py) | Checks the clean run and deliberately broken cases against a clone of the last commit. Uncommitted changes are absent from this part of the suite. |

After committing a change to installation, creation, a template or the hook, run the clean check again. Add `--cold` for an empty package cache, or `--space DIR` to retain the log in a fresh directory.

```sh
python3 skills/kp-from-scratch/scripts/from_scratch.py
```

`REPEATABLE` means both passes succeeded without changes on the second pass or calls to the model stand-ins. Exit 1 reports a wrong result or a difference. Exit 2 means a step failed and proves nothing. The test first tries a marker-only edit and expects refusal. It then cites the new decision and the part of the older decision that survives. This tests the hook, not an agent's reasoning.

With sibling checkouts, also check the [companion tests](https://github.com/cwkoenigs/ds-skills/blob/main/tests/test_skills.py) against this executable.

```sh
./main skills --check ../ds-skills/skills
KP="$PWD/main" python3 ../ds-skills/tests/test_skills.py
```

## Evidence for kp 5

**Tests at merge time.** PR #10 reported all six types repeatable, zero model requests, nine clean-check tests passing, and successful creation, installer, transfer, skills and menu drawing tests. Its terminal tests could not run in that session. The ds-skills #4 suite passed against kp #10.

**Baseline check on 2026-12-31.** Before #18 and the new hook, Linux tests of [kp `fcc61d8`](https://github.com/cwkoenigs/kp/tree/fcc61d82585fd324eb06ee2e6d1c138769a00523) with [ds-skills `99a1eef`](https://github.com/cwkoenigs/ds-skills/tree/99a1eef9f6b7d8ae82ccbac034b5621db2320247) passed for all six generated projects, the menu including terminal cases, and the companion skill. Local pushes confirmed that a stale tip fails and a corrected tip passes even with a stale intermediate commit. The clean run was repeatable for six of six types with zero calls to the stand-ins. It used GNU `cp -R --reflink=auto` in place of macOS `cp -Rc` to copy the uv cache. Without that adjustment, the isolated run couldn't reach the package index.

**Later trials.** [ds-skills #6](https://github.com/cwkoenigs/ds-skills/pull/6) reports trials on copies with Claude and Codex. Both found the same three decisions in the new-project exercise. They found different numbers of undocumented decisions in existing projects. The repeated setup left files unchanged. Cortex Code was unavailable. Those runs predate the revision 7 hook.

**The hook against real pages.** On 2026-12-31 the hook as first written for this revision refused every push on macOS: its awk takes no `/` in a character class and no line break in `-v`. The tests had run on Linux. With that repaired it still refused 13 of 36 pages that Claude and Codex had written in trials, and the pages of `oinkr` and `ringneck-pork`, all for their wording. It now accepts all 38, and the tests hold both the wordings that have to pass and the errors that have to be refused.

**Why the design changed.** kp #10 and ds-skills #4 describe one `ringneck-pork` trial with 60 ADRs. The session agent's full reread took one request, $1.26 and under two minutes. The previous curator took 56 requests, $9.70 and 12.5 minutes. PR #10 reports that the reread corrected both errors reviewers had found in the curator's text. These results describe one run. Costs and accuracy can vary.

## Historical evidence before kp 5

Keep [docs/now/](docs/now/), [docs/history.md](docs/history.md), old marked blocks, [trial reports](docs/trials/) and [recorded answers](docs/trials/answers/) as evidence. kp 5 doesn't maintain them. Earlier reports call kp `core`. Older test names in [what got through](docs/what-got-through.md) can refer to code removed in #10.

| 2026-12-23 evidence | Scope and result |
| --- | --- |
| [Trip-split](docs/trials/2026-12-23-trip-split.md) | Three fresh subagents in one real Claude Code session followed a partial decision change in a throwaway CLI project. The old push check refused and then accepted a local push. No independent terminal sessions or other agents were tested. |
| [Long decisions](docs/trials/2026-12-23-long-decisions.md) | **Failed.** Twenty synthetic architecture decisions yielded 25/25 changes found but five false alarms against a limit of one. The key stayed fixed despite disputed cases. |
| [One line first](docs/trials/2026-12-23-one-line.md) | **Passed its own threshold.** In 60 examples it lost no previously detected changes and added one false alarm. It cost $1.43 versus $1.34 for recorded full texts. Larger-list savings were projections. This was a two-step screening experiment. |
| [Earlier handoff](https://github.com/cwkoenigs/kp/blob/bf236518fb19b574329166c7b9f2ddf697479ddc/HANDOFF.md) | Reports 19 Claude requests costing $0.82 for the 15 accepted project ADRs, corrections to 011 and 013 and a review of five marks. It also reports 443 predecessor requests reconstructed byte for byte and scored with recorded answers (162/165 changes detected, 4/278 false alarms), plus a separate 565-decision comparison with no differences. The comparison is no longer in this tree. |

The earlier handoff also records cache pricing observations, simulated refusals and one real Cortex refusal. Those trials did not validate the old curator with real Codex or Cortex. Never call a real model in tests or edit recorded answers to improve a result.

## Open work and boundaries

- Extend the regression tests when something slips through and record the case in [docs/what-got-through.md](docs/what-got-through.md). Check new skill examples against an installed hook before changing the summary format.
- Test the full workflow on the intended work network and with each target agent. Local shell checks can't establish that the agent understood a long or conflicting history.
- Keep scope to one project. The former ds-preview Snowflake deployment, promotion, history, saved runs and generators are outside kp. Generators for existing projects remain an open question for the owner.

**If the name changes**, uninstall the old links first. `NAME` follows the package folder, but audit the imports in `main`, `install`, `create` and tests, literal menu and guidance strings, bootstrap scripts, both skill repositories and documentation. Plan migration for existing `[tool.kp]` entries, rule markers, links, cache paths and hooks. Preserve historical names in the evidence.
