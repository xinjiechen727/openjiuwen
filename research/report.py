"""Validated Markdown report rendering and path containment."""
from __future__ import annotations

import json
from uuid import UUID
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse

SECTIONS = ["项目概述", "研究范围", "竞争格局", "竞品对比矩阵", "竞争风险", "差异化机会",
            "产品验证计划", "证据缺口与研究限制", "来源列表"]
ARTIFACTS_ROOT = Path(__file__).resolve().parents[1] / "artifacts"
download_app = FastAPI(title="Research report delivery", docs_url=None, redoc_url=None, openapi_url=None)
download_app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["GET", "HEAD", "OPTIONS"],
    allow_headers=["Accept"],
)


@download_app.get("/health")
def report_delivery_health() -> dict[str, str]:
    return {"status": "ok"}


def validate_claims(analysis: dict, evidence: list[dict]) -> None:
    valid_ids = {item.get("evidence_id") for item in evidence}
    for claim in analysis.get("claims", []):
        kind = claim.get("type")
        refs = claim.get("evidence_ids", [])
        if kind not in {"Fact", "Inference", "Hypothesis", "Unknown"}:
            raise ValueError("Each analysis claim must be labeled Fact, Inference, Hypothesis, or Unknown")
        if any(ref not in valid_ids for ref in refs):
            raise ValueError("Analysis claim references an evidence ID that is not in this run")
        if kind == "Fact" and not refs:
            raise ValueError("Fact claims require at least one source evidence ID")


def render_report(project: dict, analysis: dict, evidence: list[dict]) -> str:
    by_id = {e["evidence_id"]: e for e in evidence}
    validate_claims(analysis, evidence)
    lines = [f"# {project.get('name', '创新项目')}：竞品调研报告", "", "> 事实标注为 Fact；分析判断为 Inference；建议性验证为 Hypothesis；无法确认的信息为 Unknown。", ""]
    for section_index, title in enumerate(SECTIONS[:-1]):
        lines.extend([f"## {title}", ""])
        body = analysis.get(title, "Unknown")
        if section_index == 3 and isinstance(body, list):
            lines.append("| 产品 | 类型 | 目标用户 | 核心功能 | 定位 | 公开价格 | 优势与局限 | 来源 |")
            lines.append("|---|---|---|---|---|---|---|---|")
            for row in body:
                refs = ", ".join(f"[{i}]" for i in row.get("evidence_ids", []) if i in by_id) or "Unknown"
                lines.append("| " + " | ".join(str(row.get(k, "Unknown")).replace("|", "\\|") for k in ("product_name", "type", "target_users", "core_features", "positioning", "public_price", "strengths_limitations")) + f" | {refs} |")
        elif isinstance(body, list):
            lines.extend(f"- {item}" for item in body)
        else:
            lines.append(str(body))
        lines.append("")
    lines.extend([f"## {SECTIONS[-1]}", ""])
    lines.append("\n".join(f"- [{e.get('source_title') or 'Unknown'}]({e['source_url']})（证据 {e['evidence_id']}）" for e in evidence)
                 or "Unknown — 本次没有通过工具取得来源。")
    return "\n".join(lines).rstrip() + "\n"


def save_run(root: Path, run_id: str, artifacts: dict[str, object]) -> Path:
    base = root.resolve()
    target = (base / run_id).resolve()
    if target.parent != base or run_id in {"", ".", ".."}:
        raise ValueError("Invalid run ID")
    target.mkdir(parents=True, exist_ok=True)
    for name, value in artifacts.items():
        if Path(name).name != name or name in {"", ".", ".."}:
            raise ValueError("Artifact name must be a simple filename")
        path = target / name
        if name.endswith(".md") and isinstance(value, str):
            path.write_text(value, encoding="utf-8")
        elif name.endswith(".jsonl") and isinstance(value, list):
            path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in value), encoding="utf-8")
        else:
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def save_report(root: Path, run_id: str, markdown: str) -> Path:
    """Persist one final report under its opaque run UUID, without arbitrary paths."""
    try:
        normalized_run_id = str(UUID(run_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("run_id must be a UUID") from exc
    if not isinstance(markdown, str) or not markdown.strip():
        raise ValueError("report must be non-empty Markdown")
    if len(markdown.encode("utf-8")) > 100_000:
        raise ValueError("report exceeds the 100 KB delivery limit")
    if markdown.lstrip().lower().startswith(("<!doctype html", "<html")):
        raise ValueError("report content must be Markdown, not HTML")
    return save_run(root, normalized_run_id, {"final_report.md": markdown.rstrip() + "\n"}) / "final_report.md"


def report_file(root: Path, run_id: str) -> Path:
    """Resolve only an existing final_report.md in one UUID run directory."""
    try:
        normalized_run_id = str(UUID(run_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(status_code=404, detail="report not found") from exc
    base = root.resolve()
    run_dir = (base / normalized_run_id).resolve()
    target = (run_dir / "final_report.md").resolve()
    if run_dir.parent != base or target.parent != run_dir or not target.is_file():
        raise HTTPException(status_code=404, detail="report not found")
    return target


@download_app.get("/research-reports/{run_id}", response_class=PlainTextResponse)
def get_report(run_id: str) -> PlainTextResponse:
    path = report_file(ARTIFACTS_ROOT, run_id)
    return PlainTextResponse(path.read_text(encoding="utf-8"), media_type="text/markdown",
                             headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@download_app.get("/research-reports/{run_id}/download")
def download_report(run_id: str) -> FileResponse:
    path = report_file(ARTIFACTS_ROOT, run_id)
    return FileResponse(
        path,
        media_type="text/markdown",
        filename=f"competitor-research-{UUID(run_id)}.md",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )
