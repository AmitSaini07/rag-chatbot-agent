import threading
from dataclasses import dataclass, replace
from typing import Optional

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


class TokenTracker:
    """Process-wide running total of LLM token usage."""

    def __init__(self):
        self._lock = threading.Lock()
        self._totals = TokenUsage()
        self._call_count = 0

    @staticmethod
    def _extract_usage(response) -> Optional[TokenUsage]:
        # Preferred: LangChain's normalized `usage_metadata`, populated by
        # most recent chat model integrations (OpenAI, Anthropic, Gemini, ...).
        usage = getattr(response, "usage_metadata", None)
        if usage:
            return TokenUsage(
                input_tokens=int(usage.get("input_tokens") or 0),
                output_tokens=int(usage.get("output_tokens") or 0),
                total_tokens=int(usage.get("total_tokens") or 0),
            )

        # Fallback: raw provider payload under response_metadata, in case a
        # provider integration hasn't populated usage_metadata yet.
        meta = getattr(response, "response_metadata", None) or {}
        raw = meta.get("token_usage") or meta.get("usage") or {}
        if raw:
            input_tokens = int(raw.get("prompt_tokens", raw.get("input_tokens", 0)) or 0)
            output_tokens = int(raw.get("completion_tokens", raw.get("output_tokens", 0)) or 0)
            total_tokens = int(raw.get("total_tokens", input_tokens + output_tokens) or 0)
            return TokenUsage(input_tokens, output_tokens, total_tokens)

        return None

    def track(self, response, context: str = "llm_call") -> Optional[TokenUsage]:
        """
        Log token usage for a single LLM response and add it to the running
        total. Safe to call unconditionally: any error is caught, logged as
        a warning, and swallowed so a token-tracking failure can never crash
        the calling request.
        """
        try:
            usage = self._extract_usage(response)
            if usage is None:
                logger.warning(
                    "Token tracking: no usage metadata found on LLM response (%s). "
                    "Skipping token accounting for this call.",
                    context,
                )
                return None

            with self._lock:
                self._call_count += 1
                self._totals.input_tokens += usage.input_tokens
                self._totals.output_tokens += usage.output_tokens
                self._totals.total_tokens += usage.total_tokens
                totals_snapshot = replace(self._totals)
                call_count = self._call_count

            logger.info(
                "Token usage [%s]: input=%d output=%d total=%d "
                "(running totals: calls=%d input=%d output=%d total=%d)",
                context,
                usage.input_tokens,
                usage.output_tokens,
                usage.total_tokens,
                call_count,
                totals_snapshot.input_tokens,
                totals_snapshot.output_tokens,
                totals_snapshot.total_tokens,
            )
            return usage
        except Exception:  # noqa: BLE001 - tracking must never break the caller
            logger.warning(
                "Token tracking failed for '%s'; continuing without it.",
                context,
                exc_info=True,
            )
            return None

    @property
    def totals(self) -> TokenUsage:
        with self._lock:
            return replace(self._totals)

    @property
    def call_count(self) -> int:
        with self._lock:
            return self._call_count


# Single process-wide tracker instance, imported wherever an LLM call happens.
token_tracker = TokenTracker()
