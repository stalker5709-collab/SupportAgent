import json
import os
import re
import time
from openai import OpenAI

from .. import metrics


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
    metrics.NODE_DURATION.labels(node=node).observe(elapsed_ms / 1000.0)


def chat_json(role: str, messages: list[dict], state: dict, node: str,
              timeout: int = 60) -> tuple[dict, dict]:
    """Вызов LLM с JSON-режимом. Возвращает (parsed_dict, meta)."""
    model_name = MODELS[role]
    client = _get_client()
    t0 = time.perf_counter()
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
        _record_latency(state, node, elapsed)
        return {}, {"error": str(e), "input_tokens": 0, "output_tokens": 0,
                    "latency_s": elapsed / 1000}
    elapsed = (time.perf_counter() - t0) * 1000
    content = r.choices[0].message.content or ""
    usage = r.usage
    in_tok = getattr(usage, "prompt_tokens", 0) if usage else 0
    out_tok = getattr(usage, "completion_tokens", 0) if usage else 0
    meta = {"input_tokens": in_tok, "output_tokens": out_tok, "latency_s": elapsed / 1000}
    metrics.LLM_TOKENS.labels(model=model_name, kind="input").inc(in_tok)
    metrics.LLM_TOKENS.labels(model=model_name, kind="output").inc(out_tok)
    metrics.LLM_COST.labels(model=model_name).inc(0)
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