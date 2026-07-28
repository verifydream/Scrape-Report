"""Report generation — PDF (WeasyPrint), HTML, and Markdown."""

from __future__ import annotations

import datetime
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

TEMPLATE_DIR = Path(__file__).parent / "templates"


def _build_context(results: list[dict], diffs: list[dict]) -> dict:
    """Build Jinja2 template context from results + diffs."""
    run_id = results[0].get("run_id", "?") if results else "?"
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Build simple bar-chart data for numeric fields
    charts = []
    for r in results:
        data = r.get("data", {})
        for field_name, value in data.items():
            if isinstance(value, (int, float)):
                charts.append({"label": field_name, "data": [{"name": "current", "value": value, "pct": 100}]})
            elif isinstance(value, list) and value and _is_numeric_list(value):
                nums = [float(x) for x in value if _is_numeric(str(x))]
                if nums:
                    mx = max(nums) or 1
                    charts.append({
                        "label": field_name,
                        "data": [{"name": f"item {i+1}", "value": n, "pct": round(n / mx * 100)} for i, n in enumerate(nums[:20])],
                    })

    return {
        "title": "Scrape Report",
        "run_id": run_id,
        "generated_at": now,
        "results": results,
        "diffs": diffs or [],
        "charts": charts,
    }


def _render_html(context: dict) -> str:
    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
    template = env.get_template("default.html")
    return template.render(**context)


def _is_numeric(v) -> bool:
    try:
        float(v)
        return True
    except (ValueError, TypeError):
        return False


def _is_numeric_list(lst) -> bool:
    return all(_is_numeric(str(x)) for x in lst)


# ---- Output formatters ----

def render_markdown(results: list[dict], diffs: list[dict] | None = None) -> str:
    """Plain Markdown report."""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [f"# Scrape Report", f"*Generated: {now}*", ""]

    for i, r in enumerate(results, 1):
        data = r.get("data", {})
        lines.append(f"## Result {i}")
        if r.get("url"):
            lines.append(f"**URL:** {r['url']}")
        lines.append("")
        lines.append("| Field | Value |")
        lines.append("|-------|-------|")
        for k, v in data.items():
            val = ", ".join(str(x) for x in v) if isinstance(v, list) else str(v)
            lines.append(f"| {k} | {val} |")
        lines.append("")

    if diffs:
        lines.append("## Changes Detected")
        lines.append("| Type | Field | Old | New |")
        lines.append("|------|-------|-----|-----|")
        for d in diffs:
            lines.append(f"| {d['change_type'].upper()} | {d['field_name']} | {d.get('old_value') or '—'} | {d.get('new_value') or '—'} |")
        lines.append("")

    return "\n".join(lines)


def render_html(results: list[dict], diffs: list[dict] | None = None) -> str:
    """Render full HTML report."""
    ctx = _build_context(results, diffs)
    return _render_html(ctx)


def generate_report(
    results: list[dict],
    diffs: list[dict] | None = None,
    fmt: str = "pdf",
    output: str | Path | None = None,
    db_path=None,
) -> Path:
    """Generate a report in the requested format and return the output path."""
    fmt = fmt.lower().replace("markdown", "md")

    if output is None:
        out = Path(f"report_{results[0].get('run_id', 'X')}.{fmt}")
    else:
        out = Path(output)

    if fmt == "md":
        content = render_markdown(results, diffs)
        out.write_text(content)
        return out

    if fmt == "html":
        content = render_html(results, diffs)
        out.write_text(content)
        return out

    if fmt == "pdf":
        html_content = render_html(results, diffs)
        from weasyprint import HTML
        HTML(string=html_content).write_pdf(str(out))
        return out

    raise ValueError(f"Unknown format: {fmt}")
