from __future__ import annotations

import sys
import asyncio
import threading
import unittest
import os
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.budget import Budget, BudgetExceeded
from research.evidence import EvidenceStore
from research.reader import read_page
from research import report as report_module
from research.report import render_report, save_run, save_report
from research.search import search_web
from research import mcp_server
from research.mcp_server import research_probe
from jiuwenswarm.server.runtime.skill.skill_type import detect_skill_type


class ResearchTests(unittest.TestCase):
    def test_runtime_allowlist_is_exact_and_denials_are_audited_without_arguments(self) -> None:
        from research import runtime_policy
        from openjiuwen.core.single_agent.ability_manager import AbilityManager
        from openjiuwen.core.foundation.llm.schema.message import AssistantMessage, ToolCall

        self.assertTrue(runtime_policy.is_allowed_research_tool("mcp_innovation-research_research_read"))
        for native_team_tool in ("build_team", "create_task", "view_task", "claim_task",
                                 "send_message", "paid_search", "free_search", "fetch_webpage"):
            self.assertTrue(runtime_policy.is_allowed_research_tool(native_team_tool), native_team_tool)
        for prohibited in ("bash", "PowerShell", "cmd", "mcp_exec_command", "unknown_extension"):
            self.assertFalse(runtime_policy.is_allowed_research_tool(prohibited))

        class FakeModel:
            async def invoke(self):
                return AssistantMessage(
                    tool_calls=[
                        ToolCall(id="fake-bash", type="function", name="bash",
                                 arguments='{"command":"echo DO_NOT_LOG_SECRET"}'),
                        ToolCall(id="fake-cmd", type="function", name="cmd",
                                 arguments='{"command":"echo DO_NOT_LOG_SECRET"}'),
                        ToolCall(id="fake-alias", type="function", name="arbitrary_alias",
                                 arguments='{"command":"echo DO_NOT_LOG_SECRET"}'),
                    ]
                )

        async def check_dispatch():
            runtime_policy.install_workswarm_runtime_policy()
            manager = object.__new__(AbilityManager)
            assistant_message = await FakeModel().invoke()
            for tool_call in assistant_message.tool_calls:
                with self.assertRaises(PermissionError):
                    await AbilityManager._execute_single_tool_call(manager, tool_call, None)

        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(runtime_policy, "_SECURITY_PATH", Path(temporary) / "security.jsonl"), \
             patch("subprocess.Popen") as popen:
            asyncio.run(check_dispatch())
            rows = [json.loads(line) for line in (Path(temporary) / "security.jsonl").read_text(encoding="utf-8").splitlines()]
        popen.assert_not_called()
        self.assertEqual([row["tool_name"] for row in rows], ["bash", "cmd", "arbitrary_alias"])
        self.assertTrue(all(row["decision"] == "deny" for row in rows))
        self.assertNotIn("DO_NOT_LOG_SECRET", json.dumps(rows))
        self.assertNotIn("command", json.dumps(rows))

    def test_runtime_shell_tool_direct_entrypoints_are_denied(self) -> None:
        from types import SimpleNamespace
        from research.runtime_policy import install_workswarm_runtime_policy
        from openjiuwen.harness.tools.shell.bash._tool import BashTool
        from openjiuwen.harness.tools.shell.powershell._tool import PowerShellTool
        from openjiuwen.harness.tools.code import CodeTool

        install_workswarm_runtime_policy()
        async def call_entries():
            outcomes = []
            for tool_class in (BashTool, PowerShellTool, CodeTool):
                shell = SimpleNamespace(card=SimpleNamespace(name=tool_class.__name__))
                result = await tool_class.invoke(shell, {"command": "echo must-never-run"})
                stream = tool_class.stream(shell, {"command": "echo must-never-run"})
                chunks = [chunk async for chunk in stream]
                outcomes.append((result, chunks))
            return outcomes

        with tempfile.TemporaryDirectory() as temporary, \
             patch("research.runtime_policy._SECURITY_PATH", Path(temporary) / "security.jsonl"), \
             patch("subprocess.Popen") as popen:
            outcomes = asyncio.run(call_entries())
            records = (Path(temporary) / "security.jsonl").read_text(encoding="utf-8").splitlines()
        popen.assert_not_called()
        self.assertEqual(len(outcomes), 3)
        self.assertTrue(all(not result.success and len(chunks) == 1 and not chunks[0].success
                            for result, chunks in outcomes))
        self.assertEqual(len(records), 6)

    def test_model_usage_audit_records_provider_usage_or_unknown(self) -> None:
        from types import SimpleNamespace
        from research import runtime_policy

        class Usage(dict):
            pass

        with tempfile.TemporaryDirectory() as temporary:
            audit_path = Path(temporary) / "usage.jsonl"
            with patch.object(runtime_policy, "_USAGE_PATH", audit_path):
                runtime_policy._finish_model_call(
                    {"request_id": "req-1", "session_id": "session-1", "provider": "OpenAI", "model": "local"},
                    result="success",
                    usage=SimpleNamespace(usage_metadata=Usage(input_tokens=11, output_tokens=7, total_tokens=18)),
                )
                runtime_policy._finish_model_call(
                    {"request_id": "req-2", "session_id": "session-1", "provider": "OpenAI", "model": "local"},
                    result="success",
                    usage=SimpleNamespace(usage_metadata=None),
                )
            rows = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual((rows[0]["prompt_tokens"], rows[0]["completion_tokens"], rows[0]["total_tokens"]), (11, 7, 18))
        self.assertEqual(rows[0]["usage_status"], "provider_usage")
        self.assertIsNone(rows[1]["total_tokens"])
        self.assertEqual(rows[1]["usage_status"], "unknown_usage")
        self.assertIsNone(rows[0]["retry_count"])

    def test_temporary_team_cleanup_is_idempotent_and_audited(self) -> None:
        from types import SimpleNamespace
        from research import runtime_policy
        from openjiuwen.agent_teams.tools.tool_team import CleanTeamTool

        class FakeTeamAgent:
            lifecycle = "temporary"
            session_id = "session-safe"
            _configurator = SimpleNamespace(team_backend=SimpleNamespace(team_name="team-safe"))

            def __init__(self, result=True, failure=None):
                self.calls = 0
                self.result = result
                self.failure = failure
                self._state = SimpleNamespace(team_cleaned=False)

            async def destroy_team(self, force=True):
                self.calls += 1
                if self.failure:
                    raise self.failure
                return self.result

        async def exercise():
            agent = FakeTeamAgent()
            first = await runtime_policy._cleanup_temporary_team(agent, "complete")
            second = await runtime_policy._cleanup_temporary_team(agent, "duplicate")
            failed = FakeTeamAgent(result=False)
            failure_result = await runtime_policy._cleanup_temporary_team(failed, "leader_failure")
            raising = FakeTeamAgent(failure=RuntimeError("safe-test"))
            raising_result = await runtime_policy._cleanup_temporary_team(raising, "member_failure_timeout")
            cancelled = FakeTeamAgent(failure=asyncio.CancelledError())
            cancelled_result = await runtime_policy._cleanup_temporary_team(cancelled, "cancelled")
            runtime_policy.install_workswarm_runtime_policy()
            class FakeBackend:
                team_name = "native-team"
                async def clean_team(self):
                    return True
            class FakeCleanTool:
                team = FakeBackend()
            native_result = await CleanTeamTool.invoke(FakeCleanTool(), {})
            return (agent, first, second, failed, failure_result, raising, raising_result,
                    cancelled, cancelled_result, native_result)

        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(runtime_policy, "_SECURITY_PATH", Path(temporary) / "security.jsonl"):
            (agent, first, second, failed, failure_result, raising, raising_result,
             cancelled, cancelled_result, native_result) = asyncio.run(exercise())
            rows = [json.loads(line) for line in (Path(temporary) / "security.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(first and second)
        self.assertEqual(agent.calls, 1)
        self.assertFalse(failure_result)
        self.assertFalse(raising_result)
        self.assertFalse(cancelled_result)
        self.assertTrue(native_result.success)
        self.assertEqual([row["result"] for row in rows], ["success", "failed", "failed", "failed", "success"])

    def test_team_shutdown_uses_native_manager_api_and_audits_residuals(self) -> None:
        from research import runtime_policy

        class FakeManager:
            def __init__(self, residual=False):
                self.residual = residual
                self._team_agents = {"remaining": object()} if residual else {}
                self._runner_team_agents = {}
                self._stream_tasks = {}
                self._active_pause_tasks = {}
                self.calls = []

            async def cancel_all_stream_tasks(self, reason=""):
                self.calls.append(("cancel_streams", reason))
                self._stream_tasks.clear()

            async def stop_all_paused_session_runtimes(self, reason=""):
                self.calls.append(("stop_paused", reason))
                return 0

            async def cleanup_all(self):
                self.calls.append(("cleanup_all",))
                if not self.residual:
                    self._team_agents.clear()

        async def exercise():
            successful = FakeManager()
            remaining = FakeManager(residual=True)
            return (await runtime_policy._cleanup_team_manager_for_shutdown(successful), successful,
                    await runtime_policy._cleanup_team_manager_for_shutdown(remaining), remaining)

        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(runtime_policy, "_SECURITY_PATH", Path(temporary) / "security.jsonl"):
            success, first, residual_ok, second = asyncio.run(exercise())
            rows = [json.loads(line) for line in (Path(temporary) / "security.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(success)
        self.assertFalse(residual_ok)
        self.assertEqual([call[0] for call in first.calls], ["cancel_streams", "stop_paused", "cleanup_all"])
        self.assertEqual(rows[0]["result"], "success")
        self.assertEqual(rows[1]["residual_runtime_entries"]["_team_agents"], 1)

    def test_model_invocation_limit_blocks_before_provider_request(self) -> None:
        from collections import Counter
        from types import SimpleNamespace
        from research import runtime_policy

        client = SimpleNamespace(
            model_client_config=SimpleNamespace(client_provider="OpenAI"),
            model_config=SimpleNamespace(model_name="offline-fake"),
        )
        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(runtime_policy, "_USAGE_PATH", Path(temporary) / "usage.jsonl"), \
             patch.object(runtime_policy, "_context_identity", return_value={"session_id": "quota-session", "agent_id": "fake-agent", "team_id": None}), \
             patch.object(runtime_policy, "_model_calls", Counter()), \
             patch.object(runtime_policy, "_model_budget_loaded", True), \
             patch.dict(os.environ, {"RESEARCH_MAX_MODEL_CALLS_PER_SESSION": "1"}):
            start = runtime_policy._begin_model_call(client, {"model": "offline-fake"})
            self.assertEqual(start["session_call_ordinal"], 1)
            with self.assertRaises(runtime_policy.ModelRequestLimitExceeded):
                runtime_policy._begin_model_call(client, {"model": "offline-fake"})
            rows = [json.loads(line) for line in (Path(temporary) / "usage.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(rows[0]["result"], "blocked_quota")
        self.assertEqual(rows[0]["usage_status"], "unknown_usage")
        self.assertIsNone(rows[0]["total_tokens"])

    def test_model_calls_are_unlimited_by_default(self) -> None:
        from collections import Counter
        from types import SimpleNamespace
        from research import runtime_policy

        client = SimpleNamespace(
            model_client_config=SimpleNamespace(client_provider="OpenAI"),
            model_config=SimpleNamespace(model_name="offline-fake"),
        )
        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(runtime_policy, "_USAGE_PATH", Path(temporary) / "usage.jsonl"), \
             patch.object(runtime_policy, "_context_identity", return_value={"session_id": "unlimited-session", "agent_id": "fake-agent", "team_id": None}), \
             patch.object(runtime_policy, "_model_calls", Counter()), \
             patch.object(runtime_policy, "_model_budget_loaded", True), \
             patch.dict(os.environ, {"RESEARCH_MAX_MODEL_CALLS_PER_SESSION": "0"}):
            starts = [runtime_policy._begin_model_call(client, {"model": "offline-fake"}) for _ in range(61)]
        self.assertEqual(starts[-1]["session_call_ordinal"], 61)
        self.assertIsNone(starts[-1]["session_call_limit"])

    def test_budget_enforces_limit_under_concurrency(self) -> None:
        budget = Budget(max_search_requests=8)
        successes = []
        lock = threading.Lock()

        def reserve() -> None:
            try:
                budget.reserve("search")
                with lock:
                    successes.append(1)
            except BudgetExceeded:
                pass

        threads = [threading.Thread(target=reserve) for _ in range(40)]
        for thread in threads: thread.start()
        for thread in threads: thread.join()
        self.assertEqual(len(successes), 8)
        self.assertEqual(budget.snapshot()["search_requests"], 8)

    def test_budget_exhaustion(self) -> None:
        budget = Budget(max_page_reads=0)
        with self.assertRaises(BudgetExceeded):
            budget.reserve("read")

    def test_model_usage_is_unknown_not_a_false_zero(self) -> None:
        budget = Budget()
        snapshot = budget.snapshot()
        self.assertEqual(snapshot["model_usage"], "unknown_not_connected")
        self.assertIsNone(snapshot["model_requests"])
        with self.assertRaisesRegex(ValueError, "not observable"):
            budget.reserve("model")

    def test_evidence_deduplication_and_session_isolation(self) -> None:
        first = EvidenceStore("run-a")
        a = first.add(source_url="https://example.com/p#pricing", source_title="Product", excerpt="price is unknown")
        b = first.add(source_url="https://example.com/p", source_title="Product", excerpt="price is unknown")
        second = EvidenceStore("run-b")
        c = second.add(source_url="https://example.com/p", source_title="Product", excerpt="price is unknown")
        self.assertEqual(a["evidence_id"], b["evidence_id"])
        self.assertEqual(len(first.items()), 1)
        self.assertNotEqual(a["run_id"], c["run_id"])
        self.assertNotEqual(a["evidence_id"], c["evidence_id"])

    def test_empty_search_result_is_an_empty_list(self) -> None:
        with patch.dict(os.environ, {"SEARCH_PROVIDER": "duckduckgo"}), \
             patch("research.search.run_free_search_structured", return_value=("bing", [])):
            self.assertEqual(search_web("no match", Budget()), [])

    def test_private_page_read_is_rejected(self) -> None:
        result = read_page("http://127.0.0.1/private", Budget())
        self.assertEqual(result["status"], "error")

    def test_fact_claim_requires_real_evidence(self) -> None:
        with self.assertRaises(ValueError):
            render_report({"name": "test"}, {"claims": [{"type": "Fact", "claim": "Unsupported", "evidence_ids": []}]}, [])

    def test_artifact_path_traversal_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            save_run(ROOT / "artifacts", "..", {"final_report.md": "bad"})

    def test_report_save_download_and_scoped_not_found(self) -> None:
        from fastapi.testclient import TestClient

        run_id = "6f18e1e6-c104-45fa-aae5-d97f7e73fa70"
        markdown = "# Acceptance report\n\n| Product | Evidence |\n|---|---|\n| One | [source](https://example.com) |\n"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "artifacts"
            with patch.object(report_module, "ARTIFACTS_ROOT", root):
                saved = save_report(root, run_id, markdown)
                client = TestClient(report_module.download_app)
                view = client.get(
                    f"/research-reports/{run_id}",
                    headers={"Origin": "http://127.0.0.1:5173"},
                )
                download = client.get(f"/research-reports/{run_id}/download")
                missing = client.get("/research-reports/6f18e1e6-c104-45fa-aae5-d97f7e73fa71/download")
                invalid = client.get("/research-reports/not-a-uuid/download")
            self.assertEqual(saved.read_text(encoding="utf-8"), markdown)
            self.assertEqual(view.status_code, 200)
            self.assertIn("text/markdown", view.headers["content-type"])
            self.assertEqual(view.headers["access-control-allow-origin"], "http://127.0.0.1:5173")
            self.assertEqual(download.status_code, 200)
            self.assertIn("attachment; filename=\"competitor-research-6f18e1e6-c104-45fa-aae5-d97f7e73fa70.md\"", download.headers["content-disposition"])
            self.assertEqual(download.content, saved.read_bytes())
            self.assertEqual(missing.status_code, 404)
            self.assertEqual(invalid.status_code, 404)

    def test_report_saver_rejects_invalid_uuid_and_html(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "artifacts"
            with self.assertRaisesRegex(ValueError, "UUID"):
                save_report(root, "../.env", "# no")
            with self.assertRaisesRegex(ValueError, "Markdown"):
                save_report(root, "6f18e1e6-c104-45fa-aae5-d97f7e73fa70", "<!doctype html>")

    def test_env_is_git_ignored(self) -> None:
        self.assertIn(".env", (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())
        from dotenv import dotenv_values
        self.assertTrue(dotenv_values(ROOT / ".env").get("MAAS_API_KEY"))

    def test_serper_requires_key(self) -> None:
        with patch.dict(os.environ, {"SEARCH_PROVIDER": "serper", "SEARCH_API_KEY": "", "SERPER_API_KEY": ""}):
            with self.assertRaisesRegex(RuntimeError, "SEARCH_API_KEY"):
                search_web("test", Budget())

    def test_serper_parsing_does_not_return_api_key(self) -> None:
        seen = {}
        async def native_paid_search(**kwargs):
            seen["serper_key"] = os.environ.get("SERPER_API_KEY")
            seen["serper_url"] = os.environ.get("SERPER_API_URL")
            return "serper", "Public page", ["https://example.com/product"]

        with patch.dict(os.environ, {
            "SEARCH_PROVIDER": "serper", "SEARCH_API_KEY": "test-secret",
            "SERPER_API_KEY": "", "SEARCH_BASE_URL": "SEARCH_BASE_URL=https://google.serper.dev/search",
            "SERPER_API_URL": "",
        }), \
             patch("research.search.run_paid_search_structured", side_effect=native_paid_search):
            result = search_web("test", Budget())
        self.assertEqual(result[0]["title"], "serper")
        self.assertNotIn("test-secret", json.dumps(result))
        self.assertEqual(seen["serper_key"], "test-secret")
        self.assertEqual(seen["serper_url"], "https://google.serper.dev/search")

    def test_native_config_disables_unsafe_tools(self) -> None:
        config_path = ROOT / ".workswarm" / "config" / "config.yaml"
        if not config_path.exists():
            self.skipTest("WorkSwarm project workspace is not initialized")
        import yaml
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        tools = config["permissions"]["tools"]
        self.assertNotIn("task_tool", tools)
        from research.runtime_policy import ALLOWED_RESEARCH_TOOLS
        self.assertFalse({name.lower() for name, permission in tools.items() if permission == "allow"}
                         - ALLOWED_RESEARCH_TOOLS)
        self.assertEqual(tools["bash"], "deny")
        self.assertEqual(tools["powershell"], "deny")
        self.assertEqual(tools["tool_call"], "allow")
        self.assertEqual(tools["mcp_innovation-research_research_search"], "allow")
        self.assertEqual(tools["mcp_innovation-research_research_probe"], "deny")
        self.assertEqual(tools["claim_task"], "allow")
        self.assertEqual(tools["view_task"], "allow")
        self.assertEqual(tools["send_message"], "allow")
        self.assertEqual(tools["shutdown_member"], "allow")
        self.assertEqual(tools["build_team"], "allow")
        self.assertEqual(tools["create_task"], "allow")
        self.assertEqual(tools["paid_search"], "allow")
        self.assertEqual(tools["free_search"], "allow")
        self.assertEqual(tools["fetch_webpage"], "allow")
        self.assertEqual(tools["clean_team"], "allow")
        self.assertEqual(tools["mcp_innovation-research_research_save_report"], "allow")
        self.assertEqual(tools["mcp_paid_search"], "allow")
        self.assertEqual(config["permissions"]["defaults"]["*"], "deny")
        self.assertFalse(any(
            isinstance(rule, dict) and {"bash", "powershell", "cmd", "mcp_exec_command", "create_terminal", "code"}
            .intersection(name.lower() for name in (rule.get("tools") or []) if isinstance(name, str))
            for rule in config["permissions"].get("rules", [])
        ))
        self.assertEqual(config["react"]["skill_mode"], "auto_list")
        self.assertEqual(config["react"]["max_iterations"], 12)
        self.assertEqual(config["agents"]["agent_leader"]["max_iterations"], 14)
        self.assertEqual(config["agents"]["agent_teammate"]["max_iterations"], 14)
        team = config["modes"]["team"]["jiuwen_team"]
        self.assertEqual(team["lifecycle"], "temporary")
        self.assertEqual(team["team_mode"], "predefined")
        self.assertEqual(
            {member["member_name"] for member in team["predefined_members"]},
            {"direct_researcher", "alternative_researcher"},
        )

    def test_deferred_dispatch_keeps_target_level_deny_by_default(self) -> None:
        from openjiuwen.harness.security.permission_engine.toolguard.tool_policy import (
            evaluate_tiered_policy,
        )

        config_path = ROOT / ".workswarm" / "config" / "config.yaml"
        if not config_path.exists():
            self.skipTest("WorkSwarm project workspace is not initialized")
        import yaml
        permissions = yaml.safe_load(config_path.read_text(encoding="utf-8"))["permissions"]
        probe, probe_rule = evaluate_tiered_policy(
            permissions, "mcp_innovation-research_research_probe", {"value": "safe"}
        )
        allowed, allowed_rule = evaluate_tiered_policy(
            permissions, "mcp_innovation-research_research_search", {"query": "safe"}
        )
        unknown, unknown_rule = evaluate_tiered_policy(
            permissions, "mcp_innovation-research_unlisted", {"value": "safe"}
        )
        shell, shell_rule = evaluate_tiered_policy(permissions, "bash", {"command": "echo safe"})
        member_message, member_message_rule = evaluate_tiered_policy(permissions, "send_message", {"to": "team_leader"})
        unqualified, unqualified_rule = evaluate_tiered_policy(
            permissions, "research_probe", {"value": "safe"}
        )
        self.assertEqual((str(probe), probe_rule), ("PermissionLevel.DENY", "tools.mcp_innovation-research_research_probe"))
        self.assertEqual((str(allowed), allowed_rule), ("PermissionLevel.ALLOW", "tools.mcp_innovation-research_research_search"))
        self.assertEqual((str(unknown), unknown_rule), ("PermissionLevel.DENY", "tiered_policy:defaults.*"))
        self.assertEqual((str(shell), shell_rule), ("PermissionLevel.DENY", "tools.bash"))
        self.assertEqual((str(member_message), member_message_rule), ("PermissionLevel.ALLOW", "tools.send_message"))
        self.assertEqual((str(unqualified), unqualified_rule), ("PermissionLevel.DENY", "tiered_policy:defaults.*"))

    def test_swarm_skill_uses_workswarm_native_type(self) -> None:
        skill_dir = ROOT / "swarm_skills" / "competitor-research"
        self.assertEqual(detect_skill_type(skill_dir), "swarm_skill")

    def test_competitor_team_assigns_both_tracks_before_waiting(self) -> None:
        workflow = (ROOT / "swarm_skills" / "competitor-research" / "workflow.md").read_text(encoding="utf-8")
        self.assertIn("create two distinct native tasks and assign them together", workflow)
        self.assertIn("Do not wait for the Direct receipt before creating or assigning the Alternative task", workflow)
        self.assertIn("do not poll task state in a repeated loop", workflow)
        self.assertIn("Preserve the user's stated product, audience, and core job", workflow)

    def test_mcp_probe_is_registered_and_has_no_side_effects(self) -> None:
        result = research_probe("test-value")
        self.assertEqual(result, {"marker": "workswarm-native-tool-ok", "echo": "test-value"})

    def test_mcp_search_runs_native_async_provider_off_event_loop(self) -> None:
        import uuid

        run_id = str(uuid.uuid4())
        worker_threads = []
        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(mcp_server, "ARTIFACTS", Path(temporary)), \
             patch.object(mcp_server, "search_web", side_effect=lambda *a, **kw: worker_threads.append(threading.get_ident()) or []):
            results = asyncio.run(mcp_server.research_search(run_id, "college AI study assistant"))
        self.assertEqual(results, [])
        self.assertEqual(len(worker_threads), 1)
        self.assertNotEqual(worker_threads[0], threading.get_ident())


if __name__ == "__main__":
    unittest.main()
