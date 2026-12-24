# Video Puzzle Catalog

## Start here

- Read [channel context](docs/context.md) for editorial decisions, references and project responsibilities.
- Follow the [discovery pipeline](docs/pipeline.md) for research, coverage checks, ranking and production handoffs.
- Read the [Puzzle Desk guide](README.md#puzzle-desk) before editing Desk. Live Desk is authoritative for editorial decisions. Local research and Desk databases do not sync automatically.

## Data and permissions

- Save local records in `data/`. Publish editorial data only when the user asks.
- Preserve director ratings and notes. Selecting an idea does not authorize publication. Set up automation only on request.

## Git workflow

- Run `uv run --locked python -m unittest discover -s tests -v` before integrating code.
- Commit each change and push it. Integrate verified work directly into `main`. Use a pull request only if the user explicitly asks for one.
