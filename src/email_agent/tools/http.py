"""Small shared HTTP helper so every tool uses the same headers and timeout."""
import httpx

from email_agent.config import get_settings

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; EmailAgentBot/1.0)",
    "Accept-Language": "en-US,en;q=0.9",
}


def get(url: str) -> httpx.Response:
    resp = httpx.get(
        url, headers=HEADERS, timeout=get_settings().request_timeout, follow_redirects=True
    )
    resp.raise_for_status()
    return resp
