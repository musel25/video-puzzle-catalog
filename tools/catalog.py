#!/usr/bin/env python3
"""Rank math puzzle ideas, record YouTube coverage and reject duplicates.

Ported from video-puzzle-catalog (math only) with a duplicate check adapted
from the yt-edit shorts catalog. Stdlib only. The database is private and
lives in the Git-ignored `data/` folder by default.

Run from the repository root:
  uv run python tools/catalog.py init
  uv run python tools/catalog.py import data/ideation/sweep.json
  uv run python tools/catalog.py list --status shortlist
  uv run python tools/catalog.py check-dup --title "..." --puzzle "..." --reveal "..."
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from contextlib import closing, contextmanager
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = REPO_ROOT / "data" / "desk.sqlite3"

# Editorial stages first, then production stages.
STATUSES = (
    "inbox",
    "shortlist",
    "reserve",
    "excluded",
    "existing_pilot",
    "in_production",
    "review",
    "published",
)
COVERAGE_STATUSES = ("no_direct_match_found", "close_variant_found", "direct_match_found")
SCHEMA_VERSION = 1
APPLICATION_ID = 0x4D505A43  # MPZC

SCHEMA = (
    f"""
    CREATE TABLE puzzles (
        id TEXT PRIMARY KEY NOT NULL,
        title TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ({", ".join(repr(s) for s in STATUSES)})),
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

STOPWORDS = frozenset(
    """a an and are as at be by can do does for from has have how if in into is it its
    of on or that the this to was what when where which who why will with you your one
    el la los las un una y de del en que es por para con se su al lo""".split()
)


# --- Database ---------------------------------------------------------------


def check_schema(db: sqlite3.Connection) -> None:
    if db.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
        raise ValueError("The existing SQLite file does not belong to the math puzzle catalog.")
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version != SCHEMA_VERSION:
        raise ValueError(f"Unsupported catalog schema version {version}. Expected {SCHEMA_VERSION}.")


def init_catalog(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        app_id = db.execute("PRAGMA application_id").fetchone()[0]
        if version == app_id == 0:
            if db.execute("SELECT 1 FROM sqlite_schema LIMIT 1").fetchone() is not None:
                raise ValueError("The existing SQLite file contains another schema.")
            for statement in SCHEMA:
                db.execute(statement)
            db.execute(f"PRAGMA application_id = {APPLICATION_ID}")
            db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        check_schema(db)


@contextmanager
def open_catalog(path: Path):
    if not path.is_file():
        raise ValueError(f"Catalog does not exist at {path}. Run init first.")
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=rw", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        check_schema(db)
        with db:
            yield db


def json_text(value) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)


def checked_date(value) -> str:
    try:
        day = date.fromisoformat(value)
        if day.isoformat() == value:
            return value
    except (TypeError, ValueError):
        pass
    raise ValueError("Check date must be a valid YYYY-MM-DD date.")


def require_puzzle(db: sqlite3.Connection, identifier: str) -> sqlite3.Row:
    row = db.execute("SELECT * FROM puzzles WHERE id = ?", (identifier,)).fetchone()
    if row is None:
        raise ValueError(f"Unknown puzzle: {identifier}")
    return row


# --- Commands ---------------------------------------------------------------


def record_coverage(db: sqlite3.Connection, identifier: str, checked_on, evidence) -> int:
    if not isinstance(evidence, dict) or evidence.get("status") not in COVERAGE_STATUSES:
        raise ValueError(f"Invalid coverage status for {identifier}.")
    reach = evidence.get("reach_assessment")
    if reach is not None and not isinstance(reach, str):
        raise ValueError(f"Reach assessment for {identifier} must be text.")
    require_puzzle(db, identifier)
    checked_on = checked_date(checked_on)
    evidence = {key: value for key, value in evidence.items() if key != "checked_on"}
    result = db.execute(
        """
        INSERT INTO coverage_checks (puzzle_id, checked_on, status, reach_assessment, evidence)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT (puzzle_id, checked_on, evidence) DO NOTHING
        """,
        (identifier, checked_on, evidence["status"], reach, json_text(evidence)),
    )
    return result.rowcount


