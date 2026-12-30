"""LangGraph Orchestrator and agent flows per SKILL.md."""

from langgraph.graph import END, StateGraph

from app.graph.state import StudyState


def orchestrator_route(state: StudyState) -> str:
    """Pure-code conditional edge on intent; never calls an LLM."""
    intent = state.get("intent", "learn")
    mapping = {
        "onboard": "profiler_node",
        "plan": "planner_node",
        "learn": "tutor_node",
        "quiz": "quiz_maker_node",
        "answer": "coach_node",
        "ask": "tutor_node",
    }
    return mapping.get(intent, "tutor_node")


async def _noop_node(state: StudyState) -> StudyState:
    return state


def build_study_graph():
    """Compile the Tayyari AI LangGraph workflow."""
    graph = StateGraph(StudyState)
    graph.add_node("orchestrator", _noop_node)
    graph.add_node("profiler_node", _noop_node)
    graph.add_node("planner_node", _noop_node)
    graph.add_node("tutor_node", _noop_node)
    graph.add_node("quiz_maker_node", _noop_node)
    graph.add_node("verifier_node", _noop_node)
    graph.add_node("coach_node", _noop_node)

    graph.set_entry_point("orchestrator")
    graph.add_conditional_edges(
        "orchestrator",
        orchestrator_route,
        {
            "profiler_node": "profiler_node",
            "planner_node": "planner_node",
            "tutor_node": "tutor_node",
            "quiz_maker_node": "quiz_maker_node",
            "coach_node": "coach_node",
        },
    )
    graph.add_edge("profiler_node", END)
    graph.add_edge("planner_node", END)
    graph.add_edge("tutor_node", END)
    graph.add_edge("quiz_maker_node", "verifier_node")
    graph.add_edge("verifier_node", END)
    graph.add_edge("coach_node", END)
    return graph.compile()


study_graph = build_study_graph()
