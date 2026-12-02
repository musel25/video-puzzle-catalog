SCHEMA = (
    """
    CREATE TABLE puzzles (
        id TEXT PRIMARY KEY NOT NULL,
        title TEXT NOT NULL,
        kind TEXT NOT NULL CHECK (kind IN ('math', 'programming', 'both')),
        status TEXT NOT NULL CHECK (status IN ('inbox', 'shortlist', 'reserve', 'excluded', 'existing_pilot')),
        rank INTEGER CHECK (rank > 0),
        source_url TEXT UNIQUE,
        details TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE coverage_checks (
        id INTEGER PRIMARY KEY,
        puzzle_id TEXT NOT NULL REFERENCES puzzles(id),
        checked_on TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('no_direct_match_found', 'close_variant_found', 'direct_match_found')),
        reach_assessment TEXT,
        evidence TEXT NOT NULL,
        UNIQUE (puzzle_id, checked_on, evidence)
    )
    """,
    """
    CREATE INDEX coverage_latest
        ON coverage_checks (puzzle_id, checked_on DESC, id DESC)
    """,
)
