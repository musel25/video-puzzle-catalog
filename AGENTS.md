# Video Puzzle Catalog

## Discovery

- At the start of each idea sweep, search this catalog and the existing `yt-edit-library` checkout. Use the library for idea leads, creator references, and prior coverage.
- Search the library with `uv run --directory "$HOME/Github/yt-edit-library" --locked python -m editing_library find 'search terms'`. If T3 lists the library at a different path, use that path.
- Check original puzzle sources for both math and programming challenges. Search YouTube by source title and by what the solver actually does. Record the queries, date, and matching videos. Record the views shown for each match.
- Rank by story. Look for a character with a goal, a setback the viewer can see, and a reveal that resolves the story. One low-view match can still qualify. Keep editorial status and YouTube coverage separate.
- Save local records in `data/`. Publish editorial data only when the user asks.

## Git workflow

- Run `uv run --locked python -m unittest discover -s tests -v` before integrating code.
- Commit each change and push it. Integrate verified work directly into `main`. Use a pull request only if the user explicitly asks for one.
