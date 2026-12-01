"""CLI: один тикет → граф → JSON."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from triage_agent.graph import build_graph
from triage_agent import metrics


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--subject", default="Проблема с возвратом")
    p.add_argument("--body",
                   default="Здравствуйте, оформил возврат 5 дней назад, деньги не пришли. Заказ #12345.")
    p.add_argument("--ticket-id", default="T-001")
    p.add_argument("--user-id", default="U-001")
    p.add_argument("--locale", default="ru")
    p.add_argument("--metrics-port", type=int, default=8001)
    args = p.parse_args()

    metrics.start_metrics(args.metrics_port)
    graph = build_graph()
    result = graph.invoke({
        "ticket_id": args.ticket_id,
        "user_id": args.user_id,
        "subject": args.subject,
        "body": args.body,
        "locale": args.locale,
        "iteration": 0,
        "token_usage": {},
        "latency_ms": {},
    })

    out = {
        "ticket_id": result.get("ticket_id"),
        "category": result.get("category"),
        "router_confidence": result.get("router_confidence"),
        "complexity": result.get("complexity"),
        "model_for_draft": result.get("model_for_draft"),
        "action": result.get("action"),
        "draft_response": result.get("draft_response"),
        "citations": result.get("citations", []),
        "policy_check": result.get("policy_check", {}),
        "critic_verdict": result.get("critic_verdict"),
        "critic_violations": result.get("critic_violations", []),
        "escalation_reason": result.get("escalation_reason"),
        "confidence": result.get("confidence"),
        "token_usage": result.get("token_usage", {}),
        "latency_ms": result.get("latency_ms", {}),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))

    metrics.REQUESTS.labels(
        category=out["category"] or "unknown",
        action=out["action"] or "unknown",
    ).inc()


if __name__ == "__main__":
    main()