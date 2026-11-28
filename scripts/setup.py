from __future__ import annotations

import os
import subprocess
import sys
import shutil
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / ".workswarm"
os.environ["JIUWENSWARM_DATA_DIR"] = str(DATA.resolve())
from jiuwenswarm.common.utils import init_user_workspace

previous_stdin = sys.stdin
try:
    sys.stdin = StringIO("yes\n")
    result = init_user_workspace(overwrite=False, workspace_dir=DATA)
finally:
    sys.stdin = previous_stdin
if result == "cancelled":
    raise SystemExit("WorkSwarm initialization was cancelled")
subprocess.run([sys.executable, str(ROOT / "scripts" / "configure_workswarm.py")], check=True, cwd=ROOT)
skill_root = DATA / "agent" / "workspace" / "skills"
skill_root.mkdir(parents=True, exist_ok=True)
for skill in ("web-search", "competitor-research"):
    source = ROOT / "skills" / skill if skill == "web-search" else ROOT / "swarm_skills" / skill
    destination = skill_root / skill
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination)
print(f"WorkSwarm workspace initialized at {DATA}")
