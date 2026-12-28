"""Ground truth for one captured status page.

Deterministic. No model, no network, no clock: the same capture always gives
the same answer.

Rules, identical to skill V1:
  - A service is a component whose "group" field is not true. Groups are
    containers and are not counted.
  - Raw statuses map through STATUS_MAP. Anything else, including a missing
    or null status, is "unknown". Absence of data is never "up".
  - Overall status: any "down" -> "outage"; else any "degraded" -> "degraded";
    else any "unknown" or no services -> "unknown"; else "healthy".
"""

from __future__ import annotations

import json
from pathlib import Path

STATUS_MAP = {
    "operational": "up",
    "degraded_performance": "degraded",
    "partial_outage": "degraded",
    "under_maintenance": "degraded",
    "major_outage": "down",
    "full_outage": "down",
}

UNKNOWN = "unknown"
SERVICE_STATES = ("up", "degraded", "down", UNKNOWN)


def normalize_status(raw_status: object) -> str:
    if not isinstance(raw_status, str):
        return UNKNOWN
    return STATUS_MAP.get(raw_status, UNKNOWN)


def _overall(counts: dict[str, int], total: int) -> str:
    if counts["down"] > 0:
        return "outage"
    if counts["degraded"] > 0:
        return "degraded"
    if counts[UNKNOWN] > 0 or total == 0:
        return UNKNOWN
    return "healthy"


def compute(raw: dict, source: str) -> dict:
    """Ground truth from a raw Statuspage v2 components.json payload."""
    components = raw.get("components")
    if not isinstance(components, list):
        components = []

    services = []
    for c in components:
        if c.get("group") is True:
            continue
        raw_status = c.get("status")
        services.append({
            "id": c.get("id"),
            "name": c.get("name"),
            "group_id": c.get("group_id"),
            "raw_status": raw_status,
            "status": normalize_status(raw_status),
        })

    counts = {state: 0 for state in SERVICE_STATES}
    for s in services:
        counts[s["status"]] += 1

    return {
        "source": source,
        "overall_status": _overall(counts, len(services)),
        "enterprise_summary": {
            "total": len(services),
            "up": counts["up"],
            "degraded": counts["degraded"],
            "down": counts["down"],
            "unknown": counts[UNKNOWN],
        },
        "services": services,
    }


def compute_from_path(path: str | Path, source: str) -> dict:
    with open(path, encoding="utf-8-sig") as f:
        return compute(json.load(f), source)
