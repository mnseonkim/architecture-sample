# Architecture Sample

## Development

The backend lives in `backend/` and uses [uv](https://docs.astral.sh/uv/).

```bash
cd backend
uv sync                    # install the app and dev tools
uv run lore                # start the server on http://localhost:8000
uv run pytest              # run the tests
```

Install the git hooks once per clone, from the repository root:

```bash
uv run --project backend pre-commit install
```

On each commit the hooks run `ruff check --fix` and `ruff format` on staged
Python files under `backend/`, using the ruff version locked in
`backend/uv.lock`. If a hook changes a file, the commit stops: review the
change, `git add` it, and commit again.
