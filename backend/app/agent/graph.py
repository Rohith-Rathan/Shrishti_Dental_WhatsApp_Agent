"""LangGraph wiring (plan: LangGraph design)."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agent.nodes import AgentNodes
from app.agent.state import AgentState

# classify route -> answer node
ROUTE_TO_NODE: dict[str, str] = {
    "clinic_question": "clinic_answer",
    "campaign_followup": "campaign_answer",
    "campaign_comparison": "comparison_answer",
    "medical_advice": "medical_answer",
    "booking_request": "booking_reply",
    "greeting": "greeting_reply",
    "out_of_scope": "out_of_scope_reply",
    "emergency": "emergency_reply",
}

REPLY_NODES = (
    "decline_reply",
    "campaign_answer",
    "comparison_answer",
    "clinic_answer",
    "medical_answer",
    "emergency_reply",
    "greeting_reply",
    "booking_reply",
    "out_of_scope_reply",
)


def _after_input(state: AgentState) -> str:
    route = state.get("route")
    if route in ("campaign_interested", "campaign_not_interested"):
        return "campaign_action"
    if route == "emergency":
        return "emergency_reply"
    return "classify"


def _after_classify(state: AgentState) -> str:
    return ROUTE_TO_NODE.get(state.get("route", "clinic_question"), "clinic_answer")


def _after_action(state: AgentState) -> str:
    return "decline_reply" if state.get("route") == "campaign_not_interested" else "campaign_answer"


def build_graph(nodes: AgentNodes) -> Any:
    graph = StateGraph(AgentState)
    graph.add_node("route_input", nodes.route_input)
    graph.add_node("classify", nodes.classify)
    graph.add_node("campaign_action", nodes.campaign_action)
    graph.add_node("decline_reply", nodes.decline_reply)
    graph.add_node("campaign_answer", nodes.campaign_answer)
    graph.add_node("comparison_answer", nodes.comparison_answer)
    graph.add_node("clinic_answer", nodes.clinic_answer)
    graph.add_node("medical_answer", nodes.medical_answer)
    graph.add_node("emergency_reply", nodes.emergency_reply)
    graph.add_node("greeting_reply", nodes.greeting_reply)
    graph.add_node("booking_reply", nodes.booking_reply)
    graph.add_node("out_of_scope_reply", nodes.out_of_scope_reply)
    graph.add_node("guardrails", nodes.guardrails)

    graph.add_edge(START, "route_input")
    graph.add_conditional_edges(
        "route_input", _after_input, ["campaign_action", "emergency_reply", "classify"]
    )
    graph.add_conditional_edges("classify", _after_classify, sorted(set(ROUTE_TO_NODE.values())))
    graph.add_conditional_edges(
        "campaign_action", _after_action, ["decline_reply", "campaign_answer"]
    )
    for name in REPLY_NODES:
        graph.add_edge(name, "guardrails")
    graph.add_edge("guardrails", END)
    return graph.compile()
