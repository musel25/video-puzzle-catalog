import sqlite3
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import catalog
import desk


def test_library(tmp_path):
    path = tmp_path / 'catalog.db'
    catalog.init_catalog(path)
    old = tmp_path / 'old.db'
    with sqlite3.connect(old) as c:
        c.executescript("""
            CREATE TABLE puzzles(id,title,kind,status,rank,details);
            INSERT INTO puzzles VALUES ('x','X','both','reserve',1,'{}'),('y','Y','programming','reserve',2,'{}');
            CREATE TABLE coverage_checks(puzzle_id,checked_on,evidence);
            INSERT INTO coverage_checks VALUES ('x','2026-01-01','{"status":"direct_match_found"}');
        """)
    desk.restore(old, path)
    desk.save(path, {'id':'x','status':'shortlist','notes':'Try this','rating':4})
    desk.restore(old, path)
    rows = desk.library(path)
    assert len(rows) == 1
    assert rows[0]['notes'] == 'Try this'
    assert rows[0]['status'] == 'shortlist'
    assert rows[0]['coverage'] == 'direct_match_found'
    import pytest
    with pytest.raises(ValueError):
        desk.save(path, {'id':'x','status':'published','notes':'','rating':0})


def test_add_rejects_duplicate_url(tmp_path):
    path = tmp_path / "catalog.db"
    catalog.init_catalog(path)
    idea = dict(title="A", puzzle="Which?", url="https://example.com/a")
    key = desk.save(path, idea)
    import pytest
    with pytest.raises(ValueError):
        desk.save(path, idea)
    assert [(r["id"], r["status"]) for r in desk.library(path)] == [(key, "inbox")]


def test_review_links():
    page = (desk.WEB / "index.html").read_text()
    assert 'href="https://explore.musel.dev/"' in page
    assert "tilted-square" not in page
    assert "tilted-square" not in (desk.WEB / "app.js").read_text()
    proxy = (desk.WEB.parents[1] / "deploy/puzzles.nginx").read_text()
    assert "8790" not in proxy
    assert "auth_request /desk/session;" in proxy
    assert "return 302 https://explore.musel.dev$request_uri" in proxy
