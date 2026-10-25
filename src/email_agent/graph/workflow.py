"""
Workflow (LangGraph)
--------------------

  parse_documents -> deep_research -> analyze_client -> map_services
                                                            |
                                                       write_email <---+
                                                            |          |
                                                       check_email --(fails, retries left)
                                                            |
                                                          END
"""
from langgraph.graph import END, START, StateGraph

from email_agent.config import get_settings
from email_agent.graph import nodes
from email_agent.graph.state import AgentState


def _after_check(state: AgentState) -> str:
    """Decide: finish, or send back to the writer for a fix."""
    if state["validation"].passed:
        return "done"
    if state.get("attempts", 0) >= get_settings().max_rewrite_attempts:
        return "done"  # give up rewriting, return best draft + issues
    return "rewrite"


def build_graph():
    g = StateGraph(AgentState)

    g.add_node("parse_documents", nodes.parse_documents)
    g.add_node("deep_research", nodes.deep_research)
    g.add_node("analyze_client", nodes.analyze_client)
    g.add_node("map_services", nodes.map_services)
    g.add_node("write_email", nodes.write_email)
    g.add_node("check_email", nodes.check_email)

    g.add_edge(START, "parse_documents")
    g.add_edge("parse_documents", "deep_research")
    g.add_edge("deep_research", "analyze_client")
    g.add_edge("analyze_client", "map_services")
    g.add_edge("map_services", "write_email")
    g.add_edge("write_email", "check_email")
    g.add_conditional_edges("check_email", _after_check, {"rewrite": "write_email", "done": END})

    return g.compile()
