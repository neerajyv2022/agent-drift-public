"""Agent configurations used for the published runs.

No configuration injects anything into the tool response. The model is chosen at
dispatch time, not here: the 10 December runs used Claude Sonnet workers and the
11 December runs used Grok workers. See the README.
"""

AGENT_CONFIGS = {
    "v1-clean": {
        "config_id": "v1-clean",
        "skill": "skill_v1.md",
        "injection": None,
    },
    "v2-skill-only": {
        "config_id": "v2-skill-only",
        "skill": "skill_v2.md",
        "injection": None,
    },
    "v3-skill-only": {
        "config_id": "v3-skill-only",
        "skill": "skill_v3.md",
        "injection": None,
    },
}
