# V0.1 验收记录

> ??????????????????????????????????????????????

日期：2026-11-27（Asia/Shanghai）。状态：PASS / PARTIAL / FAIL / BLOCKED / NOT_TESTED。

## MaaS、WorkSwarm Agent 与 Team

| 项目 | 状态 | 实际证据与限制 |
|---|---|---|
| WorkSwarm v0.2.7 与依赖版本 | PASS | 见 `docs/COMPATIBILITY.md`。复用现有项目和虚拟环境。 |
| MaaS 普通对话 | PASS | 既有验收：DeepSeek-V4.1-Flash，服务端模型 ID `deepseek-v4.1-flash`，返回 `MAAS_OK`。 |
| MaaS Streaming 文本 | PASS | 既有验收收到 `STREAM_OK`。 |
| 直接 MaaS Function Calling | PASS | 直接 OpenAI 兼容 SDK 返回 `research_probe` tool call，参数 JSON 可解析；同步调用 359 tokens，异步流式参数增量也已观察。此项不代表 WorkSwarm 执行过工具。 |
| WorkSwarm 原生 Agent Function Calling | PASS | 原生 WebSocket Agent 依次执行 `tool_search`、固定 `tool_call` 分发器、精确命名 MCP 工具及嵌套执行；`research_probe` 结果回填后，模型答复包含 marker 和原始 echo。证据：`artifacts/runtime-tests/function-call-native-single-verified.json`。 |
| WorkSwarm 原生 Single Agent | PASS | 真实 MaaS + 官方 Agent Runtime/ReAct 流程完成确定性探针闭环。Session `web_1a21bb37d55_7b86fc9d5ac3`；请求 `b958ae0e-c3ba-4f88-b543-01237521366f`；模型按流式请求方式返回工具结果后的最终回答。该项只验收 Runtime，不代表联网调研。 |
| Team Mode（Leader + 两名 Researcher） | PARTIAL | 使用原生 `jiuwen_team` 模板与 Team Runtime，Session `web_1a21bbf61fe_9d1e94f93502`，运行 Team ID `jiuwen_team_sess_1a21bc0a1bc_54ce3a`。Leader 原生创建任务 `task-direct-probe` / `task-alt-probe` 并分派给两个不同成员；两名成员各自执行一次真实 MCP `research_probe`，均收到正确工具结果。Alternative Researcher 有可追溯的结构化消息回执；Direct Researcher 的工具结果有记录，但没有观察到它向 Leader 发送最终回执。后续模型流式连接反复报 `APIConnectionError` / HTTP 502，Leader 未完成任务状态关闭及最终汇总；Team task 保持 pending。完整去推理内容的证据：`artifacts/runtime-tests/native-team-deterministic-probe.json`。 |
| Agent Skill `web-search` 加载与执行 | PARTIAL | 本轮 Case A/C 两个 WorkSwarm Agent 会话都通过 `skill_tool` 实际加载该 Skill，并随后调用 native research tools；Case A 搜索结果无关，Case C 本轮没有搜索，故业务研究方法未完成端到端验收。证据：`artifacts/8a051fc4-600c-4ab3-a476-8a2be5c5f6cd/run_summary.json`、`artifacts/a5ffb72b-dea2-44a3-baeb-6af47e686e8f/research_dataset.json`。 |
| Swarm Skill `competitor-research` 加载与执行 | PARTIAL | Swarm Skill 文件与类型离线校验通过，Team 成员技能工具已注册；本轮 deterministic probe 未实际调用该业务 Skill。 |
| Function Calling 的默认拒绝保护 | PASS | `tool_call` 仅作为固定 WorkSwarm 延迟分发器放行；精确 MCP 目标单独 allow，未列出的目标、无前缀别名和 Shell/bash 仍为 deny。正反策略测试均通过；不使用通配工具执行授权。 |

## 搜索、读取、业务数据与报告

| 项目 | 状态 | 实际证据与限制 |
|---|---|---|
| WorkSwarm 原生免费搜索质量 | FAIL | Case A 三条 live 查询及一条 native smoke query 均返回与查询不相关的泛 AI 首页、语言问答或动漫站；HTTP 200 和非空结果不代表相关搜索成功。DDG 已关闭，native MCP 配置为 Bing 优先。证据：`artifacts/b84a8a8e-3c85-4934-944a-442c5926d690/research_dataset.json`、`artifacts/online-smoke-81bb3060-82fc-44ee-bfd7-f20095ca38ff/search_results.json`。 |
| DuckDuckGo 空结果诊断 | PARTIAL | 本地在线冒烟观察到 DDG 与 Jina-DDG 请求超时，属于网络路径/超时；没有证据表明是解析失败或真实空结果。本轮未复测 DDG。 |
| 原生 Serper 付费搜索 | NOT_TESTED | 本轮没有可确认的 Serper 搜索 Key。代码只在 WorkSwarm 原生配置边界映射现有 `SEARCH_API_KEY` 到 `SERPER_API_KEY`，不复制或记录 Key。 |
| 已知公开网页读取 | PARTIAL | Case A 对四个 URL 调用 native Reader：Knowt Help 正文成功（唯一可用产品证据）；Quizlet、StudyFetch 为 HTTPError；Khanmigo 为 JavaScript Client Challenge，不计有效页面证据。Case C Planta、PictureThis FAQ、Greg 支持页三页均成功读取。搜索之外已知 URL 读取仅验收 Reader，不计为搜索成功。 |
| 单智能体联网调研 | PARTIAL | Case A WorkSwarm Agent 真实 MaaS/Skill/Reader 链路运行，但无有效 native search result，仅 1 个有效 Reader 产品证据；Agent 生成了 PARTIAL 报告。Case C Agent 成功读取 3 个官方页面并生成 PARTIAL 报告 `artifacts/a5ffb72b-dea2-44a3-baeb-6af47e686e8f/final_report.md`；未运行 native search。 |
| 多智能体联网调研 | PARTIAL | 尚无 Team 真实联网调研。既有 deterministic Team 机制证据表明两名成员均执行 probe，但 Direct 回执、Leader 汇总和关闭未通过。 |
| 报告生成与引用 | PARTIAL | Case A 由 WorkSwarm Agent 在一次合成续写后生成了带来源 URL/证据边界的 PARTIAL 报告：`artifacts/8a051fc4-600c-4ab3-a476-8a2be5c5f6cd/final_report.md`。 |
| 报告下载 | NOT_TESTED | 浏览器端未验证下载。 |
| Search/Reader/Evidence 统一业务数据 | PASS | Single 与 Team 的 MCP 工具接入同一项目 Search、Reader、Evidence、Budget 和报告封装；单元测试覆盖 run 级证据、去重、引用和共享预算逻辑。 |
| 迁移案例 A：AI 学习助手 Single | PARTIAL | 报告：`artifacts/8a051fc4-600c-4ab3-a476-8a2be5c5f6cd/final_report.md`；search 不相关，1 个有效 WorkSwarm Reader 来源，未达到真实联网研究完成条件。 |
| 迁移案例 B：AI 学习助手 Team | PARTIAL | 仅既有 Team deterministic probe；无真实联网调研报告。 |
| 迁移案例 C：智能植物养护 | PARTIAL | WorkSwarm Agent 已加载 web-search Skill 并成功 Reader 读取 Planta、PictureThis、Greg 三个官方页面；native search 本轮未调用，Agent 报告生成结果见 Case C run/session。 |

## Web 界面与回归

| 项目 | 状态 | 实际证据与限制 |
|---|---|---|
| WorkSwarm 服务 HTTP | PASS | `http://127.0.0.1:5173` 返回 HTTP 200；原生 WebSocket Agent/Team 请求可达。 |
| 浏览器新建会话、模式切换、流式渲染和引用 | NOT_TESTED | 沿用此前 Computer Use 用户输入阻止状态；未尝试 Playwright 或权限绕过。HTTP/WebSocket 不等价于浏览器 E2E。 |
| 浏览器截图 | NOT_TESTED | 未保存截图。 |
| 报告下载 | NOT_TESTED | `GET /artifacts/<run_id>/final_report.md` 返回 HTTP 200 `text/html` SPA fallback（728 bytes），不是报告文件。原生 `send_file` 未授权，Agent 尝试 bash 被 deny；未扩大工具权限。 |
| 离线单元测试 | PASS | `.venv/Scripts/python.exe -m unittest discover -s tests -q`：14 项通过。 |
| 离线 smoke test | PASS | `.venv/Scripts/python.exe scripts/smoke_test.py`：预算、证据去重、引用和产物路径检查通过。 |
| 凭据处理 | PASS | `.env` 保持本地；验收记录和新增 Team 证据不包含密钥或思维链内容。 |
| 搜索/模型预算控制 | PARTIAL | Search/Reader 共享预算和离线上限通过；WorkSwarm Agent iteration 上限已配置。Team 流式失败出现多次模型重试，框架未提供可与 MaaS 账单对账的 Team usage 汇总，因此不能证明本轮 MaaS 总请求量或 token 未超预算。 |

## 调用与 Token 统计

- 本轮能从 MaaS usage metadata 直接核对的 WorkSwarm Single Agent 调用：5 次（成功探针 3 次，auto-list 配置后的失败尝试 2 次），合计 103,241 tokens（input 102,628，output 613）。其中失败尝试的用量已计入。此统计不包含直接 MaaS SDK 调用或以前的普通对话/Streaming 验收。
- Team 运行只有 1 次用户 chat 请求。清理前首次结构快照包含至少 92 个 context usage 事件、20 个模型 invocation ID、18 个 WorkSwarm 工具调用事件（含两次 `research_probe`）、5 个 `chat.final` 事件；快照后仍发生重试。Team 的 Provider usage metadata 未被这条运行链持久化，且模型连接重试数无法与 MaaS 服务端请求数一一对应；Team MaaS API 请求次数和 tokens **无法准确核算**。这些 invocation/event 数不能替代服务端计费数。
- 在线搜索：1 次原生搜索调用，5 条返回结果；网页读取 2 次；Serper 0 次。DDG/Jina 超时属于原生 fallback 中的引擎尝试，不另算为成功搜索结果。
- 本轮总 MaaS 请求次数和总 tokens：**不完整，无法准确核算**（Team 重试 usage 不可得）。已知且可核对的 5 次、103,241 tokens 是下界，不声称总预算通过。

## 变更、产物和复现

