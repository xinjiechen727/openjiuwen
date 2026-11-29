# openJiuwen Research Agent

基于 openJiuwen WorkSwarm v0.2.7 的轻量竞品调研助手。它复用 WorkSwarm 原生 Web UI、会话、Single Agent、Team Runtime、Streaming、Skills、搜索与网页读取能力，并增加统一证据记录、调研预算、报告保存和下载。

## 功能概览

- 在 WorkSwarm 原生对话界面中选择 Single Agent 或 Team Mode。
- 使用 `web-search` Agent Skill 和 `competitor-research` Swarm Skill 执行竞品调研。
- 复用 WorkSwarm 原生免费搜索（Bing/DDG）或 Serper 搜索，以及原生网页读取工具。
- 收集带来源 URL 的证据，生成包含竞品矩阵、差异化机会和验证计划的 Markdown 报告。
- 在会话中查看报告，并通过报告卡片下载 Markdown。
- 通过 fail-closed 工具策略拒绝未授权工具；模型调用审计不记录凭据、提示词或响应正文。

当前验收状态及限制见 [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)。2026-11-29 用户实际验收了 Team Case B：两个任务分派、成员联网研究与回执、Leader 汇总、报告保存和团队清理均完成；用户确认报告卡片、查看、下载及刷新后历史恢复均通过。Run `a1f4c9e2-7b3d-4e5f-9c8a-2d6b7e1f3a90` 的报告正文由用户检查。此前 Case A Single Agent 与 Case C 植物养护案例已有联网调研证据，本轮未重复运行。V0.1 核心架构已冻结，报告深度和搜索覆盖等非阻塞改进归入 V0.2。

## 环境要求

客户安装、API 配置和使用步骤见 [CUSTOMER_GUIDE.md](CUSTOMER_GUIDE.md)。

- Windows 10/11 与 PowerShell
- Git
- Python 3.12（支持范围见 `pyproject.toml`）
- Node.js/npm（首次安装 WorkSwarm 前端时使用）
- 一个可通过 OpenAI 兼容接口访问的 MaaS 模型服务
- 可选：Serper API Key。也可先使用 WorkSwarm 原生免费搜索

## 安装

在 PowerShell 中运行：

```powershell
git clone https://github.com/xinjiechen727/openjiuwen.git
cd openjiuwen
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\scripts\install_workswarm.ps1
.\.venv\Scripts\python.exe -m pip install .
```

`install_workswarm.ps1` 会获取本项目锁定的 WorkSwarm v0.2.7 官方源码版本、构建其 Web UI 并安装到虚拟环境。首次安装需要网络、Git 和 npm，过程可能需要几分钟。

## 配置 MaaS 和搜索 API

复制示例配置。`.env` 只保存在本机，已被 Git 忽略：

```powershell
Copy-Item .env.example .env
notepad .env
```

在 `.env` 中填写你自己的值：

```dotenv
# MaaS 控制台创建/开通的模型服务凭据
MAAS_API_KEY=填写你自己的MaaS_API_Key
MAAS_BASE_URL=https://api.modelarts-maas.com/openai/v1
MAAS_MODEL=deepseek-v4.1-flash-1017

# 使用 Serper 付费搜索时，填写你自己的 Serper Key
SEARCH_PROVIDER=serper
SEARCH_API_KEY=填写你自己的Serper_API_Key
SEARCH_BASE_URL=https://google.serper.dev/search

# 可选：调节单次研究的搜索、网页读取预算和任务超时
RESEARCH_MAX_SEARCH_REQUESTS=6
RESEARCH_MAX_PAGE_READS=6
RESEARCH_TIMEOUT_SECONDS=600
```

