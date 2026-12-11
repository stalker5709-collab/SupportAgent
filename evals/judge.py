"""Rules check for a future eval run. This is not an independent judge.

It calls the same policy_check the Agent Core already uses.
The historical JSON files were scored by the previous agent's check_policy.
"""

from __future__ import annotations

from typing import Any

from triage_agent.tools.policy_check import policy_check


def rules_judge(category: str, draft: str, agent_policy: dict[str, Any]) -> dict[str, Any]:
    rules = policy_check(category, draft or "")
    reported = bool((agent_policy or {}).get("compliant", False))
    return {
        "compliant": rules["compliant"],
        "violations": rules["violations"],
        "agrees_with_agent": rules["compliant"] == reported,
        "source": "rules",
        "independent": False,
    }
