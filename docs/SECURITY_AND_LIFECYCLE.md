# Runtime security, Team lifecycle, and usage audit

## Tool permissions

`scripts/configure_workswarm.py` keeps WorkSwarm permissions deny-by-default, removes built-in shell-command allow patterns, and configures the native Team lifecycle as `temporary`. `sitecustomize.py` installs the project extension guard only in processes launched by `scripts/start.py`; if the installed SDK execution contract changes or the guard cannot install, startup exits instead of running unguarded.

The guard checks the exact tool name at `AbilityManager._execute_single_tool_call`, before WorkSwarm dispatches a Tool, Workflow, SubAgent, or deferred `tool_call` target. Deferred calls re-enter the same method with the resolved target name. Only the project research MCP tools and the specific WorkSwarm Skill/Team tools in `research/runtime_policy.py` are allowed. Bash, PowerShell, CodeTool, command execution, arbitrary aliases, and unknown extensions are denied. Bash/PowerShell/CodeTool `invoke` and `stream` methods also have a direct-entry denial layer. No WorkSwarm or openJiuwen installed source was patched.

Denials append a compact JSON record to `logs/security_audit.jsonl`. Tool arguments, commands, prompts, model responses, page HTML, API keys, and authorization headers are excluded. Audit files rotate at 5 MiB to one `.1` backup; a subsequent rotation replaces that backup. Keep logs local and do not commit them.

### Team lifecycle

The installed openJiuwen `CleanTeamTool` calls native `Team.clean_team()` without parameters; it succeeds only after all non-leader members are `SHUTDOWN`, then removes the Team DB record/workspace paths and publishes the native cleaned event. The competitor-research workflow therefore saves the report first, shuts down members, calls `clean_team`, and verifies its result. Native tool results are audited as `team_cleanup` success/failure.

For abnormal invoke/stream termination or consumer cancellation, the extension uses the installed public `TeamAgent.destroy_team(force=True)` facade. WorkSwarm's installed `TeamManager.cleanup_all()`, `cancel_all_stream_tasks()`, and `stop_all_paused_session_runtimes()` are called before the installed `AgentWebSocketServer.stop()` during graceful server shutdown. The cleanup is idempotent at the extension boundary and residual manager entries are recorded. A forced process kill or power loss cannot run Python shutdown hooks; this mechanism covers graceful application shutdown only.

The historical Case B Team created with the former persistent lifecycle remains retained with its reports and event records. A later real Team run (`jiuwen_team_web_1a223472961_799b18fca760`) used the temporary lifecycle: both members shut down, both native tasks completed, and `clean_team` returned success. The result is present in the Session history and `.workswarm/logs/security_audit.jsonl`. The same runtime audit contains real deny decisions for unlisted `list_files` and `grep` calls in an earlier Session; rejected arguments are not recorded. Fake Model/SDK boundary tests also confirm disallowed dispatch is blocked before the underlying executor and subprocess entrypoint.

## MaaS call and usage audit

The extension wraps the installed `OpenAIModelClient.invoke` and `stream` methods. Each logical client invocation records a local WorkSwarm LLM call ID when available, Session/Agent/Team identifiers, provider/model, UTC start/end timestamps, result, HTTP status/error class, and Provider `usage_metadata` token counts. Missing usage fields remain JSON `null` with `usage_status: unknown_usage`; they are never estimated. Provider request IDs, HTTP retry counts, and prices are not exposed reliably by the current SDK, so those fields remain null/unknown. This is an auditable logical invocation count, not a claim about MaaS billable HTTP attempts.

There is no default artificial logical model-call ceiling per Session. This avoids truncating a legitimate research run; finite React iteration caps, task completion timeouts, and WorkSwarm repeated-tool safeguards still bound unproductive loops. An operator may explicitly set a positive `RESEARCH_MAX_MODEL_CALLS_PER_SESSION` before startup to enforce a hard cap (`0` means unlimited); any blocked call is audited before contacting the Provider. Usage records are written to `logs/model_usage.jsonl`, with the same 5 MiB plus one-backup bound. Model/provider exceptions are recorded by class and status only; exception message bodies are excluded.

Audit activation requires restarting the existing WorkSwarm process with the project's `scripts/start.py`. Existing running processes do not acquire Python monkey patches after the fact. This change did not make MaaS, Serper, or Reader requests.

## Manual browser acceptance record

Browser automation was not available in this run. Do not mark this checklist PASS from HTTP endpoint, build, or unit-test evidence. With the project restarted, open `http://127.0.0.1:5173`, then record the date, browser/version, tester, and pass/fail for each step:

1. Home opens; both Single Agent and Team modes are visible.
2. Open existing Case A (`web_case_a_v41f_1e9a2dd55f90`), Case B (`web_1a222c83f58_db00dc6dc2d4`), and Case C (`web_case_c_v41f_523caecfbd84`) history sessions.
3. Confirm the Team session displays its two members/tasks and historical completion state.
4. Confirm each saved report card opens Markdown with headings, tables, lists, and source links.
5. Download all three reports; compare downloaded bytes with the corresponding `artifacts/<run_id>/final_report.md`.
6. Refresh and reopen the sessions/reports; confirm history is still available.
7. Confirm no blocking JavaScript errors, CORS/path/404/500 errors, or visible credentials.

2026-11-29 user-reported manual acceptance: Team Mode and its report card, report view, browser download, and refreshed historical Session recovery all passed for Run `a1f4c9e2-7b3d-4e5f-9c8a-2d6b7e1f3a90`. This is human-reported browser evidence; this environment did not capture a screenshot or independently automate the browser. Exact-run report API checks returned 200 and the download matched the saved Markdown bytes.
