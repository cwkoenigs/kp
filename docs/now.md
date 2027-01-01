# What is decided now

Rewritten whole from docs/adr up to ADR 021 on 2027-01-01. The numbered ADRs are the record.

## Project and installation

- kp creates one project at a time, maintains its skills and guidance, and makes no model requests. It has no team wiki or cross-project decision store. (020, partly 001, partly 002)
- Install kp once per machine. Projects carry source, tests, settings, decisions, a summary, agent pointers and a local Git hook. (020, partly 004)
- Use `create`, `guidance`, `skills`, `setup` and `version`, or open the interactive menu with `kp`. (020)
- `kp setup` handles the installation and skill links. Update kp itself by pulling its repository. (013)
- Claude Code, Codex and Cortex Code share one linked copy of ds-skills. Skill metadata selects project types and requires a minimum kp version. Keep the previous copy if the update needs a newer kp. (010, 020)
- Routine skill checks are spaced at least 15 minutes apart with a two-second remote query timeout. The local push check and skill validation work offline. (010)

## Creation and guidance

- A repeated create for the same project finishes missing setup without rewriting project files. An unrelated folder is refused. (006)
- Project settings belong in `pyproject.toml`. A new project gets numbered template ADRs and an initial summary of their titles. (020, partly 005, partly 011)
- A generated project points agents to `AGENTS.md` and the shared skill. `kp guidance` shows differences and `kp guidance --restore` updates managed guidance. (020, partly 009)
- In an existing Git repository, use `kp guidance --restore` to add the rules and hook, then have the agent find undocumented decisions and build the summary. Enable the hook in each clone. (020)

## Decisions and review

- Before the last commit, ask the agent to write up the changes. Use the skill’s single ADR template and number each new decision. (020)
- A decision that is written down is accepted and holds until a later one replaces it. It is proposed only when nothing uses it yet and the person did not decide it, or when an agent's own choice would replace an older decision. (021)
- The record says under Context who chose it, and the report marks the agent's own choices. (021)
- Name replaced decisions with `Supersedes: ADR-NNN`. Say what survives. For a fully replaced record in the new format, change only the old Status word to `superseded`. (020)
- Append decisions and other user-visible changes to `docs/log.md`. Update the changelog where versions ship. (020)
- When a decision changes, the agent reads every ADR in order and rewrites this page. Later decisions prevail where they conflict. Cite surviving parts, omit fully replaced rules and separate proposals from accepted decisions. (020)
- Asking where things stand is read-only. Ask the agent to check the decisions to rebuild this page. (020)
- The local push hook refuses a page with another number than the newest ADR, one that leaves out an active or proposed decision in the new format, names a source that does not exist, tells a proposal as settled or a superseded decision as current, or is older than the last change to the records. It refuses nothing for its wording. Check each claim against its sources and look for omissions before committing. (020)
- Preserve the old generated records, marks, seals, history and trials as evidence of the earlier system. (020)

## Not confirmed yet

- Compare declared changes with the old curator's findings. The curator has been retired. (015)
- Add an adoption command that generates decisions for existing repositories. The implemented guidance command has a narrower scope. (017)
- Install and update with one line and choose a default model caller. The installer exists, but kp no longer calls a model. (018)
- Open a menu with bare `kp` and remember recent projects. The menu shipped. The original ADR remains proposed. (019)

## Not decided

- Should project generation include guidance from outside the project beyond the shared skills? (002)
