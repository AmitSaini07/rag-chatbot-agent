"""
Service layer
-------------
`generate_email()` is the one function that both the API and CLI call.
"""
from typing import Optional

from email_agent.graph.workflow import build_graph
from email_agent.schemas import AgentResult

_graph = None


def _get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


def generate_email(sop_text: str, client_text: str, provider: Optional[str] = None) -> AgentResult:
    state = _get_graph().invoke({"sop_text": sop_text, "client_text": client_text, "provider": provider})
    return AgentResult(
        email=state["email"],
        email_text=state["email"].full_text,
        validation=state["validation"],
        client=state["client"],
        insights=state["insights"],
        service_mapping=state["mapping"],
        research_sources=sorted({i.url or i.title for i in state["research"]}),
        rewrite_attempts=state.get("attempts", 0),
    )
