"""Runs the whole LangGraph workflow with a FAKE LLM and FAKE research (no API keys, no internet)."""
from email_agent.graph import nodes
from email_agent.graph.workflow import build_graph
from email_agent.schemas import (ClientInsights, ClientProfile, EmailRules, GeneratedEmail,
                                 ResearchItem, SOPData, Service, ServiceMapping, ServiceMatch)

calls = {"write": 0}


def fake_llm(schema, system, user, provider=None):
    if schema is SOPData:
        return SOPData(company_name="Nova", services=[Service(name="ReAct Agents", description="x")],
                       rules=EmailRules(subject_min_words=4, subject_max_words=8, min_paragraphs=3, max_paragraphs=4))
    if schema is ClientProfile:
        return ClientProfile(name="Jane Doe", company_name="Acme")
    if schema is ClientInsights:
        return ClientInsights(business_summary="s", likely_pain_points=["p"], growth_signals=[], personalization_hooks=["h"])
    if schema is ServiceMapping:
        return ServiceMapping(matches=[ServiceMatch(service_name="ReAct Agents", why_it_fits="w", evidence="e", priority=1)], primary_pitch="p")
    if schema is GeneratedEmail:
        calls["write"] += 1
        subject = "Hi" if calls["write"] == 1 else "Ideas for Acme support automation"  # 1st draft is bad
        return GeneratedEmail(subject=subject, greeting="Hi Jane,", sign_off="Best",
                              paragraphs=["Acme looks busy.", "We build agents.", "Quick call?"])


def test_full_flow_with_rewrite(monkeypatch):
    monkeypatch.setattr(nodes, "ask_structured", fake_llm)
    monkeypatch.setattr(nodes, "run_research", lambda c: [ResearchItem(source="news", title="t", content="c")])
    state = build_graph().invoke({"sop_text": "sop", "client_text": "client"})
    assert state["validation"].passed
    assert state["attempts"] == 1  # one rewrite fixed the subject


def test_api_endpoint(monkeypatch):
    from fastapi.testclient import TestClient

    from email_agent.api import main

    monkeypatch.setattr(nodes, "ask_structured", fake_llm)
    monkeypatch.setattr(nodes, "run_research", lambda c: [ResearchItem(source="news", title="t", content="c")])
    calls["write"] = 1  # first draft already good
    res = TestClient(main.app).post("/generate-email/text", json={"sop_text": "s", "client_text": "c"})
    assert res.status_code == 200
    assert res.json()["validation"]["passed"] is True
    assert TestClient(main.app).get("/health").json() == {"status": "ok"}
