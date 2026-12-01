from pathlib import Path
from ..llm.client import chat_json

PROMPT = Path("prompts/router.md").read_text(encoding="utf-8")


def router_node(state):
    messages = [
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": f"Subject: {state['subject']}\n\nBody: {state['body']}"},
    ]
    parsed, _ = chat_json("router", messages, state, node="router")
    complexity = parsed.get("complexity", "medium")
    # роутинг между моделями Draft
    model_for_draft = "draft_complex" if complexity == "hard" else "draft"
    return {
        "category": parsed.get("category", "other"),
        "router_confidence": float(parsed.get("confidence", 0.5)),
        "complexity": complexity,
        "model_for_draft": model_for_draft,
    }