from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / ".workswarm" / "config" / "config.yaml"
project_env = dotenv_values(ROOT / ".env")
serper_enabled = (
    str(project_env.get("SEARCH_PROVIDER", "")).strip().lower() == "serper"
    and bool(str(project_env.get("SEARCH_API_KEY") or project_env.get("SERPER_API_KEY") or "").strip())
)
if not CONFIG.is_file():
    raise SystemExit("Run scripts/setup.py before configuring WorkSwarm.")
data = yaml.safe_load(CONFIG.read_text(encoding="utf-8")) or {}
# Keep ReAct bounded while allowing Skill discovery, tool research, page reads,
# and one synthesis pass in the same real business turn.
data["max_iterations"] = max(int(data.get("max_iterations", 6)), 14)
mcp = data.setdefault("mcp", {})
servers = [item for item in mcp.get("servers", []) if item.get("name") != "innovation-research"]
servers.append({
    "name": "innovation-research",
    "enabled": True,
    "transport": "stdio",
    "command": str((ROOT / ".venv" / "Scripts" / "python.exe").resolve()),
    "args": [str((ROOT / "scripts" / "mcp_entry.py").resolve())],
    "cwd": str(ROOT.resolve()),
    # First import of WorkSwarm's parser/search package may take >60s on Windows.
    "timeout_s": 180,
    "env": {
        "PYTHONPATH": str(ROOT.resolve()),
        "RESEARCH_MAX_SEARCH_REQUESTS": os.getenv("RESEARCH_MAX_SEARCH_REQUESTS", "6"),
        "RESEARCH_MAX_PAGE_READS": os.getenv("RESEARCH_MAX_PAGE_READS", "6"),
        "DEV_MAX_SEARCH_REQUESTS": os.getenv("DEV_MAX_SEARCH_REQUESTS", "50"),
        "DEV_MAX_PAGE_READS": os.getenv("DEV_MAX_PAGE_READS", "50"),
        # The prior live DDG/Jina path produced unrelated results; keep the
        # installed WorkSwarm search tools but route free search directly to Bing.
        "FREE_SEARCH_DDG_ENABLED": os.getenv("FREE_SEARCH_DDG_ENABLED", "false"),
        "FREE_SEARCH_BING_ENABLED": os.getenv("FREE_SEARCH_BING_ENABLED", "true"),
    },
})
mcp["servers"] = servers
permissions = data.setdefault("permissions", {})
permissions.update({
    "enabled": True,
    "schema": "tiered_policy",
    "permission_mode": "strict",
    "package_builtin_rules": True,
    "defaults": {"*": "deny"},
    "tools": {
        # tool_call is WorkSwarm's fixed deferred-tool dispatcher. It is only
        # a routing entry point: ProgressiveToolRail dispatches through
        # AbilityManager.execute, which checks the exact target tool against
        # this same deny-by-default policy before execution.
        "tool_call": "allow",
        # MCP tool names are server-qualified at runtime. Keep this exact
        # allowlist narrow; unqualified names do not authorize these tools.
        "mcp_innovation-research_research_search": "allow",
        "mcp_innovation-research_research_read": "allow",
        "mcp_innovation-research_research_save_report": "allow",
        "mcp_innovation-research_research_budget_status": "allow",
        "mcp_innovation-research_research_probe": "deny",
        # WorkSwarm ReAct discovers lazily registered MCP tools through this
        # read-only catalogue before making its actual function call.
        "tool_search": "allow",
        # WorkSwarm's predefined Team entrypoint creates the real native
        # Team before task dispatch. Only the research Team tool is granted.
        "build_team": "allow",
        # The native Team runtime needs its members to claim assigned tasks,
        # inspect their task, and return receipts to the Leader. Keep these
        # exact tool names explicit under the deny-by-default policy.
        "claim_task": "allow",
        "view_task": "allow",
        "send_message": "allow",
        "create_task": "allow",
        "update_task": "allow",
        "shutdown_member": "allow",
        # Exact installed Team search/reader aliases from
        # jiuwenswarm team_runtime_inheritance.TOOL_WHITELIST.
        "free_search": "allow",
        "paid_search": "allow" if serper_enabled else "deny",
        "fetch_webpage": "allow",
        # Normal native Team shutdown after all receipts and synthesis.
        "clean_team": "allow",
        "skill_tool": "allow",
        "skill_toolkit": "allow",
        "skill_retrieval": "allow",
        "ask_user": "allow",
        "bash": "deny",
        "powershell": "deny",
        "mcp_exec_command": "deny",
        "create_terminal": "deny",
        "mcp_free_search": "deny",
        # WorkSwarm exposes this native paid-search tool only when a provider
        # key is configured. Grant only this exact tool in Serper mode.
        "mcp_paid_search": "allow" if serper_enabled else "deny",
        "mcp_fetch_webpage": "deny",
        "write": "deny",
        "write_file": "deny",
        "edit_file": "deny",
        "search_replace": "deny",
    },
})
# Drop package/default command allow patterns from the research runtime's
# effective permission file. Team members do not inherit the root Agent's
# PermissionInterruptRail, so tool-level enforcement is provided by the
# fail-closed runtime guard installed through sitecustomize at process start.
shell_tools = {"bash", "powershell", "cmd", "mcp_exec_command", "create_terminal", "code"}
permissions["rules"] = [
    rule for rule in (permissions.get("rules") or [])
    if not (isinstance(rule, dict) and shell_tools.intersection(
        name.lower() for name in (rule.get("tools") or []) if isinstance(name, str)
    ))
]
file_guard = permissions.setdefault("file_guard", {})
file_guard.update({"enabled": True,
                   "defaults": {"read": "deny", "write": "deny", "exec": "deny"},
                   "workspace": {"read": "allow", "write": "deny", "exec": "deny"}})