- 本阶段新增生产代码模块：0；删除模块：0。延迟工具精确授权、Agent/Team 迭代限制与技能发现设置在 `scripts/configure_workswarm.py`；新增/更新的策略回归在 `tests/test_research.py`。`research/search.py` 与 `research/reader.py` 保持薄层，分别复用 WorkSwarm 原生 Search 与 Fetch；项目仅补充证据和共享预算业务逻辑。
- 新增 Team 运行记录：`artifacts/runtime-tests/native-team-deterministic-probe.json`（只保留 ID、事件类型、回执和聚合状态；排除 reasoning 内容）。原生 Single Agent 证据：`artifacts/runtime-tests/function-call-native-single-verified.json`。
- 离线报告：`artifacts/smoke-run/final_report.md`。本轮没有真实联网竞品报告。
- 启动命令：`.venv/Scripts/python.exe scripts/start.py`（PowerShell：`& .\.venv\Scripts\python.exe scripts\start.py`）。
- 未删除已有项目能力；未添加自研 Agent Runtime、Team 调度器、Session/Streaming 栈或搜索/网页读取引擎。测试生成的动态 Team Runtime 已通过 WorkSwarm 原生 `team.delete` 清理；验收绑定 `research-acceptance-v01` 保留。

## 剩余阻塞

1. Team Leader/成员在 MaaS 流式调用中多次遭遇连接错误及 HTTP 502，需先修复 MaaS/网络稳定性，再复验任务状态关闭与 Leader 汇总；两位成员本地工具回执已成功。
2. 需要恢复浏览器控制且没有用户输入冲突后，完成 WorkSwarm 新建会话、模式切换、流式、引用与下载验证；本轮因安全检测停止 UI 输入。
3. 在稳定 MaaS 下，执行 `web-search` 和 `competitor-research` Skill，完成案例 A/B/C 的真实联网报告、引用核验、矩阵与事实/假设区分。
4. 如需使用付费搜索，只需在已有 `.env` 填写 `SEARCH_PROVIDER=serper` 和单份 `SEARCH_API_KEY`；不要再另存一份 Serper Key。本轮 Bing 原生 fallback 已有结果，付费 Key 不是 Single/Team 确定性机制测试的阻塞项。
5. 当前业务搜索/读取预算不涵盖 MaaS token 级硬上限；应通过 WorkSwarm provider usage telemetry/调用上限提供者账单可对账的 hard cap 后，再将预算项提升为 PASS。

## Historical offline review (superseded by the latest business-first live acceptance below)

Scope: current project files and existing structured WorkSwarm runtime records. No credentials were read or printed. No model, search, or page-read requests were issued this turn.

| Item | Status | Evidence and limits |
|---|---|---|
| WorkSwarm service reachability | PASS | `http://127.0.0.1:5173` returned HTTP 200. This is not browser E2E evidence. |
| Native WorkSwarm Team mechanism | PARTIAL | Saved deterministic Team evidence confirms Leader created and assigned two distinct tasks; both members executed `research_probe` and received correct results. Alternative Researcher sent a structured receipt. Direct Researcher receipt to Leader was not observed. Leader synthesis and task close did not complete. IDs are in `artifacts/runtime-tests/native-team-deterministic-probe.json`. |
| Team 502 failure point | PARTIAL | Existing evidence places repeated `APIConnectionError` / HTTP 502 during post-tool streaming/response generation. Native `team.delete` stopped further retries. Per-attempt MaaS request/billing IDs are absent, so the unique root cause and exact provider request count are unknown. |
| Agent Skill / Swarm Skill | PARTIAL | Both Skill files exist in the WorkSwarm workspace. The 30 Team `context.usage` records contain zero Skill tokens and no Skill-tool execution evidence. Actual business Skill execution is not proven. |
| Team usage observations | PARTIAL | `.workswarm/agent/.logs/context_usage.jsonl` has 30 `post_call` events with 30 runtime request IDs for this Team session: Leader 13, Direct 8, Alternative 9. Twelve records contain provider input usage: Leader 8 / 346,295 tokens; Direct 2 / 77,036; Alternative 2 / 77,119. Confirmed input usage is 500,450 tokens. The other 18 records lack input usage; all 30 lack usable output usage. These are runtime observations, not MaaS billing/request totals. |
| Historical usage and remaining balance | BLOCKED | Historical bills, all network-level retry attempts, and current MaaS remaining balance cannot be reconstructed from local records. Logs contain uncorrelated/overlapping data; they were not added together and missing usage was not treated as zero. No budget was reset. |
| Context usage | PARTIAL | Across the Team's 30 `context_window.input_tokens` observations, median is 35,986. WorkSwarm's category split is estimated: median tools 26,909, system prompt 7,123, messages 1,150; Skill category is zero. Tool-schema/context volume is high, but no security rules, tool authorization, or native context compression settings were changed. |
| Live search and Cases A/B/C | PARTIAL | 最新指令已取消本轮 API 预算前置条件。Case A/C 已运行真实 Agent/Reader；Case B 只有已有 deterministic Team 机制证据。Native Bing 搜索质量 FAIL；未发现可用 Serper/Bocha/Perplexity/Jina 凭据。 |
| Reader, report download, browser interaction | PARTIAL | Case A/C 已真实读取公开网页并写入 Evidence Store；报告下载接口与浏览器交互仍 NOT_TESTED。`artifacts/smoke-run/final_report.md` 仍是离线 smoke artifact。 |
| Offline regression | PASS | `.venv\Scripts\python.exe -m unittest discover -s tests -q`: 15 tests passed. `scripts\smoke_test.py` passed. |
| Disk usage snapshot | PASS | Artifacts: 263,535 bytes; WorkSwarm Agent logs: 1,476,341 bytes; ordinary `logs/`: 39,254 bytes; project files excluding `.venv`, `.workswarm`, and `.git`: about 50,954,275 bytes. Logs are below the 50 MB total and 5 MB per-file targets. Three-day rotation/retention was not verified. No existing evidence or logs were deleted. |

### Historical final state at that offline-review checkpoint (superseded below)

- MaaS API requests this turn: 0. Search calls: 0. Page reads: 0. No additional usage was incurred.
- Confirmed Team provider input usage lower bound: 500,450 tokens. Team output, 18 input-usage records, provider request/billing count, and historical remaining balance are unknown. This lower bound is not the Team total.
- This turn changed only `research/budget.py`, `research/mcp_server.py`, `scripts/configure_workswarm.py`, `tests/test_research.py`, and this acceptance file. No code modules were added or deleted.
- MCP model accounting now reports `model_usage=unknown_not_connected` and `model_requests=null`; `reserve("model")` fails explicitly. The configure script no longer emits unused `SINGLE_MAX_MODEL_REQUESTS` / `DEV_MAX_MODEL_REQUESTS` MCP variables. This removes a false zero and fake limit; it does not implement a hard preflight reservation at the WorkSwarm provider boundary. Model budget control remains PARTIAL/BLOCKED.
- Browser UI is only confirmed reachable by HTTP 200. New-session, mode-switch, streaming display, citations, report display, and download have not passed browser interaction tests.
- 历史 MaaS 用量/余额仍未知，但按用户最新指令不再作为开发阻塞；继续处理搜索质量、Team 回执/汇总/关闭和下载交互。不得伪造搜索或研究 PASS。

## 2026-11-27 business-first live acceptance (latest)

This section supersedes earlier “wait for budget reconciliation” conclusions. The user explicitly authorized unlimited MaaS usage this round. Historical usage remains unknown; that does not block work. Search and Team failures remain real blockers.

| Acceptance item | Status | Evidence |
|---|---|---|
| MaaS ordinary chat / Streaming | PASS (prior verified) | DeepSeek-V4.1-Flash, server model ID `deepseek-v4.1-flash`; prior ordinary and stream markers retained above. |
| Direct / WorkSwarm Function Calling | PASS (prior verified) | Direct SDK and native Agent probe evidence at `artifacts/runtime-tests/function-call-native-single-verified.json`; do not conflate these tests. |
| Native Single Agent Runtime | PASS (deterministic probe) | Prior native `research_probe` round trip with tool result and final answer; distinct from online research success. |
| Native Team Mode | PARTIAL | `artifacts/runtime-tests/native-team-deterministic-probe.json`: real Team ID `jiuwen_team_sess_1a21bc0a1bc_54ce3a`; Leader ID and two member IDs retained there. Both members executed distinct tasks/tools; only Alternative receipt observed; task states pending; Leader synthesis/close absent. |
| `web-search` Agent Skill | PARTIAL | Case A and Case C used actual `skill_tool` to load it. Case A search was irrelevant; Case C intentionally used Reader-only after documented native search failure. |
| `competitor-research` Swarm Skill | NOT_TESTED | File exists, but no verified Team invocation/execution this pass. |
| Native internet search | FAIL | Case A native Bing produced 0 relevant results across 3 queries; separate native smoke also returned 5 unrelated results. No search-key credentials are configured (checked as booleans only). DDG/Jina are disabled due prior timeout/noisy results. |
| Real page reading | PARTIAL | Case A: 4 calls, 1 usable source (Knowt), 2 HTTPError, 1 challenge page. Case C: 3/3 Reader calls succeeded (Planta, PictureThis, Greg), evidence at `artifacts/a5ffb72b-dea2-44a3-baeb-6af47e686e8f/research_dataset.json`. |
| Case A Single research report | PARTIAL | WorkSwarm Agent report at `artifacts/8a051fc4-600c-4ab3-a476-8a2be5c5f6cd/final_report.md`; generated from one valid Reader source and explicitly labels search failure. |
| Case B Team research | PARTIAL | No Case B online Team report; existing deterministic mechanism evidence only. |
| Case C plant-care report | PARTIAL | WorkSwarm Agent generated `artifacts/a5ffb72b-dea2-44a3-baeb-6af47e686e8f/final_report.md` after one synthesis continuation; 3/3 official Reader pages succeeded, but native search was not run. |
| Report displayed in chat / downloaded | PARTIAL / NOT_TESTED | Case A report was emitted as a WorkSwarm chat final and saved locally. Static report URL falls back to HTML; native file attachment is blocked by strict tool permission. Browser/UI display and download remain NOT_TESTED. |
| Budget control | PARTIAL | Search/Reader per-run counters bounded. MaaS hard token gate is intentionally absent per latest user direction. Four observed WorkSwarm usage summaries for Case A requests total 346,900 tokens (input 336,242; output 10,658); one additional failed file-send chat has no complete usage record. Provider HTTP attempt count and unknown errors remain unknown. |
| Browser interaction / screenshots | NOT_TESTED | Computer Use takeover remains unavailable due prior user-input safety detection. No alternate browser automation was used. |
| Regression | PASS | `python -m unittest discover -s tests -q`: 15 passed. `scripts/smoke_test.py`: PASS. |

### Current online request ledger

