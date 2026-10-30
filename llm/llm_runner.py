"""
Routes prompts to a local scraper bridge or a hosted LLM provider.

Bugs fixed:

* **Local mode demanded cloud credentials.** ``__init__`` raised ``ValueError``
  unless ``LLM_API_KEY``, ``LLM_PROVIDER`` *and* ``LLM_MODEL`` were all set --
  and then built the provider client immediately -- even when ``LLM_MODE=local``
  (the default in ``.env.example``), where none of them are used. Construction
  is now lazy: the provider client is built on first cloud call only.

* **``response`` could be unbound.** In local mode, if ``mode`` was neither
  ``"raw"`` nor ``"image"``, neither branch assigned ``response`` and the
  function raised ``UnboundLocalError`` at ``return response``. There is now an
  explicit default.

* **``json.loads`` on model output was unguarded.** LLMs routinely wrap JSON in
  prose or ``` fences; a single stray character raised ``JSONDecodeError`` and
  lost the whole generation. Now fences are stripped, the outermost JSON object
  is extracted, and failures raise a clear error including a snippet.

* **``load_dotenv()`` ran at import time**, so environment state depended on
  import order.

* **``os.getenv`` on every call.** ``run_llm`` re-read ``LLM_MODE`` per
  invocation; config is now read once.

* **Malformed local URL.** ``f"http://{LOCAL_SYSTEM_IP}/playwright-scraper/..."``
  produced ``http:///playwright-scraper/...`` when the variable was unset,
  which fails with a confusing DNS error instead of a clear config message.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from src.llm.factory import LLMFactory
from src.llm.local_clinet import client
from src.utils.logger import get_logger

logger = get_logger()

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.MULTILINE)


def extract_json(text: str) -> Any:
    """
    Pull a JSON value out of a model response.

    Handles the three things models actually do: emit clean JSON, wrap it in
    ``` fences, or surround it with explanatory prose.
    """
    if not text or not text.strip():
        raise ValueError("LLM returned an empty response")

    cleaned = _FENCE_RE.sub("", text).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Fall back to the outermost {...} or [...] span.
    for opener, closer in (("{", "}"), ("[", "]")):
        start = cleaned.find(opener)
        end = cleaned.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                continue

    raise ValueError(
        f"Could not parse JSON from LLM response. First 300 chars:\n{cleaned[:300]}"
    )


class LLMRunner:
    def __init__(self, load_env: bool = True) -> None:
        if load_env:
            try:
                from dotenv import load_dotenv

                load_dotenv()
            except ImportError:
                pass

        self.mode = os.getenv("LLM_MODE", "local").strip().lower()
        self.provider = os.getenv("LLM_PROVIDER")
        self.model = os.getenv("LLM_MODEL")
        self.api_key = os.getenv("LLM_API_KEY")
        self.local_ip = os.getenv("LOCAL_SYSTEM_IP")
        self.bot_name = os.getenv("LOCAL_BOT_NAME", "chatgpt")
        self._llm = None

        # Validate only what this mode actually needs.
        if self.mode == "local":
            if not self.local_ip:
                raise ValueError(
                    "LLM_MODE=local requires LOCAL_SYSTEM_IP (e.g. 192.168.1.10:5000)"
                )
        else:
            missing = [
                name
                for name, value in (
                    ("LLM_API_KEY", self.api_key),
                    ("LLM_PROVIDER", self.provider),
                    ("LLM_MODEL", self.model),
                )
                if not value
            ]
            if missing:
                raise ValueError(
                    f"LLM_MODE={self.mode} requires: {', '.join(missing)}"
                )

    @property
    def llm(self):
        """Provider client built on first use, not at construction."""
        if self._llm is None:
            self._llm = LLMFactory.create(self.provider, self.api_key, self.model)
        return self._llm

    @property
    def local_url(self) -> str:
        host = self.local_ip.rstrip("/")
        if not host.startswith(("http://", "https://")):
            host = f"http://{host}"
        return f"{host}/playwright-scraper/api/generate-json"

    def run_llm(self, prompt: str, mode: str | None = None) -> Any:
        if not prompt or not prompt.strip():
            raise ValueError("Prompt is empty")

        if self.mode == "local":
            payload = {"bot_name": self.bot_name, "prompt": prompt}
            response = client(self.local_url, payload)

            if mode == "raw":
                return extract_json(response.get("raw_text", ""))
            if mode == "image":
                data = response.get("image_data")
                if not data:
                    raise ValueError("Local LLM returned no image_data")
                return data
            # Explicit default -- the original left `response` unbound here.
            return response

        text = self.llm.generate(prompt)
        if mode == "raw":
            return extract_json(text)
        return text
