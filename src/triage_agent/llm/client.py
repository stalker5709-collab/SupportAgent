import json
import os
import re
import time
from openai import OpenAI

from .. import metrics
from ..observability.tracing import span


OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/v1")

MODELS = {
    "router":  "phi3:mini",
    "draft":   "qwen2.5:7b-instruct-q4_K_M",
    "draft_complex": "qwen2.5:7b-instruct-q4_K_M",   # прод: qwen2.5:14b или API
    "critic":  "llama3.1:8b-instruct-q4_K_M",
}

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(base_url=OLLAMA_URL, api_key="ollama")
    return _client


def _accumulate(state: dict, model_name: str, meta: dict) -> None:
    usage = state.setdefault("token_usage", {})
    bucket = usage.setdefault(model_name, {"input": 0, "output": 0})
    bucket["input"] += meta["input_tokens"]
    bucket["output"] += meta["output_tokens"]


def _record_latency(state: dict, node: str, elapsed_ms: float) -> None:
    state.setdefault("latency_ms", {})[node] = round(elapsed_ms, 2)


def _record_api_tokens(model_name: str, category: str, usage) -> tuple[int, int, str]:
    """Count only prompt_tokens and completion_tokens from the API object."""
    if usage is None:
        metrics.LLM_USAGE_MISSING.labels(model=model_name).inc()
        return 0, 0, "unavailable"
    in_tok = int(getattr(usage, "prompt_tokens", 0) or 0)
    out_tok = int(getattr(usage, "completion_tokens", 0) or 0)
    metrics.LLM_TOKENS.labels(model=model_name, kind="input").inc(in_tok)
    metrics.LLM_TOKENS.labels(model=model_name, kind="output").inc(out_tok)
    metrics.LLM_TOKENS_CATEGORY.labels(category=category, kind="input").inc(in_tok)
    metrics.LLM_TOKENS_CATEGORY.labels(category=category, kind="output").inc(out_tok)
    metrics.LLM_COST.labels(model=model_name).inc(0)
    return in_tok, out_tok, "api"


def chat_json(role: str, messages: list[dict], state: dict, node: str,
              timeout: int = 60) -> tuple[dict, dict]:
    """Вызов LLM с JSON-режимом. Возвращает (parsed_dict, meta)."""
    model_name = MODELS[role]
    category = state.get("category") or "unknown"
    client = _get_client()
    t0 = time.perf_counter()
    with span("llm", {"node": node, "model": model_name, "request_id": state.get("request_id")}):
        try:
            r = client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=0.2,
                timeout=timeout,
                response_format={"type": "json_object"},
            )
        except Exception as e:
            elapsed = (time.perf_counter() - t0) * 1000
            metrics.ERRORS.labels(where=f"llm:{node}").inc()
            metrics.LLM_DURATION.labels(node=node, model=model_name).observe(elapsed / 1000.0)
            _record_latency(state, node, elapsed)
            return {}, {"error": type(e).__name__, "input_tokens": 0, "output_tokens": 0,
                        "latency_s": elapsed / 1000, "token_source": "unavailable"}
        elapsed = (time.perf_counter() - t0) * 1000
        content = r.choices[0].message.content or ""
        in_tok, out_tok, token_source = _record_api_tokens(model_name, category, r.usage)
        meta = {
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "latency_s": elapsed / 1000,
            "token_source": token_source,
        }
        metrics.LLM_DURATION.labels(node=node, model=model_name).observe(elapsed / 1000.0)
        _accumulate(state, model_name, meta)
        _record_latency(state, node, elapsed)

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", content, re.DOTALL)
        parsed = {}
        if m:
            try:
                parsed = json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    return parsed, meta