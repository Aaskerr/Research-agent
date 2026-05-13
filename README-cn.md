# Research Agent 使用说明

这是一个基于 OpenClaw 的智能文献检索 Agent 项目。

当前仓库已经不只是最初的 MVP 骨架，而是包含了以下核心能力：

- 模块化 FastAPI 后端
- 文献检索、规划、去重、排序
- 元数据增强
- 摘要、综述、导出
- 全文 ingest、embedding、RAG，PDF 论文总结与多轮 RAG 问答，以及 LLM 生成的精美 HTML 演示页面
- OpenClaw 插件与 `literature_*` 工具
- PostgreSQL、GROBID、Redis、Celery、Docker Compose 基础接线

## 一、如何启动当前项目

目前有三种实际可用的启动方式：

1. 只启动后端
2. 启动“本机后端 + 本机 OpenClaw”
3. 启动 Docker 全栈：backend、PostgreSQL、GROBID、Redis、Celery、OpenClaw

如果你现在主要想开发或测试后端 API，建议先用方式 1。
如果你想验证 OpenClaw 工具调用，再使用方式 2 或方式 3。

## 二、启动前必看配置清单

在真正执行启动命令前，先确定你要跑哪一种模式：

- 最小可运行后端：本机 FastAPI + 内存仓库
- 本机完整后端：FastAPI + PostgreSQL + Redis + 可选 GROBID
- 本机 OpenClaw：你自己已有的 OpenClaw + 本仓库插件 + backend
- Docker 全栈：backend + 数据库 + Redis + Celery + OpenClaw Gateway

### Backend `.env`

如果你想保留一份稳定的本地后端配置，先复制：

```powershell
Copy-Item .env.example .env -Force
```

所有环境变量及其默认值和允许值：

| 变量 | 类型 | 默认值 | 允许值 / 格式 | 用途 |
|---|---|---|---|---|
| **核心基础设施** ||||
| `REPOSITORY_BACKEND` | 枚举 | `memory` | `memory` \| `postgres` | 内存仓库 vs PostgreSQL（需 `pgvector`） |
| `APP_ENABLE_DEMO_SOURCE` | 布尔 | `false` | `true` \| `1` \| `yes` \| `on` | 启用内置 demo 检索源，无需外部 API 即可离线测试 |
| `DEFAULT_SOURCES` | 逗号分隔 | `openalex,semantic_scholar,arxiv` | 可用数据源的任意子集 | 请求未指定来源时的默认检索源 |
| `CELERY_TASK_ALWAYS_EAGER` | 布尔 | `false` | `true` \| `1` \| `yes` \| `on` | `true` = 内联运行任务；`false` = 走 Celery worker |
| **数据库** ||||
| `DATABASE_URL` | 字符串 | — | `postgresql://user:pass@host:5432/db` | `REPOSITORY_BACKEND=postgres` 时必填 |
| `DATABASE_SCHEMA` | 字符串 | `public` | PostgreSQL schema 名 | 表和扩展所在的 schema |
| **Redis / Celery** ||||
| `REDIS_URL` | 字符串 | — | `redis://host:6379/0` | `CELERY_TASK_ALWAYS_EAGER=false` 时必填 |
| **GROBID（结构化 PDF 解析）** ||||
| `GROBID_URL` | 字符串 | — | `http://host:8070` | GROBID 服务地址。仅在需要结构化 PDF 全文提取时需要 |
| `GROBID_TIMEOUT_SECONDS` | 浮点数 | `60` | 正数 | GROBID PDF 处理请求超时时间 |
| **检索 API 密钥（均可选）** ||||
| `SEMANTIC_SCHOLAR_API_KEY` | 字符串 | — | API 密钥字符串 | Semantic Scholar API 密钥，用于提高请求频率上限 |
| `NCBI_API_KEY` | 字符串 | — | API 密钥字符串 | NCBI E-utilities 密钥，用于 PubMed 访问 |
| `CROSSREF_MAILTO` | 字符串 | — | 邮箱地址 | Crossref API 的礼貌标识符 |
| `UNPAYWALL_EMAIL` | 字符串 | — | 邮箱地址 | Unpaywall OA PDF 解析必需 |
| **Embedding 向量化** ||||
| `EMBEDDING_PROVIDER` | 字符串 | `deterministic` | `deterministic`（内置）或 provider 名 | Embedding 后端。`deterministic` = 无需外部 API |
| `EMBEDDING_DIMENSIONS` | 整数 | `24` | ≥ 4 | 向量维度。deterministic 模式下建议保持 24 |
| `EMBEDDING_API_BASE_URL` | 字符串 | — | `https://api.example.com/v1` | Embedding API 端点（仅非 deterministic 时需要） |
| `EMBEDDING_API_KEY` | 字符串 | — | API 密钥字符串 | Embedding API provider 的密钥 |
| `EMBEDDING_MODEL` | 字符串 | — | 模型 ID 字符串 | Embedding 模型名（如 `text-embedding-3-small`） |
| **LLM（论文总结 + HTML 生成）** ||||
| `SUMMARY_PROVIDER` | 枚举 | `auto` | `auto` \| `heuristic` \| `llm` | `auto` = 优先 LLM，失败降级启发式。`heuristic` = 仅规则。`llm` = 强制 LLM |
| `LLM_API_BASE_URL` | 字符串 | — | `https://api.openai.com/v1` | OpenAI 兼容 API 端点 |
| `LLM_API_KEY` | 字符串 | — | API 密钥字符串 | LLM API provider 的密钥 |
| `LLM_MODEL` | 字符串 | — | 模型 ID（如 `gpt-4o`） | 用于总结和 HTML 生成的 LLM 模型 |
| `LLM_TIMEOUT_SECONDS` | 浮点数 | `45` | 正数 | LLM API 调用超时时间 |
| `RAG_CONTEXT_LIMIT` | 整数 | `6` | ≥ 1 | 每次 RAG 查询返回的最大文本块数 |
| **Zotero 同步** ||||
| `ZOTERO_API_KEY` | 字符串 | — | Zotero API 密钥 | Zotero 集成必需 |
| `ZOTERO_LIBRARY_ID` | 字符串 | — | 数字 ID | Zotero 用户或群组库 ID |
| `ZOTERO_LIBRARY_TYPE` | 枚举 | `users` | `users` \| `groups` | Zotero API 的库类型 |
| **其他** ||||
| `APP_NAME` | 字符串 | `Literature Research Backend` | 任意字符串 | API 文档中显示的应用名称 |
| `REQUEST_TIMEOUT_SECONDS` | 浮点数 | `15` | 正数 | 外部 API 调用超时时间（CrossRef、Semantic Scholar 等） |
| `MAX_UPLOAD_SIZE_MB` | 整数 | `5` | >= 1 | PDF 上传最大文件大小（MB） |

