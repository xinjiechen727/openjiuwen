# Changelog

## Unreleased — Team iteration and dispatch correction (2026-11-29)

- Updated the existing `competitor-research` Swarm Skill to create and assign both independent native tasks before waiting; clarified event-driven receipt handling, bounded research, and preservation of the user's product/audience/job scope.
- Added only exact WorkSwarm Team/search/reader tool names needed by the native runtime (`build_team`, task/receipt tools, `paid_search`, `free_search`, `fetch_webpage`, `shutdown_member`); shell, file-writing, and unknown tools remain denied.
- Increased the bounded teammate ReAct iteration ceiling from 8 to 14 together with narrower per-task completion criteria; removed the default artificial per-Session model-call ceiling (an explicit positive environment value remains opt-in).
- Deterministic regression: 26 unit tests and smoke test pass. Corrected real Team run created two tasks, received two member receipts, saved a PARTIAL report, shut down both members, and completed native `clean_team` in 2m13s from task creation. Report limitations are stated in the artifact; no case is marked fully complete when evidence is missing.
- A preceding live attempt produced a report for the wrong market and is explicitly not accepted. Its report and run evidence were retained. No WorkSwarm/openJiuwen installed source or `.env` was changed.

## Unreleased — V0.1 Release Candidate hardening (2026-11-29)

- Added fail-closed, exact-name WorkSwarm tool enforcement at the installed openJiuwen AbilityManager dispatch boundary; added direct Bash, PowerShell, and CodeTool denial.
- Removed shell command allow-patterns from generated WorkSwarm configuration and switched new Team runs to the native temporary lifecycle.
- Added compact structured security-denial and Team-cleanup audit records, plus graceful Team runtime cleanup before native AgentWebSocketServer shutdown.
- Added MaaS/OpenAI-compatible model-client logical invocation audit, Provider usage metadata capture, explicit unknown usage, and an optional per-Session request ceiling (disabled by default).
- Added offline regression coverage for dispatch denial, direct shell/code denial, cleanup outcomes/idempotency/shutdown residuals, usage fields, and request ceilings.
- Updated the competitor-research Skill to save the report before member shutdown and verify native `clean_team` success.
- Browser E2E remains NOT_TESTED; current running services need a normal restart before runtime patches become active. No live model/search/page request was made during this hardening pass.
