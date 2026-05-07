# Research Agent 使用说明

这是一个基于 OpenClaw 的智能文献检索 Agent 项目。

当前仓库已经不只是最初的 MVP 骨架，而是包含了以下核心能力：

- 模块化 FastAPI 后端
- 文献检索、规划、去重、排序
- 元数据增强
- 摘要、综述、导出
- 全文 ingest、embedding、RAG
- OpenClaw 插件与 `literature_*` 工具
- PostgreSQL、GROBID、Redis、Celery、Docker Compose 基础接线

## 一、如何启动当前项目

目前有三种实际可用的启动方式：

1. 只启动后端
2. 启动“本机后端 + 本机 OpenClaw”
3. 启动 Docker 全栈：backend、PostgreSQL、GROBID、Redis、Celery、OpenClaw

如果你现在主要想开发或测试后端 API，建议先用方式 1。
如果你想验证 OpenClaw 工具调用，再使用方式 2 或方式 3。

## 二、方式 1：只启动后端

### 1. 创建或刷新本地 Python 环境

本项目使用 `uv`，不是 Conda。

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv venv
uv sync
```

如果 `.uv-cache2` 已经存在，可以直接复用。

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

## 三、方式 2：本机 OpenClaw + 本机后端

如果你想在本机直接运行 OpenClaw，而不是放到 Docker 里，可以用这个方式。

### 1. 先启动后端

直接使用“方式 1”中的命令。

### 2. 安装 OpenClaw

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

### 3. 初始化本地 Gateway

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

### 4. 安装本仓库的插件

在仓库根目录执行：

```powershell
openclaw plugins install .\openclaw-literature-plugin
```

重启 Gateway：

```powershell
openclaw gateway restart
```

如果你是在前台运行 Gateway：

```powershell
openclaw gateway
```

### 5. 配置 OpenClaw 指向本地后端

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

### 6. 分别启动两边

终端 1：后端

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --host 127.0.0.1 --port 8000
```

终端 2：OpenClaw Gateway

```powershell
openclaw gateway
```

终端 3：Dashboard

```powershell
openclaw dashboard
```

### 7. 验证工具连接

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

注意：

- 本机非 Docker 路径更容易隔离问题，适合先验证 backend 和 plugin 是否连通。
- 如果你只想确认后端逻辑，请先直接调用 HTTP API，不要一开始就把问题扩大到 OpenClaw。

## 四、方式 3：启动 Docker 全栈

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
PACKY_API_KEY=你的-packy-api-key
OPENCLAW_GATEWAY_TOKEN=你的-gateway-token
"@ | Out-File -FilePath ".openclaw-docker/.env" -Encoding utf8
```

**第二步**：创建配置渲染脚本：

```powershell
@'
import fs from "node:fs";

const templatePath = "/home/node/.openclaw/openclaw.template.json";
const outputPath = "/home/node/.openclaw/openclaw.json";
let content = fs.readFileSync(templatePath, "utf8");

for (const key of ["PACKY_API_KEY", "OPENCLAW_GATEWAY_TOKEN"]) {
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
- `models.providers.packyapi.apiKey` 的值改为 `"${PACKY_API_KEY}"`
- gateway auth token 的值改为 `"${OPENCLAW_GATEWAY_TOKEN}"`
- 插件 `backendUrl` 从 `http://127.0.0.1:8000` 改为 `http://literature-backend:8000`

以上三个文件准备好后即可启动。`.openclaw-docker/` 下的其他所有内容（如 `openclaw.json`、`agents/`、`workspace/`、`extensions/` 等）都是首次运行时由 OpenClaw 自动生成的。

### 1. 启动前先配置密钥

确认 `.openclaw-docker/.env` 中至少有：

```dotenv
PACKY_API_KEY=...
OPENCLAW_GATEWAY_TOKEN=...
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

## 五、通用注意事项

- 使用 `uv`，不要使用 Conda。
- 在 Windows 上建议优先使用项目内本地缓存目录，例如 `.uv-cache2`。
- 如果你只想先验证后端逻辑，设置 `APP_ENABLE_DEMO_SOURCE='true'`，并让搜索请求使用 `"sources":["demo"]`。
- `POST /v1/fulltext/ingest` 和 `POST /v1/ingest-pdf` 会同时保留：
  - `/v1/ingest-pdf` 是为了与 `PROJECT.md` 对齐
  - `/v1/fulltext/ingest` 更适合直接传原文或自定义 PDF URL
- Docker 栈现在包含 Redis 和 Celery，但当前最稳定的仍然是 backend API 本身。
- OpenClaw Docker 首次启动可能会在 sidecar/runtime 初始化阶段耗时较久。
- 当前已知问题是：即使 backend 正常，OpenClaw Gateway 仍有可能在 `starting channels and sidecars...` 阶段不稳定。
- 如果拉取 `ghcr.io/astral-sh/uv:python3.13-bookworm-slim` 或 OpenClaw 基础镜像时出现 `unexpected EOF` 或超时，通常是网络问题，等待稳定后重试即可。

## 六、快速核对清单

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
  - `POST /v1/export`
  - `POST /v1/downloads/save`

## 七、当前插件暴露的工具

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

## 八、相关项目文档

- `PROJECT.md`：项目完整方案
- `PROCESS.md`：当前实现进度、已完成与未完成内容
- `README.md`：英文版说明
