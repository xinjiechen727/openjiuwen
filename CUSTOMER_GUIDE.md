# openJiuwen Research Agent V0.1 客户操作指南

本指南介绍如何在 Windows 电脑上安装、配置并使用 openJiuwen Research Agent。交付文件是**源码包**，不是离线安装器；首次安装需要联网下载 Python 依赖、WorkSwarm v0.2.7 源码和前端依赖。

## 1. 交付包内容和要求

压缩包中包含项目源码、定制后的 Web 前端、Skills、安装脚本、测试及文档，不包含真实 API Key、`.env`、虚拟环境、WorkSwarm 用户数据、运行日志或历史报告。客户需要准备：

- Windows 10/11 和 PowerShell
- Git
- Python 3.12
- Node.js 与 npm
- 可通过 OpenAI 兼容接口调用的 MaaS 模型服务
- 可选：Serper 搜索账户和 API Key；没有 Serper 时可启用 WorkSwarm 免费搜索

模型调用和 Serper 搜索可能产生费用，费用由客户自己的服务账户承担。

## 2. 解压与安装

将压缩包解压到路径简单的目录，例如 `E:\apps\openjiuwen-research-agent`。在 PowerShell 中切换至该目录：

```powershell
cd E:\apps\openjiuwen-research-agent
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\scripts\install_workswarm.ps1
.\.venv\Scripts\python.exe -m pip install .
```

安装脚本会获取项目锁定的 WorkSwarm v0.2.7 官方源码版本，构建 Web 前端并安装运行依赖。首次安装需要网络、Git、Python 和 npm。

## 3. 配置客户自己的 API

复制示例文件并编辑本机配置：

```powershell
Copy-Item .env.example .env
notepad .env
```

在 `.env` 中填写客户自己的 MaaS 服务信息：

```dotenv
MAAS_API_KEY=填写客户自己的MaaS_API_Key
MAAS_BASE_URL=https://api.modelarts-maas.com/openai/v1
MAAS_MODEL=deepseek-v4.1-flash-1017
```

- `MAAS_API_KEY`：从客户自己的 MaaS 控制台获取。不要使用项目作者的密钥。
- `MAAS_BASE_URL`：填写 MaaS 控制台提供的 OpenAI 兼容接口地址；如果使用其他服务，则填写该服务给出的地址。
- `MAAS_MODEL`：填写客户账号已开通的模型 ID。示例模型需客户账号已获得相应服务授权。

### 使用 Serper 搜索

在同一个 `.env` 中填写客户自己的 Serper 配置：

```dotenv
SEARCH_PROVIDER=serper
SEARCH_API_KEY=填写客户自己的Serper_API_Key
SEARCH_BASE_URL=https://google.serper.dev/search
```

只需要填写一次 `SEARCH_API_KEY`。项目会把该值映射给 WorkSwarm 原生 Serper 搜索工具。

### 暂无 Serper Key 时使用免费搜索

将 `.env` 中的搜索配置改为：

```dotenv
SEARCH_PROVIDER=duckduckgo
SEARCH_API_KEY=
SEARCH_BASE_URL=
FREE_SEARCH_DDG_ENABLED=false
FREE_SEARCH_BING_ENABLED=true
```

免费搜索的可用性和相关性受客户网络与上游搜索服务影响。

**安全要求：**真实密钥只放在本机 `.env`。不要把 `.env` 发给他人、上传仓库或放入交付压缩包。若密钥泄露，请在对应控制台立即撤销并重新生成。

## 4. 初始化并启动

首次安装及配置后，在项目根目录运行初始化：

```powershell
.\.venv\Scripts\python.exe .\scripts\setup.py
```

启动 WorkSwarm Web、Agent Runtime 和报告服务：

```powershell
& .\.venv\Scripts\python.exe scripts\start.py
```

保持该 PowerShell 窗口运行，在本机浏览器打开：

- 对话界面：<http://127.0.0.1:5173>
- 报告服务健康检查：<http://127.0.0.1:5174/health>

停止服务时，在启动窗口按 `Ctrl+C`。若端口已占用，请先正常关闭旧服务，再启动一次。

## 5. 开始调研

1. 打开 Web 对话界面并创建会话。
2. 选择 **Single Agent** 或 **Team Mode**。Team Mode 会由 Leader 分派任务给研究成员，再汇总结果。
3. 输入产品描述、目标用户、关注的问题及约束。例如：

   > 面向大学生期末复习的 AI 学习助手，请研究竞品和替代方案，比较课程资料整理、知识点总结、复习计划、智能答疑和错题分析能力，并提出差异化机会及产品验证计划。请提供来源链接，并区分事实与推断。

4. 等待搜索、网页读取、证据整理和报告生成。若搜索源无法访问或证据不足，报告会标明限制；请不要把部分结果当作完整结论。
5. 在对话中的报告卡片查看 Markdown、矩阵和来源，点击下载保存报告。也可以使用报告链接：

   - 在线查看：`http://127.0.0.1:5174/research-reports/<run_id>`
   - 下载 Markdown：`http://127.0.0.1:5174/research-reports/<run_id>/download`

## 6. 费用、数据和故障排查

- MaaS 模型调用按客户服务计划计费；Serper 搜索按客户 Serper 计划计费。运行前请检查账户额度。
- 本机生成的报告和证据保存在 `artifacts/`，运行数据保存在 `.workswarm/`。这些内容不属于源码交付包。
- `403` 通常需要检查 MaaS 模型服务是否已开通、模型 ID 是否正确。
- 搜索失败时，检查 `SEARCH_PROVIDER`、搜索 Key 和 `SEARCH_BASE_URL`；Serper URL 应为完整的 `/search` 端点。
- 若 `5173` 或 `5174` 被占用，先正常关闭旧的 WorkSwarm 服务，再重新启动。
- 离线回归命令：

  ```powershell
  .\.venv\Scripts\python.exe -m unittest discover -s tests -q
  .\.venv\Scripts\python.exe scripts\smoke_test.py
  ```
