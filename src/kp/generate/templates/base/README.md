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

`docs/now.md` has one line for each decision that holds. After adding or changing one in `docs/adr/`, run `{{command}} curate`.
`AGENTS.md` has the rules for any agent, and `{{command}} skills` lists what it can do here, such as finding choices that nobody wrote down.

`.githooks/pre-push` checks that before a push. In a new clone, turn it on once:

```sh
git config core.hooksPath .githooks
```
