"""Thread-safe shared request budgets for one research run."""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import Lock


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Budget:
    max_search_requests: int = 6
    max_page_reads: int = 6
    search_requests: int = 0
    page_reads: int = 0
    _lock: Lock = field(default_factory=Lock, repr=False, compare=False)

    def reserve(self, kind: str) -> int:
        # This MCP process can reserve its own search/read calls. Model calls
        # are owned by WorkSwarm's provider runtime and are deliberately not
        # represented here as a zero counter or a pretend hard limit.
        limits = {"search": "max_search_requests", "read": "max_page_reads"}
        counters = {"search": "search_requests", "read": "page_reads"}
        if kind not in limits:
            if kind == "model":
                raise ValueError("Model usage is not observable in the research MCP budget")
            raise ValueError(f"Unknown budget kind: {kind}")
        with self._lock:
            counter = counters[kind]
            value = getattr(self, counter)
            if value >= getattr(self, limits[kind]):
                raise BudgetExceeded(f"{kind} request budget exhausted")
            value += 1
            setattr(self, counter, value)
            return value

    def snapshot(self) -> dict[str, int]:
        with self._lock:
            return {"model_usage": "unknown_not_connected", "model_requests": None,
                    "search_requests": self.search_requests, "page_reads": self.page_reads,
                    "max_search_requests": self.max_search_requests, "max_page_reads": self.max_page_reads}
