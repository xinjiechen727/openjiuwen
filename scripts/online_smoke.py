from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from uuid import uuid4

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Load the one project .env for direct CLI probes as well as WorkSwarm runs.
for key, value in dotenv_values(ROOT / ".env").items():
    if value is not None:
        os.environ[key] = value
if not os.environ.get("SERPER_API_KEY"):
    os.environ["SERPER_API_KEY"] = os.environ.get("SEARCH_API_KEY", "")
os.environ.setdefault("FREE_SEARCH_DDG_ENABLED", "false")
os.environ.setdefault("FREE_SEARCH_BING_ENABLED", "true")

from research.budget import Budget
from research.evidence import EvidenceStore
from research.reader import read_page
from research.report import save_run
from research.search import search_web

run_id = str(uuid4())
budget = Budget(max_search_requests=1, max_page_reads=2)
evidence = EvidenceStore(run_id)
started = time.monotonic()
query = "AI study assistant university students exam revision app official"
try:
    results = search_web(query, budget, max_results=5)
    search_status = "success" if results else "empty"
except Exception as exc:
    results = []
    search_status = f"error:{type(exc).__name__}"
page = None
if results:
    page = read_page(results[0]["url"], budget)
    if page["status"] == "success":
        evidence.add(source_url=page["url"], source_title=page["title"], claim="Connectivity check only",
                     excerpt=page["excerpt"][:1200], status="success")
known_page = read_page("https://www.khanacademy.org", budget)
if known_page["status"] == "success":
    evidence.add(source_url=known_page["url"], source_title=known_page["title"],
                 claim="Known official product site read check", excerpt=known_page["excerpt"][:1200], status="success")
summary = {"run_id": run_id, "search_status": search_status, "search_requests": budget.search_requests,
           "page_reads": budget.page_reads, "search_result_count": len(results),
           "page_status": page.get("status") if page else "not_attempted",
           "known_page_status": known_page.get("status"), "evidence_count": len(evidence.items()),
           "elapsed_seconds": round(time.monotonic() - started, 3),
           "model_requests": "not_called"}
target = save_run(ROOT / "artifacts", f"online-smoke-{run_id}", {
    "project_profile.json": {"purpose": "Live search/page-read connectivity probe; not a competitor report.", "query": query},
    "search_plan.json": {"queries": [query]},
    "research_dataset.json": evidence.items(),
    "search_results.json": results,
    "page_read.json": page or {"status": "not_attempted"},
    "known_page_read.json": known_page,
    "analysis.json": {"type": "connectivity_smoke_only"},
    "run_log.jsonl": [{"event": "search", "status": search_status}, {"event": "page_read", "status": summary["page_status"]},
                       {"event": "known_public_site_read", "status": summary["known_page_status"]}],
    "run_summary.json": summary,
})
print(json.dumps({**summary, "artifact_dir": str(target)}, ensure_ascii=False))