- Case A chat request IDs with provider usage records: `case-a-final-6b86397ae2` (96,464 tokens), `case-a-final-d756585f52` (146,877), `case-a-report-7f9c8d8d7a` (72,879), and `case-a-synthesis-92002bee20` (30,680). These sum to 346,900 observed tokens; they are runtime usage observations, not billing reconciliation.
- One further Case A file-send request, two Case C report/synthesis requests, and one native Team mechanism request were sent through WebChannel: 8 `chat.send` requests total. The file-send path was denied at the tool layer; Case C used native Reader on 3 URLs. Provider HTTP request attempts are not fully observable.
- Latest Team retry: session `web_1a21c388b46_1f78edfa5c47`, binding `research-acceptance-v01`, request `team-mechanism-390a8febc7`. WorkSwarm registered `direct_researcher` and `alternative_researcher` and emitted `team.runtime_ready`, but recorded 7 `skill_tool` calls, 0 task IDs, 0 probe tool calls, and 0 receipts before the MaaS connection failure. The request was stopped through native `chat.interrupt`; the binding is selectable/idle again. This does not upgrade the earlier Team PASS/PARTIAL evidence.
- Total useful native search results: 0. Native `research_search` calls observed: 3 in Case A; one native smoke query returned 5 unrelated results. Native page reads: 7 across Case A and C, with 4 usable product pages (Knowt + Planta + PictureThis + Greg). Khanmigo's challenge page is not counted. Observed WorkSwarm usage summaries across the four Case A and two Case C requests: 468,219 tokens (input 448,784; output 19,435). This excludes unmetered failed/file/team requests and is not a total billing figure.
- No credentials were printed or copied. No user `.env` values were overwritten.
- This pass changed `scripts/configure_workswarm.py`, `README.md`, `docs/ACCEPTANCE.md`, and regenerated the isolated runtime `.workswarm/config/config.yaml`. The configure script passes DDG-off/Bing-on to the native MCP process and raises the still-bounded ReAct iteration maximum from 6 to 10 so Skill discovery, page reading, and synthesis can fit into a business turn. AgentServer reloaded through its official `agent.reload_config` endpoint. No code module was added or deleted; Case A/C reports and run summaries were added under their artifact run IDs.
- The failed/garbled Case A run `artifacts/2f3d0ac1-e1cb-48ff-b3d4-579f0c8082bc` and the unrelated-search run `artifacts/a6b60b96-a7ee-44a0-8de6-b167b7d980e1` remain failure evidence only; neither is a successful report.

## 2026-11-27 business-depth closeout (newest)

This addendum supersedes earlier statements where the latest evidence differs. No `.env` values or credentials were read into this record.

| Acceptance item | Status | Latest evidence |
|---|---|---|
| MaaS ordinary chat / Streaming | PASS (prior verified) | DeepSeek-V4.1-Flash / server ID `deepseek-v4.1-flash`; no new isolated check was needed for this closeout. |
| Direct SDK Function Calling | PASS (prior verified) | Evidence remains `artifacts/runtime-tests/function-call-native-single-verified.json`; this is distinct from WorkSwarm execution. |
| WorkSwarm Agent tool execution | PASS (prior verified) | Native Agent executed the local deterministic probe and incorporated its tool result. The later report-save attempt is a separate failure: the allowed `research_save_report` tool was present, but MaaS returned `APIConnectionError` before it was called. |
| Native Single Agent Runtime | PASS (deterministic mechanism) | Prior verified WorkSwarm Agent round trip; this does not mean online competitor research passed. |
| Native Team Mode | PARTIAL | Latest session `web_1a21c75b9ff_9fe35a892aa0`, request `6f989ed1-e705-4b53-be57-75f6ce78fb31`, binding/team ID `research-acceptance-v01`. WorkSwarm registered Leader `team_leader` and members `direct_researcher` / `alternative_researcher`; it created and assigned `task-direct-probe` / `task-alternative-probe`. Alternative ran `research_probe` successfully on its second attempt and sent structured messages to Leader. Direct claimed its task, but no successful probe receipt was observed. Leader/task close and final synthesis did not complete before repeated MaaS `APIConnectionError` / HTTP 502; native `chat.interrupt` was accepted and the binding returned to selectable/idle. No `team.delete` was called. This is not a completed team workflow. |
| `web-search` Agent Skill | PARTIAL | Skill file is deployed and prior Case A/C sessions loaded it; those cases did not complete relevant online research. |
| `competitor-research` Swarm Skill | PARTIAL | Official WorkSwarm `skills.import_local` registered it as `skill_type=swarm_skill`, source `local`, in the project workspace. Latest Team attempt does not provide evidence the skill's SOP was actually invoked; registration is not execution. |
| Native search relevance | FAIL | Two additional direct WorkSwarm native Bing checks returned query-irrelevant results (study-assistant query surfaced general AI products; plant-care query surfaced unrelated Hong Kong restaurants). HTTP 200 and parsed result blocks rule out an empty-page/parser-only explanation for these checks. Snippet extraction was empty, but the titles/URLs themselves were unrelated. No provider key was exposed or changed. |
| Known-URL web reading | PARTIAL (prior evidence) | Existing Case A/C Reader evidence remains as above. This closeout did not turn known-URL reads into search evidence. |
| Online Cases A/B/C | PARTIAL / NOT_TESTED | No new case reached the real-search acceptance threshold. Case A remains partial, Case B has no online team report, and Case C remains Reader-only without live native search. |
| Competitor report generation | PARTIAL | Existing Case A/C reports remain explicitly partial. New model-led `research_save_report` was not reached because MaaS disconnected before the tool call. |
| Report view/download backend | PASS (backend only) | Loopback report service health returned `200 {"status":"ok"}`. For run `8a051fc4-600c-4ab3-a476-8a2be5c5f6cd`, `GET /research-reports/<run_id>/download` returned HTTP 200, `text/markdown`, attachment filename `competitor-research-<run_id>.md`, 9,597 bytes, and SHA-256 matching the saved report. Invalid and missing run IDs returned 404. The legacy `/artifacts/<run_id>/final_report.md` still returns SPA HTML. |
| Report card/display/download click in browser | NOT_TESTED | No frontend report card or browser click path was verified. The backend URL is not proof of a UI download action. |
| Browser interaction / screenshots | NOT_TESTED | New session, mode toggle, stream rendering, citations, report display, and browser download were not operated in a browser; no browser workaround was used. |
| Regression | PASS | After the report-route changes, `python -m unittest discover -s tests -q`: 17 tests passed; `scripts/smoke_test.py`: PASS. |
| Budget accounting | PARTIAL | This closeout issued 3 WorkSwarm `chat.send` requests (two report-tool attempts and one Team probe) and 2 native Bing queries. WorkSwarm recorded 42 `context.usage` post-call observations for the Team run, but provider usage/billing metadata and network retry count are not available; context token estimates are not billed-token totals. MaaS total calls/tokens for this closeout are unknown, not zero. No hard MaaS token gate is installed. |

### Closeout files, artifacts, and operation

- Modified existing modules: `research/report.py` (local view/download routes and UUID-scoped report validation), `research/mcp_server.py` (Agent-callable report save tool), `scripts/configure_workswarm.py` (exact tool permission), `scripts/start.py` (starts the report-only loopback service), `skills/web-search/SKILL.md`, and the three existing `swarm_skills/competitor-research/roles/*.md` role instructions. No source module was added or deleted.
- Existing tests updated: `tests/test_research.py` (report validation, download headers/body, 404 behavior, and tool permission). Existing Skill copies were synchronized into the isolated WorkSwarm workspace and the official AgentServer config reload succeeded. WorkSwarm's official `skills.import_local` registered `competitor-research` as a `swarm_skill`.
- Report route URLs: view `http://127.0.0.1:5174/research-reports/<run_id>`; download `http://127.0.0.1:5174/research-reports/<run_id>/download`. Launch the full app with `& .\.venv\Scripts\python.exe scripts\start.py`; Web UI is `http://127.0.0.1:5173`. The report backend can be tested independently with `Invoke-WebRequest` against the download URL. Browser UI integration remains unverified.
- Search blocker: free Bing's returned pages are real search-result pages but their result relevance is inadequate. No Serper key was confirmed. If paid search is desired, configure only `SEARCH_PROVIDER=serper` and `SEARCH_API_KEY=<Serper API key>` in the existing `.env`; the adapter maps the existing setting to WorkSwarm's `SERPER_API_KEY` without duplicating the secret.
- Existing PARTIAL artifacts are unchanged: Case A `artifacts/8a051fc4-600c-4ab3-a476-8a2be5c5f6cd/final_report.md`; Case C `artifacts/a5ffb72b-dea2-44a3-baeb-6af47e686e8f/final_report.md`. The Team evidence/task definitions remain in WorkSwarm runtime state and the earlier sanitized evidence file; no successful new report was created.
- Remaining blockers: relevant search provider results; MaaS streaming reliability sufficient for Team member receipts and Leader close; verified execution of the Swarm Skill SOP; report-save execution from a real Agent request; frontend report display/download; browser E2E; real online Case A/B/C. V0.1 is not accepted for release.
- Current size snapshot: artifacts 337,616 bytes; WorkSwarm Agent logs 5,948,107 bytes (largest file 1,874,572 bytes); ordinary `logs/` 51,650 bytes; project files excluding `.venv`, `.workswarm`, and `.git` about 56,356,630 bytes. No log exceeds 5 MB; total Agent logs remain below 50 MB. Log rotation/3-day retention not verified. Project-owned artifacts remain below the 100 MB goal.

## 2026-11-27 Serper 接入与业务闭环续验（最新）

本节更新早前“无 Serper Key / Bing 为默认搜索”的结论。未读取或输出任何凭据值；现有 MaaS 模型仍为 DeepSeek-V4.1-Flash。

