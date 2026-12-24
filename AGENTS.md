# Video Puzzle Catalog

## Channel direction

The math channel is about mathematical curiosity and discovery. Start with something worth watching before the viewer knows which mathematics explains it. Puzzles are one format. Keep programming challenges in scope when requested.

Use the director's three reference videos to judge ideas. Verify the details independently before treating them as factual sources.

- **Futurama and manhole covers.** An apparent cartoon mistake raises a question about which lids can fall through a hole. Compare shapes to discover constant width.
- **Geometry on Earth.** Follow a route from the North Pole to the equator, a quarter turn along it and back to the pole. Three right angles challenge what we expect from a triangle.
- **A computer without electronics.** Trace a mechanical input to its output. Show how moving parts implement logic.

For an explainer, show an observation, test an expectation and reveal why it happens. Only timed challenges need a complete opening puzzle and a guess pause. A character, goal and setback can help either story.

## Discovery

- At the start of each idea sweep, search this catalog and the existing `yt-edit-library` checkout. Use the library for idea leads, creator references, and prior coverage.
- Search the library with `uv run --directory "$HOME/Github/yt-edit-library" --locked python -m editing_library find 'search terms'`. If T3 lists the library at a different path, use that path.
- Combine creator research, original sources and connections you find yourself. Explore everyday objects, machines, experiments, history, films, illusions, paradoxes, probability, visual mathematics and interactive puzzles. Work backwards from a strange wheel to the road shape it needs, or from a checkout line to the probability of delay.
- Creator starting points include Lemnismath, Javier Gironza, Numberphile, Stand-up Maths, Veritasium, Vsauce, 3Blue1Brown, Mathologer, Steve Mould and TED-Ed. Record what attracts attention, how the demonstration works and what a Spanish-speaking audience could gain from a fresh explanation. Separate creative inspiration from evidence for a claim.
- For a typical five-idea sweep, review 12–15 leads from at least three independent sources before choosing. Consider museums, engineering demonstrations, historical records, journals, books, math circles, contests and original posts. Follow credits to earlier versions. Respect the requested topic.
- Verify each finalist against original evidence. Check claims, assumptions and credits. For puzzles, check the statement and solution. Test the proposed visual with a small example, proof, experiment or replay. Flag unresolved claims and keep them out of the verified shortlist.
- Search YouTube and a web index for each finalist. Check Shorts and full videos. Search in English and Spanish by source title and author, the observation or action, and the mechanism, key move or result. Try aliases and changes to the props, numbers, or story. Follow promising videos to the creator's related uploads and the sources they cite.
- Check the description, transcript, or relevant video segment for each plausible match. Treat a video with the same central reveal as direct coverage even if it uses different props or numbers. Record close variants that share the setup or method and have a different payoff. One low-view match can still qualify. Keep story rank, editorial status, and YouTube coverage separate.
- Save the source trails, leads considered, reasons for passing on them, and the queries, dates, links, and displayed view counts for matching videos. Run a second pass on the strongest candidates with the aim of finding earlier coverage. If a pass is limited, record the limit. Report what the searches found. Keep close variants visible when there is no confirmed direct match.
- Save local records in `data/`. Publish editorial data only when the user asks.

## Ranking and production

- Rank by viewer interest. Give the most weight to the opening question, surprise and visual demonstration, then familiar connections, clarity and feasibility. Explain why someone would stay for the reveal. Track freshness and coverage separately from story rank, director ratings and production status. Familiar ideas can win.
- Prepare a natural Latin American Spanish title and opening line, the viewer's expectation, the surprise, the mathematics, a concrete shot or demonstration, production difficulty, sources, reference videos and coverage evidence for each finalist. Explain what each reference contributes. Preserve the director's own ratings and notes.
- This project owns [Puzzle Desk](https://puzzles.musel.dev/desk/) for browsing, rating and selecting ideas. Read the [README](README.md#puzzle-desk) before editing it. Live Desk is authoritative for editorial decisions. Local research and Desk databases do not sync automatically.
- For a selected idea, pass the stable ID, question, format, opening, demonstration, evidence, references and director notes to [math-puzzles](https://github.com/musel25/t3-math-puzzles/blob/main/docs/puzzle-desk.md). That project verifies the proof and produces the video. Shared Studio hosts designs, drafts and feedback in [Explore](https://explore.musel.dev/). Keep the math workspace, thread, assets and release decisions with production. Selection grants no publishing permission.
- Use available director feedback and published results to revisit older ideas. The proposed recurring schedule is daily creator scans, weekly reviews of 20–30 leads for five finalists and monthly reassessment of coverage and performance. Check actual schedules before reporting activity. Set up automation only on request.

## Git workflow

- Run `uv run --locked python -m unittest discover -s tests -v` before integrating code.
- Commit each change and push it. Integrate verified work directly into `main`. Use a pull request only if the user explicitly asks for one.
