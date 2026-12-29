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

Each decision is a file in `docs/adr/`, numbered; a later one wins where they disagree. Ask your agent what is decided now:
with the `{{command}}` skill it reads them all and writes `docs/now.md` again, whole.
`AGENTS.md` has the rules for any agent, and `{{command}} skills` lists what it can do here.

`.githooks/pre-push` refuses a push while `docs/now.md` is behind `docs/adr/`. In a new clone, turn it on once:

```sh
git config core.hooksPath .githooks
```
