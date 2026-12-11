import time

from langgraph.graph import StateGraph, END

from . import metrics
from .observability.logging_setup import current_trace_id
from .observability.tracing import span
from .state import TicketState
from .nodes.security import security_node
from .nodes.router import router_node
from .nodes.planner import planner_node
from .nodes.executor import executor_node
from .nodes.critic import critic_node
from .nodes.escalate import escalate_node


def _traced(name, fn):
    """Time and trace one existing node. The node function itself is unchanged."""

    def wrapped(state):
        import logging
        started = time.perf_counter()
        request_id = state.get("request_id") or state.get("ticket_id") or ""
        logger = logging.getLogger("triage")
        with span("node." + name, {"node": name, "request_id": request_id}):
            logger.info(
                "node start",
                extra={"event": "node_start", "node": name, "request_id": request_id,
                       "trace_id": current_trace_id()},
            )
            try:
                result = fn(state)
            except Exception:
                metrics.ERRORS.labels(where=name).inc()
                logger.error(
                    "node error",
                    extra={"event": "node_error", "node": name, "request_id": request_id,
                           "where": name, "trace_id": current_trace_id()},
                )
                raise
        elapsed = time.perf_counter() - started
        metrics.NODE_DURATION.labels(node=name).observe(elapsed)
        logger.info(
            "node end",
            extra={"event": "node_end", "node": name, "request_id": request_id,
                   "trace_id": current_trace_id()},
        )
        return result

    wrapped.__name__ = name
    return wrapped

MAX_ITERATIONS = 2


def route_after_router(state):
    if state.get("injection_detected"):
        return "escalate"
    if state.get("router_confidence", 1.0) < 0.6:
        return "escalate"
    return "planner"


def route_after_critic(state):
    verdict = state.get("critic_verdict", "escalate")
    if verdict == "ok":
        return "done"
    if verdict == "escalate":
        return "escalate"
    if state.get("iteration", 0) >= MAX_ITERATIONS:
        return "escalate"
    return "planner"


def build_graph(checkpointer=None):
    g = StateGraph(TicketState)
    g.add_node("security", _traced("security", security_node))
    g.add_node("router", _traced("router", router_node))
    g.add_node("planner", _traced("planner", planner_node))
    g.add_node("executor", _traced("executor", executor_node))
    g.add_node("critic", _traced("critic", critic_node))
    g.add_node("escalate", _traced("escalate", escalate_node))

    g.set_entry_point("security")
    g.add_edge("security", "router")
    g.add_conditional_edges("router", route_after_router,
                            {"planner": "planner", "escalate": "escalate"})
    g.add_edge("planner", "executor")
    g.add_edge("executor", "critic")
    g.add_conditional_edges("critic", route_after_critic,
                            {"planner": "planner", "escalate": "escalate", "done": END})
    g.add_edge("escalate", END)
    return g.compile(checkpointer=checkpointer)