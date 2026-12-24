"""Private math library. Serve only on loopback."""
import argparse
import os
import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4

import catalog

WEB = Path(__file__).with_name("desk")
DB = Path(os.environ.get("PUZZLE_DB", catalog.DEFAULT_DB))
ORIGIN = os.environ.get("PUZZLE_ORIGIN")


def restore(old, path):
    with closing(sqlite3.connect(old.resolve().as_uri() + "?mode=ro", uri=True)) as source:
        entries = [
            json.loads(details) | dict(id=key, title=title, rank=rank, status=status)
            for key, title, rank, status, details in source.execute(
                "SELECT id,title,rank,status,details FROM puzzles WHERE kind IN ('math','both')"
            )
        ]
        with catalog.open_catalog(path) as db:
            catalog.import_collection(db, {"entries": entries})
            for key, day, evidence in source.execute(
                "SELECT puzzle_id,checked_on,evidence FROM coverage_checks "
                "JOIN puzzles ON puzzles.id=puzzle_id WHERE kind IN ('math','both')"
            ):
                catalog.record_coverage(db, key, day, json.loads(evidence))


def library(path):
    with catalog.open_catalog(path) as db:
        rows = catalog.list_puzzles(db)
        for row in rows:
            data = catalog.show_puzzle(db, row["id"])
            row.update({k: data.get(k) for k in (
                "source", "puzzle", "solution", "story", "math_check", "notes", "rating", "difficulty"
            )})
        return rows


def save(path, data):
    with catalog.open_catalog(path) as db:
        if "id" not in data:
            title, puzzle, url = (data[k].strip() for k in ("title", "puzzle", "url"))
            if not title or not puzzle or (url and not url.startswith(("https://", "http://"))):
                raise ValueError("Check title, question and source.")
            key = "idea-" + uuid4().hex
            catalog.import_collection(db, {"entries": [dict(
                id=key, title=title, puzzle=puzzle, source={"url": url} if url else {}
            )]})
            return key
        key, status, notes, rating = (data[k] for k in ("id", "status", "notes", "rating"))
        if (status not in catalog.STATUSES[:-1] or not isinstance(notes, str)
                or type(rating) is not int or not 0 <= rating <= 5):
            raise ValueError("Invalid edit.")
        db.execute("BEGIN IMMEDIATE")
        row = catalog.require_puzzle(db, key)
        if row["status"] == "published":
            raise ValueError("Published records are locked.")
        details = json.loads(row["details"]) | dict(notes=notes, rating=rating)
        db.execute("UPDATE puzzles SET details=?,status=? WHERE id=?",
                   (catalog.json_text(details), status, key))
        return key


class Desk(BaseHTTPRequestHandler):
    def reply(self, body, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        if ORIGIN:
            return "https://" + self.headers.get("Host", "") == ORIGIN and self.headers.get("X-Desk-Auth") == "1"
        return self.headers.get("Host") in {"127.0.0.1:8770", "localhost:8770"}

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        if self.path == "/library":
            return self.reply(json.dumps(library(DB)).encode())
        pages = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                 "/app.css": ("app.css", "text/css")}
        if self.path not in pages:
            return self.send_error(404)
        name, mime = pages[self.path]
        self.reply((WEB / name).read_bytes(), mime)

    def do_POST(self):
        if (not self.allowed() or self.path != "/library"
                or self.headers.get("Origin") != (ORIGIN or "http://" + self.headers["Host"])
                or self.headers.get("Content-Type") != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 32768:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            key = save(DB, data)
        except (ValueError, TypeError, KeyError, AttributeError, sqlite3.IntegrityError):
            return self.reply(b'{"error":"Check the fields and look for a duplicate source."}', status=400)
        self.reply(json.dumps(key).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--restore", type=Path)
    args = parser.parse_args()
    catalog.init_catalog(DB)
    if args.restore:
        restore(args.restore, DB)
        print(len(library(DB)), "puzzles")
    else:
        ThreadingHTTPServer(("127.0.0.1", 8770), Desk).serve_forever()
