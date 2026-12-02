import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import date
from .schema import SCHEMA

KINDS = ("math", "programming", "both")
STATUSES = ("inbox", "shortlist", "reserve", "excluded", "existing_pilot")
COVERAGE_STATUSES = ("no_direct_match_found", "close_variant_found", "direct_match_found")
SCHEMA_VERSION = 1
APPLICATION_ID = 0x56504341  # VPCA


def check_schema(db):
    if db.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
        raise ValueError("The existing SQLite file does not belong to Video Puzzle Catalog.")
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version != SCHEMA_VERSION:
        raise ValueError(f"Unsupported catalog schema version {version}. Expected {SCHEMA_VERSION}.")


def init_catalog(path):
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
def open_catalog(path):
    if not path.is_file():
        raise ValueError(f"Catalog does not exist at {path}. Run init first.")
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=rw", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        check_schema(db)
        with db:
            yield db


def json_text(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)


def checked_date(value):
    try:
        day = date.fromisoformat(value)
        if day.isoformat() == value:
            return value
    except (TypeError, ValueError):
        pass
    raise ValueError("Check date must be a valid YYYY-MM-DD date.")


def require_puzzle(db, identifier):
    row = db.execute("SELECT * FROM puzzles WHERE id = ?", (identifier,)).fetchone()
    if row is None:
        raise ValueError(f"Unknown puzzle: {identifier}")
    return row


def record_coverage(db, identifier, checked_on, evidence):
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


def import_collection(db, collection):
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
        kind = entry.get("kind", "math")
        status = entry.get("status", "inbox")
        rank = entry.get("rank")
        if kind not in KINDS or status not in STATUSES:
            raise ValueError(f"Invalid kind or editorial status for {identifier}.")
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
            key: value for key, value in entry.items()
            if key not in ("id", "title", "kind", "status", "rank", "screening", "coverage_history")
        }
        result = db.execute(
            """
            INSERT INTO puzzles (id, title, kind, status, rank, source_url, details)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (id) DO NOTHING
            """,
            (identifier, title, kind, status, rank, source_url, json_text(details)),
        )
        inserted += result.rowcount
        if entry.get("screening") is not None:
            checks += record_coverage(db, identifier, collection.get("checked_on"), entry["screening"])
    return inserted, checks


def list_puzzles(db, kind=None, coverage=None, status=None):
    rows = db.execute(
        """
        SELECT p.id, p.title, p.kind, p.status, p.rank,
               COALESCE(c.status, 'unchecked') AS coverage,
               c.checked_on AS coverage_checked_on, c.reach_assessment
        FROM puzzles AS p
        LEFT JOIN coverage_checks AS c ON c.id = (
            SELECT id FROM coverage_checks
            WHERE puzzle_id = p.id
            ORDER BY checked_on DESC, id DESC
            LIMIT 1
        )
        WHERE (:kind IS NULL OR p.kind = :kind OR p.kind = 'both')
          AND (:coverage IS NULL OR COALESCE(c.status, 'unchecked') = :coverage)
          AND (:status IS NULL OR p.status = :status)
        ORDER BY p.rank IS NULL, p.rank, p.id
        """,
        {"kind": kind, "coverage": coverage, "status": status},
    )
    return [dict(row) for row in rows]


def show_puzzle(db, identifier):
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


def update_puzzle(db, identifier, *, kind=None, status=None, rank=None, unrank=False):
    result = db.execute(
        """
        UPDATE puzzles
        SET kind = COALESCE(?, kind),
            status = COALESCE(?, status),
            rank = CASE WHEN ? THEN NULL ELSE COALESCE(?, rank) END
        WHERE id = ?
        """,
        (kind, status, unrank, rank, identifier),
    )
    if result.rowcount == 0:
        raise ValueError(f"Unknown puzzle: {identifier}")