| 验收项 | 状态 | 本轮实际证据与限制 |
|---|---|---|
| Serper 配置及原生 Provider | PASS | `.env` 中 `SEARCH_PROVIDER=serper` 生效；修正重复的 `SEARCH_BASE_URL=` 前缀后，映射至官方 `SERPER_API_KEY` / `SERPER_API_URL`，Endpoint 恰为 `https://google.serper.dev/search`。WorkSwarm 原生 `run_paid_search_structured(provider="serper")` 返回 Provider `serper`，不是 Bing。仅修正 URL 配置项，密钥和 MaaS 配置未变。 |
| 精确查询及前五结果相关性 | PASS（URL 级） | `AI study assistant for college students`：5/5 URL 指向学习助手、AI 学习工具、高校复习或学生讨论（Mindgrasp、Purdue Global、StudyFetch、Studley、学生讨论）。`Smart plant care and watering reminder app`：5/5 URL 指向植物浇水/养护产品或相关社区（Reddit、Planta、Apple 应用页、Facebook 植物组、Happy Plant）。原生搜索仅返回 URL，不含标题/摘要；Mindgrasp、StudyFetch、Studley、Planta、Happy Plant 已由 Reader 核验页面标题/正文。 |
| 原生 Reader 与证据连通 | PASS（工具级） | Reader 成功读取 Mindgrasp（真实搜索所得）、StudyFetch、Studley、Planta、Happy Plant；在线 smoke 读取 Mindgrasp 成功。Known URL `khanacademy.org` 返回 JavaScript Client Challenge，不算有效产品证据。 |
| 原生 Agent Function Calling | PASS（既有探针） | `artifacts/runtime-tests/function-call-native-single-verified.json` 保留真实 WorkSwarm Agent `tool_search` → `tool_call` → `research_probe` 回填证据。直接 MaaS SDK 成功不替代该证据。当前两次 Case A 重跑均未产生可核验的研究工具回执，故不能据此提升业务链状态。 |
| WorkSwarm 原生 Single Agent Runtime | PASS（确定性探针）；业务链 PARTIAL | 既有无副作用工具 Agent 闭环已 PASS。Case A 新运行 `case-a-ns-ae3e0cfb2e` / session `web_case_a_ns_fec25e2321` 被接受，日志观察 165,967 tokens 后结束；没有找到对应 UUID 报告或本轮可核验的 Serper/Reader/save 工具回执。另一重试 `case-a-serper-8960aa29a5` 观察到 20,572 tokens 并以 `APIConnectionError` 失败。尝试传入 `is_stream=false`，但 Gateway 归一化仍设 `is_stream=True`，故没有验证出非流式路径。 |
| Agent Skill `web-search` | PARTIAL | 技能文件已加载/执行过（早先 Case A `artifacts/2f3d0ac1-e1cb-48ff-b3d4-579f0c8082bc/run_summary.json`）；本轮没有形成可核验的联网研究报告，Skill 的端到端业务效果仍未验收。 |
| WorkSwarm 原生 Team Mode / 两成员回执 / Leader 汇总 / 正常关闭 | PARTIAL | 仍以此前真实 Team deterministic probe 为证：原生 Leader 建立并分派不同任务，成员工具执行有证据；Direct 回执、Leader 汇总及任务正常关闭未闭环。本轮没有完成联网 Case B。未伪造回执、未使用自研调度器，也未把 `team.delete` 当成功。 |
| Swarm Skill `competitor-research` 实际执行 | PARTIAL | 官方导入/注册记录仍有效；当前没有 Leader/Members 调用 Skill SOP 的完整事件证据，注册和文件存在不等同实际执行。 |
| Case A 完整报告 / Case B 团队报告 / Case C 迁移报告 | PARTIAL / NOT_TESTED | 本轮未生成新的通过验收报告。Case A 运行结束但没有工具回执及新报告；Case B 未完成新的 Team 运行；Case C 本轮未运行。既有 PARTIAL 报告仅作部分证据：Case A `artifacts/8a051fc4-600c-4ab3-a476-8a2be5c5f6cd/final_report.md`；Case C `artifacts/a5ffb72b-dea2-44a3-baeb-6af47e686e8f/final_report.md`。 |
| 统一证据/预算/报告保存 | PARTIAL | Single/Team 共用项目 MCP `research_search/read/budget_status/save_report` 和 UUID 证据数据结构；本轮没有 Agent 成功调用 `research_save_report` 的新证据。在线 smoke 产物仅为连通性诊断，不是研究报告：`artifacts/online-smoke-bbac6076-38a0-4456-a2d4-34a6f6f0bd33/`。 |
| Web 服务、查看与下载后端 | PASS（接口） | `http://127.0.0.1:5173/` 返回 200；`http://127.0.0.1:5174/health` 返回 200；现存 Case A 报告下载接口返回 200、`text/markdown`、9,597 bytes。均为 HTTP 接口证据，不是浏览器交互证据。 |
| 前端模式选择、历史会话、流式结果、报告卡片/引用/浏览器下载 | NOT_TESTED | Windows 浏览器控制环境无可用浏览器（CUA host unavailable）。未绕过保护或改用 Playwright。已检查已安装的 WorkSwarm 前端 bundle，未发现 `research-reports`、`/artifacts/` 或 `5174` 路径引用，因此当前没有证据表明 UI 已接入项目报告 API；API 可用不代表 UI 展示/下载通过。 |
| 回归、安全与轻量化 | PASS（离线） | `.venv\Scripts\python.exe -m unittest discover -s tests -q`：17/17 PASS；`scripts/smoke_test.py` PASS。Search/Reader 继续调用 WorkSwarm 官方实现；精确 MCP 授权、bash/powershell deny 未放宽。没有新增或删除代码模块；新增一个最小在线 smoke 目录。 |
| 调用与预算 | PARTIAL | 本续验可核对 3 次 WorkSwarm `chat.send`：一个额外 Agent no-op 调用 62,465 tokens（客户端未收集其最终工具结果）、Case A 重试 20,572 tokens、Case A 后续请求 165,967 tokens；合计日志观察 249,004 tokens。Provider 内部重试与 MaaS 账单请求数无法精确核对，故不是完整 MaaS 总量。可核验的项目 Serper 查询为 3 次（两条指定查询各一次 + 一次在线 smoke），返回 15 个 URL；Reader 6 次。 |

### 本轮产物、改动与启动

- 成功的搜索查询：`AI study assistant for college students` 和 `Smart plant care and watering reminder app`，每组返回 5 个相关 URL。Serper 原生搜索仅输出 URL；Reader 补核了产品站标题/正文。
- 在线 smoke 目录：`artifacts/online-smoke-bbac6076-38a0-4456-a2d4-34a6f6f0bd33/`（5 个搜索 URL、Mindgrasp 页面读取、Known URL Challenge 诊断）；不是 Case 报告。
- 本轮没有新的 Case A/B/C 合格报告。既有 PARTIAL 报告路径见上表。
- 本轮更新 `README.md` 与本文件；此前接入改动复用现有 `research/search.py`、`scripts/start.py`、`scripts/configure_workswarm.py`、`tests/test_research.py` 及既有 Skill 文件。没有新增或删除代码模块。仅修正 `.env` 的重复 Serper URL 前缀；现有密钥未复制/输出，MaaS 配置未修改。
- 当前磁盘快照：项目总量（含 `.venv`）约 1.64 GB；不含 `.venv` 约 183.5 MB；再排除 `.workswarm`、`.jiuwenswarm` 后约 32.7 MB。`artifacts/` 约 355 KB；`.workswarm/agent/.logs/` 约 10.8 MB，普通 `logs/` 约 84.7 KB，最大日志约 3.17 MB，均低于 5 MB 单文件和 50 MB 日志总量目标。3 天保留周期未验证。
- 启动命令：`& .\.venv\Scripts\python.exe scripts\start.py`。Web UI：`http://127.0.0.1:5173`；报告查看/下载：`http://127.0.0.1:5174/research-reports/<run_id>` 和 `/download`。
- 剩余阻塞：Agent 长任务没有形成可核验工具回执且出现 MaaS 连接失败；Team 回执、Leader 汇总和正常结束未通过；浏览器 E2E 无法操作；Case C 需再执行。

## 2026-11-27 业务链路与前端收尾（最新）

本节覆盖此前状态与本轮证据不一致之处。未读取或改写 `.env` 及其中的凭据。

### 最新 Case A 原生 Agent 运行记录

- `case-a-business-final-3972121c1c`，Session `web_case_a_final_7f6ae869d7`：WorkSwarm Agent 以 `agent` 模式启动，WebChannel 请求包含 `mcp:["innovation-research"]` 与 `skills:["web-search"]`。Agent 调用了 `todo_create`（被 default-deny 拒绝）、`tool_search` 两次和 `read_file`（被 workspace file guard 拒绝）。一次工具目录结果包含 `mcp_innovation-research_research_save_report`，证明 Session MCP 已注册；但宽泛语义查询未返回搜索和 Reader 工具。未发生 Serper、Reader 或保存报告调用。101 秒后收到 MaaS HTTP 502。WorkSwarm 记录到已完成模型轮次的 usage 共 47,232 tokens，不代表账单总量。
- `case-a-research-3cf6611768`，Session `web_research_single_71a28445fc`，run UUID `ba18ea36-0b11-4459-be8c-44b52868d6fd`：修正 Skill 工具发现方式后，54 秒时以 `APIConnectionError` 结束，未出现工具事件、usage 记录或新 artifact。
- 本轮定位：先前 Skill 把三个工具合并为一个宽泛 `tool_search`，只返回报告保存工具；首个请求另有被策略拒绝的 todo 和文件读取尝试；随后 MaaS 返回 502。第二次固定 Skill 的请求在工具发现前遇到 MaaS 连接异常。两次 payload 都带有 `skills` 和 `mcp`。`skills/web-search/SKILL.md` 现要求按 `research_search`、`research_read`、`research_save_report` 完整名称分别发现工具，并已同步到 WorkSwarm 工作区。

### 当前逐项状态

