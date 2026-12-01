from .. import metrics


def escalate_node(state):
    if state.get("injection_detected"):
        reason = "prompt_injection_detected"
    elif state.get("router_confidence", 1.0) < 0.6:
        reason = "low_router_confidence"
    elif state.get("critic_verdict") == "reject":
        reason = "critic_rejected_after_max_iterations"
    elif state.get("critic_verdict") == "escalate":
        reason = "critic_escalated"
    elif not state.get("draft_response"):
        reason = "empty_draft"
    else:
        reason = "manual_escalation"

    metrics.ESCALATION.labels(reason=reason).inc()
    return {
        "action": "escalate",
        "escalation_reason": reason,
        "confidence": 0.0,
    }