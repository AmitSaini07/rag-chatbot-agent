"""
Agent state
-----------
The "shared notebook" that every LangGraph node reads from and writes to.
Each node returns only the keys it wants to update.
"""
from typing import Optional, TypedDict

from email_agent.schemas import (
    ClientInsights,
    ClientProfile,
    GeneratedEmail,
    ResearchItem,
    SOPData,
    ServiceMapping,
    ValidationResult,
)


class AgentState(TypedDict, total=False):
    # inputs
    sop_text: str
    client_text: str
    provider: Optional[str]  # "openai" | "gemini" | None (use default)

    # step outputs
    sop: SOPData
    client: ClientProfile
    research: list[ResearchItem]
    insights: ClientInsights
    mapping: ServiceMapping
    email: GeneratedEmail
    validation: ValidationResult
    attempts: int  # how many rewrites happened
