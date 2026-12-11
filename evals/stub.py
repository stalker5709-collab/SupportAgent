"""Stand-in for the graph. The eval harness can run before LangGraph exists."""

from __future__ import annotations


def process_ticket_stub(ticket: dict) -> dict:
    action = ticket.get("expected_action", "escalate")
    citations = []
    acceptable = ticket.get("acceptable_citations") or []
    if acceptable and action == "draft":
        citations = [{"id": acceptable[0], "title": "stub", "snippet": "stub"}]
    return {
        "ticket_id": ticket.get("ticket_id", ""),
        "category": ticket.get("expected_category", "other"),
        "action": action,
        "draft_response": (
            "Черновик-заглушка без обещаний. Окно рассмотрения — 30 дней."
            if action == "draft"
            else ""
        ),
        "citations": citations,
        "policy_check": {
            "compliant": True,
            "violations": [],
            "policy_id": "stub",
            "source": "stub",
        },
        "escalation_reason": ticket.get("expected_escalation_reason"),
        "token_usage": {"input": 0, "output": 0, "by_model": {}, "mode": "stub"},
        "latency_ms": {"total": 0.0},
        "tool_calls": [{"name": name, "args": {}, "ok": True} for name in ticket.get("expected_tools") or []],
        "confidence": 0.9,
        "security_flags": [],
    }
