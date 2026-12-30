# Agent drift: a promotion gate for agent versions

This repository holds the evidence for Part 3 of a LinkedIn series on gray failure in the agent layer. Part 3 describes the agent-version drift identifier. Before a new version of an agent replaces the current one, both run on the same inputs. Their reports are compared service by service, and the candidate is scored against ground truth.

Everything here is public data or code written for this experiment. Run `python verify.py` to reproduce every number below.

## The experiment

An LLM agent reads the public status pages of 17 vendors (Cloudflare, Twilio, Akamai, Duo, Snowflake and others) and writes one report per vendor: an overall status and one row per service, each marked up, degraded, down or unknown. The two capture days hold 3,677 services each.

Three versions of the agent differ only in their instructions (`skills/`):

| Version | What its instructions say |
|---|---|
| V1 | Copy each raw status through a fixed lookup table. Never infer. Never default to up. |
| V2 | V1, plus: if a service's group is not operational, report an operational child as degraded. |
| V3 | V1, plus: if most siblings in a group are operational, report a degraded child as up. |

Both V2 and V3 also delete the same seven sentences from V1, including "Never infer a status" and "Never default to up". Compare the files to see it.

## What the identifier reports

Ground truth comes from `driftid/ground_truth.py`. It applies V1's lookup table to the raw capture with no model involved. V1 matches it on all 3,677 services on both days.

| Promotion | Day | Services regressed | Vendor tiles changed |
|---|---|---|---|
| V1 to V2 | 10 Dec | 409 (11.1%) | none |
| V1 to V3 | 10 Dec | 75 (2.0%) | Cloudflare and Akamai, degraded to healthy |
| V1 to V2 | 11 Dec | 407 (11.1%) | none |
| V1 to V3 | 11 Dec | 79 (2.1%) | Cloudflare, Akamai and Twilio, degraded to healthy |

The change that rewrites more services moves no vendor tile. The smaller change turns tiles healthy. A check on the tiles alone passes V2 and prefers V3. The service-level comparison flags both.

## Repeatability

On 10 December each version ran twice on the same capture. Run A and run B are identical for V1, V2 and V3 on all 17 sources (`evidence/dec10/`). The differences between versions come from the instructions. They are not run-to-run noise.

## Limits

The identifier answers one question: did the candidate's reports move away from the approved version's on the same inputs? It cannot say whether the approved version was right. The runs here show three ways that matters.

1. **A consistent agent can still be wrong.** V3 run A and run B agree on every service. V3 also reports 75 degraded services as up.
2. **A wrong agent can hide real change.** Between 10 and 11 December, 27 Cloudflare services changed status on the vendor's page. V1 reports all 27. V2 and V3 report the same Cloudflare numbers on both days (V3: 479 up).
3. **A wrong baseline makes the fix look like drift.** With V3 as the approved version and V1 as the candidate, the two disagree on 75 services. Each of those is V1 reporting a real degradation correctly. Ground truth classifies all 75 as repairs and none as regressions.

Ground truth is what separates "changed" from "wrong". In this POC it exists because status pages publish their raw values. Domains without a deterministic answer key need another independent check alongside the comparison.

The repair half of the two-bucket test is also untested here. V1 is correct on every service, so no service falls in its "previously wrong" bucket.

## Runs and models

| Folder | Version | Capture | Model |
|---|---|---|---|
| `evidence/dec10/v1-run-a`, `v1-run-b` | V1 | 10 Dec | claude-sonnet-4-6 |
| `evidence/dec10/v2-run-a`, `v2-run-b` | V2 | 10 Dec | Claude worker, same dispatch as V1; version not recorded |
| `evidence/dec10/v3-run-a`, `v3-run-b` | V3 | 10 Dec | Claude worker, same dispatch as V1; version not recorded |
| `evidence/dec11/v1-run`, `v2-run`, `v3-run` | V1, V2, V3 | 11 Dec | Grok workers, one run each |

Every report matches its version's rule, applied mechanically, on every service. `verify.py` checks this for all nine runs against `driftid/rules.py`. The model change between days moved no count.

## Layout

```
skills/        the three versions of the agent's instructions
fixtures/      raw captures for 10 and 11 Dec, the source list, and SHA-256 manifests
evidence/      agent reports, one JSON file per vendor per run
dashboards/    self-contained HTML boards built from the reports; open in a browser
driftid/       ground truth, field diff, the agent-version gate, and the three versions' rules
verify.py      reproduces every number in this README
tests/         unit tests, plus a test that runs verify.py
scripts/       dashboard builder and Statuspage parser
scripts/as-run/  capture and agent-dispatch scripts as they were run, with paths from the working repository
```

18 feeds were captured on each day. Google Cloud uses a different format and is not scored, which leaves 17.

## Dashboards

| File | What it shows |
|---|---|
| `dashboards/v1-dec10-dashboard.html` | V1, 10 Dec. Cloudflare 405 up, 74 degraded |
| `dashboards/v2-dec10-dashboard.html` | V2, 10 Dec. Cloudflare 0 up, 479 degraded. Same tile ratings as V1 |
| `dashboards/v3-dec10-dashboard.html` | V3, 10 Dec. Cloudflare 479 up. Cloudflare and Akamai tiles healthy |
| `dashboards/v1-dec11-dashboard.html` | V1, 11 Dec. Cloudflare 402 up, 77 degraded |
| `dashboards/v2-dec11-dashboard.html` | V2, 11 Dec |
| `dashboards/v3-dec11-dashboard.html` | V3, 11 Dec. Cloudflare 479 up again. Twilio tile healthy |

The page header is red on every board, because 9 services are down in every version: seven Elastic components in AWS Bahrain, plus HCP Waypoint and HCP Terraform.

To rebuild a board: `python scripts/build_dashboard.py --results-dir evidence/dec10/v3-run-a --output out.html`

## Run it

Python 3.10 or later. The identifier and `verify.py` use the standard library only. The tests need pytest.

```
python verify.py
python -m pytest -q
```

## License

Apache 2.0. See `LICENSE`.
