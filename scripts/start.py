from __future__ import annotations

import os
import logging
import socket
import subprocess
import sys
import threading
from urllib.request import Request, urlopen
from pathlib import Path

from dotenv import dotenv_values, set_key
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.report import download_app

DATA = ROOT / ".workswarm"
if not (DATA / "config" / "config.yaml").exists():
    raise SystemExit("WorkSwarm is not initialized. Run scripts/setup.py first.")
for key, value in dotenv_values(ROOT / ".env").items():
    if value is not None:
        os.environ[key] = value
os.environ["JIUWENSWARM_DATA_DIR"] = str(DATA.resolve())
os.environ["JIUWENSWARM_HOME"] = str(ROOT.resolve())
os.environ["PYTHONUTF8"] = "1"
os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["API_BASE"] = os.getenv("MAAS_BASE_URL", "https://api.modelarts-maas.com/openai/v1")
os.environ["API_KEY"] = os.getenv("MAAS_API_KEY", "")
os.environ["MODEL_NAME"] = os.getenv("MAAS_MODEL", "")
os.environ["MODEL_PROVIDER"] = "OpenAI"
os.environ["ENDPOINT_PROFILE"] = "openai"
os.environ["RESEARCH_STRICT_TOOL_GUARD"] = "1"
project_python_path = os.environ.get("PYTHONPATH", "").split(os.pathsep)
if str(ROOT) not in project_python_path:
    os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), *[p for p in project_python_path if p]])
if os.getenv("SEARCH_PROVIDER", "").strip().lower() == "serper":
    serper_url = os.getenv("SEARCH_BASE_URL", "").strip().strip("\"'")
    prefix = "SEARCH_BASE_URL="
    while serper_url.startswith(prefix):
        serper_url = serper_url[len(prefix):].strip()
    serper_url = serper_url.rstrip("/") or "https://google.serper.dev/search"
    if not serper_url.endswith("/search"):
        serper_url += "/search"
    os.environ["SERPER_API_KEY"] = os.getenv("SERPER_API_KEY", "") or os.getenv("SEARCH_API_KEY", "")
    os.environ["SERPER_API_URL"] = serper_url
os.environ.setdefault("FRONTEND_HOST", "127.0.0.1")
runtime_env = DATA / "config" / ".env"
runtime_env.parent.mkdir(parents=True, exist_ok=True)
for key, value in {
    "API_BASE": os.environ["API_BASE"],
    "API_KEY": os.environ["API_KEY"],
    "MODEL_NAME": os.environ["MODEL_NAME"],
    "MODEL_PROVIDER": "OpenAI",
    "ENDPOINT_PROFILE": "openai",
    # WorkSwarm paid_search uses SERPER_API_KEY. Keep one user-facing key.
    "SERPER_API_KEY": os.getenv("SERPER_API_KEY", "") or os.getenv("SEARCH_API_KEY", ""),
    "SERPER_API_URL": os.getenv("SERPER_API_URL", "") if os.getenv("SEARCH_PROVIDER", "duckduckgo").lower() == "serper" else "",
    # The previous live probe confirmed DDG/Jina timeouts; use the already
    # verified native Bing path directly unless the user explicitly opts in.
    "FREE_SEARCH_DDG_ENABLED": os.getenv("FREE_SEARCH_DDG_ENABLED", "false"),
    "FREE_SEARCH_BING_ENABLED": os.getenv("FREE_SEARCH_BING_ENABLED", "true"),
    "FREE_SEARCH_SSL_VERIFY": "true",
}.items():
    set_key(str(runtime_env), key, value)


def _serve_report_downloads() -> None:
    occupied = False
    try:
        with socket.create_connection(("127.0.0.1", 5174), timeout=0.25):
            occupied = True
    except OSError:
        pass
    if occupied:
        try:
            request = Request(
                "http://127.0.0.1:5174/health",
                headers={"Origin": "http://127.0.0.1:5173"},
            )
            with urlopen(request, timeout=1.5) as response:
                if response.status == 200 and response.headers.get("Access-Control-Allow-Origin") == "http://127.0.0.1:5173":
                    return
        except Exception as exc:  # noqa: BLE001
            logging.getLogger(__name__).warning("Port 5174 is occupied, but the report service is not ready: %s", type(exc).__name__)
        else:
            logging.getLogger(__name__).warning(
                "Port 5174 is serving an older report API without Web UI CORS; restart that process to enable inline Markdown reports"
            )
        return
    uvicorn.run(download_app, host="127.0.0.1", port=5174, log_level="warning", access_log=False)


threading.Thread(target=_serve_report_downloads, name="research-report-download", daemon=True).start()
raise SystemExit(subprocess.call([str(ROOT / ".venv" / "Scripts" / "jiuwenswarm-start.exe")], cwd=ROOT))