- 在华为云 MaaS 控制台开通模型服务后，将模型服务 API Key 填入 `MAAS_API_KEY`。保留控制台提供的 Base URL；若使用其他 MaaS/OpenAI 兼容服务，请填写该服务给出的兼容接口地址和模型 ID。
- `MAAS_MODEL` 必须与账号已开通的模型服务标识一致。上面是示例值，请按自己的控制台服务填写。
- Serper Key 仅填写在 `SEARCH_API_KEY` 一处。本项目会映射给 WorkSwarm 原生 Serper 工具，不需要再复制到其他变量。
- 如果暂时没有 Serper Key，可将搜索配置改为免费搜索：

  ```dotenv
  SEARCH_PROVIDER=duckduckgo
  SEARCH_API_KEY=
  SEARCH_BASE_URL=
  FREE_SEARCH_DDG_ENABLED=false
  FREE_SEARCH_BING_ENABLED=true
  ```

  免费搜索的可用性和相关性取决于网络及上游服务，不能保证每次都返回结果。

**不要把真实 API Key 写入 README、源码或示例文件，也不要提交 `.env`。** 不要在聊天或 issue 中公开密钥。若密钥意外泄露，请立即在对应服务控制台撤销并重新生成。

## 初始化与启动

首次配置后，在项目根目录执行初始化：

```powershell
.\.venv\Scripts\python.exe .\scripts\setup.py
```

然后启动 WorkSwarm Web、Agent Runtime 和报告服务：

```powershell
& .\.venv\Scripts\python.exe scripts\start.py
```

保持该进程运行，在本机浏览器打开：

- Web 对话界面：<http://127.0.0.1:5173>
- 报告服务健康检查：<http://127.0.0.1:5174/health>

退出服务时，在启动该命令的终端按 `Ctrl+C`。若端口被占用，请先正常关闭已有 WorkSwarm 进程后再启动。不要通过重复启动来解决端口冲突。

## 使用教程

1. 打开 <http://127.0.0.1:5173>，创建新会话。
2. 选择 **Single Agent**（单智能体）或 **Team Mode**（多智能体）。Team 模式由 Leader 分派任务给研究成员，再汇总成员结果。
3. 输入具体的产品、目标用户、待研究问题和约束。例如：

   > 面向大学生期末复习的 AI 学习助手，研究竞品和替代方案，比较课程资料整理、知识点总结、复习计划、智能答疑和错题分析能力，并提出差异化机会及验证计划。请给出来源链接，并区分已证实事实与推断。

4. 等待 Agent 搜索公开网页、读取来源并整理证据。搜索或网页读取失败时，报告会说明证据缺口；不要将部分报告误认为完整调研结论。
5. 在对话中的报告卡片查看 Markdown、表格和来源链接；点击下载按钮保存 `final_report.md`。
6. 如需从报告链接直接查看或下载，可使用：

   - 查看：`http://127.0.0.1:5174/research-reports/<run_id>`
   - 下载：`http://127.0.0.1:5174/research-reports/<run_id>/download`

模型调用及 Serper 搜索可能产生费用。请先了解 MaaS/Serper 账户计费规则，并按需调整研究预算。完成状态和 Token usage 以报告与运行审计中实际可获得的数据为准；Provider 未返回 usage 时会标记未知，不会估算成真实 Token 数。

## 测试

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts\smoke_test.py
```

这些离线测试不能代替真实搜索质量验收或浏览器端到端验收。状态、已知限制、安全策略和生命周期说明见：

- [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)
- [docs/SECURITY_AND_LIFECYCLE.md](docs/SECURITY_AND_LIFECYCLE.md)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)

## 目录说明

- `research/`：搜索、网页读取、证据、预算、报告接口和运行时安全策略
- `skills/web-search/`：Single Agent 联网研究 Skill
- `swarm_skills/competitor-research/`：WorkSwarm 原生 Team Skill 与角色流程
- `frontend/workswarm-v0.2.7/`：定制后的 WorkSwarm Web UI 源码
- `scripts/`：WorkSwarm 安装、初始化、配置、启动和前端构建脚本
- `tests/`：离线回归测试
- `artifacts/`：本机生成的报告和证据（不会提交到 Git）
