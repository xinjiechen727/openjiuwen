from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.budget import Budget, BudgetExceeded
from research.evidence import EvidenceStore
from research.report import render_report, save_run

budget = Budget(max_search_requests=1)
assert budget.reserve("search") == 1
try:
    budget.reserve("search")
except BudgetExceeded:
    pass
else:
    raise AssertionError("budget limit was not enforced")

store = EvidenceStore("smoke")
a = store.add(source_url="https://example.com/product", source_title="Example", excerpt="A sourced claim")
b = store.add(source_url="https://example.com/product#overview", source_title="Example", excerpt="A sourced claim")
assert a["evidence_id"] == b["evidence_id"]
assert len(store.items()) == 1

report = render_report({"name": "smoke"}, {}, store.items())
assert "## 来源列表" in report and a["evidence_id"] in report
out = save_run(ROOT / "artifacts", "smoke-run", {"final_report.md": report, "research_dataset.json": store.items()})
assert (out / "final_report.md").is_file()
print("PASS: budget cap, evidence deduplication, report citations, artifact path")
