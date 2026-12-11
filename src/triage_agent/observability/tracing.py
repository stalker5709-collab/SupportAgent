"""OpenTelemetry spans for the existing graph nodes.

Disabled when OTEL_EXPORTER_OTLP_ENDPOINT is empty or the SDK is missing.
Export errors do not change the ticket result.
"""
from __future__ import annotations

import os
from contextlib import contextmanager

_READY = False
_FAILED = False


def _endpoint() -> str:
    return os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()


def setup_tracing() -> bool:
    global _READY, _FAILED
    if _READY:
        return True
    if _FAILED or not _endpoint():
        return False
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        provider = TracerProvider(resource=Resource.create({
            "service.name": os.getenv("OTEL_SERVICE_NAME", "triage-agent"),
        }))
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=_traces_url())))
        trace.set_tracer_provider(provider)
        _READY = True
        return True
    except Exception:
        _FAILED = True
        return False


def _traces_url() -> str:
    base = _endpoint().rstrip("/")
    if base.endswith("/v1/traces"):
        return base
    return base + "/v1/traces"


def force_flush() -> None:
    if not _READY:
        return
    try:
        from opentelemetry import trace
        provider = trace.get_tracer_provider()
        flush = getattr(provider, "force_flush", None)
        if flush:
            flush(timeout_millis=5000)
    except Exception:
        return


@contextmanager
def span(name: str, attributes: dict | None = None):
    if not setup_tracing():
        yield None
        return
    from opentelemetry import trace
    tracer = trace.get_tracer("triage_agent")
    with tracer.start_as_current_span(name) as current:
        for key, value in (attributes or {}).items():
            if value is None or isinstance(value, (dict, list)):
                continue
            current.set_attribute(key, value)
        try:
            yield current
        except Exception as exc:
            current.record_exception(exc)
            raise