### 本机 OpenClaw 的必备条件

如果你不是用 Docker，而是想把插件接到你自己已经在跑的 OpenClaw 上：

| 项目                                                            | 是否必选 | 说明                                                                              |
| --------------------------------------------------------------- | -------- | --------------------------------------------------------------------------------- |
| 一个可用的本机 OpenClaw 安装                                    | 是       | 先完成 OpenClaw 安装 / onboard                                                    |
| 你自己的模型 / provider 凭据                                    | 是       | 本仓库不会替你给现有 OpenClaw 注入模型 API key                                    |
| 已构建的插件运行时 `openclaw-literature-plugin/dist/index.js` | 是       | 必须先 `npm install` + `npm run build` 再安装插件                             |
| `plugins.entries.literature.config.backendUrl`                | 是       | 通常设为 `http://127.0.0.1:8000`                                                |
| literature 多智能体配置（`agents.list`）                      | 强烈建议 | 用 `scripts/sync-openclaw-literature-config.ps1` 合并，不要手抄 Docker 配置文件 |

### Docker OpenClaw 的必备条件

Docker 模式下，先从版本化模板创建 `.openclaw-docker/.env`：

```powershell
Copy-Item .openclaw-docker/.env.example .openclaw-docker/.env -Force
```

然后设置：

| 变量                       | 是否必选         | 说明                                              |
| -------------------------- | ---------------- | ------------------------------------------------- |
| `OPENCLAW_GATEWAY_TOKEN` | 是               | Gateway 鉴权 token                                |
| `LITERATURE_BACKEND_URL` | 是               | 明确Literature backend监听地址                    |
| `DEEPSEEK_API_KEY`       | 按当前模板是必选 | 当前模板默认主模型是 `deepseek/deepseek-v4-pro` |
| `PACKY_API_KEY`          | 默认不是必选     | 只有切到 Packy provider 时才需要                  |

