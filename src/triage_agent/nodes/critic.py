from pathlib import Path
from ..llm.client import chat_json
from .. import metrics

PROMPT = Path("prompts/critic.md").read_text(encoding="utf-8")


def critic_node(state):
    kb_context = "\n\n".join(
        f"[{h['kb_id']}] {h['title']}\n{h['span']}" for h in state.get("kb_hits", [])
    ) or "(no KB hits)"

    messages = [
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": (
            f"Category: {state.get('category', 'other')}\n"
            f"Ticket: {state['body']}\n\n"
            f"Draft reply:\n{state.get('draft_response', '')}\n\n"
            f"Policy check: {state.get('policy_check', {})}\n\n"
            f"KB sources:\n{kb_context}\n\n"
            f"Return JSON verdict."
        )},
    ]
    parsed, _ = chat_json("critic", messages, state, node="critic")
    verdict = parsed.get("verdict", "escalate")
    if verdict not in {"ok", "reject", "escalate"}:
        verdict = "escalate"
    if verdict == "reject":
        metrics.CRITIC_REJECT.inc()
    update = {
        "critic_verdict": verdict,
        "critic_violations": parsed.get("violations", []) or [],
        "hallucination_flags": parsed.get("hallucination_flags", []) or [],
        "iteration": state.get("iteration", 0) + 1,
    }
    if verdict == "ok":
        update["action"] = "auto_reply"
        update["confidence"] = round(state.get("router_confidence", 0.7), 2)
    return update