"""
Retry helpers.

``src/utils/retry.py`` existed but was empty, while ``config.json`` advertised
``retry_attempts`` and ``retry_delay_seconds`` that nothing read. Every network
call in the uploaders was a single unguarded attempt, so one transient 503 from
the Graph API failed the whole scheduled post.
"""

from __future__ import annotations

import functools
import random
import time
from typing import Callable, Sequence, Type

from src.utils.logger import get_logger

logger = get_logger()

# HTTP statuses worth retrying. 4xx (except 429) mean the request is wrong and
# repeating it just burns quota.
RETRYABLE_STATUS = frozenset({408, 429, 500, 502, 503, 504})


class RetryExhausted(RuntimeError):
    """Raised when every attempt failed."""


def retry(
    attempts: int = 3,
    delay: float = 2.0,
    backoff: float = 2.0,
    max_delay: float = 60.0,
    exceptions: Sequence[Type[BaseException]] = (Exception,),
    jitter: bool = True,
):
    """
    Decorator: retry with exponential backoff and full jitter.

    Jitter matters when several uploads are scheduled at the same minute --
    without it, retries from parallel jobs resynchronise and hammer the API in
    lockstep.
    """

    def decorator(fn: Callable):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            wait = delay
            last: BaseException | None = None
            for attempt in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except tuple(exceptions) as exc:
                    last = exc
                    if attempt == attempts:
                        break
                    sleep_for = min(wait, max_delay)
                    if jitter:
                        sleep_for = random.uniform(0, sleep_for)
                    logger.warning(
                        "%s failed (attempt %d/%d): %s -- retrying in %.1fs",
                        fn.__name__, attempt, attempts, exc, sleep_for,
                    )
                    time.sleep(sleep_for)
                    wait *= backoff
            raise RetryExhausted(
                f"{fn.__name__} failed after {attempts} attempts: {last}"
            ) from last

        return wrapper

    return decorator


def is_retryable_http(exc: BaseException) -> bool:
    """True for transient HTTP failures (timeouts, 429, 5xx)."""
    response = getattr(exc, "response", None)
    if response is not None and getattr(response, "status_code", None):
        return response.status_code in RETRYABLE_STATUS
    # requests/httpx timeouts and connection errors carry no response.
    name = type(exc).__name__.lower()
    return any(k in name for k in ("timeout", "connection", "ssl"))