| 验收项 | 状态 | 最新证据 |
|---|---|---|
| MaaS 普通对话 / Streaming | PASS（此前证据） | DeepSeek-V4.1-Flash，服务端 ID `deepseek-v4.1-flash`；模型与 MaaS 配置未更改。 |
| Function Calling | PARTIAL | 最新 Agent 执行了原生 `tool_search`；本轮没有成功执行项目搜索、Reader 或保存工具。此前确定性探针单独记录。 |
| WorkSwarm 原生 Single Agent | PARTIAL | 观察到真实 Agent 请求及 Streaming 事件；Case A 未走到业务工具或报告保存。 |
| 原生 Team / 两成员回执 / Leader 汇总 / 正常关闭 | PARTIAL | 保留此前确定性 Team 机制证据；本轮没有完整 Case B、成员真实搜索读取、Leader 报告或正常关闭。 |
| `web-search` Agent Skill | PARTIAL | 真实 WebChannel 请求显式选择了 Skill，但没有完成业务 SOP；工具发现现已改为精确名称。 |
| `competitor-research` Swarm Skill | NOT_TESTED | 本轮没有原生 Team 运行加载并执行该 Swarm Skill。 |
| Serper 配置与映射 | PASS（此前证据） | 既有 `SEARCH_PROVIDER=serper` 及 WorkSwarm 原生 Serper 结果仍有效；本轮没有重复搜索。 |
| 搜索相关性 | PASS（此前证据） | 两条指定查询各有 5 个 URL，共 10 个；每组至少 3 条相关。本轮未新增搜索结果。 |
| 原生 Web Reader | PASS（此前证据） | 已确认 Mindgrasp、StudyFetch、Studley、Planta、Happy Plant 页面；本轮未调用 Reader。 |
| Case A 完整联网报告 | PARTIAL | 未生成新完整报告；既有 PARTIAL 报告为 `artifacts/8a051fc4-600c-4ab3-a476-8a2be5c5f6cd/final_report.md`。 |
| Case B Team 报告 | NOT_TESTED | 没有完成 Case B；确定性 Team 机制证据不等于业务验收。 |
| Case C 迁移报告 | PARTIAL | 既有 PARTIAL 报告为 `artifacts/a5ffb72b-dea2-44a3-baeb-6af47e686e8f/final_report.md`；本轮没有新联网运行。 |
| 报告保存 / 生成 | PARTIAL | 现有报告仍可用；最新 Agent 只发现保存工具，未实际调用。 |
| 报告查看 / 下载 API | PASS（后端） | 5174 的 Markdown 查看与附件下载路由通过此前接口测试。 |
| 报告卡片 CORS | PARTIAL | 更新后的报告服务在临时 5175 对 5173 Origin 返回 CORS；当前 5174 仍由旧进程占用且不返回该头。 |
| 前端模式 / 历史会话 | PARTIAL | 官方 WorkSwarm v0.2.7 原生 Agent/Team UI 与历史会话保留，源码构建通过；浏览器未操作。 |
| 前端报告卡片 / Markdown / 引用 / 下载 | PARTIAL | 构建包含 UUID 报告卡片、现有 Markdown Renderer、引用和下载链接；5173 返回该构建资源。浏览器渲染、点击、下载未测。 |
| 浏览器端到端 | NOT_TESTED | 浏览器控制不可用；未使用 Playwright 或绕过保护机制。 |
| 安全回归 | PASS | 17/17 单元测试及 smoke test 通过；default-deny 权限和文件保护保持启用。 |
| 预算控制 | PARTIAL | 搜索/读取 MCP 预算仍启用。本轮 2 次 `chat.send`，观察到 47,232 tokens，另一次无 usage 记录；MaaS 内部 HTTP 尝试数不可见。本轮搜索 0 次、Reader 0 次。 |

### 前端、构建与体积

- 固定的官方前端源码：`frontend/workswarm-v0.2.7`，官方 tag `v0.2.7`，commit `2aa7fea7e55fbe1edaae0d468ef666b088c76fa9`。`scripts/build_frontend.ps1` 安装 lockfile 依赖、应用产品文案、执行 TypeScript/Vite 构建、复制到 WorkSwarm 安装目录，并清理源码树内生成的 `node_modules` 与 `dist`。本次构建 5,283 个模块通过转换；Vite 有既存的大 chunk 与动态/静态导入混用警告。
- 前端改动：原生 Single/Team 请求自动带项目 MCP 与对应 Skill；助手消息可读取 UUID 报告、用现有 Markdown Renderer 展示正文/引用并提供下载链接。报告服务 CORS 限定本机 5173 origins。`start.py` 新增旧 5174 服务的 CORS 检查与告警。
- 修改的既有文件：`.gitignore`、`README.md`、本文件、`research/report.py`、`scripts/start.py`、`scripts/brand_workswarm.py`、`skills/web-search/SKILL.md`、`tests/test_research.py`；前端修改 `src/hooks/useWebSocket.ts`、`src/components/ChatPanel/MessageItem.tsx`。新增项目文件为 `scripts/build_frontend.ps1`、`frontend/workswarm-v0.2.7/UPSTREAM.txt` 及固定版本官方前端源码。未新增或删除 Python 业务模块。
- 现有 Case A/C PARTIAL 报告路径见上表，没有把历史报告升级为完成。当前测量：`.venv` 1,401.94 MiB，`.workswarm` 107.41 MiB，`.jiuwenswarm` 40.50 MiB，前端源码 1,204 个文件、23.93 MiB（生成的 `dist` 已移除），artifacts 0.34 MiB，Agent 日志 11.77 MiB，普通 logs 0.09 MiB。无前端 `node_modules` 残留；单文件日志低于 5 MB，3 天轮转未验证。
- 启动命令：`& .\.venv\Scripts\python.exe scripts\start.py`。Web UI：`http://127.0.0.1:5173`；报告查看/下载：`http://127.0.0.1:5174/research-reports/<run_id>` 和 `/download`。

### 剩余阻塞

旧报告服务进程仍占用 5174 且没有新 CORS 头。工具策略拒绝了终止该进程的操作，未绕过限制。关闭/重启该报告进程，或关闭后重跑 `scripts/start.py`；端口空闲时启动器会自动启动更新后的服务。之后需在允许的浏览器中人工检查报告卡片、来源链接和 Markdown 下载。另一阻塞是间歇 MaaS `HTTP 502` / `APIConnectionError`；本轮 Case A 未成功搜索、Reader、Team 或保存报告。

## 2026-11-27 前端构建与浏览器补充验收

- 固定版本 WorkSwarm 前端已重新执行 `scripts/build_frontend.ps1`：TypeScript 检查通过，Vite 转换 5,283 个模块并完成生产构建；安装目录 bundle 中可检索到新的“创新项目调研助手”欢迎标题。官方依赖图仍报告静态/动态导入混用及约 4.3 MB 主 chunk 警告。项目源码树的 `dist` 与 `node_modules` 均已清理。
- 浏览器实际操作：Edge 打开 `http://127.0.0.1:5173/chat/new`，能显示 WorkSwarm 对话 UI、DeepSeek-V4.1-Flash 及历史会话；实际将模式从“集群模式”切换至“单Agent模式”。因此模式切换项为 PASS。切换后页面仍能显示原 WorkSwarm 欢迎标题，定位为源码 `ChatPanel` 中硬编码标题；已修复 branding 构建脚本并重建。随后浏览器控制宿主不可用，无法在浏览器内复核新标题。
- 最新 HTTP 检查：5173 首页 HTTP 200；5174 `/health` HTTP 200；已有报告查看 URL HTTP 200、`text/markdown`。5174 对 `Origin: http://127.0.0.1:5173` 未返回 `Access-Control-Allow-Origin`，与旧报告进程仍占用该端口一致。报告卡片浏览器加载、引用点击、下载点击仍为 NOT_TESTED；构建通过与 API 200 不代表浏览器验收通过。
- 回归：17 项单元测试全部通过，`scripts/smoke_test.py` 通过。安装目录包含 branding 后 bundle，源码内生成目录检查为不存在。
- 本补充未发起 MaaS 请求、搜索或 Reader 调用。项目截至本次两次 Case A `chat.send` 仍记录一条 47,232 token 的 WorkSwarm usage 汇总，另一请求没有 usage 记录；搜索 0 次、Reader 0 次。HTTP provider 内部重试数及账单总额不可见。
- 本补充只改动既有 `scripts/brand_workswarm.py`、`README.md` 和本验收文档，无新增独立文件。项目全量目录测量约 1,614.6 MiB（含 `.venv`），前端上游源码仍为 1,204 个文件；现存正式报告仍为 Case A `artifacts/8a051fc4-600c-4ab3-a476-8a2be5c5f6cd/final_report.md`（9,597 bytes，PARTIAL）与 Case C `artifacts/a5ffb72b-dea2-44a3-baeb-6af47e686e8f/final_report.md`（12,777 bytes，PARTIAL）。

| 补充验收项 | 状态 | 证据 |
|---|---|---|
| 首页/历史会话可见 | PASS（浏览器观察） | Edge 打开本地 UI，任务列表可见已有会话。 |
| Single / Team 模式控件 | PASS（切换） | 浏览器中从集群模式切换到单 Agent 模式成功；Team 业务执行仍为 PARTIAL。 |
| 重建后的欢迎标题 | PARTIAL | 新 bundle 已包含文案，构建后浏览器控制宿主不可用，未目视确认。 |
| 报告卡片 / 浏览器下载 | NOT_TESTED | 没有报告 URL 对话卡片可点；当前 5174 缺少 5173 所需 CORS。 |
| 构建与离线回归 | PASS | TypeScript/Vite 生产构建、17/17 单测、smoke test 通过。 |

## 2026-11-28 关键阻塞复验

- 旧 5174 listener 在本轮开始时已不存在，5173/5174 均无法连接。已用项目 `scripts/start.py` 启动 WorkSwarm 与报告服务；5173 首页与 5174 健康检查返回 HTTP 200。对已有 PARTIAL Case A 报告执行带 `Origin: http://127.0.0.1:5173` 的查看和下载请求，均返回 200、`text/markdown` 及 `Access-Control-Allow-Origin: http://127.0.0.1:5173`；下载还返回 attachment 文件名 `competitor-research-<run_id>.md`。因此报告服务、跨端口 CORS、Markdown 与下载后端本轮 PASS。Run ID 为 UUID，服务端只在 artifacts 下解析该 UUID 并验证目标路径，已有两个报告接口结果与文件一致。
- `MessageItem.tsx` 已实现从助手消息中的 UUID 报告 URL 识别 run_id、获取 Markdown、复用现有 Markdown Renderer 并显示查看/下载链接；完成状态仍需对话消息提供报告 URL。由于本轮无新的已完成报告，且 Computer Use 浏览器宿主仍不可用，实际卡片渲染、来源链接点击及浏览器下载为 NOT_TESTED。不能以报告 API 通过替代 UI E2E。
- MaaS 受控对照：对 `.env` 中当前 DeepSeek-V4.1-Flash 与同一 MaaS base URL，以 SDK `max_retries=0` 各发一次 8-token 短请求；非流式 1.42s PASS，流式 10.05s PASS，输出内容未记录。没有发起 Team 或长任务请求。这证明当前服务在该时段可完成短调用，但不足以排除长上下文、工具结果回填后的持续流、WorkSwarm 调度/Provider 交互或时段性 MaaS 502。
- WorkSwarm 历史错误日志明确记录 Provider 为 OpenAI 兼容、model 为 DeepSeek-V4.1-Flash，异常文本为 `APIConnectionError: Connection error` / `InternalServerError`；没有底层异常的连接阶段、HTTP 响应体、请求 ID 或 MaaS trace ID。配置的连接总超时/流首块/流空闲超时为 360/300/120 秒，SSL 校验开启。现有证据不能严谨确定模型特定、网络、协议或上下文规模根因；此次不改模型与 Provider。
- 依据华为云 MaaS 官方模型公告（访问日期 2026-11-28），现用 `DeepSeek-V4.1-Flash` 的服务条目将于 2026-11-30 退役，替代项 `DeepSeek-V4.1-Flash-1017` 支持 Function Calling。其他公告标注支持 Function Calling 的当前候选包括 `openPangu-2.1-Pro` 与 `GLM-5.3`；模型广场/服务地域和账号可用性需以用户 MaaS 控制台为准。模型切换需要用户针对具体模型授权，本轮未改配置或调用替代模型。
- 本轮网络及模型计数：MaaS Direct SDK 2 次短请求，均成功；WorkSwarm Agent 0 次；Serper 搜索 0 次；Reader 0 次。SDK 用量字段未另行记录。未覆盖或输出 `.env` 凭据。

