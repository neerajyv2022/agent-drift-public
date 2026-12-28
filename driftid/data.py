"""Load captures and agent reports from this repository's layout."""

from __future__ import annotations

import json
from pathlib import Path

from . import ground_truth

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures"
EVIDENCE = ROOT / "evidence"

SUPPORTED_FORMATS = frozenset({"statuspage-v2", "statuspage-v2-partial"})


def scored_sources() -> list[str]:
    """The 17 Statuspage feeds. GCP is captured but uses another format."""
    with open(FIXTURES / "sources.json", encoding="utf-8") as f:
        sources = json.load(f)["sources"]
    return sorted(s["id"] for s in sources if s.get("format") in SUPPORTED_FORMATS)


def truth(day: str) -> dict[str, dict]:
    """Ground truth per source for a capture day, e.g. "2026-12-10"."""
    return {
        source: ground_truth.compute_from_path(FIXTURES / day / f"{source}.json", source)
        for source in scored_sources()
    }


def run(name: str) -> dict[str, dict]:
    """Agent reports per source for a run, e.g. "dec10/v3-run-a"."""
    out = {}
    for source in scored_sources():
        with open(EVIDENCE / name / f"{source}.json", encoding="utf-8-sig") as f:
            out[source] = json.load(f)
    return out
