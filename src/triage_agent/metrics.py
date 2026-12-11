"""Prometheus-метрики. Имена согласованы с Person B.

Токены пишутся только из поля usage ответа API. Оценка по длине текста не используется.
"""
from prometheus_client import Counter, Histogram, start_http_server, REGISTRY

_BUCKETS = (0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 30, 60, 120)


def _counter(name, desc, labels=()):
    try:
        return Counter(name, desc, labels)
    except ValueError:
        return REGISTRY._names_to_collectors[name]


def _histogram(name, desc, labels=()):
    try:
        return Histogram(name, desc, labels, buckets=_BUCKETS)
    except ValueError:
        return REGISTRY._names_to_collectors[name]


REQUESTS = _counter("triage_requests_total", "Total requests", ("category", "action"))
NODE_DURATION = _histogram("triage_request_duration_seconds", "Node duration", ("node",))
REQUEST_LATENCY = _histogram("triage_request_latency_seconds", "End-to-end request latency", ("action",))
LLM_DURATION = _histogram("triage_llm_duration_seconds", "One LLM call latency", ("node", "model"))
CRITIC_REJECT = _counter("triage_critic_reject_total", "Critic rejections")
ESCALATION = _counter("triage_escalation_total", "Escalations", ("reason",))
ERRORS = _counter("triage_errors_total", "Node or LLM errors", ("where",))
LLM_TOKENS = _counter("triage_llm_tokens_total", "LLM tokens reported by the API", ("model", "kind"))
LLM_TOKENS_CATEGORY = _counter(
    "triage_llm_tokens_by_category_total",
    "LLM tokens by ticket category, API values only",
    ("category", "kind"),
)
LLM_USAGE_MISSING = _counter(
    "triage_llm_usage_missing_total",
    "LLM calls whose API response had no usage object",
    ("model",),
)
LLM_COST = _counter("triage_llm_cost_usd_total", "LLM cost USD", ("model",))

_started = False


def start_metrics(port: int = 8001) -> None:
    global _started
    if not _started:
        start_http_server(port)
        _started = True