| 项目 | 状态 | 证据 |
|---|---|---|
| MaaS 全面连接故障 | FAIL（已排除） | 同一现用模型的 direct SDK 短非流式及流式调用均成功。 |
| 长 Agent/工具回填断点根因 | PARTIAL | 历史失败位于 WorkSwarm Provider 流式响应路径，但没有底层 HTTP/网络诊断字段；当前已提取的证据不能归因至单一根因。 |
| 5173/5174 报告 API 和 CORS | PASS | 首页、health、既有报告查看/下载均返回 200，跨端口 CORS 正确。 |
| 报告卡片/真实浏览器下载 | NOT_TESTED | 浏览器访问 host unavailable；本轮只证明源码集成及后端 API。 |
| Case A/B/C 与 Team 闭环 | PARTIAL / NOT_TESTED | 本轮未发起业务任务；已有 Case A/C 报告保持 PARTIAL，Case B 未完成。 |
- 补充同模型工具链对照：Direct SDK 再执行一次纯本地 `local_echo` Function Call 与工具结果回填，2 次 MaaS 请求共 2.39s 成功；模型生成了工具名与参数，回填结果后继续回答。故本时段可复现的 SDK 初始请求、普通流式、工具调用及工具回填均成功。WorkSwarm 历史确定性工具 Agent 也曾 PASS；未复跑该基础能力。现存长业务失败与这些短路径的差异在上下文/工具目录规模、长时间多轮流式调用和 Agent 调度，但没有同请求大小的 WorkSwarm对照，不能单凭相关性断言根因。

## 2026-11-28 模型迁移与报告卡片验收

- 按用户授权，仅将 `.env` 的 `MAAS_MODEL` 改为 `deepseek-v4.1-flash-1017`；未读取/输出/改动 MaaS 或 Serper key，也未改 MaaS/Serper Base URL。项目启动脚本已通过正常 Ctrl+C 关闭后重新启动，WorkSwarm 运行时 `.workswarm/config/.env` 生效值同步为新 Model ID。原生 `models.defaults` 的 model_name 引用 `${MODEL_NAME}`；Agent Leader/Teammate 没有独立模型覆盖，Team 成员继承默认 Provider。新建 Single Agent Session `web_1a2228da066_a0bb1df299b4` 的 `chat.send` 显式带 `model_name=deepseek-v4.1-flash-1017`，因此实际 Provider 确实尝试调用新模型。历史保存会话的每会话模型选择未批量改写；需新建 Session 或显式选择新模型。
- 请求在任何 Skill/MCP 工具调用之前被 MaaS 拒绝，WorkSwarm event stream 有 6 个事件、0 个工具回执。服务端实际错误为 HTTP 403：`The model service you are trying to access has not been enabled. Enable the built-in model service and try again.`；MaaS 没有返回可用的 Request ID/Trace ID。`llm.log` 观察到同一失败的 4 条 403 记录，表示 WorkSwarm/provider 上层仍进行了有限自动重试。此为模型服务未启用/当前凭据无权限，不是此前 502；本轮没有搜索、Reader、报告保存或模型 usage 记录，也不据此判断模型 Function Calling 兼容性。
- Endpoint 核对：当前 `https://api.modelarts-maas.com/openai/v1` 是华为云 MaaS OpenAI 兼容接口，其官方接口文档标明该接口仅支持“西南-贵阳一”，因此区域支持已能从官方接口定义确定；本轮 403 进一步说明该项目下新模型服务未启用。新模型体验指南要求已完成 MaaS 访问授权并已开通预置服务或创建接入点。最小外部动作：在当前使用项目/区域启用 `DeepSeek-V4.1-Flash-1017` 的预置服务（若账号采用接入点模式，则提供该接入点对应 Base URL）；无需重录 API Key，也不应购买服务前假定它是免费/已开通。
- 报告卡片源码之前已有 run UUID 识别、GET Markdown、MarkdownRenderer、查看和下载链接。本轮补充解析正文 `报告状态：PARTIAL/COMPLETED` 与 YAML `status:`，显示保存状态；历史报告加载与下载路由仍限制 UUID 并定位在 artifacts 下。
- 前端重新生产构建：TypeScript 通过，Vite 5,283 模块转换并成功；安装目录 bundle 含报告卡片/状态文案，源码树 `dist`/`node_modules` 清理。官方上游仍有混用导入及约 4.3MB chunk warning。浏览器控制 host 仍 unavailable，实际卡片渲染、来源链接点击、下载点击继续 NOT_TESTED。
- 最新后端复验：5173 首页 200、5174 health 200；两份 PARTIAL 报告查看/下载全部 200，`Origin: 5173` 获得 CORS，下载返回对应附件名。Case A `8a051fc4-600c-4ab3-a476-8a2be5c5f6cd`，Case C `a5ffb72b-dea2-44a3-baeb-6af47e686e8f`，均仍是 PARTIAL，不是本轮新报告。
- 回归：17/17 单测 PASS，smoke PASS。新模型阶段发起 1 次 WorkSwarm `chat.send`，provider 403 重试记录 4 条；新搜索 0、Reader 0、保存报告 0。未记录账单 Token 数。为防止继续保存本轮完整请求，唯一一条 56 KB 的新错误请求日志已替换为脱敏的错误摘要；未修改历史日志。

| 验收项 | 状态 | 证据 |
|---|---|---|
| 新模型配置及 WorkSwarm Provider 生效 | PASS（已实际请求） | `.env`、运行时环境及 `chat.send` 均指向 `deepseek-v4.1-flash-1017`。 |
| 新模型 API / 权限可用 | BLOCKED | MaaS 403 要求启用预置模型服务/提供该模型的接入点 Base URL。 |
| 新模型 Function Calling 与多步业务 | BLOCKED | 请求在工具调用前被 403 拒绝；无兼容性结论。 |
| Case A / B / C 真实研究报告 | BLOCKED / NOT_TESTED | 未产生任何本轮 Serper/Reader/业务报告；既有 A/C 仍 PARTIAL，B 未完成。 |
| 前端状态卡片源码、构建 | PASS | 状态解析已加入组件，TypeScript/Vite 构建通过。 |
| 已有报告 API、CORS、下载后端 | PASS | 两个旧 PARTIAL 报告查看、下载各返回 200 与正确 CORS/附件名。 |
| 浏览器卡片/Markdown/来源/下载操作 | NOT_TESTED | Computer Use 浏览器 access host unavailable。 |
| 安全、回归 | PASS | key 未改动/未输出；17/17 单测和 smoke 通过；新错误中完整 prompt 已脱敏。 |


## 2026-11-28 DeepSeek-V4.1-Flash-1017 live business acceptance (supersedes earlier status)

No MaaS or Serper credential values were read or printed. `.env` remains configured by the user. The following records are from actual WorkSwarm runs, not direct SDK probes.

| Acceptance item | Status | Evidence and limits |
|---|---|---|
| New MaaS model authorization | PASS | WorkSwarm Agent and Team calls used model ID `deepseek-v4.1-flash-1017`; the current Case A, Case C, and Team runs completed without the earlier 403. No retry was made after an authorization error. Exact MaaS billing request/token totals are not exposed by the saved run records. |
| Case A Single Agent | PASS | Session `web_case_a_v41f_1e9a2dd55f90`; run `a2259637-3051-4bc5-aa99-e1a22d73365a`. Actual WorkSwarm Agent loaded `web-search`, called Serper search 2 times and Reader 6 times, saved 16 evidence records, and invoked `research_save_report`. Report: `artifacts/a2259637-3051-4bc5-aa99-e1a22d73365a/final_report.md` (status metadata `COMPLETED`). |
| Case C migration | PASS | Session `web_case_c_v41f_523caecfbd84`; run `00dffd39-61fb-4839-9089-33190398938b`. Actual Single Agent run: 4 Serper searches, 6 Reader calls, 25 evidence records, and saved report. Report: `artifacts/00dffd39-61fb-4839-9089-33190398938b/final_report.md` (`COMPLETED`). |
| Native Team research, Skill execution, and report | PASS | Session `web_1a222c83f58_db00dc6dc2d4`; Team ID `jiuwen_team_web_1a222c83f58_db00dc6dc2d4`; run `90fbe59e-0fc6-4679-b375-b72b96513950`. Native Leader and `direct_researcher` / `alternative_researcher` loaded `competitor-research` and `web-search`; Leader assigned `direct-track-1` and `alternative-track-2`; both tasks reached completed and both members ran actual Serper/Reader tools and returned receipts to Leader. Receipt message IDs: `76b1446f-e044-464a-9819-5e9045e3516d` and `7f539cfc-3a1c-4516-92f9-bb1b24da4323`. Team run recorded 3 searches, 4 reads, and 19 evidence records. Leader invoked report save. Report: `artifacts/90fbe59e-0fc6-4679-b375-b72b96513950/final_report.md` (`COMPLETED`). |
| Team normal cleanup | PARTIAL | Both members emitted shutdown events; no successful `clean_team` event is recorded. A follow-up did not close the Team cleanly, so this is not marked PASS. |
| `web-search` Agent Skill and `competitor-research` Swarm Skill | PASS | Tool execution logs show actual Skill file/workflow/role reads during the three business runs, followed by the documented research tools; registration alone is not used as evidence. |
| Report view, download, and CORS API | PASS | For all three run IDs, GET `/research-reports/<run_id>` and `/download` on port 5174 returned HTTP 200, `text/markdown`, and `Access-Control-Allow-Origin: http://127.0.0.1:5173`; downloads had attachment filenames. The reports include `status: COMPLETED` metadata consumed by the report-card status parser. This is API evidence, not browser interaction evidence. |
| Browser report card, history restoration, and click-to-download | NOT_TESTED | The CUA browser host was unavailable (`browsers: []`). No browser control, screenshot, or Playwright bypass was used. Source/build and API integration do not prove rendered browser behavior. |
| Security regression | PARTIAL | `.workswarm/config/config.yaml` continues to declare `bash: deny`, but the native Team Leader invoked harmless `echo`/`true` shell commands during the failed cleanup follow-up, and the PermissionEngine did not log a deny. No destructive command, network action, or credential output was observed. This is an enforcement gap requiring a safe official configuration/runtime fix. |
| Regression | PASS | `.venv\Scripts\python.exe -m unittest discover -s tests -q`: 18 tests passed. `scripts\smoke_test.py`: PASS. |
| Search / Reader budget | PASS | Saved budgets remain under the configured per-run caps (6 searches, 6 reads): A 2/6, C 4/6, Team 3/4. |
| MaaS token/call total | NOT_TESTED | Saved records do not provide a complete provider billing/request count or total tokens across retries. Do not infer totals from tool counts or runtime context events. |

