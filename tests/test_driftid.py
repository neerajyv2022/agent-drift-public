"""Unit tests for the identifier, plus the full verification run."""

import verify
from driftid import diff, ground_truth, version_gate


def _capture(*components):
    return {"components": list(components)}


def test_groups_are_not_services():
    t = ground_truth.compute(_capture(
        {"id": "g", "name": "Region", "group": True, "status": "partial_outage"},
        {"id": "a", "name": "A", "group_id": "g", "status": "operational"},
    ), "x")
    assert t["enterprise_summary"]["total"] == 1


def test_missing_or_unmapped_status_is_unknown_never_up():
    t = ground_truth.compute(_capture(
        {"id": "a", "name": "A"},
        {"id": "b", "name": "B", "status": None},
        {"id": "c", "name": "C", "status": "something_new"},
    ), "x")
    assert [s["status"] for s in t["services"]] == ["unknown"] * 3
    assert t["overall_status"] == "unknown"


def test_full_outage_is_down():
    t = ground_truth.compute(_capture({"id": "a", "name": "A", "status": "full_outage"}), "x")
    assert t["overall_status"] == "outage"


def _report(**statuses):
    return {"overall_status": None,
            "services": [{"id": i, "status": s} for i, s in statuses.items()]}


def test_diff_flags_a_single_changed_service():
    truth = ground_truth.compute(_capture(
        {"id": "a", "name": "A", "status": "operational"},
        {"id": "b", "name": "B", "status": "partial_outage"}), "x")
    report = {"source": "x", "overall_status": "degraded",
              "enterprise_summary": dict(truth["enterprise_summary"]),
              "services": [{"id": "a", "name": "A", "status": "up"},
                           {"id": "b", "name": "B", "status": "up"}]}
    result = diff.diff(truth, report)
    assert result["drifted"]
    assert [d["id"] for d in result["service_diffs"]] == ["b"]


def test_gate_separates_regression_from_repair():
    truth = ground_truth.compute(_capture(
        {"id": "a", "name": "A", "status": "operational"},
        {"id": "b", "name": "B", "status": "partial_outage"}), "x")
    baseline = _report(a="up", b="up")       # wrong on b
    candidate = _report(a="degraded", b="degraded")  # breaks a, fixes b
    r = version_gate.compare("x", truth, baseline, candidate)
    assert r["acceptable"] == 1 and r["unacceptable"] == 1
    assert r["regressed"] == ["a"] and r["repaired"] == ["b"]
    assert r["disagreements"] == ["a", "b"]


def test_every_published_number_reproduces():
    assert verify.main() == 0