> ⚠️ **重要提示**：Docker 模式下 `LITERATURE_BACKEND_URL` 必须设为 `http://literature-backend:8000`。
> 如果使用 `http://localhost:8000`，所有工具调用都会出现 "fetch failed" 错误，
> 因为 Docker 容器内的 `localhost` 指向容器自身，而不是 backend。
> `.env.example` 中已经预设了正确的值。

`.openclaw-docker/openclaw.template.json` 是 Docker 定向配置，不适合整体复制进一个已经在运行的个人 OpenClaw 安装。

## 三、方式 1：只启动后端

### 1. 创建或刷新本地 Python 环境

本项目使用 `uv`，不是 Conda。

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv venv
uv sync
```

如果 `.uv-cache2` 已经存在，可以直接复用。

这种方式保持默认的 `REPOSITORY_BACKEND=memory`，所以不需要 PostgreSQL、Redis 或 Celery。

### 2. 启动 FastAPI 后端

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000
```

后端地址：

```text
http://127.0.0.1:8000
```

### 3. 检查后端健康状态

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
```

期望结果：

```json
{"status":"ok"}
```

### 4. 直接调用几个基础 API

先调用检索接口：

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/search `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"query":"multi-agent RAG for medical question answering","year_from":2021,"year_to":2026,"sources":["openalex","semantic_scholar","arxiv"],"limit":20}'
```

### 5. 离线 smoke test

如果你现在不想访问真实学术 API，可以启用项目内置的 demo source：

```powershell
$env:APP_ENABLE_DEMO_SOURCE='true'
$env:CELERY_TASK_ALWAYS_EAGER='true'
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000
```

然后可以测试：

- `/v1/search`，并把 `sources` 设为 `["demo"]`
- `/v1/enrich`
- `/v1/ingest-pdf`
- `/v1/projects`
- `/v1/tracking`

注意：

- `CELERY_TASK_ALWAYS_EAGER='true'` 会让 tracking 任务在当前进程内直接执行，不依赖 Redis。
- 这是当前在 Windows 上做后端开发最省心的路径。

## 四、方式 2：本机 OpenClaw + 本机后端

如果你想在本机直接运行 OpenClaw，而不是放到 Docker 里，可以用这个方式。

这里实际上有两种“本机模式”：

- 最小本机模式：只跑 backend + 本机 OpenClaw。保持 `REPOSITORY_BACKEND=memory`，并设置 `CELERY_TASK_ALWAYS_EAGER=true`，不需要 PostgreSQL、Redis、Celery。
- 完整本机模式：跑 backend + 本机 OpenClaw + PostgreSQL + Redis + Celery。如果你需要 PDF / 全文 ingest 或基于解析全文的 RAG，再加上 GROBID。

### 1. 先准备本地后端配置

先创建本地 `.env`：

```powershell
Copy-Item .env.example .env -Force
```

重要说明：项目会以 `override=True` 方式加载 `.env`，所以 `.env` 中的值会覆盖 shell 里的同名环境变量。

如果你只想先跑通最小本机后端，真正必选的是下面这三项：

最小本机模式至少这样配：

```dotenv
REPOSITORY_BACKEND=memory
APP_ENABLE_DEMO_SOURCE=true
CELERY_TASK_ALWAYS_EAGER=true
```

完整本机模式至少改成：

```dotenv
REPOSITORY_BACKEND=postgres
DATABASE_URL=postgresql://literature:literature@127.0.0.1:5432/literature
REDIS_URL=redis://127.0.0.1:6379/0
CELERY_TASK_ALWAYS_EAGER=false
GROBID_URL=http://127.0.0.1:8070
APP_ENABLE_DEMO_SOURCE=true
```

补充说明：

- PostgreSQL 必须带 `pgvector` 扩展；最容易对齐当前仓库的方式是直接用 `pgvector/pgvector:pg16`。
- 这个仓库没有 Alembic 迁移步骤。后端启动时会自动初始化 schema，并执行 `CREATE EXTENSION IF NOT EXISTS vector`。
- 如果你不需要 `/v1/ingest-pdf`、`literature_ingest_pdf`、`literature_ingest_fulltext` 或基于 PDF 解析结果的 RAG，可以先不启动 GROBID。
- `SEMANTIC_SCHOLAR_API_KEY`、`NCBI_API_KEY`、`CROSSREF_MAILTO`、`UNPAYWALL_EMAIL` 都属于增强项，不是启动阻塞项。

### 2. 为完整本机模式启动外围组件

如果你本机已经原生安装好了 PostgreSQL / Redis / GROBID，直接让 `.env` 指向它们即可。否则，最省事的方式是让 backend 和 OpenClaw 跑在宿主机，但把这些外围组件作为独立容器启动：

```powershell
docker volume create research-agent-postgres-data
docker run -d --name research-agent-postgres `
  -e POSTGRES_DB=literature `
  -e POSTGRES_USER=literature `
  -e POSTGRES_PASSWORD=literature `
  -p 5432:5432 `
  -v research-agent-postgres-data:/var/lib/postgresql/data `
  pgvector/pgvector:pg16