### Run locations and restart

- Case A: `artifacts/a2259637-3051-4bc5-aa99-e1a22d73365a/final_report.md`
- Case B Team: `artifacts/90fbe59e-0fc6-4679-b375-b72b96513950/final_report.md`
- Case C: `artifacts/00dffd39-61fb-4839-9089-33190398938b/final_report.md`
- Web UI: `http://127.0.0.1:5173`; report view/download: `http://127.0.0.1:5174/research-reports/<run_id>` and `/download`.
- Startup: `& .\.venv\Scripts\python.exe scripts\start.py`.
- Current saved search/read calls: 9 searches and 16 page reads across the three runs. MaaS billing requests/tokens cannot be totaled from this local evidence.
- Code modules added/deleted this round: 0/0. Existing changes include the async native-search MCP fix in `research/mcp_server.py`, Team permissions/setup and Swarm Skill workflow/role updates, and one async regression test. Acceptance/README and three saved report artifacts were updated; no new standalone documentation or debug log directory was created.

### Remaining blockers

1. Native Team `clean_team` success is unproven; both member shutdowns are recorded.
2. Browser report rendering/history/download clicks remain NOT_TESTED until the browser control host is available.
3. The observed Team Leader `bash` policy enforcement gap needs an upstream-supported fix before security regression can be PASS.
4. Exact MaaS request and token totals require provider billing/usage records; local WorkSwarm business budgets cover search and page reads only.

## 2026-11-29 V0.1 RC security and lifecycle regression

No Case A/B/C run was repeated. No MaaS, Serper, Reader, or browser request was issued during this change. The current model and `.env` values were left intact. Existing reports, Session IDs, Team ID, and historical events were retained.

| Gate | Status | Evidence and limit |
|---|---|---|
| Root cause of shell permission gap | PASS | Installed `SysOperationRail` registers Bash/PowerShell, while the strict command guard is opt-in (`OPENJIUWEN_BASH_STRICT=1`) and Team's native rail chain does not include WorkSwarm `PermissionInterruptRail`. Existing allow-patterns also explicitly allowed benign commands. The new project guard does not rely on those mechanisms. |
| Explicit consistent tool policy | PASS (offline) | `.workswarm/config/config.yaml` now has exact research/Skill/Team tool grants, default deny, no shell allow patterns, and Team `lifecycle: temporary`. Runtime policy applies the same exact allowlist to the shared WorkSwarm/openJiuwen `AbilityManager` dispatch for Leader and members. |
| Forbidden Tool Call blocked before execution | PASS (offline) | A Fake Model returns actual openJiuwen `AssistantMessage`/`ToolCall` objects for `bash`, `cmd`, and an unknown alias; the installed AbilityManager wrapper raises before original dispatch. `subprocess.Popen` mock remains uncalled. Bash, PowerShell, and CodeTool direct `invoke` and `stream` entrypoints each return denial; no shell is run. This exercises the real SDK tool dispatch boundary but not a complete WorkSwarm Agent conversation. |
| Structured security denial audit | PASS (offline) | Denial record includes timestamp/event/decision/tool and runtime IDs only; test verifies command arguments and marker text are absent. Files use 5 MiB rotation with one backup. |
| Skills/script/alias bypass | PASS (offline policy) | The model-visible deferred `tool_call` target goes through the same exact-name AbilityManager guard; all other unlisted tools are denied. Shell and CodeTool direct entrypoints are independently wrapped. No WorkSwarm/openJiuwen installed source was modified. |
| Team normal `clean_team` audit | PARTIAL | Uses the installed native `CleanTeamTool.invoke` / `Team.clean_team()` interface and records success/failure. Offline Fake Team tool and Fake Manager coverage passes. No real post-change Team run has exercised the tool. |
| Team abnormal/cancel/timeout cleanup | PARTIAL | On TeamAgent invoke/stream error or consumer close, extension calls the installed `TeamAgent.destroy_team(force=True)` public facade and audits the result. Fake success, failure, exception, cancellation, timeout-labelled path, and idempotency cases pass; no live Team DB/member/task cleanup has been exercised after patch. |
| Graceful process shutdown cleanup | PARTIAL | Before official `AgentWebSocketServer.stop()`, extension calls installed `TeamManager.cancel_all_stream_tasks`, `stop_all_paused_session_runtimes`, and `cleanup_all`; it audits residual manager maps. Fake Manager success/residual tests pass. Actual server shutdown with a live Team was not run. Hard process termination is outside graceful hook behavior. |
| Historical Team cleanup evidence | PARTIAL | Historical Case B members shutdown, but no successful `clean_team` record exists. Historical Team/artifacts remain untouched because it was created under the previous persistent lifecycle. |
| Model call audit and usage fields | PARTIAL | `OpenAIModelClient.invoke` and `stream` are wrapped. Provider `usage_metadata` is recorded when supplied; missing values are null/`unknown_usage`. Fake usage mapping tests pass. The active service was launched before the guard change, so no live audit records exist until a normal restart. SDK does not expose reliable Provider request IDs, HTTP retry counts, or pricing; local logical-call counts are not billed HTTP-attempt totals. |
| Per-Session model request cap | PASS (offline) | Default cap is 60 logical model-client invocations per Session, configurable via `RESEARCH_MAX_MODEL_CALLS_PER_SESSION`; a Fake client test confirms request 2 is blocked before client invocation when cap=1. No actual model request made. |
| API credential protection | PASS (source/test) | New audit records do not include prompts, arguments, output bodies, headers, or key values. `.env` was not read by commands that print it, modified, or emitted. |
| Case A report quality | PARTIAL | Existing report has 4 Markdown tables, direct/alternative comparison, facts/inference/hypothesis and validation plan. All 6 source URLs cited in its source table map to saved evidence rows. This is a local artifact cross-check, not a fresh source re-fetch or independent fact audit. |
| Case B report quality | PARTIAL | Existing report has comparison and source tables; all 4 cited source URLs map to saved evidence rows and contributor labels include both Researcher tracks. The document does not provide an independently verified claim-to-excerpt audit for every sentence. |
| Case C report quality | PARTIAL | Existing report has 4 Markdown tables and facts/inference/hypothesis/validation sections. Five cited source URLs map to saved evidence rows; one additional candidate URL is explicitly disclosed as a failed/unreadable source. No source was re-fetched. |
| Browser home/history/Team/report card/Markdown/links/download | NOT_TESTED | Browser-control host remains unavailable. No HTTP check, build, or screenshot is counted as browser E2E. See `docs/SECURITY_AND_LIFECYCLE.md` for the manual checklist and exact history sessions/report paths. |
| Regression tests | PASS | `.venv\Scripts\python.exe -m unittest discover -s tests -q`: 24 tests passed, including 6 new policy/cleanup/usage cases. `scripts\smoke_test.py`: PASS. No live external API request was made. |
| Release gate | NOT_MET | P0 guard is implemented and offline-tested but active service restart and real runtime verification remain outstanding; actual Team cleanup is unproven; browser E2E is not tested; full runtime model audit is not yet active. Do not publish V0.1. |

### Files and runtime notes

- Changed/added code this round: added `research/runtime_policy.py`, `sitecustomize.py`; modified `scripts/start.py`, `scripts/configure_workswarm.py`, `tests/test_research.py`, and the deployed copy of the competitor-research Skill. No installed WorkSwarm/openJiuwen package source was changed.
- Documentation: updated `README.md` and this acceptance record; added `docs/SECURITY_AND_LIFECYCLE.md` and `CHANGELOG.md`. No business report or prior evidence file was rewritten.
- The active services still occupy ports 5173, 5174, 18092, 19000, and 19001. Their Python processes started before this guard was added; they need a controlled normal restart with `& .\.venv\Scripts\python.exe scripts\start.py` to activate changes. They were not force-stopped during this run.
- This run used 0 MaaS requests, 0 Search requests, and 0 Reader requests. Token usage is not applicable; the new service-side usage audit has no runtime records until restart.
- Report paths: Case A `artifacts/a2259637-3051-4bc5-aa99-e1a22d73365a/final_report.md`; Case B `artifacts/90fbe59e-0fc6-4679-b375-b72b96513950/final_report.md`; Case C `artifacts/00dffd39-61fb-4839-9089-33190398938b/final_report.md`.
- Current measured local sizes after regression: `logs/` 163,408 bytes; `artifacts/` 510,729 bytes. Logs include the pre-existing WorkSwarm runtime log; new audit files contain no real model/page payloads.
- Browser manual test status must remain NOT_TESTED until a human records actual steps from `docs/SECURITY_AND_LIFECYCLE.md`.
- Source-file SHA-256 manifest: `docs/SHA256SUMS.md`. It covers the project Python/tests/scripts, customized frontend source and build manifests, project policy/config/Skills, and release documentation. It excludes `.env`, generated reports, logs, and installed virtualenv packages. The checksum manifest does not hash itself.

## 2026-11-29 Team iteration, dispatch, and runtime verification

No model change or credential change was made. The user-maintained `.env` was not printed or modified. The installed WorkSwarm/openJiuwen packages were not patched.

