"""Change detection — compare run N vs N-1."""

from __future__ import annotations


def detect_changes(prev_run_id: int, curr_run_id: int, db_path) -> list[dict]:
    """Compare results of two runs. Returns list of diff dicts.

    Comparison logic:
      - For each field present in current results, compare against previous.
      - Detect additions (field not in prev), removals (field in prev not in curr),
        and modifications (value changed).
      - If both are lists, compare as sets for added/removed items.
    """
    from scrape_report import db

    prev_results = db.get_results_for_run(prev_run_id, db_path)
    curr_results = db.get_results_for_run(curr_run_id, db_path)

    if not prev_results and not curr_results:
        return []

    # Flatten all fields across results into a single merged dict per run
    prev_merged = _merge_results(prev_results)
    curr_merged = _merge_results(curr_results)

    all_keys = set(prev_merged) | set(curr_merged)
    diffs = []

    for key in sorted(all_keys):
        old_val = prev_merged.get(key)
        new_val = curr_merged.get(key)

        if old_val is None:
            diffs.append({"field_name": key, "old_value": None, "new_value": _to_str(new_val), "change_type": "added"})
        elif new_val is None:
            diffs.append({"field_name": key, "old_value": _to_str(old_val), "new_value": None, "change_type": "removed"})
        elif old_val != new_val:
            # Check list-level changes
            if isinstance(old_val, list) and isinstance(new_val, list):
                old_set, new_set = set(map(str, old_val)), set(map(str, new_val))
                added_items = new_set - old_set
                removed_items = old_set - new_set
                if added_items or removed_items:
                    diffs.append({
                        "field_name": key,
                        "old_value": _to_str(sorted(removed_items)) if removed_items else None,
                        "new_value": _to_str(sorted(added_items)) if added_items else None,
                        "change_type": "modified",
                    })
            else:
                diffs.append({
                    "field_name": key,
                    "old_value": _to_str(old_val),
                    "new_value": _to_str(new_val),
                    "change_type": "modified",
                })

    return diffs


def _merge_results(results: list[dict]) -> dict:
    """Merge all result.data dicts into one. Later results overwrite earlier for scalar fields.
    For list fields, concatenate."""
    merged: dict = {}
    for r in results:
        data = r.get("data", {})
        for k, v in data.items():
            if k in merged and isinstance(merged[k], list) and isinstance(v, list):
                merged[k].extend(v)
            else:
                merged[k] = v
    return merged


def _to_str(val) -> str | None:
    if val is None:
        return None
    if isinstance(val, list):
        return ", ".join(str(x) for x in val)
    return str(val)
