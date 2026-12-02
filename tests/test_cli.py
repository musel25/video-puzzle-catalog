import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CatalogCLI(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.database = self.folder / "data" / "catalog.sqlite3"
        self.run_cli("init")

    def run_cli(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, "-m", "video_puzzle_catalog", "--db", str(self.database), *map(str, args)],
            text=True,
            capture_output=True,
        )
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result.stdout if ok else result.stderr

    def write_json(self, filename, data):
        path = self.folder / filename
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def entry(self, identifier, **fields):
        return {
            "id": identifier,
            "title": f"Puzzle {identifier}",
            "source": {"url": f"https://example.com/{identifier}"},
            **fields,
        }

    def import_entries(self, *entries, checked_on="2026-12-01", ok=True):
        path = self.write_json("collection.json", {"checked_on": checked_on, "entries": entries})
        return self.run_cli("import", path, ok=ok)

    def rows(self, *filters):
        return json.loads(self.run_cli("list", "--json", *filters))

    def show(self, identifier):
        return json.loads(self.run_cli("show", identifier))

    def test_import_ranks_both_kinds_and_filters_coverage(self):
        self.import_entries(
            self.entry("first", kind="programming", rank=1, status="shortlist"),
            self.entry("second", rank=2, status="shortlist", screening={"status": "no_direct_match_found"}),
            self.entry("third", kind="both"),
        )
        self.assertEqual([row["id"] for row in self.rows()], ["first", "second", "third"])
        self.assertEqual([row["id"] for row in self.rows("--kind", "math")], ["second", "third"])
        self.assertEqual([row["id"] for row in self.rows("--kind", "both")], ["third"])
        self.assertEqual([row["id"] for row in self.rows("--kind", "programming", "--coverage", "unchecked")], ["first", "third"])
        checked = self.rows("--coverage", "no_direct_match_found", "--status", "shortlist")
        self.assertEqual([row["id"] for row in checked], ["second"])

    def test_repeat_import_preserves_local_edits_and_source_details(self):
        entry = self.entry(
            "puzzle",
            status="reserve",
            rank=3,
            story={"opening": "One clue."},
            related_sources=[{"url": "https://example.com/reference"}],
            screening={"status": "direct_match_found", "videos": [{"views_displayed": "480"}]},
        )
        self.import_entries(entry)
        self.run_cli("update", "puzzle", "--kind", "both", "--status", "shortlist", "--rank", 1)
        self.import_entries(entry)
        record = self.show("puzzle")
        self.assertEqual((record["kind"], record["status"], record["rank"]), ("both", "shortlist", 1))
        self.assertEqual(record["story"], entry["story"])
        self.assertEqual(record["related_sources"], entry["related_sources"])
        self.assertEqual(len(record["coverage_history"]), 1)
        self.assertEqual(record["coverage_history"][0]["videos"][0]["views_displayed"], "480")
        self.run_cli("update", "puzzle", "--unrank")
        self.assertIsNone(self.show("puzzle")["rank"])

    def test_new_checks_keep_history_and_older_checks_do_not_replace_latest(self):
        self.import_entries(self.entry("puzzle", screening={"status": "no_direct_match_found"}))
        evidence = self.write_json("check.json", {
            "status": "direct_match_found",
            "reach_assessment": "low_reach",
            "videos": [{"url": "https://www.youtube.com/watch?v=example", "views_displayed": "400"}],
        })
        for _ in range(2):
            self.run_cli("record-coverage", "puzzle", evidence, "--checked-on", "2026-12-02")
        self.run_cli("record-coverage", "puzzle", evidence, "--checked-on", "2026-11-30")
        self.assertEqual(self.rows()[0]["coverage"], "direct_match_found")
        self.assertEqual(self.rows()[0]["coverage_checked_on"], "2026-12-02")
        self.assertEqual(self.rows()[0]["reach_assessment"], "low_reach")
        self.assertEqual([check["checked_on"] for check in self.show("puzzle")["coverage_history"]],
                         ["2026-12-02", "2026-12-01", "2026-11-30"])

    def test_invalid_import_rolls_back_all_records(self):
        error = self.import_entries(
            self.entry("valid"), self.entry("invalid", screening={"status": "made_up"}),
            ok=False,
        )
        self.assertIn("coverage status", error)
        self.assertEqual(self.rows(), [])

    def test_duplicate_source_does_not_create_a_second_record(self):
        self.import_entries(self.entry("first"))
        error = self.import_entries(self.entry("second", source={"url": "https://example.com/first"}), ok=False)
        self.assertIn("first", error)
        self.assertEqual([row["id"] for row in self.rows()], ["first"])

    def test_unknown_id_and_invalid_date_fail_without_writing(self):
        self.import_entries(self.entry("known"))
        evidence = self.write_json("check.json", {"status": "no_direct_match_found"})
        self.assertIn("Unknown puzzle", self.run_cli("record-coverage", "missing", evidence, "--checked-on", "2026-12-01", ok=False))
        self.assertIn("YYYY-MM-DD", self.run_cli("record-coverage", "known", evidence, "--checked-on", "2026-02-30", ok=False))
        self.assertEqual(self.show("known")["coverage_history"], [])

    def test_init_is_repeatable_and_rejects_unknown_schema(self):
        self.import_entries(self.entry("puzzle"))
        self.run_cli("init")
        self.assertEqual(self.rows()[0]["id"], "puzzle")
        with sqlite3.connect(self.database) as db:
            db.execute("PRAGMA user_version = 100")
        self.assertIn("schema version 100", self.run_cli("init", ok=False))


    def test_init_leaves_an_unrelated_sqlite_file_intact(self):
        self.database = self.folder / "unrelated.sqlite3"
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE puzzles (answer TEXT)")
            db.execute("INSERT INTO puzzles VALUES ('untouched')")
        before = self.database.read_bytes()
        self.assertIn("existing SQLite", self.run_cli("init", ok=False))
        self.assertEqual(self.database.read_bytes(), before)
        with sqlite3.connect(self.database) as db:
            db.execute("PRAGMA user_version = 1")
        before = self.database.read_bytes()
        self.assertIn("existing SQLite", self.run_cli("init", ok=False))
        self.assertEqual(self.database.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
