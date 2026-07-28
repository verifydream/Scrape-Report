"""Click CLI entry point."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from scrape_report import __version__
from scrape_report.config import load_config
from scrape_report import db


@click.group()
@click.version_option(__version__)
def cli():
    """Scrape & Report — scrape the web, generate reports."""
    db.init_db()


@cli.command()
@click.argument("config_path", type=click.Path(exists=True))
@click.option("--db", "db_path", type=click.Path(), default=None, help="Custom DB path")
def scrape(config_path: str, db_path: str | None):
    """Run a scrape from a YAML config file."""
    from scrape_report.scraper import run_scrape_to_dict

    cfg = load_config(config_path)
    p = Path(db_path) if db_path else db.DEFAULT_DB

    # Save config
    config_id = db.save_config(cfg["name"], Path(config_path).read_text(), p)
    run_id = db.start_run(config_id, p)

    click.echo(f"Scraping {len(cfg['urls'])} URL(s) with {len(cfg['selectors'])} selectors...")
    items = run_scrape_to_dict(cfg["urls"], cfg["selectors"])

    for item in items:
        db.save_result(run_id, item["data"], item["raw_html"], p)

    db.complete_run(run_id, "ok", p)
    click.echo(f"Done. Run #{run_id}: {len(items)} result(s) saved.")


@cli.command()
@click.argument("run_id", type=int)
@click.option("--format", "-f", "fmt", type=click.Choice(["pdf", "html", "markdown", "md"]), default="pdf")
@click.option("--output", "-o", type=click.Path(), default=None, help="Output file path")
@click.option("--db", "db_path", type=click.Path(), default=None)
def report(run_id: int, fmt: str, output: str | None, db_path: str | None):
    """Generate a report from a completed run."""
    from scrape_report.report import generate_report

    p = Path(db_path) if db_path else db.DEFAULT_DB
    results = db.get_results_for_run(run_id, p)
    diffs = db.get_diffs_for_run(run_id, p)

    if not results:
        click.echo(f"No results for run #{run_id}", err=True)
        sys.exit(1)

    out_path = generate_report(results, diffs, fmt=fmt, output=output, db_path=p)
    click.echo(f"Report written to: {out_path}")


@cli.command()
@click.argument("run_id", type=int)
@click.option("--db", "db_path", type=click.Path(), default=None)
def changes(run_id: int, db_path: str | None):
    """Detect and show changes between run N and N-1."""
    from scrape_report.changes import detect_changes

    p = Path(db_path) if db_path else db.DEFAULT_DB
    # find run's config
    with db.connect(p) as conn:
        row = conn.execute("SELECT config_id FROM scrape_runs WHERE id = ?", (run_id,)).fetchone()
    if not row:
        click.echo(f"Run #{run_id} not found", err=True)
        sys.exit(1)

    prev_id = db.get_previous_run_id(row["config_id"], run_id, p)
    if prev_id is None:
        click.echo("No previous run to compare against.")
        return

    diffs = detect_changes(prev_id, run_id, p)
    db.save_diffs(run_id, diffs, p)
    click.echo(f"{len(diffs)} change(s) detected:")
    for d in diffs:
        click.echo(f"  [{d['change_type']}] {d['field_name']}: {d.get('old_value')} → {d.get('new_value')}")


@cli.command()
@click.option("--limit", "-n", type=int, default=20)
@click.option("--db", "db_path", type=click.Path(), default=None)
def runs(limit: int, db_path: str | None):
    """List recent scrape runs."""
    p = Path(db_path) if db_path else db.DEFAULT_DB
    run_list = db.list_runs(limit, p)
    if not run_list:
        click.echo("No runs yet.")
        return
    click.echo(f"{'ID':>5}  {'Config':>7}  {'Status':<10}  {'Started':<20}  {'Completed'}")
    click.echo("-" * 70)
    for r in run_list:
        click.echo(
            f"{r['id']:>5}  {r['config_id']:>7}  {r['status']:<10}  "
            f"{r['started_at'][:19]:<20}  {(r.get('completed_at') or '—')[:19]}"
        )


@cli.command()
@click.option("--interval", type=str, default="3600", help="Seconds between runs")
@click.option("--config", "config_path", type=click.Path(exists=True), required=True)
@click.option("--db", "db_path", type=click.Path(), default=None)
def schedule(config_path: str, interval: str, db_path: str | None):
    """Run a scrape on a schedule (blocks forever)."""
    import time
    import signal

    secs = int(interval)
    click.echo(f"Scheduled scrape every {secs}s — Ctrl+C to stop.")

    def _run_once():
        from scrape_report.scraper import run_scrape_to_dict
        cfg = load_config(config_path)
        p = Path(db_path) if db_path else db.DEFAULT_DB
        config_id = db.save_config(cfg["name"], Path(config_path).read_text(), p)
        run_id = db.start_run(config_id, p)
        items = run_scrape_to_dict(cfg["urls"], cfg["selectors"])
        for item in items:
            db.save_result(run_id, item["data"], item["raw_html"], p)
        db.complete_run(run_id, "ok", p)
        click.echo(f"[schedule] Run #{run_id}: {len(items)} result(s)")

    try:
        while True:
            _run_once()
            time.sleep(secs)
    except KeyboardInterrupt:
        click.echo("\nStopped.")


if __name__ == "__main__":
    cli()
