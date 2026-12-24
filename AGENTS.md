# Video Puzzle Catalog

## Discovery

- Rank by viewer interest. Explain the question and the payoff. Familiar and unusual ideas both qualify. Keep coverage separate from interest.
- This project owns Puzzle Desk. Read the README before editing it. Keep the live Desk database separate from local research data.

- At the start of each idea sweep, search this catalog and the existing `yt-edit-library` checkout. Use the library for idea leads, creator references, and prior coverage.
- Search the library with `uv run --directory "$HOME/Github/yt-edit-library" --locked python -m editing_library find 'search terms'`. If T3 lists the library at a different path, use that path.
- Explore before you pick finalists. For a typical sweep of five ideas, aim to review 12–15 leads from at least three independent sources. Mix sources such as math circle or contest archives, journals or puzzle books, interactive demonstrations, and original puzzle posts. Follow credits and references to earlier versions. Use the requested topic to guide the search.
- Verify each finalist against the original statement and solution. Check the proposed demo with a small example, proof, or replay. Rank by story. Look for a character with a goal, a visible setback, and a reveal that resolves the story.
- Search YouTube and a web index for each finalist. Check Shorts and full videos. Search in English and Spanish by source title and author, what the solver does, and the key move or result. Try aliases and changes to the props, numbers, or story. Follow promising videos to the creator's related uploads and the sources they cite.
- Check the description, transcript, or relevant video segment for each plausible match. Treat a video with the same central reveal as direct coverage even if it uses different props or numbers. Record close variants that share the setup or method and have a different payoff. One low-view match can still qualify. Keep story rank, editorial status, and YouTube coverage separate.
- Save the source trails, leads considered, reasons for passing on them, and the queries, dates, links, and displayed view counts for matching videos. Run a second pass on the strongest candidates with the aim of finding earlier coverage. If a pass is limited, record the limit. Report what the searches found. Keep close variants visible when there is no confirmed direct match.
- Save local records in `data/`. Publish editorial data only when the user asks.

## Git workflow

- Run `uv run --locked python -m unittest discover -s tests -v` before integrating code.
- Commit each change and push it. Integrate verified work directly into `main`. Use a pull request only if the user explicitly asks for one.