docker run -d --name research-agent-redis `
  -p 6379:6379 `
  redis:7-alpine

docker run -d --name research-agent-grobid `
  -p 8070:8070 `
  lfoppiano/grobid:0.8.1
```

快速检查：

```powershell
docker ps --filter "name=research-agent-"
```

至少先确认 `research-agent-postgres` 和 `research-agent-redis` 正常运行，再启动 backend。`research-agent-grobid` 只有在上面提到的 PDF / 全文功能中才是必须的。

### 3. 安装 OpenClaw

如果你已经自己管理 Node：

```powershell
npm install -g openclaw@latest
openclaw --version
```

或者使用官方 PowerShell 安装脚本：

```powershell
iwr -useb https://openclaw.ai/install.ps1 | iex
```

官方文档：

- 安装说明：https://docs.openclaw.ai/install
- 快速开始：https://docs.openclaw.ai/

### 4. 启动本机 backend

无论是最小本机模式还是完整本机模式，backend 启动命令都一样，区别只来自前面 `.env` 的配置：

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv sync
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000
```

后端健康地址是 `http://127.0.0.1:8000/health`。

### 5. 在完整本机模式下启动 Celery

最小本机模式下不需要这两个进程，因为 `CELERY_TASK_ALWAYS_EAGER=true` 会让任务直接在当前进程执行。

终端 2：worker

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run celery -A literature_backend.celery_app worker --loglevel=info
```

终端 3：beat

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run celery -A literature_backend.celery_app beat --loglevel=info
```

它们的作用分别是：

- `celery worker` 负责消费 Redis 中的后台任务。
- `celery beat` 负责触发 tracking 扫描等定时任务。

### 6. 初始化本地 Gateway

```powershell
openclaw onboard --mode local
```

如果你想让 OpenClaw 管理后台服务：

```powershell
openclaw onboard --install-daemon
```

常用检查命令：

```powershell
openclaw doctor
openclaw gateway status
```

你的本机 OpenClaw 必须自己已经配置好可用的模型/provider。本仓库只负责注入 literature 插件和 agent 布局，不会替已有 OpenClaw 安装写入模型 API key。

### 7. 安装本仓库的插件

先构建插件运行时入口。这一步在“本机手动安装插件”时是必须的，因为当前包声明了 `openclaw.runtimeExtensions = ./dist/index.js`，OpenClaw 安装和运行时会直接加载这个编译后的 JS 文件。

先进入 `openclaw-literature-plugin/`：

```powershell
cd .\openclaw-literature-plugin
npm install
npm run build
```

然后回到仓库根目录安装：

```powershell
cd ..
openclaw plugins install .\openclaw-literature-plugin
```

快速检查：

```powershell
Test-Path .\openclaw-literature-plugin\dist\index.js
openclaw plugins inspect literature --json
openclaw plugins doctor
```

如果跳过 `npm run build`，本机安装时常见报错会是：

- `runtime extension entry not found: ./dist/index.js`
- `Also not a valid hook pack: Error: package.json missing openclaw.hooks`

在这个仓库里，真正的根因是第一条：编译后的运行时入口还不存在。后面的 hook-pack 报错只是附带的 fallback 提示，`dist/index.js` 构建出来之后通常就会消失。

### 新增功能（2026-05）

新增了两项功能：

| 功能 | Agent | 工具 |
|------|-------|------|
| PDF 论文总结 | `literature-analyst` | `literature_upload_pdf` → `literature_summarize_paper` → `literature_rag_query` |
| HTML 演示页面 | `literature-presenter` | `literature_generate_html`, `literature_cluster_papers` |

