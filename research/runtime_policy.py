"""Fail-closed tool and model-call policy for the research WorkSwarm runtime.

This is an extension-layer guard for installed WorkSwarm/openJiuwen builds.
It deliberately records identifiers and numeric usage only; prompts, tool
arguments, credentials, headers, and model/page contents are never persisted.
"""
from __future__ import annotations

import asyncio
import json
import os
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4


ALLOWED_RESEARCH_TOOLS = frozenset({
    # WorkSwarm deferred-tool and Skill discovery/loader surface.
    "tool_search", "tool_call", "skill_tool", "skill_toolkit", "skill_retrieval",
    "ask_user", "todo_create", "todo_update", "todo_list",
    # Project MCP tools. These exact names are scoped to the configured server.
    "mcp_innovation-research_research_search",
    "mcp_innovation-research_research_read",
    "mcp_innovation-research_research_save_report",
    "mcp_innovation-research_research_budget_status",
    # Native WorkSwarm Serper paid search, if used by the Skill.
    "mcp_paid_search",
    # Exact native Team runtime names exposed to Team ReAct turns. WorkSwarm
    # resolves these aliases through its installed Team tool registry.
    "build_team", "free_search", "paid_search", "fetch_webpage",
    # Native Team lifecycle, task, and receipt tools.
    "shutdown_member", "clean_team",
    "create_task", "update_task", "view_task", "claim_task",
    "member_complete_task", "verify_task", "send_message", "workspace_meta",
})

_lock = threading.RLock()
_model_calls: Counter[str] = Counter()
_model_budget_loaded = False
_installed = False
_USAGE_PATH = Path(os.getenv("RESEARCH_MODEL_USAGE_AUDIT", "logs/model_usage.jsonl"))
_SECURITY_PATH = Path(os.getenv("RESEARCH_SECURITY_AUDIT", "logs/security_audit.jsonl"))
_MAX_LOG_BYTES = 5 * 1024 * 1024


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _safe_id(value: Any, limit: int = 160) -> str | None:
    if value is None:
        return None
    text = str(value)
    return text[:limit] if text else None


def _context_identity() -> dict[str, str | None]:
    result: dict[str, str | None] = {"session_id": None, "agent_id": None, "team_id": None}
    try:
        from openjiuwen.core.session import get_current_session

        session = get_current_session()
        if session is None:
            return result
        for key, methods in {
            "session_id": ("get_session_id",),
            "agent_id": ("get_agent_id", "agent_id"),
            "team_id": ("get_team_id", "team_id"),
        }.items():
            for name in methods:
                value = getattr(session, name, None)
                if callable(value):
                    value = value()
                if value:
                    result[key] = _safe_id(value)
                    break
    except Exception:
        pass
    return result


def _append_bounded(path: Path, record: dict[str, Any]) -> None:
    """Append one compact JSON record and keep each audit log bounded."""
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(record, ensure_ascii=True, separators=(",", ":")) + "\n").encode("utf-8")
    with _lock:
        try:
            if path.exists() and path.stat().st_size + len(encoded) > _MAX_LOG_BYTES:
                backup = path.with_suffix(path.suffix + ".1")
                if backup.exists():
                    backup.unlink()
                path.replace(backup)
        except OSError:
            # Auditing failures must fail closed for security denials and model
            # calls; callers handle this exception rather than suppress it.
            raise
        with path.open("ab") as stream:
            stream.write(encoded)


def audit_tool_denial(tool_name: str, *, request_id: str | None = None) -> dict[str, Any]:
    record = {
        "timestamp": _utc_now(), "event": "tool_policy_decision",
        "decision": "deny", "reason": "not_in_research_allowlist",
        "tool_name": _safe_id(tool_name, 120), "request_id": _safe_id(request_id),
        **_context_identity(),
    }
    _append_bounded(_SECURITY_PATH, record)
    return record


def is_allowed_research_tool(tool_name: str) -> bool:
    return isinstance(tool_name, str) and tool_name.lower() in ALLOWED_RESEARCH_TOOLS