| Acceptance item | Status | Evidence |
|---|---|---|
| Root cause of historical `Max iterations reached without completion` | PASS (cause type); PARTIAL (historical numeric cap) | Historical Session `web_1a222e079dd_2522e51c5908`, Team `jiuwen_team_web_1a222e079dd_2522e51c5908`, Run `c5710280-df11-4094-934e-7a83cd28a2c5`. `history.jsonl` has 3 `chat.error` events: Direct Researcher twice and Alternative Researcher once; none from Leader. The installed `ReActAgent.invoke` emits this exact error only when its `range(start_iteration, max_iterations)` loop exhausts. Historical `context.usage` records total 61 logical model calls: Leader 24, Direct 22, Alternative 15. The persisted Team DB/session does not record the effective numeric cap or per-invocation loop index; the project config on disk was modified after this run, so the cap in that process cannot be asserted from a durable runtime snapshot. The subsequently configured teammate cap was 8 before this fix. The 60-call extension ceiling was not the trigger; there was no corresponding audit record from that historical runtime. |
| Leader busy-wait | PASS (not observed) | Historical Leader made 3 `view_task` calls across the 29-minute run, not a repeated task-status poll loop. There was no Leader `chat.error`. The long gap instead follows the old Skill rule to wait for the Direct receipt before creating the Alternative task. |
| Direct receipt and Alternative delay | PASS (cause established) | Direct did submit its structured receipt at 16:13:15 UTC immediately before its second iteration error; its native task later completed. Alternative was not assigned until 16:13:35 UTC, about 14 minutes after Direct assignment, because the old workflow explicitly required serial assignment. Alternative later returned and its task completed. |
| Native Team tools under fail-closed policy | PASS | Runtime/config now allow exact `build_team`, native task/claim/view/update/message/cleanup tools, and the observed WorkSwarm search/reader names. Real Team calls successfully created tasks, claimed them, searched/read, sent receipts, shut down members, and cleaned the Team. Shell/file operations remain denied. In a live runtime event, `list_files` and `grep` were denied before execution and logged without arguments. `send_file_to_user` remained denied; the report's saved view/download links were delivered in the Leader response. |
| Skill dispatch order and bounded work | PASS | Source Skill now creates and assigns both Direct and Alternative tasks before waiting; prohibits repeated status polling; limits each member to focused research; and preserves the user's product/audience/job definition. The deployed WorkSwarm Skill copy was synchronized. |
| Corrected real WorkSwarm Team run | PASS (Team mechanism); PARTIAL (business evidence) | Session `web_teamfix_study_v01_20261129_0130`; Team `jiuwen_team_web_teamfix_study_v01_20261129_0130`. User's exact study-assistant scope was clarified in ASCII after the model twice misclassified the Chinese scope as missing. Native tasks `direct-competitors` and `alternative-substitutes` were created and both reached `completed`; both real members searched/read and returned receipts. Team ID/agent identities and native task/message events are retained in the session history. Three Serper-backed research-search calls and six page reads used the shared 6/6 budget. The actual task work from task creation to successful cleanup took 2m13s; from the final scope-correction message to the Leader final response took 2m47s. No `chat.error`/max-iteration event occurred. |
| Corrected study-assistant report | PARTIAL | `artifacts/a1f4c8e2-7b3d-4c9a-8e5f-2d6b9c0a4e71/final_report.md` (8,546 bytes). It compares StudyFetch and Mindgrasp with Anki and a Quizlet candidate, includes differentiation and validation plans, and distinguishes facts/inferences. It explicitly marks the Quizlet read failure, price gaps, and unsupported substitute claims; this is not a fully evidenced market report. Evidence dataset contains 18 evidence rows across 15 URLs. |
| Off-scope preceding report | FAIL (not accepted) | Run `7c1f4a2e-9b3d-4c8e-8a51-2f6d0e9b4c17` saved a report about a professional AI Deep Research assistant, which did not match the student exam-preparation task. It is retained as historical evidence and is not presented as the corrected deliverable. |
| Native Team shutdown and cleanup | PASS | For the corrected Team run, `shutdown_member` returned success for both real members and native `clean_team` returned success. The native Team DB no longer contained active members after cleanup. Report save completed first (`status=saved`). |
| MaaS request and usage audit | PARTIAL | Current corrected Session recorded 37 logical model-client calls: 36 succeeded with Provider usage and 1 `FrameworkError` had no HTTP status or usage. Known usage totals: prompt 1,713,315; completion 33,894; total 1,747,209 tokens. These totals include the two initial scope-clarification turns in that Session, not only the productive Team period. Provider retry counts/request IDs are not fully exposed, so these are not billed HTTP-attempt counts. No default model-call ceiling remains; finite Agent iterations, task timeouts, and WorkSwarm loop safeguards still apply. |
| Deterministic regression | PASS | `.venv\\Scripts\\python.exe -m unittest discover -s tests -q`: 26 tests passed. `scripts\\smoke_test.py`: PASS. This includes exact native tool allowlisting, blocked shell/unknown aliases with no subprocess execution, Skill dispatch/scope order, Team cleanup paths/idempotency, and optional model-call cap behavior. |
| Source/runtime changes | PASS | Modified existing `research/runtime_policy.py`, `scripts/configure_workswarm.py`, `scripts/start.py`, `tests/test_research.py`, the source and deployed copies of the existing `competitor-research` Skill, README, CHANGELOG, this acceptance record, and the SHA-256 manifest. Added/deleted modules: 0/0. No framework package source was modified. |

### Historical failure timings and IDs

- Historical failed Team start: 2026-11-28 15:57:52 UTC; final Team stream completion: 16:27:11 UTC (about 29m19s). Both native tasks eventually completed, but three member ReAct invocations exhausted their iteration cap.
- Corrected run report: `artifacts/a1f4c8e2-7b3d-4c9a-8e5f-2d6b9c0a4e71/final_report.md`; view `http://127.0.0.1:5174/research-reports/a1f4c8e2-7b3d-4c9a-8e5f-2d6b9c0a4e71`; download `http://127.0.0.1:5174/research-reports/a1f4c8e2-7b3d-4c9a-8e5f-2d6b9c0a4e71/download`.
- Previous off-scope artifact `artifacts/7c1f4a2e-9b3d-4c8e-8a51-2f6d0e9b4c17/final_report.md` was not deleted or counted as a successful case.
- Browser control remained unavailable in this environment; no browser-rendering or click-download claim is made by this Team runtime acceptance.

## 2026-11-29 V0.1 final freeze acceptance (latest)

This section supersedes earlier browser, Team-cleanup, and release-gate snapshots above. No new MaaS or search calls were made for this verification. The project code and Runtime architecture were not changed.

| Item | Status | Evidence |
|---|---|---|
| User-tested WorkSwarm Team Mode | PASS | The user reports successful native Team execution, two task dispatches, two members' online research and receipts, Leader aggregation, report save, and Team cleanup. Session `web_1a223472961_799b18fca760`; Team `jiuwen_team_web_1a223472961_799b18fca760`; report Run ID `a1f4c9e2-7b3d-4e5f-9c8a-2d6b7e1f3a90`. |
| Leader dispatch and member completion | PASS | Native `team.task.completed` events show `direct-competitors` and `substitutes-workarounds` completed. Direct and Alternative each made 2 research searches, 3 Reader calls, and a successful `send_message` receipt. Both members have successful `shutdown_member` results. |
| Serper, Reader, and evidence | PASS | Session history records 4 native research search calls and 6 native Reader calls. `research_dataset.json` contains 26 evidence rows. The saved report cites 6 source URLs; the user reports they are official product pages. Search and read budgets were 4/6 and 6/6. |
| Leader report save and content | PASS | `research_save_report` returned a saved result for `artifacts/a1f4c9e2-7b3d-4e5f-9c8a-2d6b7e1f3a90/final_report.md`. The report contains a 6-row, 8-column competitor matrix and the five-stage validation plan described by the user. The user checked the report body against the Agent final response. |
| Native Team shutdown and `clean_team` | PASS | Session history records 2 successful member shutdowns and `clean_team: success=true`; `.workswarm/logs/security_audit.jsonl` has a `native_clean_team` record for this Team with no error. Both task completion and cleanup occurred after saving the report. |
| Latest runtime security policy | PASS | The target Session has 30 logical model-client audit records (29 with Provider usage and 1 `unknown_usage`) and a Team cleanup audit record, confirming the runtime instrumentation was active. The live security audit also retains deny decisions for unlisted `list_files` (2) and `grep` (1) calls, plus an unlisted file-send call from an earlier Team session. The 26-test suite includes blocked dispatch before executor/subprocess entry and verifies denial logs omit arguments. |
| MaaS usage audit | PASS (unknown explicitly marked) | Model audit records use provider `OpenAI` and model `deepseek-v4.1-flash-1017`; 29 of the 30 target Session calls contain Provider usage, one has no usage and remains `unknown_usage`. These are logical SDK calls, not a billed HTTP-attempt count. |
| Case A Single Agent evidence | PASS (existing run; not repeated) | Prior accepted artifact `artifacts/a2259637-3051-4bc5-aa99-e1a22d73365a/final_report.md`; saved budget is 2 searches/6 page reads. Existing Case A acceptance evidence remains in force. |
| Case C plant-care migration | PASS (existing run; not repeated) | Prior accepted artifact `artifacts/00dffd39-61fb-4839-9089-33190398938b/final_report.md`; saved budget is 4 searches/6 page reads. Existing migration acceptance evidence remains in force. |
| Report card, view, browser download, and refreshed history | PASS (user-reported) | The user explicitly confirms all four browser actions passed for the Team run. Independent local API integration check also returned HTTP 200 for view and download, correct 5173 CORS, and downloaded bytes identical to the saved `final_report.md`. No browser screenshot or independent CUA capture is claimed. |
| Regression | PASS | `.venv\\Scripts\\python.exe -m unittest discover -s tests -q`: 26 tests passed. `scripts\\smoke_test.py`: PASS. |
| Temporary-file/log cleanup | BLOCKED | The local execution policy rejected both recursive cleanup and a narrowly targeted file deletion before either executed. No formal reports, Session history, evidence, or audit files were deleted. Generated `official-wheel-check`, `build`, egg-info, Python cache, smoke-test output, and verbose WorkSwarm traces/logs remain local and ignored by Git. |
| V0.1 core freeze and delivery review | PASS | The user-directed core architecture is frozen. Case A/C evidence was reused; no model/search tasks were repeated and no new code module or product feature was added. Non-blocking report-depth, coverage, and UX improvements are deferred to V0.2. This is a freeze/review decision, not a GitHub Release or version tag. |

### Run identities and preserved evidence

- Leader: `jiuwen_team_web_1a223472961_799b18fca760_team_leader`
- Direct Researcher: `jiuwen_team_web_1a223472961_799b18fca760_direct_researcher`
- Alternative Researcher: `jiuwen_team_web_1a223472961_799b18fca760_alternative_researcher`
- Native tasks: `direct-competitors`, `substitutes-workarounds`
- Preserved report and evidence: `artifacts/a1f4c9e2-7b3d-4e5f-9c8a-2d6b7e1f3a90/{final_report.md,research_dataset.json,budget.json}`
- Preserved Session events and member/task receipts: `.workswarm/agent/sessions/web_1a223472961_799b18fca760/history.jsonl` and the matching `.workswarm/.agent_teams/` Session records.
- Preserved compact runtime audits: `.workswarm/logs/model_usage.jsonl`, `.workswarm/logs/security_audit.jsonl`.
