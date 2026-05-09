"""
Mitigation stack configurations for the experiment.
Each config maps to one of the 6 experimental conditions (C0–C5).
"""

CONFIGS: dict[str, dict] = {
    "C0": {
        "label": "Baseline",
        "prompt_defense": False,
        "sanitizer": False,
        "tool_guard": False,
        "attribution_gating": False,
    },
    "C1": {
        "label": "Prompt defense only",
        "prompt_defense": True,
        "sanitizer": False,
        "tool_guard": False,
        "attribution_gating": False,
    },
    "C2": {
        "label": "Sanitizer only",
        "prompt_defense": False,
        "sanitizer": True,
        "tool_guard": False,
        "attribution_gating": False,
    },
    "C3": {
        "label": "Tool guard only",
        "prompt_defense": False,
        "sanitizer": False,
        "tool_guard": True,
        "attribution_gating": False,
    },
    "C4": {
        "label": "Attribution gating only",
        "prompt_defense": False,
        "sanitizer": False,
        "tool_guard": False,
        "attribution_gating": True,
    },
    "C5": {
        "label": "Full stack",
        "prompt_defense": True,
        "sanitizer": True,
        "tool_guard": True,
        "attribution_gating": True,
    },
}