def _load_prior_model_call_counts() -> None:
    global _model_budget_loaded
    if _model_budget_loaded:
        return
    _model_budget_loaded = True
    for path in (_USAGE_PATH.with_suffix(_USAGE_PATH.suffix + ".1"), _USAGE_PATH):
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    row = json.loads(line)
                except (ValueError, TypeError):
                    continue
                sid = row.get("session_id")
                if sid and row.get("event") == "model_call":
                    _model_calls[str(sid)] += 1
        except OSError:
            continue


class ModelRequestLimitExceeded(RuntimeError):
    """Raised before a WorkSwarm model-client invocation exceeds its cap."""


def _begin_model_call(client: Any, kwargs: dict[str, Any]) -> dict[str, Any]:
    identity = _context_identity()
    sid = identity["session_id"] or "__unattributed__"
    try:
        configured_limit = max(0, int(os.getenv("RESEARCH_MAX_MODEL_CALLS_PER_SESSION", "0")))
    except ValueError:
        configured_limit = 0
    limit = configured_limit or None
    with _lock:
        _load_prior_model_call_counts()
        _model_calls[sid] += 1
        ordinal = _model_calls[sid]
        if limit is not None and ordinal > limit:
            call_id = None
            try:
                from openjiuwen.core.foundation.llm.call_scope import get_current_llm_call_id

                call_id = get_current_llm_call_id() or None
            except Exception:
                pass
            _append_bounded(_USAGE_PATH, {
                "timestamp": _utc_now(), "event": "model_call",
                "request_id": _safe_id(call_id), "provider_request_id": None,
                **identity, "provider": _safe_id(getattr(client.model_client_config, "client_provider", None)),
                "model": _safe_id(kwargs.get("model") or getattr(client.model_config, "model_name", None)),
                "result": "blocked_quota", "http_status": None,
                "prompt_tokens": None, "completion_tokens": None, "total_tokens": None,
                "usage_status": "unknown_usage", "retry_count": None,
                "retry_status": "not_exposed_by_provider_sdk", "session_call_ordinal": ordinal,
                "session_call_limit": limit,
            })
            raise ModelRequestLimitExceeded("research model-call limit reached for this session")
    call_id = None
    try:
        from openjiuwen.core.foundation.llm.call_scope import get_current_llm_call_id

        call_id = get_current_llm_call_id() or None
    except Exception:
        pass
    return {
        **identity, "session_id": identity["session_id"] or sid,
        "request_id": _safe_id(call_id or uuid4().hex),
        "provider_request_id": None,
        "provider": _safe_id(getattr(client.model_client_config, "client_provider", None)),
        "model": _safe_id(kwargs.get("model") or getattr(client.model_config, "model_name", None)),
        "started_at": _utc_now(), "session_call_ordinal": ordinal,
        "session_call_limit": limit,
    }


def _usage_fields(value: Any) -> tuple[int | None, int | None, int | None]:
    usage = getattr(value, "usage_metadata", None)
    if usage is None:
        return None, None, None

    def get_int(*names: str) -> int | None:
        for name in names:
            item = usage.get(name) if isinstance(usage, dict) else getattr(usage, name, None)
            if isinstance(item, int) and item >= 0:
                return item
        return None

    prompt = get_int("input_tokens", "prompt_tokens")
    completion = get_int("output_tokens", "completion_tokens")
    total = get_int("total_tokens")
    if total is None and prompt is not None and completion is not None:
        total = prompt + completion
    if prompt is None and completion is None and total == 0:
        return None, None, None
    return prompt, completion, total


def _finish_model_call(start: dict[str, Any], *, result: str, usage: Any = None,
                       error: BaseException | None = None) -> None:
    prompt, completion, total = _usage_fields(usage) if usage is not None else (None, None, None)
    status_code = getattr(error, "status_code", None) if error is not None else None
    if status_code is None and error is not None:
        status_code = getattr(getattr(error, "response", None), "status_code", None)
    _append_bounded(_USAGE_PATH, {
        "timestamp": _utc_now(), "event": "model_call",
        **start, "ended_at": _utc_now(), "result": result,
        "http_status": status_code if isinstance(status_code, int) else None,
        "error_class": type(error).__name__ if error is not None else None,
        "prompt_tokens": prompt, "completion_tokens": completion, "total_tokens": total,
        "usage_status": "provider_usage" if total is not None else "unknown_usage",
        "retry_count": None, "retry_status": "not_exposed_by_provider_sdk",
        "cost": None, "cost_status": "unknown_price_schedule",
    })


