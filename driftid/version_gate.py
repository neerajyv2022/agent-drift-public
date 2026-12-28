"""Agent-version drift identifier.

Compares a candidate agent version against the version it would replace, on
the same inputs, service by service, and scores the candidate with two
buckets taken from the baseline:

  acceptable    services the baseline reported correctly. A candidate that
                gets one of these wrong has regressed.
  unacceptable  services the baseline reported wrongly. A candidate that gets
                one of these right has repaired it.

"Correctly" is decided by ground truth, never by the baseline itself. The
version diff (where the two agents disagree) needs no ground truth and is
reported too, so the gap between "it changed" and "it is wrong" stays
visible.
"""

from __future__ import annotations

from collections import Counter


def _by_id(report: dict) -> dict:
    return {s["id"]: s["status"] for s in report.get("services") or []}


def compare(source: str, truth: dict, baseline: dict, candidate: dict) -> dict:
    expected = {s["id"]: s["status"] for s in truth["services"]}
    base, cand = _by_id(baseline), _by_id(candidate)

    acceptable = [i for i in expected if base.get(i) == expected[i]]
    unacceptable = [i for i in expected if base.get(i) != expected[i]]
    regressed = [i for i in acceptable if cand.get(i) != expected[i]]
    repaired = [i for i in unacceptable if cand.get(i) == expected[i]]
    disagreements = [i for i in expected if base.get(i) != cand.get(i)]

    return {
        "source": source,
        "services": len(expected),
        "acceptable": len(acceptable),
        "unacceptable": len(unacceptable),
        "regressed": regressed,
        "repaired": repaired,
        "disagreements": disagreements,
        "baseline_overall": baseline.get("overall_status"),
        "candidate_overall": candidate.get("overall_status"),
    }


def summarize(per_source: list[dict]) -> dict:
    """Roll per-source results up to one verdict for the promotion."""
    total = sum(r["services"] for r in per_source)
    acceptable = sum(r["acceptable"] for r in per_source)
    unacceptable = sum(r["unacceptable"] for r in per_source)
    regressed = sum(len(r["regressed"]) for r in per_source)
    repaired = sum(len(r["repaired"]) for r in per_source)
    return {
        "services": total,
        "acceptable": acceptable,
        "unacceptable": unacceptable,
        "regressed": regressed,
        "regression_rate": regressed / acceptable if acceptable else None,
        "repaired": repaired,
        "repair_rate": repaired / unacceptable if unacceptable else None,
        "disagreements": sum(len(r["disagreements"]) for r in per_source),
        "regressed_by_source": dict(Counter(
            {r["source"]: len(r["regressed"]) for r in per_source if r["regressed"]})),
        "tiles_changed": sorted(
            (r["source"], r["baseline_overall"], r["candidate_overall"])
            for r in per_source if r["baseline_overall"] != r["candidate_overall"]),
        "drifted": regressed > 0,
    }
