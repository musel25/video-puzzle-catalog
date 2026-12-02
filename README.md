# Video Puzzle Catalog

A story-first catalog of math puzzles and programming challenges for videos.

## Set up a local catalog

Use Python 3.11 or later and uv. SQLite comes with Python.

```sh
uv sync --locked
uv run --locked python -m video_puzzle_catalog init
```

The default database is `data/catalog.sqlite3`. Git ignores the `data/` directory. Save private collections and their database there. Set `--db PATH` before the command to use a different database.

## Import, rank, and filter puzzles

```sh
uv run --locked python -m video_puzzle_catalog import data/collection.json
uv run --locked python -m video_puzzle_catalog list
uv run --locked python -m video_puzzle_catalog list --kind programming --coverage unchecked
uv run --locked python -m video_puzzle_catalog show example-challenge
uv run --locked python -m video_puzzle_catalog update example-challenge --rank 1 --status shortlist
```

A collection is a JSON object with an `entries` list. Each entry needs a stable `id` and a `title`. Use this example as a starting point.

```json
{
  "entries": [
    {
      "id": "example-challenge",
      "title": "An example programming challenge",
      "kind": "programming",
      "status": "inbox",
      "source": {"url": "https://example.com/example-challenge"},
      "story": {
        "opening": "The last package is still in the warehouse.",
        "goal": "Find a route that delivers it before closing time."
      }
    }
  ]
}
```

- Use `math`, `programming`, or `both` for the kind. The math and programming filters include puzzles marked `both`. Older collections without a kind import as math.
- Use `inbox`, `shortlist`, `reserve`, `excluded`, or `existing_pilot` for editorial status.
- Put the strongest story at rank 1. Consider the character's goal, the first setback, and what the viewer sees at the reveal. Ties sort by ID. Unranked records follow ranked records. Use `update ID --unrank` to remove a rank.
- Include the puzzle, solution, source credit, or other notes as fields on the entry. The catalog preserves them and displays them with `show`.
- A repeat import preserves the original puzzle record and any local edits. It adds new dated coverage evidence. Reuse the same ID and source URL. Each exact nonempty source URL belongs to one puzzle record.

## Record YouTube coverage

Coverage and editorial status are independent. A single direct match with a few hundred views can still qualify. Consider the audience reach, upload date, and how much of the puzzle the video explains.

| Coverage | Meaning |
| --- | --- |
| `unchecked` | The catalog has no recorded check. |
| `no_direct_match_found` | The search revealed no direct match in the results reviewed. |
| `close_variant_found` | A video covers a related version. |
| `direct_match_found` | A video covers the same puzzle or the same central reveal. |

Add a `screening` object to an imported entry and set `checked_on` on its collection. You can also record a later check for an existing ID.

```sh
uv run --locked python -m video_puzzle_catalog record-coverage example-challenge data/check.json --checked-on 2026-12-01
uv run --locked python -m video_puzzle_catalog list --coverage direct_match_found --json
```

`data/check.json` takes the same fields as `screening`. For example:

```json
{
  "status": "direct_match_found",
  "reach_assessment": "low_reach",
  "queries": [{"query": "example programming challenge"}],
  "videos": [
    {
      "url": "https://www.youtube.com/watch?v=example",
      "relation": "same_puzzle",
      "views_displayed": "400",
      "views_checked_on": "2026-12-01"
    }
  ]
}
```

The newest dated check sets the coverage shown by `list`. Use `show` to see the history. A retry with the same puzzle, date, and evidence adds no duplicate. The command accepts distinct evidence on the same date and lists the most recently recorded check first for that date.

## Interface for future sweeps

Follow the [discovery rules](AGENTS.md) for each sweep. Start with this catalog and the shared editing library.

Use `list --json` to read candidate IDs, coverage, and the last check date. Import discoveries with stable IDs and a source URL. Append the search results for each known puzzle with `record-coverage`. This makes a sweep retryable and keeps editorial decisions in place.

## Run the checks

```sh
uv run --locked python -m unittest discover -s tests -v
```