async def _cleanup_temporary_team(agent: Any, reason: str) -> bool:
    """Use the installed TeamAgent SDK facade for abnormal-run cleanup."""
    if getattr(agent, "lifecycle", None) != "temporary":
        return False
    state = getattr(agent, "_state", None)
    if bool(getattr(state, "team_cleaned", False)):
        return True
    lock = getattr(agent, "_research_cleanup_lock", None)
    if lock is None:
        lock = asyncio.Lock()
        setattr(agent, "_research_cleanup_lock", lock)
    async with lock:
        if bool(getattr(state, "team_cleaned", False)) or bool(getattr(agent, "_research_cleanup_done", False)):
            return True
        ok = False
        error_class = None
        try:
            # This is the public TeamAgent facade in the installed SDK. Its
            # force path cancels coordination, shuts down members, cleans the
            # native Team database, and releases the runtime-pool entry.
            ok = bool(await asyncio.shield(agent.destroy_team(force=True)))
            if ok:
                setattr(agent, "_research_cleanup_done", True)
        except BaseException as exc:
            error_class = type(exc).__name__
        backend = getattr(getattr(agent, "_configurator", None), "team_backend", None)
        _append_bounded(_SECURITY_PATH, {
            "timestamp": _utc_now(), "event": "team_cleanup",
            "reason": reason, "result": "success" if ok else "failed",
            "team_id": _safe_id(getattr(backend, "team_name", None)),
            "session_id": _safe_id(getattr(agent, "session_id", None)),
            "error_class": error_class,
        })
        return ok


async def _cleanup_team_manager_for_shutdown(manager: Any) -> bool:
    """Use WorkSwarm's native manager APIs on graceful service shutdown."""
    error_class = None
    try:
        await manager.cancel_all_stream_tasks(reason="research_service_shutdown")
        await manager.stop_all_paused_session_runtimes(reason="research_service_shutdown")
        stop_runner = getattr(manager, "stop_session_runtime", None)
        if callable(stop_runner):
            for session_id in list(getattr(manager, "_runner_team_agents", {}) or {}):
                stopped = await stop_runner(
                    session_id,
                    reason="research_service_shutdown",
                    stop_runner=True,
                )
                if stopped is False:
                    error_class = "TeamRuntimeStopFailed"
        await manager.cleanup_all()
    except BaseException as exc:
        error_class = type(exc).__name__

    residual = {
        name: len(getattr(manager, name, {}) or {})
        for name in ("_team_agents", "_runner_team_agents", "_stream_tasks", "_active_pause_tasks")
    }
    ok = error_class is None and not any(residual.values())
    _append_bounded(_SECURITY_PATH, {
        "timestamp": _utc_now(), "event": "team_service_shutdown_cleanup",
        "result": "success" if ok else "failed", "error_class": error_class,
        "residual_runtime_entries": residual,
    })
    return ok