def import_collection(db: sqlite3.Connection, collection) -> tuple[int, int]:
    if not isinstance(collection, dict) or not isinstance(collection.get("entries"), list):
        raise ValueError("Collection must contain an entries list.")
    db.execute("BEGIN IMMEDIATE")
    inserted = checks = 0
    for entry in collection["entries"]:
        if not isinstance(entry, dict):
            raise ValueError("Each puzzle entry must be an object.")
        identifier = entry.get("id")
        title = entry.get("title")
        if not all(isinstance(value, str) and value.strip() for value in (identifier, title)):
            raise ValueError("Each puzzle entry must have an id and a title.")
        if entry.get("kind", "math") != "math":
            raise ValueError(f"Puzzle {identifier} is not a math puzzle. This catalog holds math only.")
        status = entry.get("status", "inbox")
        rank = entry.get("rank")
        if status not in STATUSES:
            raise ValueError(f"Invalid status for {identifier}.")
        if rank is not None and (type(rank) is not int or rank < 1):
            raise ValueError(f"Rank for {identifier} must be a positive integer.")
        source = entry.get("source", {})
        if not isinstance(source, dict):
            raise ValueError(f"Source for {identifier} must be an object.")
        source_url = source.get("url")
        if source_url is not None and (not isinstance(source_url, str) or not source_url.strip()):
            raise ValueError(f"Source URL for {identifier} must be text.")
        existing = db.execute("SELECT source_url FROM puzzles WHERE id = ?", (identifier,)).fetchone()
        if existing is not None and existing["source_url"] != source_url:
            raise ValueError(f"Puzzle {identifier} already has a different source.")
        if source_url is not None:
            owner = db.execute("SELECT id FROM puzzles WHERE source_url = ?", (source_url,)).fetchone()
            if owner is not None and owner["id"] != identifier:
                raise ValueError(f"Source is already cataloged as {owner['id']}.")
        details = {
            key: value
            for key, value in entry.items()
            if key not in ("id", "title", "kind", "status", "rank", "screening", "coverage_history")
        }
        result = db.execute(
            """
            INSERT INTO puzzles (id, title, status, rank, source_url, details)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (id) DO NOTHING
            """,
            (identifier, title, status, rank, source_url, json_text(details)),
        )
        inserted += result.rowcount
        if entry.get("screening") is not None:
            checks += record_coverage(db, identifier, collection.get("checked_on"), entry["screening"])
    return inserted, checks


def list_puzzles(db: sqlite3.Connection, coverage=None, status=None) -> list[dict]:
    rows = db.execute(
        """
        SELECT p.id, p.title, p.status, p.rank,
               COALESCE(c.status, 'unchecked') AS coverage,
               c.checked_on AS coverage_checked_on, c.reach_assessment
        FROM puzzles AS p
        LEFT JOIN coverage_checks AS c ON c.id = (
            SELECT id FROM coverage_checks
            WHERE puzzle_id = p.id
            ORDER BY checked_on DESC, id DESC
            LIMIT 1
        )
        WHERE (:coverage IS NULL OR COALESCE(c.status, 'unchecked') = :coverage)
          AND (:status IS NULL OR p.status = :status)
        ORDER BY p.rank IS NULL, p.rank, p.id
        """,
        {"coverage": coverage, "status": status},
    )
    return [dict(row) for row in rows]


def show_puzzle(db: sqlite3.Connection, identifier: str) -> dict:
    row = dict(require_puzzle(db, identifier))
    details = json.loads(row.pop("details"))
    row.pop("source_url")
    row["coverage_history"] = [
        json.loads(check["evidence"]) | {"checked_on": check["checked_on"]}
        for check in db.execute(
            """
            SELECT checked_on, evidence FROM coverage_checks
            WHERE puzzle_id = ?
            ORDER BY checked_on DESC, id DESC
            """,
            (identifier,),
        )
    ]
    return details | row


def update_puzzle(db: sqlite3.Connection, identifier: str, *, status=None, rank=None, unrank=False) -> None:
    result = db.execute(
        """
        UPDATE puzzles
        SET status = COALESCE(?, status),
            rank = CASE WHEN ? THEN NULL ELSE COALESCE(?, rank) END
        WHERE id = ?
        """,
        (status, unrank, rank, identifier),
    )
    if result.rowcount == 0:
        raise ValueError(f"Unknown puzzle: {identifier}")


# --- Duplicate check --------------------------------------------------------


def tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9áéíóúñü]+", text.lower())
    return {w for w in words if len(w) >= 2 and w not in STOPWORDS}


def bigrams(text: str) -> set[tuple[str, str]]:
    words = [w for w in re.findall(r"[a-z0-9áéíóúñü]+", text.lower()) if w not in STOPWORDS]
    return {(words[i], words[i + 1]) for i in range(len(words) - 1)}


