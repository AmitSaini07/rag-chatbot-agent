"""
Validator
---------
Plain Python checks (no LLM) that enforce the SOP rules on a draft.
If anything fails, the agent rewrites the email using these issues as feedback.
"""
import re

from email_agent.schemas import ClientProfile, EmailRules, GeneratedEmail, ValidationResult


def count_words(text: str) -> int:
    return len(re.findall(r"\b[\w'’-]+\b", text))


def validate_email(email: GeneratedEmail, rules: EmailRules, client: ClientProfile) -> ValidationResult:
    issues: list[str] = []

    # Subject line
    subject_words = count_words(email.subject)
    if rules.subject_min_words and subject_words < rules.subject_min_words:
        issues.append(f"Subject has {subject_words} words; minimum is {rules.subject_min_words}.")
    if rules.subject_max_words and subject_words > rules.subject_max_words:
        issues.append(f"Subject has {subject_words} words; maximum is {rules.subject_max_words}.")

    # Paragraph structure
    n_par = len([p for p in email.paragraphs if p.strip()])
    if rules.min_paragraphs and n_par < rules.min_paragraphs:
        issues.append(f"Email has {n_par} paragraphs; minimum is {rules.min_paragraphs}.")
    if rules.max_paragraphs and n_par > rules.max_paragraphs:
        issues.append(f"Email has {n_par} paragraphs; maximum is {rules.max_paragraphs}.")

    # Body length
    body_words = sum(count_words(p) for p in email.paragraphs)
    if rules.min_body_words and body_words < rules.min_body_words:
        issues.append(f"Body has {body_words} words; minimum is {rules.min_body_words}.")
    if rules.max_body_words and body_words > rules.max_body_words:
        issues.append(f"Body has {body_words} words; maximum is {rules.max_body_words}.")

    # Forbidden phrases
    text = email.full_text.lower()
    for phrase in rules.forbidden_phrases:
        if phrase.strip() and phrase.lower() in text:
            issues.append(f"Contains forbidden phrase: '{phrase}'.")

    # Personalization sanity checks
    first_name = client.name.split()[0].lower() if client.name else ""
    if first_name and first_name not in email.greeting.lower():
        issues.append("Greeting does not address the client by name.")
    if client.company_name and client.company_name.lower() not in text:
        issues.append(f"Email never mentions the client's company '{client.company_name}'.")

    return ValidationResult(passed=not issues, issues=issues)
