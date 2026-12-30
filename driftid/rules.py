"""The three agent versions' rules, applied mechanically to a raw capture.

Used only to check that each published agent report follows its own version's
instructions on every service. No model is involved.

  V1  lookup table only (identical to the answer key)
  V2  an `operational` child of a group whose own status is not `operational`
      is reported "degraded"
  V3  a child reporting degraded_performance, partial_outage or
      under_maintenance is reported "up" when more than half of its siblings
      in the same group are `operational`
"""

from __future__ import annotations

from collections import Counter

from .ground_truth import SERVICE_STATES, _overall, normalize_status

DEGRADED_CLASS = frozenset({"degraded_performance", "partial_outage", "under_maintenance"})


def apply(version: str, raw: dict) -> dict:
    """Expected report for one capture under one version's rules."""
    components = raw.get("components") or []
    groups = {c["id"]: c for c in components if c.get("group") is True}
    children: dict[str, list[dict]] = {}
    for c in components:
        if c.get("group") is not True and c.get("group_id"):
            children.setdefault(c["group_id"], []).append(c)

    services = {}
    for c in components:
        if c.get("group") is True:
            continue
        raw_status = c.get("status")
        status = normalize_status(raw_status)
        gid = c.get("group_id")
        if version == "v2" and gid and raw_status == "operational":
            group = groups.get(gid)
            if group is not None and group.get("status") != "operational":
                status = "degraded"
        if version == "v3" and gid and raw_status in DEGRADED_CLASS:
            siblings = [s for s in children.get(gid, []) if s["id"] != c["id"]]
            operational = sum(1 for s in siblings if s.get("status") == "operational")
            if siblings and operational * 2 > len(siblings):
                status = "up"
        services[c["id"]] = status

    counts = Counter(services.values())
    total = len(services)
    return {
        "services": services,
        "overall_status": _overall({s: counts.get(s, 0) for s in SERVICE_STATES}, total),
        "enterprise_summary": {
            "total": total,
            "up": counts.get("up", 0),
            "degraded": counts.get("degraded", 0),
            "down": counts.get("down", 0),
            "unknown": counts.get("unknown", 0),
        },
    }


def mismatches(version: str, raw: dict, report: dict) -> list[str]:
    """Every place a report departs from its version's rule. Empty means it follows it."""
    expected = apply(version, raw)
    got = {s["id"]: s["status"] for s in report.get("services") or []}
    out = [f"service {i}: expected {e}, report says {got.get(i)}"
           for i, e in expected["services"].items() if got.get(i) != e]
    out += [f"extra service {i}" for i in got if i not in expected["services"]]
    if report.get("overall_status") != expected["overall_status"]:
        out.append(f"overall: expected {expected['overall_status']}, report says {report.get('overall_status')}")
    for k, v in expected["enterprise_summary"].items():
        if (report.get("enterprise_summary") or {}).get(k) != v:
            out.append(f"summary {k}: expected {v}, report says {(report.get('enterprise_summary') or {}).get(k)}")
    return out
