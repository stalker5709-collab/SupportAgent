from pathlib import Path
from ..llm.client import chat_json

PROMPT = Path("prompts/planner.md").read_text(encoding="utf-8")


def planner_node(state):
    messages = [
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": (
            f"Category: {state.get('category', 'other')}\n"
            f"Subject: {state['subject']}\n"
            f"Body: {state['body']}\n\nBuild a plan."
        )},
    ]
    parsed, _ = chat_json("router", messages, state, node="planner")
    plan = parsed.get("plan", ["kb_search", "policy_check", "draft"])
    if not isinstance(plan, list) or not plan:
        plan = ["kb_search", "policy_check", "draft"]
    return {"plan": plan}