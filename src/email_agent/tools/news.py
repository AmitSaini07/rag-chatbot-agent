"""News tool: latest headlines about the client company (Google News RSS, no API key)."""
import logging
import xml.etree.ElementTree as ET
from urllib.parse import quote_plus

from email_agent.schemas import ResearchItem
from email_agent.tools.http import get

log = logging.getLogger(__name__)


def research_news(company_name: str, limit: int = 6) -> list[ResearchItem]:
    if not company_name:
        return []
    url = f"https://news.google.com/rss/search?q={quote_plus(company_name)}&hl=en-US&gl=US&ceid=US:en"
    try:
        root = ET.fromstring(get(url).content)
    except Exception as err:
        log.warning("News fetch failed: %s", err)
        return []

    items = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        date = (item.findtext("pubDate") or "").strip()
        link = (item.findtext("link") or "").strip()
        items.append(ResearchItem(source="news", title=title, content=f"Published: {date}", url=link))
        if len(items) >= limit:
            break
    return items
