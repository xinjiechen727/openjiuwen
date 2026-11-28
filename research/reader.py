"""Thin evidence/budget adapter around WorkSwarm's native public-web reader."""
from __future__ import annotations

from datetime import datetime, timezone

from jiuwenswarm.agents.harness.common.tools.web_fetch_tools import (
    _check_fetch_url,
    _fetch_webpage_sync,
)

from .budget import Budget

MAX_CHARS = 12_000


def read_page(url: str, budget: Budget, *, timeout: float = 15, max_chars: int = MAX_CHARS) -> dict:
    """Read one public HTTPS page using WorkSwarm's redirect and URL guards."""
    budget.reserve("read")
    timestamp = datetime.now(timezone.utc).isoformat()
    try:
        _check_fetch_url(url)
        page = _fetch_webpage_sync(
            url, max(1, min(int(timeout), 60)), public_https=True,
        )
        status_code = int(page.get("status_code", 0))
        if status_code < 200 or status_code >= 300:
            raise RuntimeError(f"HTTP {status_code}")
        excerpt = " ".join(str(page.get("content", "") or "").split())[:max(0, min(int(max_chars), MAX_CHARS))]
        return {
            "url": str(page.get("url", url)),
            "title": str(page.get("title", "") or url),
            "excerpt": excerpt,
            "retrieved_at": timestamp,
            "status": "success" if excerpt else "empty",
        }
    except Exception as exc:
        return {
            "url": url,
            "title": "Unknown",
            "excerpt": "",
            "retrieved_at": timestamp,
            "status": "error",
            "error": type(exc).__name__,
        }