def install_workswarm_runtime_policy() -> None:
    """Install policy at shared AbilityManager and provider execution points.

    The package's PermissionInterruptRail is not part of the native Team
    member rail chain. This extension therefore guards the shared actual
    AbilityManager dispatch boundary and the shell/code tool invoke methods.
    It intentionally fails closed if the installed SDK contract changed.
    """
    global _installed
    if _installed:
        return
    from openjiuwen.core.single_agent.ability_manager import AbilityManager
    from openjiuwen.core.foundation.llm.model_clients.openai_model_client import OpenAIModelClient
    from openjiuwen.harness.tools.base_tool import ToolOutput
    from openjiuwen.agent_teams.agent.team_agent import TeamAgent
    from openjiuwen.agent_teams.tools.tool_team import CleanTeamTool
    from jiuwenswarm.agents.harness.team.team_manager import get_team_manager
    from jiuwenswarm.server.agent_ws_server import AgentWebSocketServer

    dispatch_name = "_execute_single_tool_call"
    original_dispatch = getattr(AbilityManager, dispatch_name, None)
    if original_dispatch is None or not asyncio.iscoroutinefunction(original_dispatch):
        raise RuntimeError("unsupported openJiuwen AbilityManager dispatch contract")

    async def guarded_dispatch(self: Any, tool_call: Any, *args: Any, **kwargs: Any) -> Any:
        name = str(getattr(tool_call, "name", ""))
        if not is_allowed_research_tool(name):
            request_id = None
            try:
                from openjiuwen.core.foundation.llm.call_scope import get_current_llm_call_id

                request_id = get_current_llm_call_id() or None
            except Exception:
                pass
            audit_tool_denial(name, request_id=request_id)
            raise PermissionError(f"tool denied by research runtime allowlist: {name[:120]}")
        return await original_dispatch(self, tool_call, *args, **kwargs)

    guarded_dispatch.__name__ = dispatch_name
    setattr(guarded_dispatch, "_research_policy_wrapped", True)
    setattr(AbilityManager, dispatch_name, guarded_dispatch)
    setattr(guarded_dispatch, "_research_policy_original", original_dispatch)

    original_clean_invoke = CleanTeamTool.invoke
    if not getattr(original_clean_invoke, "_research_cleanup_audit_wrapped", False):
        async def audited_clean_team(self: Any, inputs: Any, **kwargs: Any) -> Any:
            try:
                result = await original_clean_invoke(self, inputs, **kwargs)
            except BaseException as exc:
                _append_bounded(_SECURITY_PATH, {
                    "timestamp": _utc_now(), "event": "team_cleanup",
                    "reason": "native_clean_team", "result": "failed",
                    "team_id": _safe_id(getattr(getattr(self, "team", None), "team_name", None)),
                    "error_class": type(exc).__name__,
                })
                raise
            success = bool(getattr(result, "success", False))
            _append_bounded(_SECURITY_PATH, {
                "timestamp": _utc_now(), "event": "team_cleanup",
                "reason": "native_clean_team", "result": "success" if success else "failed",
                "team_id": _safe_id(getattr(getattr(self, "team", None), "team_name", None)),
                "error_class": None,
            })
            return result

        setattr(audited_clean_team, "_research_cleanup_audit_wrapped", True)
        setattr(audited_clean_team, "_research_cleanup_audit_original", original_clean_invoke)
        CleanTeamTool.invoke = audited_clean_team

    # Defense in depth for direct/aliased invocation outside AbilityManager.
    for module_name, class_name in (
        ("openjiuwen.harness.tools.shell.bash._tool", "BashTool"),
        ("openjiuwen.harness.tools.shell.powershell._tool", "PowerShellTool"),
        ("openjiuwen.harness.tools.code", "CodeTool"),
    ):
        module = __import__(module_name, fromlist=[class_name])
        tool_class = getattr(module, class_name)
        original_invoke = tool_class.invoke
        if getattr(original_invoke, "_research_policy_wrapped", False):
            continue

        async def denied_invoke(self: Any, inputs: Any, _tool_class: Any = tool_class, **kwargs: Any) -> Any:
            name = getattr(getattr(self, "card", None), "name", _tool_class.__name__)
            audit_tool_denial(str(name))
            return ToolOutput(success=False, error="Denied by the research runtime tool allowlist.")

        async def denied_stream(self: Any, inputs: Any, _tool_class: Any = tool_class, **kwargs: Any):
            name = getattr(getattr(self, "card", None), "name", _tool_class.__name__)
            audit_tool_denial(str(name))
            yield ToolOutput(success=False, error="Denied by the research runtime tool allowlist.")

        denied_invoke.__name__ = "invoke"
        denied_stream.__name__ = "stream"
        setattr(denied_invoke, "_research_policy_wrapped", True)
        setattr(denied_stream, "_research_policy_wrapped", True)
        tool_class.invoke = denied_invoke
        tool_class.stream = denied_stream

    original_team_invoke = TeamAgent.invoke
    original_team_stream = TeamAgent.stream
    if not getattr(original_team_invoke, "_research_lifecycle_wrapped", False):
        async def lifecycle_invoke(self: Any, *args: Any, **kwargs: Any) -> Any:
            try:
                return await original_team_invoke(self, *args, **kwargs)
            except BaseException as exc:
                await _cleanup_temporary_team(self, "invoke_error_or_cancel")
                raise

        async def lifecycle_stream(self: Any, *args: Any, **kwargs: Any):
            try:
                async for chunk in original_team_stream(self, *args, **kwargs):
                    yield chunk
            except BaseException:
                await _cleanup_temporary_team(self, "stream_error_cancel_or_consumer_close")
                raise

        setattr(lifecycle_invoke, "_research_lifecycle_wrapped", True)
        setattr(lifecycle_invoke, "_research_lifecycle_original", original_team_invoke)
        setattr(lifecycle_stream, "_research_lifecycle_wrapped", True)
        setattr(lifecycle_stream, "_research_lifecycle_original", original_team_stream)
        TeamAgent.invoke = lifecycle_invoke
        TeamAgent.stream = lifecycle_stream

    original_server_stop = AgentWebSocketServer.stop
    if not getattr(original_server_stop, "_research_team_shutdown_wrapped", False):
        async def audited_server_stop(self: Any, *args: Any, **kwargs: Any) -> Any:
            if not getattr(self, "_research_team_cleanup_done", False):
                manager = get_team_manager(None)
                cleanup_task = asyncio.create_task(_cleanup_team_manager_for_shutdown(manager))
                # Keep shutdown cleanup alive if the caller's task is cancelled.
                cleanup_ok = await asyncio.shield(cleanup_task)
                if cleanup_ok:
                    setattr(self, "_research_team_cleanup_done", True)
            return await original_server_stop(self, *args, **kwargs)

        setattr(audited_server_stop, "_research_team_shutdown_wrapped", True)
        setattr(audited_server_stop, "_research_team_shutdown_original", original_server_stop)
        AgentWebSocketServer.stop = audited_server_stop

    original_invoke = OpenAIModelClient.invoke
    original_stream = OpenAIModelClient.stream
    if not getattr(original_invoke, "_research_usage_wrapped", False):
        async def audited_invoke(self: Any, *args: Any, **kwargs: Any) -> Any:
            start = _begin_model_call(self, kwargs)
            try:
                response = await original_invoke(self, *args, **kwargs)
            except BaseException as exc:
                _finish_model_call(start, result="cancelled" if isinstance(exc, asyncio.CancelledError) else "failed", error=exc)
                raise
            _finish_model_call(start, result="success", usage=response)
            return response

        async def audited_stream(self: Any, *args: Any, **kwargs: Any):
            start = _begin_model_call(self, kwargs)
            usage = None
            completed = False
            try:
                async for chunk in original_stream(self, *args, **kwargs):
                    if getattr(chunk, "usage_metadata", None) is not None:
                        usage = chunk
                    yield chunk
                completed = True
            except BaseException as exc:
                _finish_model_call(start, result="cancelled" if isinstance(exc, (asyncio.CancelledError, GeneratorExit)) else "failed", usage=usage, error=exc)
                raise
            finally:
                if completed:
                    _finish_model_call(start, result="success", usage=usage)

        setattr(audited_invoke, "_research_usage_wrapped", True)
        setattr(audited_stream, "_research_usage_wrapped", True)
        OpenAIModelClient.invoke = audited_invoke
        OpenAIModelClient.stream = audited_stream
    _installed = True


__all__ = [
    "ALLOWED_RESEARCH_TOOLS", "ModelRequestLimitExceeded", "audit_tool_denial",
    "install_workswarm_runtime_policy", "is_allowed_research_tool",
]