- **PDF 论文总结**：上传 PDF → 提取全文 → LLM 生成结构化总结（一句话摘要、研究问题、方法、发现）。随后支持对已摄入论文进行多轮 RAG 深度问答。
- **HTML 演示页面**：从论文数据或领域分析生成自包含、样式精美的 HTML 页面。提供三种视觉风格：modern（现代）、academic（学术）、minimal（简约）。无外部 CSS 依赖。

### 7.1 把 literature agent 配置同步到现有 OpenClaw

仅仅安装插件，对于这个仓库的多智能体行为还不够。OpenClaw 可以加载插件和其打包的 skills，但不会自动把本仓库完整的 `agents.list` 权限/职责策略直接注入到别人的现有 `openclaw.json`。

插件安装完成后，直接使用仓库脚本：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/sync-openclaw-literature-config.ps1
```

Linux/macOS 可直接使用 Bash 版：

```bash
bash scripts/sync-openclaw-literature-config.sh
```

常见变体：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/sync-openclaw-literature-config.ps1 -BackendUrl http://127.0.0.1:8000
powershell -ExecutionPolicy Bypass -File scripts/sync-openclaw-literature-config.ps1 -SetAsDefault
powershell -ExecutionPolicy Bypass -File scripts/sync-openclaw-literature-config.ps1 -DryRun
```

```bash
LITERATURE_BACKEND_URL=http://127.0.0.1:8000 bash scripts/sync-openclaw-literature-config.sh
bash scripts/sync-openclaw-literature-config.sh --backend-url http://127.0.0.1:8000 --set-as-default
bash scripts/sync-openclaw-literature-config.sh --dry-run
```

这个脚本会：

- 通过官方 `openclaw config` CLI 读取当前活动配置
- 按 `id` 合并四个 literature agents
- 合并 `plugins.entries.literature`
- 最后运行 `openclaw config validate`

`-DryRun` 会把将要应用的 JSON patch 打印出来，但不会真正写入。

如果你没有显式传 `-BackendUrl` 或 `--backend-url`，两个脚本都会优先读取 `LITERATURE_BACKEND_URL`；如果这个环境变量也没设，才会回退到 `http://127.0.0.1:8000`。

这和直接整体复制 `.openclaw-docker/openclaw.template.json` 或 `.openclaw-docker/openclaw.json` 是不同的。后者是 Docker 定向配置，不一定适合已经在跑的个人 OpenClaw。

重启 Gateway：

```powershell
openclaw gateway restart
```

如果你是在前台运行 Gateway：

```powershell
openclaw gateway
```

### 8. 配置 OpenClaw 指向本地后端

OpenClaw 默认从这里读配置：

```text
~/.openclaw/openclaw.json
```

本仓库提供了一个起步模板：

```text
openclaw.config.example.json
```

至少要保证插件启用，并指向：

```json
{
  "plugins": {
    "entries": {
      "literature": {
        "enabled": true,
        "config": {
          "backendUrl": "http://127.0.0.1:8000"
        }
      }
    }
  }
}
```

### 9. 分别启动各个进程

- 最小本机模式：
  `backend`、`OpenClaw Gateway`、`Dashboard`
- 完整本机模式：
  `backend`、`celery worker`、`celery beat`、`OpenClaw Gateway`、`Dashboard`

Gateway：

```powershell
openclaw gateway
```

Dashboard：

```powershell
openclaw dashboard
```

### 10. 验证工具连接

