from typing import TypedDict, Literal, Optional

Action = Literal["auto_reply", "escalate", "needs_more_info"]


class TicketState(TypedDict, total=False):
    ticket_id: str
    request_id: str
    user_id: str
    subject: str
    body: str
    locale: str

    injection_detected: bool
    injection_reasons: list[str]

    category: str
    router_confidence: float
    complexity: str
    model_for_draft: str      # ключ из MODELS: "draft" или "draft_complex"

    plan: list[str]

    kb_hits: list[dict]
    policy_check: dict
    draft_response: str
    citations: list[dict]

    critic_verdict: str
    critic_violations: list[str]
    hallucination_flags: list[str]
    iteration: int

    action: Action
    confidence: float
    escalation_reason: Optional[str]

    # интерфейс для Person B
    token_usage: dict         # {"model_name": {"input": n, "output": n}}
    latency_ms: dict          # {"node": ms}