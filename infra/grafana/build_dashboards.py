"""Write the four Grafana dashboards. Run once; the JSON files are what Grafana loads."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "dashboards"
P = {"type": "prometheus", "uid": "prometheus"}
L = {"type": "loki", "uid": "loki"}


def base(uid, title):
    return {
        "uid": uid,
        "title": title,
        "tags": ["triage"],
        "timezone": "browser",
        "schemaVersion": 39,
        "version": 1,
        "refresh": "5s",
        "time": {"from": "now-30m", "to": "now"},
        "panels": [],
    }


def stat(i, title, expr, unit, x, y, w=6):
    return {
        "id": i, "type": "stat", "title": title,
        "datasource": P,
        "gridPos": {"h": 4, "w": w, "x": x, "y": y},
        "targets": [{"refId": "A", "expr": expr, "datasource": P}],
        "fieldConfig": {"defaults": {"unit": unit}, "overrides": []},
        "options": {"reduceOptions": {"calcs": ["lastNotNull"]}, "colorMode": "value", "graphMode": "area"},
    }


def series(i, title, targets, unit, x, y, w=12, h=8):
    return {
        "id": i, "type": "timeseries", "title": title,
        "datasource": P,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "targets": [{"refId": chr(65 + n), "expr": expr, "legendFormat": legend, "datasource": P}
                    for n, (expr, legend) in enumerate(targets)],
        "fieldConfig": {"defaults": {"unit": unit}, "overrides": []},
        "options": {"legend": {"displayMode": "list", "placement": "bottom", "showLegend": True}},
    }


def logs_panel(i, title, expr, x, y, w=24, h=10):
    return {
        "id": i, "type": "logs", "title": title,
        "datasource": L,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "targets": [{"refId": "A", "expr": expr, "datasource": L}],
        "options": {
            "showTime": True, "showLabels": True, "wrapLogMessage": True,
            "prettifyLogMessage": False, "enableLogDetails": True,
            "dedupStrategy": "none", "sortOrder": "Descending",
        },
    }


llm = base("triage-llm-observability", "LLM Observability")
llm["panels"] = [
    stat(1, "Input tokens", 'sum(triage_llm_tokens_total{kind="input"})', "short", 0, 0),
    stat(2, "Output tokens", 'sum(triage_llm_tokens_total{kind="output"})', "short", 6, 0),
    stat(3, "Total tokens", "sum(triage_llm_tokens_total)", "short", 12, 0),
    stat(4, "Tokens per request", "sum(triage_llm_tokens_total) / clamp_min(sum(triage_requests_total), 1)", "short", 18, 0),
    stat(5, "Requests", "sum(triage_requests_total)", "short", 0, 4),
    stat(6, "Errors", "sum(triage_errors_total)", "short", 6, 4),
    stat(7, "API usage missing", "sum(triage_llm_usage_missing_total)", "short", 12, 4),
    stat(8, "LLM latency p95", "histogram_quantile(0.95, sum by (le) (triage_llm_duration_seconds_bucket))", "s", 18, 4),
    series(9, "Tokens over time", [
        ('sum(triage_llm_tokens_total{kind="input"})', "input"),
        ('sum(triage_llm_tokens_total{kind="output"})', "output"),
    ], "short", 0, 8),
    series(10, "Tokens by category", [
        ("sum by (category, kind) (triage_llm_tokens_by_category_total)", "{{category}} {{kind}}"),
    ], "short", 12, 8),
    series(11, "LLM latency p50 / p95 / p99", [
        ("histogram_quantile(0.50, sum by (le) (triage_llm_duration_seconds_bucket))", "p50"),
        ("histogram_quantile(0.95, sum by (le) (triage_llm_duration_seconds_bucket))", "p95"),
        ("histogram_quantile(0.99, sum by (le) (triage_llm_duration_seconds_bucket))", "p99"),
    ], "s", 0, 16),
    series(12, "LLM latency by node", [
        ("histogram_quantile(0.95, sum by (le, node) (triage_llm_duration_seconds_bucket))", "{{node}}"),
    ], "s", 12, 16),
]

infra = base("triage-infrastructure", "Infrastructure")
infra["panels"] = [
    stat(1, "CPU total", 'windows_cpu_usage_percent{core="_Total"}', "percent", 0, 0, 8),
    stat(2, "GPU utilization max", "max(windows_gpu_utilization_percent)", "percent", 8, 0, 8),
    stat(3, "GPU dedicated memory max", "max(windows_gpu_memory_bytes)", "bytes", 16, 0, 8),
    series(4, "CPU by core", [
        ("windows_cpu_usage_percent", "{{core}}"),
    ], "percent", 0, 4),
    series(5, "Process CPU", [
        ("windows_process_cpu_percent", "{{name}}"),
    ], "percent", 12, 4),
    series(6, "GPU utilization by engine", [
        ("windows_gpu_utilization_percent", "{{luid}} {{engine}}"),
    ], "percent", 0, 12),
    series(7, "GPU dedicated memory", [
        ("windows_gpu_memory_bytes", "{{luid}}"),
    ], "bytes", 12, 12),
    series(9, "Host RAM", [
        ("windows_memory_used_bytes", "used"),
        ("windows_memory_available_bytes", "available"),
        ("windows_memory_total_bytes", "total"),
    ], "bytes", 0, 20, 24),
    {
        "id": 8, "type": "text", "title": "Not exposed by Windows counters",
        "gridPos": {"h": 4, "w": 24, "x": 0, "y": 28},
        "options": {"mode": "markdown", "content": (
            "GPU temperature and GPU power are not in the Windows GPU performance counters "
            "used by `observability/host_exporter.py`. Those panels are omitted on purpose. "
            "Utilization and dedicated memory are the counters Windows actually returns for the AMD adapter."
        )},
    },
]

agent = base("triage-agent-behavior", "Agent Behavior")
agent["panels"] = [
    stat(1, "Requests", "sum(triage_requests_total)", "short", 0, 0),
    stat(2, "auto_reply", 'sum(triage_requests_total{action="auto_reply"})', "short", 6, 0),
    stat(3, "escalate", 'sum(triage_requests_total{action="escalate"})', "short", 12, 0),
    stat(4, "Errors", "sum(triage_errors_total)", "short", 18, 0),
    stat(5, "Request latency p50", "histogram_quantile(0.50, sum by (le) (triage_request_latency_seconds_bucket))", "s", 0, 4),
    stat(6, "Request latency p95", "histogram_quantile(0.95, sum by (le) (triage_request_latency_seconds_bucket))", "s", 6, 4),
    stat(7, "Request latency p99", "histogram_quantile(0.99, sum by (le) (triage_request_latency_seconds_bucket))", "s", 12, 4),
    stat(8, "Escalations", "sum(triage_escalation_total)", "short", 18, 4),
    series(9, "Requests by category", [
        ("sum by (category) (triage_requests_total)", "{{category}}"),
    ], "short", 0, 8),
    series(10, "Requests by action", [
        ("sum by (action) (triage_requests_total)", "{{action}}"),
    ], "short", 12, 8),
    series(11, "Node latency p95", [
        ("histogram_quantile(0.95, sum by (le, node) (triage_request_duration_seconds_bucket))", "{{node}}"),
    ], "s", 0, 16, 24),
]

logs = base("triage-logs-traces", "Logs and Traces")
logs["templating"] = {"list": [
    {
        "name": "level", "type": "custom", "label": "level",
        "query": ".*,INFO,WARNING,ERROR",
        "current": {"text": "All", "value": ".*"},
        "options": [
            {"text": "All", "value": ".*", "selected": True},
            {"text": "INFO", "value": "INFO", "selected": False},
            {"text": "WARNING", "value": "WARNING", "selected": False},
            {"text": "ERROR", "value": "ERROR", "selected": False},
        ],
    },
    {
        "name": "request_id", "type": "textbox", "label": "request_id",
        "query": ".*", "current": {"text": ".*", "value": ".*"},
    },
]}
logs["panels"] = [
    logs_panel(1, "Agent logs", '{job="triage-agent"} | json | level=~"$level" | request_id=~"$request_id"', 0, 0, 24, 12),
    logs_panel(2, "Errors only", '{job="triage-agent"} | json | level="ERROR"', 0, 12, 24, 8),
    {
        "id": 3, "type": "text", "title": "Traces",
        "gridPos": {"h": 4, "w": 24, "x": 0, "y": 20},
        "options": {"mode": "markdown", "content": (
            "Each log line can contain `trace_id`. The Loki datasource field **Open trace** opens that id in Tempo. "
            "Spans are `request`, `node.security`, `node.router`, `node.planner`, `node.executor`, `node.critic`, "
            "`node.escalate`, `llm`, `tool.kb_search` and `tool.policy_check`. "
            "Explore → Tempo → Search by service name `triage-agent`."
        )},
    },
]

for dash in (llm, infra, agent, logs):
    (OUT / f"{dash['uid']}.json").write_text(json.dumps(dash, ensure_ascii=False, indent=2), encoding="utf-8")
    print(dash["uid"], len(dash["panels"]))