先确认后端健康检查：

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
```

然后在 OpenClaw Dashboard 中发送类似请求：

```text
Find papers from 2021 to 2026 about multi-agent RAG for medical question answering, then export the results as BibTeX.
```

如果插件正常加载，OpenClaw 至少应该能够调用：

- `literature_search`
- `literature_export`

如果你跑的是完整本机模式，再额外确认：

- tracking 相关流程不会因为没人消费 Redis 而卡住
- `celery beat` 日志里能看到定时扫描触发
- PDF / 全文相关调用只在 GROBID 已经启动后再测

注意：

- 本机非 Docker 路径更容易隔离问题，适合先验证 backend 和 plugin 是否连通。
- 这个模式里 backend 和 OpenClaw 运行在宿主机上，但 PostgreSQL / Redis / GROBID 完全可以用独立容器托管，这也是当前最省事的做法。
- 如果你只想确认后端逻辑，请先直接调用 HTTP API，不要一开始就把问题扩大到 OpenClaw。

## 五、方式 3：启动 Docker 全栈

如果你想把 PostgreSQL、pgvector 路径、Redis、Celery、OpenClaw Gateway 都一起带起来，推荐使用这个方式。

### Docker Gateway 说明

这个方式遵循 OpenClaw 官方 Docker 文档：

- https://docs.openclaw.ai/zh-CN/install/docker

当前仓库 `Dockerfile.openclaw` 使用的基础镜像 digest 是：

```text
ghcr.io/openclaw/openclaw@sha256:1e6e1b562bbaa4816005f7a379fe2f5bc894289a08c0631f64263d705b81d809
```

派生镜像只额外加入：

- `openclaw-literature-plugin`
- 插件生产依赖

官方镜像默认使用 `node` 用户，并将状态目录放在：

```text
/home/node/.openclaw
```

因此 Compose 会把宿主机目录挂载到：

```text
宿主机:   ./.openclaw-docker
容器内:   /home/node/.openclaw
```

大一些的 OpenClaw 运行时目录使用 Docker named volume，而不是 Windows bind mount：

- `openclaw-plugin-runtime-deps`
- `openclaw-plugins`
- `openclaw-tasks`

这样可以避免 Windows 下大量小文件导致的启动慢问题。

### 0. 首次使用：准备 `.openclaw-docker` 目录

`.openclaw-docker/` 目录是 Docker 启动所必需的，但它**被 gitignore 排除**，从仓库 clone 后不存在。首次启动前需要创建目录并放入以下三个文件。

**第一步**：创建目录和环境变量文件：

```powershell
New-Item -ItemType Directory -Path ".openclaw-docker" -Force

@"
OPENCLAW_GATEWAY_TOKEN=你的-gateway-token
DEEPSEEK_API_KEY=你的-deepseek-api-key
"@ | Out-File -FilePath ".openclaw-docker/.env" -Encoding utf8
```

或者直接复制仓库里版本化的模板：

```powershell
Copy-Item ".openclaw-docker/.env.example" ".openclaw-docker/.env" -Force
```

**第二步**：创建配置渲染脚本：

```powershell
@'
import fs from "node:fs";

const templatePath = "/home/node/.openclaw/openclaw.template.json";
const outputPath = "/home/node/.openclaw/openclaw.json";
let content = fs.readFileSync(templatePath, "utf8");

for (const key of ["PACKY_API_KEY", "DEEPSEEK_API_KEY", "OPENCLAW_GATEWAY_TOKEN", "LITERATURE_BACKEND_URL"]) {
  content = content.replaceAll(`$${"{"}${key}}`, process.env[key] ?? "");
}

fs.writeFileSync(outputPath, content, "utf8");
'@ | Out-File -FilePath ".openclaw-docker/render-config.mjs" -Encoding utf8 -NoNewline
```

**第三步**：创建 Agent 配置模板。可以复制仓库自带的 `openclaw.config.example.json` 作为起点，再修改以下内容：

```powershell
Copy-Item "openclaw.config.example.json" ".openclaw-docker/openclaw.template.json"
```

然后编辑 `.openclaw-docker/openclaw.template.json`，做以下修改：

- `models.providers.deepseek.apiKey` 的值改为 `"${DEEPSEEK_API_KEY}"`
- gateway auth token 的值改为 `"${OPENCLAW_GATEWAY_TOKEN}"`
- 插件 `backendUrl` 从 `http://127.0.0.1:8000` 改为 `"${LITERATURE_BACKEND_URL}"`

以上三个文件准备好后即可启动。`.openclaw-docker/` 下的其他所有内容（如 `openclaw.json`、`agents/`、`workspace/`、`extensions/` 等）都是首次运行时由 OpenClaw 自动生成的。

### 1. 启动前先配置密钥

确认 `.openclaw-docker/.env` 中至少有：

```dotenv
OPENCLAW_GATEWAY_TOKEN=...
LITERATURE_BACKEND_URL=http://literature-backend:8000
DEEPSEEK_API_KEY=...
# 只有切到 Packy provider 时才需要：
PACKY_API_KEY=...
```

如果你希望真实使用元数据增强或 Zotero，同样建议检查：

- `.env.example`
- `docker-compose.yml`

