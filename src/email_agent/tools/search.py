"""
Web search + LinkedIn tool
--------------------------
LinkedIn blocks scraping and its terms forbid it, so we do NOT scrape it.
Instead we read the *public search snippets* about the person/company
(title, headline, short description) via a normal web search.
"""
import logging

from email_agent.schemas import ClientProfile, ResearchItem

log = logging.getLogger(__name__)


def web_search(query: str, max_results: int = 5) -> list[dict]:
    """Return a list of {title, href, body}. Never raises."""
    try:
        from ddgs import DDGS

        return list(DDGS().text(query, max_results=max_results))
    except Exception as err:
        log.warning("Web search failed for '%s': %s", query, err)
        return []


def research_linkedin(client: ClientProfile) -> list[ResearchItem]:
    queries = [f'{client.name} {client.company_name} site:linkedin.com/in']
    if client.linkedin_url:
        queries.insert(0, client.linkedin_url)  # search engines often return the profile snippet
    queries.append(f"{client.company_name} site:linkedin.com/company")

    items: list[ResearchItem] = []
    seen: set[str] = set()
    for q in queries:
        for r in web_search(q, max_results=3):
            url = r.get("href", "")
            if "linkedin.com" in url and url not in seen:
                seen.add(url)
                items.append(ResearchItem(source="linkedin", title=r.get("title", ""), content=r.get("body", ""), url=url))
    return items


def research_general(client: ClientProfile) -> list[ResearchItem]:
    """Extra context: interviews, funding, tech stack, partnerships."""
    items: list[ResearchItem] = []
    for q in (
        f"{client.company_name} company overview products customers",
        f"{client.company_name} funding OR partnership OR expansion OR hiring",
    ):
        for r in web_search(q, max_results=4):
            items.append(ResearchItem(source="web_search", title=r.get("title", ""), content=r.get("body", ""), url=r.get("href", "")))
    return items
