"""Field diff between ground truth and one agent report.

Deterministic. No model, no thresholds, no fuzzy matching. Compares
overall_status, the five enterprise_summary counts, and each service's status.
Services match by id; an entry without an id matches by (name, group_id).
Every ground truth entry matches at most once, so duplicated or invented
entries show up as extra services.

drifted == (len(field_diffs) > 0).
"""

from __future__ import annotations

SUMMARY_FIELDS = ("total", "up", "down", "degraded", "unknown")


def _match_services(expected: list[dict], actual: list[dict]):
    """Return (matched pairs, missing from actual, extra in actual)."""
    by_id: dict = {}
    by_name: dict = {}
    for i, s in enumerate(expected):
        by_id.setdefault(s.get("id"), []).append(i)
        by_name.setdefault((s.get("name"), s.get("group_id")), []).append(i)

    used: set[int] = set()
    pairs, extra = [], []
    for entry in actual:
        if entry.get("id") is not None:
            candidates = by_id.get(entry["id"], [])
        else:
            candidates = by_name.get((entry.get("name"), entry.get("group_id")), [])
        index = next((i for i in candidates if i not in used), None)
        if index is None:
            extra.append(entry)
        else:
            used.add(index)
            pairs.append((expected[index], entry))
    missing = [s for i, s in enumerate(expected) if i not in used]
    return pairs, missing, extra


def diff(truth: dict, output: dict) -> dict:
    """Compare an AgentOutput against GroundTruth for the same source."""
    if truth.get("source") != output.get("source"):
        raise ValueError(
            f"source mismatch: truth={truth.get('source')!r} output={output.get('source')!r}")

    field_diffs: list[dict] = []

    def record(field, expected, actual):
        field_diffs.append({"field": field, "expected": expected, "actual": actual})

    if truth["overall_status"] != output.get("overall_status"):
        record("overall_status", truth["overall_status"], output.get("overall_status"))

    summary_diffs = {}
    actual_summary = output.get("enterprise_summary") or {}
    for name in SUMMARY_FIELDS:
        expected, actual = truth["enterprise_summary"][name], actual_summary.get(name)
        if expected != actual:
            delta = actual - expected if isinstance(actual, int) else None
            summary_diffs[name] = {"expected": expected, "actual": actual, "delta": delta}
            record(f"enterprise_summary.{name}", expected, actual)

    pairs, missing, extra = _match_services(truth["services"], output.get("services") or [])

    service_diffs = []
    for expected, actual in pairs:
        if expected["status"] != actual.get("status"):
            service_diffs.append({
                "id": expected["id"], "name": expected["name"],
                "expected": expected["status"], "actual": actual.get("status"),
            })
            record(f"services[{expected['id']}].status", expected["status"], actual.get("status"))

    def brief(s):
        return {"id": s.get("id"), "name": s.get("name"), "status": s.get("status")}

    for s in missing:
        record(f"services[{s.get('id') or s.get('name')}]", s.get("status"), None)
    for s in extra:
        record(f"services[{s.get('id') or s.get('name')}]", None, s.get("status"))

    return {
        "drifted": bool(field_diffs),
        "source": truth["source"],
        "agent_config": output.get("agent_config"),
        "field_diffs": field_diffs,
        "summary_diffs": summary_diffs,
        "service_diffs": service_diffs,
        "missing_services": [brief(s) for s in missing],
        "extra_services": [brief(s) for s in extra],
    }
