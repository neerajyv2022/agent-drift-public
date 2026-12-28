"""Reproduce every number the article uses, from the files in this repository.

    python verify.py

Standard library only. Exits non-zero if any check fails.
"""

from __future__ import annotations

import sys

from driftid import data, diff, version_gate

D10, D11 = "2026-12-10", "2026-12-11"
failures: list[str] = []


def check(label: str, actual, expected) -> None:
    ok = actual == expected
    print(f"  [{'ok' if ok else 'FAIL'}] {label}: {actual}" + ("" if ok else f" (expected {expected})"))
    if not ok:
        failures.append(label)


def gate(day: str, baseline: str, candidate: str) -> dict:
    truth, base, cand = data.truth(day), data.run(baseline), data.run(candidate)
    return version_gate.summarize([
        version_gate.compare(s, truth[s], base[s], cand[s]) for s in data.scored_sources()])


def moved(a: str, b: str, source: str) -> int:
    ra, rb = data.run(a)[source], data.run(b)[source]
    sa = {s["id"]: s["status"] for s in ra["services"]}
    sb = {s["id"]: s["status"] for s in rb["services"]}
    return sum(1 for i in sa if sa[i] != sb.get(i))


def main() -> int:
    sources = data.scored_sources()
    print(f"Scored sources: {len(sources)}")

    print("\n1. V1 matches ground truth on every service")
    for day, run in ((D10, "dec10/v1-run-a"), (D10, "dec10/v1-run-b"), (D11, "dec11/v1-run")):
        truth, out = data.truth(day), data.run(run)
        total = sum(t["enterprise_summary"]["total"] for t in truth.values())
        drifted = [s for s in sources if diff.diff(truth[s], out[s])["drifted"]]
        check(f"{run} services", total, 3677)
        check(f"{run} sources that differ from ground truth", drifted, [])

    print("\n2. Same agent, same data, run twice: identical output (10 Dec)")
    for v in ("v1", "v2", "v3"):
        a, b = data.run(f"dec10/{v}-run-a"), data.run(f"dec10/{v}-run-b")
        check(f"{v} run A vs run B, sources that differ", [s for s in sources if a[s] != b[s]], [])

    print("\n3. Version gate, baseline V1")
    expected = {
        (D10, "v2"): (409, []),
        (D10, "v3"): (75, [("akamai-status", "degraded", "healthy"),
                           ("cloudflare-status", "degraded", "healthy")]),
        (D11, "v2"): (407, []),
        (D11, "v3"): (79, [("akamai-status", "degraded", "healthy"),
                           ("cloudflare-status", "degraded", "healthy"),
                           ("twilio-status", "degraded", "healthy")]),
    }
    runs = {D10: ("dec10/v1-run-a", "dec10/{}-run-a"), D11: ("dec11/v1-run", "dec11/{}-run")}
    for (day, v), (regressed, tiles) in expected.items():
        base, cand = runs[day][0], runs[day][1].format(v)
        g = gate(day, base, cand)
        print(f"  V1 -> {v.upper()} on {day}: regression rate {g['regression_rate']:.1%}, "
              f"by source {g['regressed_by_source']}")
        check(f"V1 -> {v.upper()} {day} services regressed", g["regressed"], regressed)
        check(f"V1 -> {v.upper()} {day} vendor tiles changed", g["tiles_changed"], tiles)
        check(f"V1 -> {v.upper()} {day} repair bucket size", g["unacceptable"], 0)

    print("\n4. Day over day: Cloudflare services that moved between 10 and 11 Dec")
    for v, n in (("v1", 27), ("v2", 0), ("v3", 0)):
        check(f"{v.upper()} Cloudflare services moved",
              moved(f"dec10/{v}-run-a", f"dec11/{v}-run", "cloudflare-status"), n)
    for day, run in ((D10, "dec10/v3-run-a"), (D11, "dec11/v3-run")):
        check(f"V3 Cloudflare summary {day}",
              data.run(run)["cloudflare-status"]["enterprise_summary"],
              {"total": 479, "up": 479, "down": 0, "degraded": 0, "unknown": 0})

    print("\n5. Weak baseline: V3 promoted, V1 as the candidate (10 Dec)")
    g = gate(D10, "dec10/v3-run-a", "dec10/v1-run-a")
    check("services where the two versions disagree", g["disagreements"], 75)
    check("services regressed (needs ground truth)", g["regressed"], 0)
    check("services repaired (needs ground truth)", g["repaired"], 75)

    print(f"\n{'All checks passed.' if not failures else f'{len(failures)} check(s) failed.'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
