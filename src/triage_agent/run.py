"""CLI: один тикет → граф → JSON.

По умолчанию процесс завершается: так устроен исходный CLI, и tests/test_smoke.py
ждёт код возврата. Постоянный сервер метрик — явный флаг --hold.
"""
import argparse
import json
import logging
import sys
import threading
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from triage_agent.graph import build_graph
from triage_agent import metrics
from triage_agent.observability.logging_setup import current_trace_id, setup_logging
from triage_agent.observability.tracing import force_flush, span

sys.path.insert(0, str(PROJECT_ROOT))
from observability.process_lock import refuse_if_running, stop, write_pid, clear_pid


def _load_requests(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _one(graph, logger, ticket: dict) -> dict:
    request_id = ticket.get("ticket_id") or "local"
    started = time.perf_counter()
    try:
        with span("request", {"request_id": request_id, "ticket_id": request_id}):
            logger.info(
                "request start",
                extra={"event": "request_start", "request_id": request_id,
                       "trace_id": current_trace_id()},
            )
            result = graph.invoke({
                "ticket_id": request_id,
                "request_id": request_id,
                "user_id": ticket.get("user_id") or "local-user",
                "subject": ticket.get("subject") or "",
                "body": ticket.get("body") or "",
                "locale": ticket.get("locale") or "ru",
                "iteration": 0,
                "token_usage": {},
                "latency_ms": {},
            })
    except Exception:
        metrics.ERRORS.labels(where="request").inc()
        logger.error(
            "request error",
            extra={"event": "request_error", "request_id": request_id,
                   "where": "request", "trace_id": current_trace_id()},
        )
        force_flush()
        raise
    elapsed = time.perf_counter() - started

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

    action = out["action"] or "unknown"
    metrics.REQUESTS.labels(
        category=out["category"] or "unknown",
        action=action,
    ).inc()
    metrics.REQUEST_LATENCY.labels(action=action).observe(elapsed)
    logger.info(
        "request end",
        extra={"event": "request_end", "request_id": request_id, "action": action,
               "category": out.get("category") or "", "trace_id": current_trace_id()},
    )
    force_flush()
    print(
        f"DONE {out.get('ticket_id')} action={action} category={out.get('category')} seconds={elapsed:.1f}",
        file=sys.stderr,
        flush=True,
    )
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--subject", default="Проблема с возвратом")
    p.add_argument("--body",
                   default="Здравствуйте, оформил возврат 5 дней назад, деньги не пришли. Заказ #12345.")
    p.add_argument("--ticket-id", default="T-001")
    p.add_argument("--user-id", default="U-001")
    p.add_argument("--locale", default="ru")
    p.add_argument("--metrics-port", type=int, default=8001)
    p.add_argument("--requests", type=Path, default=None,
                   help="JSONL of tickets. When set, the single CLI ticket is not sent.")
    p.add_argument("--hold", action="store_true",
                   help="Keep /metrics open after the tickets. Default exits for the smoke tests.")
    p.add_argument("--stop", action="store_true", help="Stop the process started with --hold.")
    args = p.parse_args()

    if args.stop:
        raise SystemExit(stop("agent"))
    if args.hold and refuse_if_running("agent"):
        raise SystemExit(1)

    logger = setup_logging(PROJECT_ROOT)
    held = False
    try:
        try:
            metrics.start_metrics(args.metrics_port)
        except OSError as exc:
            print(f"Порт {args.metrics_port} занят ({exc}). Остановите процесс: python -m triage_agent.run --stop",
                  file=sys.stderr)
            raise SystemExit(1)
        if args.hold:
            write_pid("agent")
            held = True
        graph = build_graph()
        if args.requests:
            tickets = _load_requests(args.requests)
        else:
            tickets = [{
                "ticket_id": args.ticket_id,
                "user_id": args.user_id,
                "subject": args.subject,
                "body": args.body,
                "locale": args.locale,
            }]
        for ticket in tickets:
            _one(graph, logger, ticket)
        if not args.hold:
            return
        print(f"HOLD metrics on :{args.metrics_port}", flush=True)
        threading.Event().wait()
    finally:
        if held:
            clear_pid("agent")
        logging.shutdown()


if __name__ == "__main__":
    main()