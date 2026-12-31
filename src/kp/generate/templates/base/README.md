# {{name}}

{{description}}

## Try it locally

Run these commands in the folder containing this README. If setup already
created `.venv`, you can skip `uv sync`.

```sh
uv sync
uv run pytest -q
{{example}}
```

{{expected}}

## What is decided

Each decision is a file in `docs/adr/`, and `docs/now.md` says in one page what holds now. Tell your agent "write up my changes":
with the `{{command}}` skill it writes the decisions, the log and that page. `AGENTS.md` has the rules for any agent.

Review each line against the ADRs it cites. The local `.githooks/pre-push` checks the opening number, citations and whether the committed summary is current.
If a push is refused, ask your agent to check the decisions, review the summary and commit it before retrying.

In a new clone, turn the hook on once:

```sh
git config core.hooksPath .githooks
```