data.setdefault("rsi", {})["enabled"] = False
data["auto_recap"] = {"enabled": False}
data["auto_memory_enabled"] = False
data.setdefault("memory", {})["engine"] = "none"
react = data.setdefault("react", {})
react["max_iterations"] = min(max(int(react.get("max_iterations", 12) or 12), 12), 14)
react["skill_mode"] = "auto_list"
react.setdefault("subagent_runtime", {})["enabled"] = False
for agent in react.setdefault("subagents", {}).values():
    agent["enabled"] = False
agents = data.setdefault("agents", {})
for name, limit in (("agent_leader", 14), ("agent_teammate", 14)):
    definition = agents.setdefault(name, {})
    # A teammate turn has to load one skill, inspect/claim its task, perform
    # bounded research, and send its native receipt. Keep the cap finite while
    # allowing that full tool loop; avoid preserving
    # the lower stock value through min().
    definition["max_iterations"] = limit
    # Bound a stuck remote stream while still allowing one full research turn.
    definition["completion_timeout"] = min(float(definition.get("completion_timeout", 600) or 600), 600)
team_observability = data.setdefault("team_observability", {})
team_observability["redact_prompts"] = True
team_observability["redact_completions"] = True
data.setdefault("telemetry", {})["log_messages"] = False
team = data.setdefault("modes", {}).setdefault("team", {}).setdefault("jiuwen_team", {})
team["team_mode"] = "predefined"
team["lifecycle"] = "temporary"
team["leader"] = {
    **(team.get("leader") if isinstance(team.get("leader"), dict) else {}),
    "member_name": "team_leader",
    "display_name": "Research Leader",
    "persona": "Coordinate evidence-based competitor research. Assign one direct-competitor task and one alternative-solution task to the two named researchers, review their receipts, then synthesize.",
}
team["agents"] = {"leader": "$agent_leader", "teammate": "$agent_teammate"}
team["predefined_members"] = [
    {
        "member_name": "direct_researcher",
        "name": "Direct Researcher",
        "display_name": "Direct Researcher",
        "desc": "Researches direct products and returns a concise evidence-backed result.",
        "prompt": "Handle only directly competing products. Use only assigned inputs and authorized tools. Return a short structured receipt with findings, source URLs, and unknowns.",
        "role_type": "teammate",
    },
    {
        "member_name": "alternative_researcher",
        "name": "Alternative Researcher",
        "display_name": "Alternative Researcher",
        "desc": "Researches substitutes and current user workarounds.",
        "prompt": "Handle only substitutes, existing workflows, and indirect alternatives. Use only assigned inputs and authorized tools. Return a short structured receipt with findings, source URLs, and unknowns.",
        "role_type": "teammate",
    },
]
CONFIG.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
print(f"Configured the official WorkSwarm MCP server in {CONFIG}")