def _text(value) -> str:
    return value if isinstance(value, str) else ""


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def check_duplicate(
    db: sqlite3.Connection,
    title: str,
    puzzle: str = "",
    reveal: str = "",
    source_url: str = "",
    exclude_id: str = "",
) -> list[dict]:
    """Return up to five catalog entries that look like the candidate.

    `title` is the hook, `puzzle` the setup and rule, `reveal` the key move or
    answer. A same-reveal match counts as a duplicate even with new props.
    """
    cand_title = tokenize(title)
    cand_struct = tokenize(f"{puzzle} {reveal}")
    cand_all = cand_title | cand_struct
    cand_bi = bigrams(f"{title} {puzzle} {reveal}")
    matches: list[dict] = []
    for row in db.execute("SELECT id, title, status, source_url, details FROM puzzles"):
        if exclude_id and row["id"] == exclude_id:
            continue
        details = json.loads(row["details"])
        story = details.get("story") if isinstance(details.get("story"), dict) else {}
        row_reveal = " ".join(
            _text(v) for v in (details.get("reveal"), details.get("solution"), story.get("reveal"))
        )
        row_title = tokenize(row["title"])
        row_struct = tokenize(f"{_text(details.get('puzzle'))} {row_reveal}")
        row_all = row_title | row_struct
        base = {"id": row["id"], "title": row["title"], "status": row["status"]}
        if source_url and row["source_url"] == source_url:
            matches.append(base | {"severity": "exact", "score": 1.0, "overlap": [], "reason": "Same source URL"})
            continue
        overlap = cand_all & row_all
        if not overlap:
            continue
        j_title = jaccard(cand_title, row_title)
        bi_boost = min(0.25, 0.12 * len(cand_bi & bigrams(f"{row['title']} {details.get('puzzle', '')} {row_reveal}")))
        score = min(1.0, max(jaccard(cand_all, row_all), j_title * 0.95, jaccard(cand_struct, row_struct) * 0.95) + bi_boost)
        if score >= 0.45 or (len(overlap) >= 3 and j_title >= 0.35):
            matches.append(
                base
                | {
                    "severity": "high" if score >= 0.55 else "medium",
                    "score": round(score, 3),
                    "overlap": sorted(overlap)[:8],
                    "reason": "Overlap on title, setup or reveal",
                }
            )
    matches.sort(key=lambda m: (-m["score"], m["id"]))
    return matches[:5]


# --- CLI --------------------------------------------------------------------


def positive_rank(value: str) -> int:
    rank = int(value)
    if rank <= 0:
        raise argparse.ArgumentTypeError("rank must be a positive integer")
    return rank


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def print_json(value) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Rank math puzzle ideas, record YouTube coverage and reject duplicates.",
        epilog="check-dup exits with status 3 when it finds an exact or high match.",
    )
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help=f"SQLite catalog (default {DEFAULT_DB})")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("init", help="create the private database")
    load = commands.add_parser("import", help="import puzzle records from a JSON collection")
    load.add_argument("file", type=Path)

    listing = commands.add_parser("list", help="list puzzles in rank order")
    listing.add_argument("--coverage", choices=("unchecked", *COVERAGE_STATUSES))
    listing.add_argument("--status", choices=STATUSES)
    listing.add_argument("--json", action="store_true")

    show = commands.add_parser("show", help="show a puzzle and its coverage history")
    show.add_argument("id")

    edit = commands.add_parser("update", help="change rank or status")
    edit.add_argument("id")
    edit.add_argument("--status", choices=STATUSES)
    ranking = edit.add_mutually_exclusive_group()
    ranking.add_argument("--rank", type=positive_rank)
    ranking.add_argument("--unrank", action="store_true")

    coverage = commands.add_parser("record-coverage", help="append a dated YouTube coverage check")
    coverage.add_argument("id")
    coverage.add_argument("file", type=Path)
    coverage.add_argument("--checked-on", required=True, metavar="YYYY-MM-DD")

    dup = commands.add_parser("check-dup", help="compare a candidate with every cataloged puzzle")
    dup.add_argument("--title", required=True, help="hook or working title")
    dup.add_argument("--puzzle", default="", help="setup and rules")
    dup.add_argument("--reveal", default="", help="key move or answer")
    dup.add_argument("--source-url", default="")
    dup.add_argument("--exclude-id", default="", help="skip this id (when re-checking an entry)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            init_catalog(args.db)
            print(f"Catalog ready at {args.db}")
            return 0
        with open_catalog(args.db) as db:
            if args.command == "import":
                inserted, checks = import_collection(db, read_json(args.file))
                print(f"Added {inserted} puzzle(s) and {checks} coverage check(s).")
            elif args.command == "list":
                rows = list_puzzles(db, args.coverage, args.status)
                if args.json:
                    print_json(rows)
                else:
                    print(f"{'RANK':>4}  {'STATUS':<14}  {'COVERAGE':<22}  ID | TITLE")
                    for row in rows:
                        rank = row["rank"] or "-"
                        print(f"{rank:>4}  {row['status']:<14}  {row['coverage']:<22}  {row['id']} | {row['title']}")
            elif args.command == "show":
                print_json(show_puzzle(db, args.id))
            elif args.command == "update":
                if not any((args.status, args.rank, args.unrank)):
                    raise ValueError("Set a status or rank.")
                update_puzzle(db, args.id, status=args.status, rank=args.rank, unrank=args.unrank)
                print(f"Updated {args.id}.")
            elif args.command == "record-coverage":
                count = record_coverage(db, args.id, args.checked_on, read_json(args.file))
                print(f"Added {count} coverage check(s) for {args.id}.")
            else:
                matches = check_duplicate(db, args.title, args.puzzle, args.reveal, args.source_url, args.exclude_id)
                print_json(matches)
                if any(m["severity"] in ("exact", "high") for m in matches):
                    return 3
        return 0
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
