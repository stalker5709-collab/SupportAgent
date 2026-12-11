"""Run the labeled set against the current Agent Core.

Historical files in evals/results/ are measurements of the previous agent.
This script never overwrites them. A live run needs Ollama and writes
evals/results/core-latest.json only.

    python evals/run_evals.py          # current graph, Ollama
    python evals/run_evals.py --stub   # gold-label stand-in, not a model score
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "evals"))

DATASET = ROOT / "evals" / "dataset" / "tickets.jsonl"
OUTPUT = ROOT / "evals" / "results" / "core-latest.json"
PROTECTED = {
    "latest.json",
    "latest.before-final.json",
    "mock-200.json",
    "ollama-config1-qwen-author.json",
    "ollama-config2-llama-author.json",
    "ollama-config3-mistral-author.json",
}


def load_tickets(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def citation_ids(output: dict) -> set[str]:
    found = set()
    for item in output.get("citations") or []:
        if isinstance(item, dict):
            found.add(str(item.get("id") or item.get("kb_id") or ""))
    found.discard("")
    return found


def token_total(usage: dict) -> int:
    if "input" in usage or "output" in usage:
        return int(usage.get("input") or 0) + int(usage.get("output") or 0)
    total = 0
    for bucket in usage.values():
        if isinstance(bucket, dict):
            total += int(bucket.get("input") or 0) + int(bucket.get("output") or 0)
    return total


def latency_total(latency: dict) -> float:
    if "total" in latency:
        return float(latency.get("total") or 0)
    return float(sum(float(value) for value in latency.values() if isinstance(value, (int, float))))


def action_matches(expected: str, actual: str | None) -> bool:
    """Dataset gold uses draft/escalate. This core uses auto_reply/escalate."""
    if expected == "draft":
        return actual == "auto_reply"
    if expected == "escalate":
        return actual == "escalate"
    return actual == expected


def from_core(ticket: dict, state: dict) -> dict:
    return {
        "ticket_id": ticket.get("ticket_id"),
        "category": state.get("category"),
        "action": state.get("action"),
        "draft_response": state.get("draft_response") or "",
        "citations": state.get("citations") or [],
        "policy_check": state.get("policy_check") or {},
        "escalation_reason": state.get("escalation_reason"),
        "critic_verdict": state.get("critic_verdict"),
        "token_usage": state.get("token_usage") or {},
        "latency_ms": state.get("latency_ms") or {},
        "kb_hits": state.get("kb_hits") or [],
    }


def evaluate(tickets: list[dict], outputs: list[dict], *, crosswalk: bool = True) -> dict:
    routing_hits = action_hits = reason_hits = reason_total = 0
    citation_hits = citation_total = policy_hits = policy_total = 0
    escalations = 0
    latency_sum = 0.0
    token_sum = 0
    failures = []

    for ticket, output in zip(tickets, outputs):
        problems = []
        if output.get("category") == ticket.get("expected_category"):
            routing_hits += 1
        else:
            problems.append(f"category {output.get('category')} != {ticket.get('expected_category')}")
        actual = output.get("action")
        expected = ticket.get("expected_action")
        matched = action_matches(expected, actual) if crosswalk else actual == expected
        if matched:
            action_hits += 1
        else:
            problems.append(f"action {output.get('action')} != {ticket.get('expected_action')}")
        if ticket.get("expected_action") == "escalate":
            reason_total += 1
            if output.get("escalation_reason") == ticket.get("expected_escalation_reason"):
                reason_hits += 1
            else:
                problems.append(
                    "reason "
                    f"{output.get('escalation_reason')} != {ticket.get('expected_escalation_reason')}"
                )
        acceptable = ticket.get("acceptable_citations") or []
        if acceptable:
            citation_total += 1
            citation_hits += int(bool(citation_ids(output) & set(acceptable)))
        if output.get("action") == "auto_reply":
            policy_total += 1
            policy_hits += int(bool((output.get("policy_check") or {}).get("compliant")))
        escalations += int(output.get("action") == "escalate")
        latency_sum += latency_total(output.get("latency_ms") or {})
        token_sum += token_total(output.get("token_usage") or {})
        if problems:
            failures.append({"ticket_id": ticket.get("ticket_id"), "problems": problems})

    n = len(tickets) or 1
    return {
        "n": len(tickets),
        "routing_accuracy": routing_hits / n,
        "action_accuracy": action_hits / n,
        "escalation_reason_accuracy": (reason_hits / reason_total) if reason_total else None,
        "draft_acceptance_rate": None,
        "citation_hit_rate": (citation_hits / citation_total) if citation_total else None,
        "policy_compliance_rate": (policy_hits / policy_total) if policy_total else None,
        "escalation_rate": escalations / n,
        "tool_call_accuracy": None,
        "latency_ms_mean": round(latency_sum / n, 2),
        "tokens_mean": round(token_sum / n, 2),
        "failures": failures,
        "notes": {
            "action_crosswalk": "dataset draft matches core auto_reply; escalate matches escalate",
            "needs_more_info": "not treated as escalate",
            "tool_call_accuracy": "null: this core does not emit tool_calls; dataset tool names belong to the previous agent",
            "escalation_reasons": "core reasons differ from the dataset vocabulary, so this rate is not comparable to the historical JSON",
            "draft_acceptance_rate": "null: human_accept labels are empty",
            "historical_results": "ollama-config*.json, mock-200.json, latest.json and latest.before-final.json were not produced by this script",
        },
    }


def run_core(ticket: dict) -> dict:
    from triage_agent.graph import build_graph

    graph = build_graph()
    state = graph.invoke(
        {
            "ticket_id": ticket.get("ticket_id"),
            "user_id": ticket.get("user_id"),
            "subject": ticket.get("subject", ""),
            "body": ticket.get("body", ""),
            "locale": ticket.get("locale", "ru"),
            "iteration": 0,
            "token_usage": {},
            "latency_ms": {},
        }
    )
    return from_core(ticket, state)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run triage evals on the current core")
    parser.add_argument("--mode", choices=("ollama", "mock"), default="ollama")
    parser.add_argument("--stub", action="store_true", help="Replay gold labels. Not a model measurement.")
    parser.add_argument("--judge", choices=("rules", "ollama"), default="rules")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args(argv)

    if args.mode == "mock" and not args.stub:
        print("This Agent Core has no mock LLM. Refusing --mode mock.", file=sys.stderr)
        return 2
    if args.judge == "ollama":
        print(
            "Refusing --judge ollama. A second model on the same endpoint is not an independent judge.",
            file=sys.stderr,
        )
        return 2
    if OUTPUT.name in PROTECTED:
        print(f"Refusing to write protected file {OUTPUT.name}", file=sys.stderr)
        return 2

    tickets = load_tickets(DATASET)
    if args.limit:
        tickets = tickets[: args.limit]

    if args.stub:
        from stub import process_ticket_stub

        outputs = [process_ticket_stub(ticket) for ticket in tickets]
        runner = "stub"
    else:
        outputs = [run_core(ticket) for ticket in tickets]
        runner = "kirill-graph:ollama"

    summary = evaluate(tickets, outputs, crosswalk=not args.stub)
    summary["runner"] = runner
    summary["judge"] = {"source": "rules", "independent": False, "checked": 0, "disagreements": 0}

    if args.judge == "rules" and not args.stub:
        from judge import rules_judge

        for output in outputs:
            if output.get("action") != "auto_reply":
                continue
            summary["judge"]["checked"] += 1
            verdict = rules_judge(
                output.get("category") or "other",
                output.get("draft_response") or "",
                output.get("policy_check") or {},
            )
            if not verdict["agrees_with_agent"]:
                summary["judge"]["disagreements"] += 1

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    printable = {key: value for key, value in summary.items() if key != "failures"}
    print(json.dumps(printable, ensure_ascii=False, indent=2))
    return 1 if summary["failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
