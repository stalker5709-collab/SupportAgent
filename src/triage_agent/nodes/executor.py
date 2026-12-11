from pathlib import Path
from ..llm.client import chat_json
from ..observability.tracing import span
from ..tools.kb_search import kb_search
from ..tools.policy_check import policy_check

PROMPT = Path("prompts/executor.md").read_text(encoding="utf-8")


def executor_node(state):
    query = f"{state['subject']} {state['body']}"
    with span("tool.kb_search", {"request_id": state.get("request_id"), "node": "executor"}):
        hits = kb_search(query, state.get("locale", "ru"))
    kb_context = "\n\n".join(
        f"[{h['kb_id']}] {h['title']}\n{h['span']}" for h in hits
    ) or "(нет релевантных статей)"

    messages = [
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": (
            f"Locale: {state.get('locale', 'ru')}\n"
            f"Category: {state.get('category', 'other')}\n\n"
            f"Ticket:\nSubject: {state['subject']}\nBody: {state['body']}\n\n"
            f"Knowledge base:\n{kb_context}\n\n"
            f"Return JSON: draft + citations."
        )},
    ]
    parsed, _ = chat_json(
        state.get("model_for_draft", "draft"), messages, state, node="executor"
    )
    draft = parsed.get("draft", "") or ""
    citations = parsed.get("citations", []) or []
    with span("tool.policy_check", {"request_id": state.get("request_id"), "node": "executor"}):
        pc = policy_check(state.get("category", "other"), draft)
    return {
        "kb_hits": hits,
        "draft_response": draft,
        "citations": citations,
        "policy_check": pc,
    }