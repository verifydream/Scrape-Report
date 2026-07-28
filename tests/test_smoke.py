"""Smoke tests for scrape_report modules."""
import json
import tempfile
from pathlib import Path

# -- config loader --
from scrape_report.config import load_config

def test_load_config():
    import yaml
    cfg = {"name": "test", "urls": ["http://x.com"], "selectors": {"title": "h1::text"}}
    p = Path(tempfile.mktemp(suffix=".yaml"))
    p.write_text(yaml.dump(cfg))
    result = load_config(p)
    assert result["name"] == "test"
    assert len(result["urls"]) == 1
    p.unlink()

# -- db --
from scrape_report import db as dbmod

def test_db_roundtrip():
    tmp = Path(tempfile.mktemp(suffix=".db"))
    dbmod.init_db(tmp)
    cid = dbmod.save_config("test-cfg", "yaml-text", tmp)
    rid = dbmod.start_run(cid, tmp)
    dbmod.save_result(rid, {"title": "Hello"}, "<h1>Hello</h1>", tmp)
    dbmod.complete_run(rid, "ok", tmp)
    results = dbmod.get_results_for_run(rid, tmp)
    assert len(results) == 1
    assert results[0]["data"]["title"] == "Hello"
    runs = dbmod.list_runs(10, tmp)
    assert len(runs) == 1
    tmp.unlink()

# -- change detection --
from scrape_report.changes import detect_changes

def test_detect_changes():
    tmp = Path(tempfile.mktemp(suffix=".db"))
    dbmod.init_db(tmp)
    cid = dbmod.save_config("c", "y", tmp)
    r1 = dbmod.start_run(cid, tmp)
    dbmod.save_result(r1, {"price": "10", "title": "A"}, "", tmp)
    dbmod.complete_run(r1, "ok", tmp)
    r2 = dbmod.start_run(cid, tmp)
    dbmod.save_result(r2, {"price": "20", "title": "A"}, "", tmp)
    dbmod.complete_run(r2, "ok", tmp)
    diffs = detect_changes(r1, r2, tmp)
    assert any(d["field_name"] == "price" and d["change_type"] == "modified" for d in diffs)
    tmp.unlink()

# -- markdown renderer --
from scrape_report.report import render_markdown

def test_render_markdown():
    results = [{"run_id": 1, "url": "http://x.com", "data": {"title": "Hello", "score": "10"}}]
    md = render_markdown(results)
    assert "# Scrape Report" in md
    assert "Hello" in md

# -- html renderer --
from scrape_report.report import render_html

def test_render_html():
    results = [{"run_id": 1, "url": "http://x.com", "data": {"title": "Hello"}}]
    html = render_html(results)
    assert "<h1>" in html
    assert "Hello" in html

# -- emailer import --
from scrape_report.emailer import send_report as _  # just check import

# -- middleware import --
from scrape_report.middleware import RotatingUserAgentMiddleware, ThrottleMiddleware

def test_middleware_init():
    mw = RotatingUserAgentMiddleware()
    assert len(mw.agents) == 5
    tmw = ThrottleMiddleware()
    assert tmw.min_delay == 2.0

if __name__ == "__main__":
    test_load_config()
    print("PASS: test_load_config")
    test_db_roundtrip()
    print("PASS: test_db_roundtrip")
    test_detect_changes()
    print("PASS: test_detect_changes")
    test_render_markdown()
    print("PASS: test_render_markdown")
    test_render_html()
    print("PASS: test_render_html")
    test_middleware_init()
    print("PASS: test_middleware_init")
    print("\nAll smoke tests passed.")
