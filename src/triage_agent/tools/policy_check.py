import json
from pathlib import Path

POLICIES_PATH = Path("data/policies.json")


def _load() -> dict:
    if not POLICIES_PATH.exists():
        return {}
    return json.loads(POLICIES_PATH.read_text(encoding="utf-8"))


def policy_check(category: str, draft: str) -> dict:
    rules = _load().get(category, [])
    violations = []
    for rule in rules:
        if rule["type"] == "forbidden_phrase":
            if rule["value"].lower() in draft.lower():
                violations.append(rule["message"])
        elif rule["type"] == "required_inclusion":
            if rule["value"].lower() not in draft.lower():
                violations.append(rule["message"])
    return {"compliant": not violations, "violations": violations}