相关可选变量包括：

- `SEMANTIC_SCHOLAR_API_KEY`
- `UNPAYWALL_EMAIL`
- `CROSSREF_MAILTO`
- `NCBI_API_KEY`
- `ZOTERO_API_KEY`
- `ZOTERO_LIBRARY_ID`
- `ZOTERO_LIBRARY_TYPE`

不要把 `docker compose config` 的完整输出贴到日志或 issue 中，因为它会展开 `env_file`，有泄露密钥的风险。

### 2. 启动完整栈

```powershell
docker compose up -d --build
```

当前会拉起：

- `postgres`
- `grobid`
- `redis`
- `literature-backend`
- `celery-worker`
- `celery-beat`
- `openclaw-gateway`

### 3. 检查服务状态

```powershell
docker compose ps -a
docker compose logs -f literature-backend
docker compose logs -f openclaw-gateway
```

### 4. 检查 backend 和 worker 侧

后端健康检查：

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
```

也可以做几次 API smoke test：

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/plan `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"query":"medical rag","limit":5}'
```

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/search `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"query":"medical rag","sources":["demo"],"limit":1}'
```

### 5. 检查 OpenClaw 侧

```powershell
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:18789/healthz
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:18789/readyz
docker compose run --rm --no-deps openclaw-cli gateway status
docker compose run --rm --no-deps openclaw-cli plugins list
```

OpenClaw 官方镜像第一次启动时，可能会在 `openclaw-plugin-runtime-deps` 里安装 sidecar/runtime 依赖。如果网络较慢，这一步可能需要几分钟；后续启动通常会快很多。

Dashboard 地址：

```text
http://127.0.0.1:18789/
```

在 Docker 网络中，插件访问后端使用：

```text
http://literature-backend:8000
```

配置模板位于：

```text
.openclaw-docker/openclaw.template.json
```

Gateway 容器启动时会运行 `render-config.mjs`，把模板渲染为 `.openclaw-docker/openclaw.json`。

后端容器由 `Dockerfile.backend` 构建，基础镜像为 uv Python 镜像，并通过 Docker volume 保存 uv cache 和虚拟环境。

## 六、在别人的 OpenClaw 上同步 agent 设置的正确方式

根据 OpenClaw 官方文档，职责边界大致是这样：

- plugin 负责安装工具，并可以打包 skills
- skills 也可以通过 OpenClaw 的 skills 体系单独安装/查看
- 持久化的 agent 权限、角色、subagent allowlist 属于 OpenClaw config
- config 的正确编辑、patch、校验方式，应通过 `openclaw config` CLI 完成

因此，这个仓库不推荐让用户把 `.openclaw-docker/openclaw.json` 整个复制到自己已有的 OpenClaw 安装里。更友好的官方对齐路径是：

1. 安装插件
2. 用 `scripts/sync-openclaw-literature-config.ps1` 把 literature agent 配置合并进当前活动配置
3. 运行 `openclaw config validate`

相关官方文档：

- https://docs.openclaw.ai/cli/plugins
- https://docs.openclaw.ai/cli/skills
- https://docs.openclaw.ai/tools/plugin
- https://docs.openclaw.ai/tools/skills
- https://docs.openclaw.ai/cli/config

## 七、通用注意事项

- 使用 `uv`，不要使用 Conda。
- 在 Windows 上建议优先使用项目内本地缓存目录，例如 `.uv-cache2`。
- 如果你只想先验证后端逻辑，设置 `APP_ENABLE_DEMO_SOURCE='true'`，并让搜索请求使用 `"sources":["demo"]`。
- 这个仓库里的 RAG 是基于 embedding 的检索，不是让聊天模型直接“凭记忆回答”。
- `POST /v1/fulltext/ingest` 和 `POST /v1/ingest-pdf` 会同时保留：
  - `/v1/ingest-pdf` 是为了与 `PROJECT.md` 对齐
  - `/v1/fulltext/ingest` 更适合直接传原文或自定义 PDF URL
- Docker 栈现在包含 Redis 和 Celery，但当前最稳定的仍然是 backend API 本身。
- OpenClaw Docker 首次启动可能会在 sidecar/runtime 初始化阶段耗时较久。
- 当前已知问题是：即使 backend 正常，OpenClaw Gateway 仍有可能在 `starting channels and sidecars...` 阶段不稳定。
- 如果拉取 `ghcr.io/astral-sh/uv:python3.13-bookworm-slim` 或 OpenClaw 基础镜像时出现 `unexpected EOF` 或超时，通常是网络问题，等待稳定后重试即可。

## 八、当前 RAG 是怎么工作的

当前 RAG 流程是：

1. 先检索文献，并把 paper 保存到仓库中
2. 通过 `POST /v1/fulltext/ingest`、`POST /v1/ingest-pdf` 或上传接口导入全文
3. 把全文切成 chunk
4. 为每个 chunk 生成 embedding
5. 为用户问题生成 query embedding
6. 在已保存的 chunk embedding 上做相似度检索
7. 把命中的片段拼成 grounded answer 返回

关键说明：

- 是的，当前实现确实使用了 embedding。
- 检索逻辑在 `literature_backend/services/rag.py`。
- chunk embedding 在 ingest 阶段生成，代码在 `literature_backend/services/fulltext.py`。
- PostgreSQL 模式会把向量存进 `pgvector` 列，并在 `literature_backend/services/repositories/postgres.py` 里用 `embedding <=> query_vector` 做检索。
- 内存模式同样使用 embedding，但在 `literature_backend/services/repositories/memory.py` 里用本地 cosine similarity 打分。
- 当前返回的最终答案是基于命中片段拼接出来的 extractive grounded response，还不是 LLM 改写后的综述式回答。

### 默认 embedding 行为

后端默认配置是：

```dotenv
EMBEDDING_PROVIDER=deterministic
EMBEDDING_DIMENSIONS=24
```

这意味着 RAG 默认就已经在使用 embedding，但它用的是本地 deterministic 向量，主要用于开发和 smoke test，并不是真正的高质量语义 embedding 模型。

### 如何启用真实 embedding

如果你要接入真实 embedding API，请在 `.env` 中配置：

```dotenv
EMBEDDING_PROVIDER=openai_compatible
EMBEDDING_API_BASE_URL=https://your-embedding-endpoint
EMBEDDING_API_KEY=your_api_key
EMBEDDING_MODEL=your_embedding_model
EMBEDDING_DIMENSIONS=1536
```

把 `1536` 替换成你实际 embedding 模型输出的维度。

注意：

- 当前实现里，除了 `deterministic` 之外，唯一支持的真实 provider 是 `openai_compatible`。
- 后端会向 `{EMBEDDING_API_BASE_URL}/embeddings` 发送 OpenAI-compatible 格式的请求。
- 如果你使用 PostgreSQL，`EMBEDDING_DIMENSIONS` 必须和真实模型输出维度一致，因为 `paper_chunks.embedding` 列会按 `vector(EMBEDDING_DIMENSIONS)` 创建。
- 如果你切换了 embedding provider 或维度，已经 ingest 过的全文需要重新 ingest，才能重新生成 chunk embedding。
- 如果 PostgreSQL schema 已经按错误维度建好了，重新 ingest 之前需要先重建 schema 或数据库，否则向量写入可能失败。

## 九、快速核对清单

启动后，最小健康信号应当包括：

- Backend：
  - `GET /health -> 200`
- 本机或 Docker OpenClaw：
  - `plugins list` 中能看到 `literature`
  - `gateway status` 能探测到 Gateway
- 可选 API 检查：
  - `POST /v1/search`
  - `POST /v1/enrich`
  - `POST /v1/ingest-pdf`
  - `POST /v1/rag/query`
  - `POST /v1/export`
  - `POST /v1/downloads/save`

## 十、当前插件暴露的工具

插件目录位于：

```text
openclaw-literature-plugin/
```

当前插件暴露：

- `literature_search`
- `literature_enrich`
- `literature_summarize`
- `literature_synthesize`
- `literature_ingest_pdf`
- `literature_ingest_fulltext`
- `literature_rag_query`
- `literature_export`
- `literature_get_run`
- `literature_get_papers`
- `literature_save_download`

本地 OpenClaw 运行时，可使用 `openclaw.config.example.json` 作为受限 agent 配置模板。
Docker 运行时，插件后端地址通过 `.openclaw-docker/openclaw.template.json` 配置。

## 十一、相关项目文档

- `PROJECT.md`：项目完整方案
- `PROCESS.md`：当前实现进度、已完成与未完成内容
- `README.md`：英文版说明
