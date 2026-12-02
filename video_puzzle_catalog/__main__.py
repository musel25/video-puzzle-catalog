import argparse
import json
import sqlite3
from pathlib import Path

from .catalog import (
    COVERAGE_STATUSES,
    KINDS,
    STATUSES,
    import_collection,
    init_catalog,
    list_puzzles,
    open_catalog,
    record_coverage,
    show_puzzle,
    update_puzzle,
)


def positive_rank(value):
    rank = int(value)
    if rank <= 0:
        raise argparse.ArgumentTypeError("rank must be a positive integer")
    return rank


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def print_json(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def parser_for_catalog():
    parser = argparse.ArgumentParser(description="Catalog puzzles and their YouTube coverage.")
    parser.add_argument("--db", type=Path, default=Path("data/catalog.sqlite3"), help="path to the SQLite catalog")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("init", help="create a local database")
    load = commands.add_parser("import", help="import puzzle records from a JSON collection")
    load.add_argument("file", type=Path)

    listing = commands.add_parser("list", help="list puzzles in story rank order")
    listing.add_argument("--kind", choices=KINDS)
    listing.add_argument("--coverage", choices=("unchecked", *COVERAGE_STATUSES))
    listing.add_argument("--status", choices=STATUSES)
    listing.add_argument("--json", action="store_true")

    show = commands.add_parser("show", help="show a puzzle and its coverage history")
    show.add_argument("id")

    edit = commands.add_parser("update", help="edit story rank, kind, or editorial status")
    edit.add_argument("id")
    edit.add_argument("--kind", choices=KINDS)
    edit.add_argument("--status", choices=STATUSES)
    ranking = edit.add_mutually_exclusive_group()
    ranking.add_argument("--rank", type=positive_rank)
    ranking.add_argument("--unrank", action="store_true")

    coverage = commands.add_parser("record-coverage", help="append a dated YouTube coverage check")
    coverage.add_argument("id")
    coverage.add_argument("file", type=Path)
    coverage.add_argument("--checked-on", required=True, metavar="YYYY-MM-DD")
    return parser


def main():
    parser = parser_for_catalog()
    args = parser.parse_args()
    try:
        if args.command == "init":
            init_catalog(args.db)
            print(f"Catalog ready at {args.db}")
            return
        with open_catalog(args.db) as db:
            if args.command == "import":
                inserted, checks = import_collection(db, read_json(args.file))
                message = f"Added {inserted} puzzle(s) and {checks} coverage check(s)."
            elif args.command == "list":
                rows = list_puzzles(db, args.kind, args.coverage, args.status)
                if args.json:
                    print_json(rows)
                else:
                    print(f"{'RANK':>4}  {'KIND':<11}  {'STATUS':<14}  {'COVERAGE':<22}  ID | TITLE")
                    for row in rows:
                        rank = row["rank"] or "-"
                        print(
                            f"{rank:>4}  {row['kind']:<11}  {row['status']:<14}  "
                            f"{row['coverage']:<22}  {row['id']} | {row['title']}"
                        )
                return
            elif args.command == "show":
                print_json(show_puzzle(db, args.id))
                return
            elif args.command == "update":
                if not any((args.kind, args.status, args.rank, args.unrank)):
                    raise ValueError("Set a kind, status, or rank.")
                update_puzzle(db, args.id, kind=args.kind, status=args.status, rank=args.rank, unrank=args.unrank)
                message = f"Updated {args.id}."
            else:
                count = record_coverage(db, args.id, args.checked_on, read_json(args.file))
                message = f"Added {count} coverage check(s) for {args.id}."
        print(message)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
