"""
Nodes
-----
One function per workflow step. Each takes the state and returns a dict
with the keys it updates. Read them top to bottom = the order they run.
"""
import logging

from email_agent import prompts
from email_agent.graph.state import AgentState
from email_agent.llm import ask_structured
from email_agent.research import format_research, run_research
from email_agent.schemas import (
    ClientInsights,
    ClientProfile,
    GeneratedEmail,
    SOPData,
    ServiceMapping,
)
from email_agent.validator import validate_email

log = logging.getLogger(__name__)


# STEP 1 -------------------------------------------------------------
def parse_documents(state: AgentState) -> dict:
    """Read the 2 documents and turn them into structured data."""
    log.info("Step 1: parsing SOP and client documents")
    provider = state.get("provider")
    sop = ask_structured(SOPData, prompts.PARSE_SOP, state["sop_text"], provider)
    client = ask_structured(ClientProfile, prompts.PARSE_CLIENT, state["client_text"], provider)
    return {"sop": sop, "client": client, "attempts": 0}


# STEP 2 -------------------------------------------------------------
def deep_research(state: AgentState) -> dict:
    """Collect data from website, LinkedIn snippets, news, stocks, web search."""
    log.info("Step 2: deep research")
    return {"research": run_research(state["client"])}


# STEP 3 -------------------------------------------------------------
def analyze_client(state: AgentState) -> dict:
    """Turn raw research into insights (pain points, growth signals, hooks)."""
    log.info("Step 3: analyzing client")
    user = (
        f"CLIENT PROFILE:\n{state['client'].model_dump_json(indent=2)}\n\n"
        f"RESEARCH NOTES:\n{format_research(state['research'])}"
    )
    insights = ask_structured(ClientInsights, prompts.ANALYZE_CLIENT, user, state.get("provider"))
    return {"insights": insights}


# STEP 4 -------------------------------------------------------------
def map_services(state: AgentState) -> dict:
    """Match our services to the client's needs."""
    log.info("Step 4: mapping services")
    user = (
        f"OUR SERVICES:\n{[s.model_dump() for s in state['sop'].services]}\n\n"
        f"CLIENT INSIGHTS:\n{state['insights'].model_dump_json(indent=2)}"
    )
    mapping = ask_structured(ServiceMapping, prompts.MAP_SERVICES, user, state.get("provider"))
    return {"mapping": mapping}


# STEP 5 -------------------------------------------------------------
def write_email(state: AgentState) -> dict:
    """Write the email. On a retry, the validator's issues are added as feedback."""
    attempts = state.get("attempts", 0)
    log.info("Step 5: writing email (attempt %d)", attempts + 1)
    sop = state["sop"]
    user = (
        f"SENDER: {sop.sender_name} {sop.sender_title} at {sop.company_name}\n"
        f"SIGNATURE: {sop.signature}\n\n"
        f"CLIENT:\n{state['client'].model_dump_json(indent=2)}\n\n"
        f"INSIGHTS:\n{state['insights'].model_dump_json(indent=2)}\n\n"
        f"SERVICE MAPPING:\n{state['mapping'].model_dump_json(indent=2)}\n\n"
        f"SOP EMAIL RULES (strict):\n{sop.rules.model_dump_json(indent=2)}"
    )
    # Retry: tell the writer exactly what was wrong
    previous, validation = state.get("email"), state.get("validation")
    if previous and validation and not validation.passed:
        user += prompts.FIX_EMAIL_SUFFIX.format(
            issues="\n".join(f"- {i}" for i in validation.issues), draft=previous.full_text
        )
        attempts += 1

    email = ask_structured(GeneratedEmail, prompts.WRITE_EMAIL, user, state.get("provider"))
    return {"email": email, "attempts": attempts}


# STEP 6 -------------------------------------------------------------
def check_email(state: AgentState) -> dict:
    """Check the draft against the SOP rules (plain Python, no LLM)."""
    log.info("Step 6: validating email")
    result = validate_email(state["email"], state["sop"].rules, state["client"])
    if not result.passed:
        log.info("Validation issues: %s", result.issues)
    return {"validation": result}
