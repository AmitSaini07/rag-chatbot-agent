"""
Website tool
------------
Reads the client's homepage plus a few useful inner pages
(about, products, solutions, careers, news...).
"""
import logging
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from email_agent.schemas import ResearchItem
from email_agent.tools.http import get

log = logging.getLogger(__name__)

USEFUL_WORDS = ("about", "product", "solution", "service", "platform", "career", "news", "blog", "press")
MAX_CHARS = 3000
MAX_EXTRA_PAGES = 3


def _clean(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style", "noscript", "nav", "footer", "svg", "form"]):
        tag.decompose()
    return " ".join(soup.get_text(" ", strip=True).split())


def _normalize(url: str) -> str:
    return url if url.startswith("http") else f"https://{url}"


def research_website(url: str) -> list[ResearchItem]:
    if not url:
        return []
    url = _normalize(url)
    items: list[ResearchItem] = []
    try:
        soup = BeautifulSoup(get(url).text, "html.parser")
    except Exception as err:
        log.warning("Website fetch failed for %s: %s", url, err)
        return []

    title = soup.title.string.strip() if soup.title and soup.title.string else url
    # Find inner pages on the same domain that look useful
    domain = urlparse(url).netloc
    inner: list[str] = []
    for a in soup.find_all("a", href=True):
        link = urljoin(url, a["href"]).split("#")[0]
        if urlparse(link).netloc == domain and any(w in link.lower() for w in USEFUL_WORDS):
            if link not in inner and link != url:
                inner.append(link)

    items.append(ResearchItem(source="website", title=f"Homepage: {title}", content=_clean(soup)[:MAX_CHARS], url=url))

    for link in inner[:MAX_EXTRA_PAGES]:
        try:
            page = BeautifulSoup(get(link).text, "html.parser")
            page_title = page.title.string.strip() if page.title and page.title.string else link
            items.append(ResearchItem(source="website", title=page_title, content=_clean(page)[:MAX_CHARS], url=link))
        except Exception as err:
            log.info("Skipping %s: %s", link, err)
    return items
