"""
Schemas (Pydantic models)
-------------------------
Every piece of data that moves through the agent has a model here.
The LLM is forced to answer in these shapes, so we never parse free text.

Reading order = workflow order:
  SOPData + ClientProfile  ->  ResearchItem  ->  ClientInsights
  ->  ServiceMapping  ->  GeneratedEmail  ->  ValidationResult
"""
from typing import Literal, Optional

from pydantic import BaseModel, Field


# ---------- 1. Inputs extracted from the two documents ----------

class Service(BaseModel):
    name: str
    description: str
    best_for: str = Field(default="", description="Type of client/problem this service suits")


class EmailRules(BaseModel):
    """Writing rules from the SOP. `None` means the SOP did not specify it."""
    subject_min_words: Optional[int] = None
    subject_max_words: Optional[int] = None
    min_paragraphs: Optional[int] = None
    max_paragraphs: Optional[int] = None
    min_body_words: Optional[int] = None
    max_body_words: Optional[int] = None
    tone_guidelines: list[str] = Field(default_factory=list)
    forbidden_phrases: list[str] = Field(default_factory=list)
    must_include: list[str] = Field(default_factory=list)
    call_to_action_rule: str = ""
    other_rules: list[str] = Field(default_factory=list)


class SOPData(BaseModel):
    company_name: str
    sender_name: str = ""
    sender_title: str = ""
    signature: str = ""
    services: list[Service]
    rules: EmailRules


class ClientProfile(BaseModel):
    name: str
    company_name: str
    job_title: str = ""
    email: str = ""
    website_url: str = ""
    linkedin_url: str = ""
    location: str = ""
    industry: str = ""
    stock_ticker: str = ""
    other_details: list[str] = Field(default_factory=list)


# ---------- 2. Research ----------

class ResearchItem(BaseModel):
    source: Literal["website", "linkedin", "news", "stocks", "web_search"]
    title: str
    content: str
    url: str = ""


# ---------- 3. Analysis ----------

class ClientInsights(BaseModel):
    business_summary: str
    likely_pain_points: list[str]
    growth_signals: list[str] = Field(description="Funding, hiring, launches, expansion, stock moves...")
    personalization_hooks: list[str] = Field(description="Specific, true facts we can mention in the email")
    confidence_notes: str = Field(default="", description="What we could NOT verify")


class ServiceMatch(BaseModel):
    service_name: str
    why_it_fits: str
    evidence: str = Field(description="The research fact that supports this match")
    priority: int = Field(description="1 = strongest match")


class ServiceMapping(BaseModel):
    matches: list[ServiceMatch]
    primary_pitch: str = Field(description="One sentence: the single best angle for the email")


# ---------- 4. Output ----------

class GeneratedEmail(BaseModel):
    subject: str
    greeting: str
    paragraphs: list[str]
    sign_off: str
    facts_used: list[str] = Field(default_factory=list, description="Research facts used (for traceability)")

    @property
    def body(self) -> str:
        return "\n\n".join([self.greeting, *self.paragraphs, self.sign_off])

    @property
    def full_text(self) -> str:
        return f"Subject: {self.subject}\n\n{self.body}"


class ValidationResult(BaseModel):
    passed: bool
    issues: list[str] = Field(default_factory=list)


# ---------- 5. API response ----------

class AgentResult(BaseModel):
    email: GeneratedEmail
    email_text: str
    validation: ValidationResult
    client: ClientProfile
    insights: ClientInsights
    service_mapping: ServiceMapping
    research_sources: list[str]
    rewrite_attempts: int
