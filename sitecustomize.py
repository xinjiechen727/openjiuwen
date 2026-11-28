"""Load the research runtime guard only for processes launched by scripts/start.py."""
from __future__ import annotations

import os

if os.getenv("RESEARCH_STRICT_TOOL_GUARD") == "1":
    try:
        from research.runtime_policy import install_workswarm_runtime_policy

        install_workswarm_runtime_policy()
    except BaseException:
        # Python reports and ignores many sitecustomize import failures. An
        # enabled security guard must instead prevent the runtime from starting.
        os._exit(78)
