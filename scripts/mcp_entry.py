"""Launch the MCP tools while keeping search credentials in the ignored project .env."""
from __future__ import annotations

import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env", override=False)

_protocol_stdout = sys.stdout
try:
    # Importing WorkSwarm's native search/fetch modules emits startup logs.
    # Keep MCP stdio's stdout exclusively for JSON-RPC frames.
    sys.stdout = sys.stderr
    from research.mcp_server import app  # noqa: E402
finally:
    sys.stdout = _protocol_stdout

app.run(transport="stdio")
