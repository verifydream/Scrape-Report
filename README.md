# Scrape & Report

Automated web scraping with PDF/HTML/Markdown reports, change detection, and email delivery.

## Install

```bash
# Requires Python 3.10+
pip install weasyprint  # PDF rendering — installs system deps
pip install -e .
```

## Quick Start

```bash
# 1. Run a scrape
scrape-report scrape examples/example_config.yaml

# 2. Generate a report (PDF, HTML, Markdown)
scrape-report report 1 --format html -o report.html
scrape-report report 1 --format markdown -o report.md
scrape-report report 1 --format pdf -o report.pdf

# 3. Detect changes between runs
scrape-report changes 2

# 4. List recent runs
scrape-report runs

# 5. Run on a schedule (blocks)
scrape-report schedule --config examples/example_config.yaml --interval 3600
```

## Project Structure

```
src/scrape_report/
├── __init__.py       # Package init
├── cli.py            # Click CLI entry point
├── config.py         # YAML config loader
├── db.py             # SQLite storage
├── scraper.py        # Scrapy integration
├── middleware.py     # Anti-bot middleware (rotating UAs, throttle)
├── changes.py        # Change detection engine
├── report.py         # PDF/HTML/MD generation (WeasyPrint, Jinja2)
├── emailer.py        # SMTP delivery
└── templates/
    └── default.html  # Jinja2 report template
```

## YAML Config

```yaml
name: "My Scraper"
urls:
  - "https://example.com"
selectors:
  title: "h1::text"
  score: ".score::text"
  link: "a.link::attr(href)"
schedule: "0 */6 * * *"  # optional
email:                   # optional
  smtp_host: "smtp.gmail.com"
  smtp_port: 587
  username: "you@gmail.com"
  password: "app-password"
  from_addr: "you@gmail.com"
  to_addrs:
    - "recipient@example.com"
```

## Database

SQLite at `~/.config/scrape-report/scrape_report.db`. Tables: `configs`, `scrape_runs`, `scrape_results`, `diffs`.

## Features

- **Scrape**: CSS selectors via Scrapy, rotating user-agents, throttling
- **Report**: PDF via WeasyPrint, HTML, Markdown with charts
- **Change Detection**: Diff run N vs N-1, flags added/removed/modified
- **Email**: SMTP delivery of report attachments
- **Schedule**: Interval-based re-scraping