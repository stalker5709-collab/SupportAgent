"""JSON logs for the agent process. No ticket body, draft, or secrets."""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path


class _JsonLine(logging.Formatter):
    _FIELDS = ("request_id", "trace_id", "node", "event", "category", "action", "where")

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key in self._FIELDS:
            value = getattr(record, key, None)
            if value:
                payload[key] = value
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(project_root: Path) -> logging.Logger:
    log_dir = project_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("triage")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.propagate = False
    formatter = _JsonLine()
    file_handler = logging.FileHandler(log_dir / "agent.jsonl", encoding="utf-8")
    file_handler.setFormatter(formatter)
    err_handler = logging.StreamHandler(sys.stderr)
    err_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(err_handler)
    return logger


def current_trace_id() -> str:
    try:
        from opentelemetry import trace
    except ImportError:
        return ""
    span = trace.get_current_span()
    context = span.get_span_context()
    if not context or not context.is_valid:
        return ""
    return format(context.trace_id, "032x")
