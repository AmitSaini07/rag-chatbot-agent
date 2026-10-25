"""
Research runner
---------------
Runs all research tools at the same time (threads) so the agent is fast.
Each tool is safe: if one source fails, the others still work.
"""
import logging
from concurrent.futures import ThreadPoolExecutor

from email_agent.schemas import ClientProfile, ResearchItem
from email_agent.tools.news import research_news
from email_agent.tools.search import research_general, research_linkedin
from email_agent.tools.stocks import research_stocks
from email_agent.tools.website import research_website

log = logging.getLogger(__name__)


def run_research(client: ClientProfile) -> list[ResearchItem]:
    jobs = {
        "website": lambda: research_website(client.website_url),
        "linkedin": lambda: research_linkedin(client),
        "news": lambda: research_news(client.company_name),
        "stocks": lambda: research_stocks(client),
        "web_search": lambda: research_general(client),
    }
    results: list[ResearchItem] = []
    with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        futures = {name: pool.submit(fn) for name, fn in jobs.items()}
        for name, future in futures.items():
            try:
                found = future.result()
                log.info("research[%s]: %d items", name, len(found))
                results.extend(found)
            except Exception as err:  # tools should not raise, but be safe
                log.warning("research[%s] failed: %s", name, err)
    return results


def format_research(items: list[ResearchItem], max_chars: int = 14000) -> str:
    """Pack research into one text block for the LLM prompt."""
    blocks = [f"[{i.source.upper()}] {i.title}\n{i.content}\n{i.url}".strip() for i in items]
    return "\n\n---\n\n".join(blocks)[:max_chars]
