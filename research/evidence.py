"""Session-scoped evidence storage with URL and excerpt deduplication."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urldefrag, urlsplit, urlunsplit
from uuid import uuid4


def canonical_url(url: str) -> str:
    p = urlsplit(urldefrag(url.strip())[0])
    if p.scheme not in {"http", "https"} or not p.hostname:
        raise ValueError("Evidence source must be an absolute HTTP(S) URL")
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path or "/", p.query, ""))


class EvidenceStore:
    def __init__(self, run_id: str, agent_id: str = "Unknown", task_id: str = "Unknown") -> None:
        self.run_id, self.agent_id, self.task_id = run_id, agent_id, task_id
        self._items: dict[str, dict] = {}
        self._hashes: set[str] = set()

    def add(self, *, product_name: str = "Unknown", source_url: str, source_title: str = "Unknown",
            claim: str = "", excerpt: str = "", status: str = "success", agent_id: str | None = None,
            task_id: str | None = None) -> dict:
        url = canonical_url(source_url)
        clean_excerpt = re.sub(r"\s+", " ", excerpt).strip()
        fingerprint = hashlib.sha256(f"{url}\n{clean_excerpt.casefold()}".encode()).hexdigest()
        if fingerprint in self._hashes:
            return next(x for x in self._items.values()
                        if x["source_url"] == url and re.sub(r"\s+", " ", x["excerpt"]).strip().casefold() == clean_excerpt.casefold())
        item = {"evidence_id": str(uuid4()), "run_id": self.run_id, "agent_id": agent_id or self.agent_id,
                "task_id": task_id or self.task_id, "product_name": product_name or "Unknown",
                "source_url": url, "source_title": source_title or "Unknown",
                "retrieved_at": datetime.now(timezone.utc).isoformat(), "claim": claim or "Unknown",
                "excerpt": clean_excerpt, "status": status}
        self._hashes.add(fingerprint)
        self._items[item["evidence_id"]] = item
        return item

    def items(self) -> list[dict]:
        return list(self._items.values())

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.items(), ensure_ascii=False, indent=2), encoding="utf-8")
