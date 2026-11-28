"""Thin business wrapper around WorkSwarm's native search providers."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from urllib.parse import urlparse

from jiuwenswarm.agents.harness.common.tools.search_tools import (
    run_free_search_structured,
    run_paid_search_structured,
)

from .budget import Budget


def search_web(query: str, budget: Budget, *, timeout: float = 15, max_results: int = 5) -> list[dict]:
    """Use WorkSwarm native DDG/Jina/Bing or paid search, adding run metadata."""
    budget.reserve("search")
    provider = os.getenv("SEARCH_PROVIDER", "duckduckgo").strip().lower()
    limit = min(max_results, 5)
    if provider == "serper":
        # Keep one user-facing key; WorkSwarm's paid_search expects SERPER_API_KEY.
        key = (os.getenv("SERPER_API_KEY") or os.getenv("SEARCH_API_KEY") or "").strip()
        if not key:
            raise RuntimeError("SEARCH_API_KEY or SERPER_API_KEY is required when SEARCH_PROVIDER=serper")
        # SEARCH_BASE_URL is the project-facing setting; WorkSwarm reads
        # SERPER_API_URL. Accept a pasted key prefix defensively and never add
        # a second /search path when the configured value is already an endpoint.
        base_url = os.getenv("SEARCH_BASE_URL", "").strip().strip("\"'")
        prefix = "SEARCH_BASE_URL="
        while base_url.startswith(prefix):
            base_url = base_url[len(prefix):].strip()
        if base_url:
            base_url = base_url.rstrip("/")
            if not base_url.endswith("/search"):
                base_url += "/search"
        previous = os.environ.get("SERPER_API_KEY")
        previous_url = os.environ.get("SERPER_API_URL")
        os.environ["SERPER_API_KEY"] = key
        if base_url:
            os.environ["SERPER_API_URL"] = base_url
        try:
            provider_name, answer, urls = asyncio.run(run_paid_search_structured(
                query=query, provider="serper", max_results=limit,
                timeout_seconds=max(10, min(int(timeout), 120)),
            ))
        finally:
            if previous is None:
                os.environ.pop("SERPER_API_KEY", None)
            else:
                os.environ["SERPER_API_KEY"] = previous
            if previous_url is None:
                os.environ.pop("SERPER_API_URL", None)
            else:
                os.environ["SERPER_API_URL"] = previous_url
        rows = [{"title": provider_name, "url": url, "snippet": answer} for url in urls]
    elif provider in {"duckduckgo", "free", "auto"}:
        # The native free tool falls back DDG -> Jina -> Bing. Never replace its
        # diagnostics with model-generated or fabricated results.
        os.environ.setdefault("FREE_SEARCH_DDG_ENABLED", "false")
        os.environ.setdefault("FREE_SEARCH_BING_ENABLED", "true")
        _engine, rows = run_free_search_structured(
            query=query, max_results=limit,
            timeout_seconds=max(5, min(int(timeout), 60)),
        )
    else:
        raise ValueError("SEARCH_PROVIDER must be duckduckgo/free/auto or serper")

    results = []
    for row in rows:
        url = str(row.get("url", "") or "")
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            continue
        results.append({
            "query": query,
            "title": str(row.get("title", "") or ""),
            "url": url,
            "snippet": str(row.get("snippet", "") or ""),
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "status": "success",
        })
        if len(results) >= limit:
            break
    return results
