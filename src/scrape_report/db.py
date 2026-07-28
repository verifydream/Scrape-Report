"""SQLite storage layer."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB = Path.home() / ".config" / "scrape-report" / "scrape_report.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS configs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    yaml_config TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS scrape_runs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    config_id    INTEGER NOT NULL REFERENCES configs(id),
    started_at   TEXT NOT NULL,
    completed_at TEXT,
    status       TEXT NOT NULL DEFAULT 'running'
);

CREATE TABLE IF NOT EXISTS scrape_results (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id     INTEGER NOT NULL REFERENCES scrape_runs(id),
    data_json  TEXT NOT NULL,
    raw_html   TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS diffs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id     INTEGER NOT NULL REFERENCES scrape_runs(id),
    field_name TEXT NOT NULL,
    old_value  TEXT,
    new_value  TEXT,
    change_type TEXT NOT NULL
);
"""


def _ensure_db(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def connect(db_path: Path | str = DEFAULT_DB):
    """Context manager yielding a connection with WAL mode + foreign keys."""
    db_path = Path(db_path)
    _ensure_db(db_path)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str = DEFAULT_DB) -> None:
    """Create tables if they don't exist."""
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


# ---- configs ----

def save_config(name: str, yaml_text: str, db_path: Path | str = DEFAULT_DB) -> int:
    with connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO configs (name, yaml_config) VALUES (?, ?)",
            (name, yaml_text),
        )
        return cur.lastrowid


def get_config(config_id: int, db_path: Path | str = DEFAULT_DB) -> dict | None:
    with connect(db_path) as conn:
        row = conn.execute("SELECT * FROM configs WHERE id = ?", (config_id,)).fetchone()
        return dict(row) if row else None


def list_configs(db_path: Path | str = DEFAULT_DB) -> list[dict]:
    with connect(db_path) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM configs ORDER BY id")]


# ---- runs ----

def start_run(config_id: int, db_path: Path | str = DEFAULT_DB) -> int:
    now = datetime.now(timezone.utc).isoformat()
    with connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO scrape_runs (config_id, started_at, status) VALUES (?, ?, 'running')",
            (config_id, now),
        )
        return cur.lastrowid


def complete_run(run_id: int, status: str = "ok", db_path: Path | str = DEFAULT_DB) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with connect(db_path) as conn:
        conn.execute(
            "UPDATE scrape_runs SET completed_at = ?, status = ? WHERE id = ?",
            (now, status, run_id),
        )


def list_runs(limit: int = 20, db_path: Path | str = DEFAULT_DB) -> list[dict]:
    with connect(db_path) as conn:
        return [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM scrape_runs ORDER BY id DESC LIMIT ?", (limit,)
            )
        ]


# ---- results ----

def save_result(run_id: int, data: dict, raw_html: str = "", db_path: Path | str = DEFAULT_DB) -> int:
    with connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO scrape_results (run_id, data_json, raw_html) VALUES (?, ?, ?)",
            (run_id, json.dumps(data), raw_html),
        )
        return cur.lastrowid


def get_results_for_run(run_id: int, db_path: Path | str = DEFAULT_DB) -> list[dict]:
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM scrape_results WHERE run_id = ? ORDER BY id", (run_id,)
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["data"] = json.loads(d["data_json"])
            out.append(d)
        return out


def get_previous_run_id(config_id: int, current_run_id: int, db_path: Path | str = DEFAULT_DB) -> int | None:
    """Return the most recent completed run_id before current_run_id, or None."""
    with connect(db_path) as conn:
        row = conn.execute(
            "SELECT id FROM scrape_runs WHERE config_id = ? AND id < ? AND status = 'ok' ORDER BY id DESC LIMIT 1",
            (config_id, current_run_id),
        ).fetchone()
        return row["id"] if row else None


# ---- diffs ----

def save_diffs(run_id: int, diffs: list[dict], db_path: Path | str = DEFAULT_DB) -> None:
    with connect(db_path) as conn:
        conn.executemany(
            "INSERT INTO diffs (run_id, field_name, old_value, new_value, change_type) VALUES (?, ?, ?, ?, ?)",
            [(run_id, d["field_name"], d.get("old_value"), d.get("new_value"), d["change_type"]) for d in diffs],
        )


def get_diffs_for_run(run_id: int, db_path: Path | str = DEFAULT_DB) -> list[dict]:
    with connect(db_path) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM diffs WHERE run_id = ?", (run_id,))]
