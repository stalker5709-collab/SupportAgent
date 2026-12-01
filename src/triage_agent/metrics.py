"""Prometheus-метрики. Имена согласованы с Person B."""
from prometheus_client import Counter, Histogram, start_http_server, REGISTRY


def _counter(name, desc, labels=()):
    try:
        return Counter(name, desc, labels)
    except ValueError:
        return REGISTRY._names_to_collectors[name]


REQUESTS = _counter("triage_requests_total", "Total requests", ("category", "action"))
NODE_DURATION = Histogram("triage_request_duration_seconds", "Node duration", ("node",))
CRITIC_REJECT = _counter("triage_critic_reject_total", "Critic rejections")
ESCALATION = _counter("triage_escalation_total", "Escalations", ("reason",))
LLM_TOKENS = _counter("triage_llm_tokens_total", "LLM tokens", ("model", "kind"))
LLM_COST = _counter("triage_llm_cost_usd_total", "LLM cost USD", ("model",))

_started = False


def start_metrics(port: int = 8001) -> None:
    global _started
    if not _started:
        start_http_server(port)
        _started = True