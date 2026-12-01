from langgraph.graph import StateGraph, END
from .state import TicketState
from .nodes.security import security_node
from .nodes.router import router_node
from .nodes.planner import planner_node
from .nodes.executor import executor_node
from .nodes.critic import critic_node
from .nodes.escalate import escalate_node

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
    g.add_node("security", security_node)
    g.add_node("router", router_node)
    g.add_node("planner", planner_node)
    g.add_node("executor", executor_node)
    g.add_node("critic", critic_node)
    g.add_node("escalate", escalate_node)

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