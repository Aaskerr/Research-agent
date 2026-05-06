此文件考虑弃用，将记录功能迁移到 `PROJECT_NOW.md`中

# 项目实现进度记录

更新时间：2026-04-29

## 当前状态

已基于 `PROJECT.md` 实现一个可运行并继续扩展中的版本。当前版本重点完成：

- 使用 `uv` 创建 Python 虚拟环境。
- 搭建模块化 FastAPI 后端。
- 实现文献检索、去重、排序、摘要、综述和导出基础能力。
- 将 repository 抽象为可切换的内存版与 PostgreSQL 版。
- 增加 PDF/GROBID 解析、全文分块、embedding 入库与 RAG 检索能力。
- 增加基于 LLM structured outputs 的摘要生成链路，并保留启发式回退。
- 扩展 OpenClaw 插件工具面，覆盖全文 ingest 与 RAG 查询。
- 增加测试、运行说明、Docker Compose 示例和 OpenClaw 配置示例。

当前项目不是 git repository，因此未生成 git diff 或提交记录。

## 环境与包管理

已执行：

```powershell
$env:UV_CACHE_DIR='.uv-cache'
uv venv
```

由于默认 uv cache 位于用户 AppData，当前沙箱无权限写入，因此将 cache 改为项目目录内路径。

第一次使用 `.uv-cache` 执行 `uv sync` 时，editable package 构建阶段遇到 Windows 权限问题。后续处理：

- 将 `pyproject.toml` 中 `[tool.uv] package` 设置为 `false`。
- 改用项目内 `.uv-cache2` 作为 cache 目录。
- 成功执行 `uv sync`。

当前推荐开发命令：

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv sync
uv run uvicorn literature_backend.main:app --reload --port 8000
```

## 已实现功能

### 1. [backend] FastAPI 后端与可切换存储层

新增后端包：

```text
literature_backend/
  api/
  schemas/
  services/
  services/clients/
  services/repositories/
  utils/
```

已实现 API：

- `GET /health`
- `POST /v1/search`
- `GET /v1/runs/{run_id}`
- `GET /v1/papers/{paper_id}`
- `POST /v1/summarize`
- `POST /v1/synthesize`
- `POST /v1/export`
- `POST /v1/fulltext/ingest`
- `GET /v1/fulltext/{paper_id}`
- `POST /v1/rag/query`

已实现 repository 抽象：

- `InMemoryRepository`
- `PostgresRepository`

其中 `PostgresRepository` 已支持：

- 自动建表。
- `pgvector` extension 初始化。
- 论文、检索 run、摘要、全文文档、全文 chunk 的持久化。
- 基于 `pgvector` 的 chunk 相似度检索。

### 2. [backend] 文献检索 MVP

已实现 source client：

- `OpenAlexClient`
- `SemanticScholarClient`
- `ArxivClient`
- `DemoClient`

其中 `DemoClient` 默认关闭，只在 `APP_ENABLE_DEMO_SOURCE=true` 时启用，用于离线 smoke test。它明确标记为 demo 数据，避免与真实论文混淆。

检索流程：

```text
SearchRequest
  -> QueryPlanner
  -> 多 source client 并发检索
  -> PaperDeduplicator
  -> PaperRanker
  -> LiteratureRepository
  -> SearchResponse
```

### 3. [backend] 查询规划

`QueryPlanner` 已支持：

- 从 query 中识别年份区间。
- 识别中文“近五年”。
- 抽取关键词。
- 初步推断领域，例如 medicine、computer science。

### 4. [backend] 去重

`PaperDeduplicator` 已支持按以下优先级去重：

```text
DOI > arXiv ID > PMID > normalized title
```

合并时会尽量保留：

- DOI。
- abstract。
- PDF URL。
- citation count。
- source_ids。
- open access 标记。

### 5. [backend] 排序

`PaperRanker` 已实现初始排序公式：

```text
final_score =
  0.40 * semantic_relevance
+ 0.20 * keyword_match
+ 0.15 * citation_score_normalized
+ 0.10 * recency_score
+ 0.10 * venue_or_source_score
+ 0.05 * open_access_bonus
```

当前语义相关性仍是轻量关键词覆盖近似，尚未接入 embedding/reranker。

### 6. [backend] 摘要、综述与 LLM structured outputs

`SummarizerService` 已支持：

- 基于 `StructuredLLMSummaryGenerator` 的结构化摘要生成。
- 在 LLM 不可用或调用失败时自动回退到 `HeuristicSummaryGenerator`。
- 使用 abstract 或已入库全文作为摘要上下文。
- 生成一句话摘要、研究问题、方法、材料、发现、limitations 和 evidence。

已实现 `SynthesisService`：

- 按 method 聚类。
- 输出 markdown 综述。
- 输出基础 research gaps。

### 7. [backend] PDF/GROBID 解析、全文分块、embedding 与 RAG

已新增：

- `FullTextService`
- `TextChunker`
- `EmbeddingService`
- `PypdfExtractor`
- `GrobidClient`
- `RagService`

已支持：

- 通过原始全文内容或 PDF URL 进行全文 ingest。
- 优先走 GROBID，失败时回退到 `pypdf` 解析。
- 对全文进行 chunk 切分。
- 对 chunk 生成 embedding。
- 将全文与 embedding 一并存入 repository。
- 按 `paper_ids` 或 `run_id` 对全文 chunk 做相似度检索。
- 返回基于证据片段拼装的 grounded answer。

### 8. [backend] 导出

`ExportService` 已支持：

- Markdown。
- CSV。
- BibTeX。
- RIS。
- JSON。

导出结果通过 API response 返回 `filename`、`media_type` 和 `content`。

### 9. [plugin] OpenClaw 插件

新增：

```text
openclaw-literature-plugin/
  package.json
  openclaw.plugin.json
  index.ts
  skills/literature-research/SKILL.md
```

已注册工具：

- `literature_search`
- `literature_summarize`
- `literature_synthesize`
- `literature_ingest_fulltext`
- `literature_rag_query`
- `literature_export`

插件默认连接：

```text
http://127.0.0.1:8000
```

当前仓库中的插件代码已对接新增全文与 RAG API，但本轮尚未把修改后的插件重新安装到用户 OpenClaw 目录并复测新工具。

### 10. [plugin] OpenClaw 配置示例

新增：

```text
openclaw.config.example.json
```

该配置示例将文献 Agent 的工具权限限制在 `literature_*` 工具，并显式 deny：

- `exec`
- `process`
- `browser`
- `write`
- `edit`
- `apply_patch`

### 11. [backend] Docker Compose 示例

新增：

```text
docker-compose.yml
```

当前已包含：

- `literature-backend`
- `postgres`（`pgvector/pgvector:pg16`）
- `grobid`

## 验证结果

已成功执行：

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv sync
```

已成功执行单元测试：

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run pytest
```

结果：

```text
7 passed
```

已成功执行 lint：

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run ruff check literature_backend tests
```

结果：

```text
All checks passed!
```

已成功执行应用级 smoke test：

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
$env:APP_ENABLE_DEMO_SOURCE='true'
uv run python -c "from fastapi.testclient import TestClient; from literature_backend.main import app; c=TestClient(app); search=c.post('/v1/search', json={'query':'medical rag','sources':['demo'],'limit':1}); run=search.json(); paper_id=run['results'][0]['paper']['id']; ingest=c.post('/v1/fulltext/ingest', json={'paper_id':paper_id,'content':'Medical RAG systems retrieve guideline evidence and coordinate specialist agents to answer clinical questions with citations. The retrieved passages are chunked and embedded for grounded question answering.'}); rag=c.post('/v1/rag/query', json={'query':'How are clinical questions answered?','paper_ids':[paper_id]}); summary=c.post('/v1/summarize', json={'paper_ids':[paper_id],'prefer_llm':False}); print(search.status_code, ingest.status_code, rag.status_code, summary.status_code)"
```

结果：

```text
200 200 200 200
```

已成功执行 FastAPI health check：

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run python -c "from fastapi.testclient import TestClient; from literature_backend.main import app; c=TestClient(app); r=c.get('/health'); print(r.status_code, r.json())"
```

结果：

```text
200 {'status': 'ok'}
```

已成功执行 demo source API 闭环：

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
$env:APP_ENABLE_DEMO_SOURCE='true'
uv run python -c "from fastapi.testclient import TestClient; from literature_backend.main import app; c=TestClient(app); search=c.post('/v1/search', json={'query':'multi-agent RAG for medical question answering','year_from':2021,'year_to':2026,'sources':['demo'],'limit':5}); data=search.json(); export=c.post('/v1/export', json={'run_id':data['run_id'],'format':'markdown'}); print(search.status_code, len(data['results']), export.status_code, export.json()['filename'])"
```

结果：

```text
200 1 200 literature_export.markdown
```

## 尚未实现的功能

以下功能在 `PROJECT.md` 中规划，但当前仍未实现或未完成生产级闭环：

- Redis + Celery 异步任务。
- Crossref 元数据增强。
- Unpaywall 开放全文查找。
- PubMed / Europe PMC source client。
- Zotero API 同步。
- 定时追踪新论文。
- 多 Agent 拆分。
- TypeScript 插件编译验证。
- Redis 服务与异步编排在 Docker Compose 中的完整落地。
- 修改后的新增插件工具在真实 OpenClaw Gateway 中再次安装与复测。
- 基于真实 PostgreSQL + pgvector + GROBID + 外部 LLM 的端到端联调。

## 已知限制

- 默认配置仍使用 `InMemoryRepository`，如需 PostgreSQL 持久化需要显式设置 `REPOSITORY_BACKEND=postgres` 和 `DATABASE_URL`。
- 当前真实文献 API client 已实现基础调用，但本轮未进行外网真实 API 搜索验证。
- 当前排序使用关键词覆盖近似语义相关性，尚未使用 embedding。
- `RagService` 当前输出为基于检索证据片段拼装的 grounded answer，尚未接入更强的生成式回答器。
- `StructuredLLMSummaryGenerator` 已实现，但本轮未接入真实 LLM endpoint 做在线验证；smoke test 使用的是 `prefer_llm=false` 回退路径。
- GROBID 路径已实现，但本轮未启动真实 GROBID 服务做在线解析验证。
- PostgreSQL/pgvector 路径已通过单元测试覆盖初始化与写入逻辑，但本轮未实际启动数据库做端到端验证。
- 仓库中的 OpenClaw 插件代码已扩展新工具，但修改后的插件尚未重新安装到本机 OpenClaw 并复测。
- 当前 Docker Compose 通过容器内安装 uv 并同步依赖，适合示例和开发，不是生产镜像方案。

## 后续建议

推荐下一步按以下顺序推进：

1. 以真实 PostgreSQL + pgvector + GROBID + LLM endpoint 进行一次完整端到端联调。
2. 增加 Crossref 和 Unpaywall，提升 DOI、出版信息和开放全文链接质量。
3. 增加 PubMed / Europe PMC，增强医学文献覆盖。
4. 将 `RagService` 升级为更强的生成式问答链路，并补充 citation rendering。
5. 在真实 OpenClaw Gateway 中重新安装本轮更新后的插件，并验证新增的 `literature_ingest_fulltext`、`literature_rag_query`。
6. 增加 Zotero 同步和定时追踪新论文能力。

## 2026-04-24 联调更新

今天完成了 OpenClaw 本地插件安装、配置合并、Gateway 启动和实际联调测试。

### 已完成

- 修正 `openclaw-literature-plugin` 的插件 manifest，使其适配当前 OpenClaw 版本。
- 成功安装本地插件到：
  - `C:\Users\admin\.openclaw\extensions\literature`
- 成功合并 OpenClaw 配置，启用：
  - `plugins.entries.literature.enabled = true`
  - `plugins.entries.literature.config.backendUrl = "http://127.0.0.1:8000"`
- 成功启动 `literature_backend` 并验证：
  - `GET /health -> 200`
- 成功启动 OpenClaw Gateway，并在日志中确认：
  - `literature` 插件已被 Gateway 加载
- 成功通过 Gateway 的 `/tools/invoke` 完成：
  - `literature_search`
  - `literature_export`

### 新发现的问题

- OpenClaw 当前上游模型路由不可用，`openclaw agent --local` 返回模型提供方 `503`，因此未完成自然语言 Agent 全链路测试。
- `openclaw gateway call health` 一类 CLI WebSocket RPC 仍受 pairing/scope 审批限制。
- `Semantic Scholar` 在本轮检索中返回了 `429`，但后端已正确将其记录为警告并返回其他数据源结果。

### 新增文档

- `TEST_REPORT.md`：记录本次 OpenClaw 插件安装、配置、服务启动、工具调用测试、问题与结论。

## 2026-04-24 功能扩展更新

今天继续完成了 `PROCESS.md` 原“后续建议”中的 1、4、5、6 项对应实现。

### 本轮新增实现

- [backend] 新增 `PostgresRepository`，支持自动建表、摘要/全文/chunk 持久化和 `pgvector` 相似度检索。
- [backend] 新增 `FullTextService`、`PypdfExtractor`、`GrobidClient`、`TextChunker`，支持 PDF/GROBID 解析与全文分块。
- [backend] 新增 `EmbeddingService` 与 `RagService`，支持全文 embedding 入库和 RAG 检索问答。
- [backend] 新增 `StructuredLLMSummaryGenerator`，并在 `SummarizerService` 中实现 LLM 优先、启发式回退。
- [plugin] 扩展 OpenClaw 插件工具：
  - `literature_ingest_fulltext`
  - `literature_rag_query`
  - `literature_summarize` 新增 `prefer_llm` 参数
- [backend] 更新 `docker-compose.yml`，加入 `postgres` 与 `grobid` 服务示例。
- [backend] 更新 `.env.example`，补充 PostgreSQL、GROBID、embedding、LLM 相关配置项。

### 本轮验证

- `uv sync` 成功。
- `uv run ruff check literature_backend tests` 成功。
- `uv run pytest` 成功，结果为 `7 passed`。
- 基于 FastAPI `TestClient` 的搜索 -> ingest -> rag -> summarize smoke test 成功。

## 2026-04-28 Docker OpenClaw 联调更新

今天开始推进容器化联调，目标是在 `docker-compose.yml` 中加入 OpenClaw Gateway 服务，并基于 `apikey_config.yaml` 自动生成容器内 OpenClaw 配置。

### 本轮已完成

- [plugin] 修正 [openclaw-literature-plugin/index.ts](D:/Project/Researc-agent/openclaw-literature-plugin/index.ts)，改为优先读取 `api.pluginConfig.backendUrl`，以支持容器网络中的 `http://literature-backend:8000`。
- [backend] 更新 [docker-compose.yml](D:/Project/Researc-agent/docker-compose.yml)，加入：
  - `openclaw-gateway` 服务
  - `literature-backend` 的 demo source 启用配置，便于离线联调
- [plugin] 新增容器专用 OpenClaw 配置目录：
  - [openclaw.json](D:/Project/Researc-agent/.openclaw-docker/openclaw.json)
  - [.env](D:/Project/Researc-agent/.openclaw-docker/.env)
- [plugin] 基于 [apikey_config.yaml](D:/Project/Researc-agent/apikey_config.yaml) 推断并写入了 OpenAI-compatible provider 配置：
  - `baseUrl = https://www.packyapi.com/v1`
  - `apiKey = ${PACKY_API_KEY}`
  - 默认模型键 `packyapi/gpt-4.1-mini`
- [backend] 执行 `docker compose config` 成功，说明 Compose 语法、volume 挂载和环境变量展开均通过解析。

### 本轮未完成

- 未能实际执行 `docker compose up -d`。
- 因此未能启动以下容器：
  - `postgres`
  - `grobid`
  - `literature-backend`
  - `openclaw-gateway`
- 未能完成 Gateway `/tools/invoke` 的容器内联调复测。

### 中断原因

- 按权限规则，启动 Compose 需要提权，因为涉及：
  - 拉取 Docker 镜像
  - 写入 Docker 本地状态
  - 容器内联网安装 OpenClaw plugin 依赖
- 本轮提权请求被自动审批链路拒绝，具体错误为：

```text
503 Service Unavailable: 分组 codex 下模型 codex-auto-review 无可用渠道（distributor）
```

- 这是外部审批/模型路由问题，不是仓库代码或 Compose 配置本身的报错。

### 当前结论

- Docker 化 OpenClaw 配置已完成到“可解析、可启动命令已准备好”的状态。
- 当前阻塞点是提权审批链路不可用，而不是 `docker-compose.yml`、plugin 或 backend 配置错误。

## 2026-04-28 Docker OpenClaw 联调重试更新

在权限开放后，已继续执行真实的 Docker 联调，并完成到比上一轮更深入的验证。

### 本轮已完成

- [backend] 成功执行 `docker compose up -d`，并拉起：
  - `postgres`
  - `grobid`
  - `literature-backend`
  - `openclaw-gateway`
- [backend] 修正了 `literature-backend` 容器中的 `uv` 环境路径问题：
  - 改为 `UV_PROJECT_ENVIRONMENT=/tmp/literature-venv`
  - 避免了 Windows 挂载目录下 `/app/.venv` 的 I/O 错误
- [plugin] 修正了 `openclaw-gateway` 的 Node 版本要求：
  - 从 `node:20-bookworm-slim` 升级到 `node:22-bookworm-slim`
- [plugin] 新增 [Dockerfile.openclaw](D:/Project/Researc-agent/Dockerfile.openclaw)，将 `openclaw` CLI 固化进镜像，避免每次容器启动都重新全局安装
- [plugin] 将 plugin 入口从 `index.ts` 切换为预生成的 [dist/index.js](D:/Project/Researc-agent/openclaw-literature-plugin/dist/index.js)，减少 TypeScript 直读加载变量
- [plugin] 去除了不必要的 `devDependency typescript`，降低插件安装阶段的不确定性
- [plugin] 发现并绕过了 OpenClaw 对 `world-writable path` 的拦截：
  - 不再让 Gateway 直接从 `/workspace/openclaw-literature-plugin` 加载插件
  - 改为在容器启动时将 plugin 复制到 `/root/.openclaw/extensions/literature`
  - 递归收紧权限后执行 `openclaw plugins registry --refresh`
- [plugin] 通过 `openclaw plugins list` 确认：
  - `literature` 插件已进入 registry
  - 状态为 `enabled`
  - source 为 `global:literature/dist/index.js`

### 本轮验证结果

- [backend] `GET http://127.0.0.1:8000/health` 返回 `200`
- [backend] `POST /v1/search` 使用 `demo` source 返回 `1` 条结果
- [backend] `POST /v1/fulltext/ingest` 返回 `200`
- [backend] `POST /v1/rag/query` 返回 `200`
- [backend] `GET /v1/fulltext/{paper_id}` 返回 `200`
- [backend] PostgreSQL 中已确认存在并写入：
  - `papers`
  - `runs`
  - `fulltext_documents`
  - `paper_chunks`
- [backend] `GET http://127.0.0.1:8070` 返回 `200`，说明 `grobid` 容器已启动

### 当前仍未打通的部分

- [plugin] 虽然 `openclaw-gateway` 容器保持 `Up`，且日志显示：
  - `Plugin registry refreshed: 68/116 enabled plugins indexed.`
  - `discovered non-bundled plugins may auto-load: literature (/root/.openclaw/extensions/literature/dist/index.js)`
- 但 Gateway 仍未真正对 `ws://127.0.0.1:18789` 开始监听：
  - 宿主机访问 `http://127.0.0.1:18789/` 返回 `502`
  - 容器内执行 `openclaw gateway probe` 返回：

```text
Connect: failed - connect ECONNREFUSED 127.0.0.1:18789
```

### 本轮结论

- Docker 栈中的 backend、PostgreSQL、GROBID 已成功启动并完成了真实 API 联调。
- OpenClaw plugin 已被容器内 registry 识别并显示为 `enabled`。
- 当前剩余阻塞点已经收敛为：
  - `openclaw gateway run` 进入 `starting...` 后未真正打开 WebSocket 监听端口
  - 现有日志未继续给出明确 fatal error
- 这说明问题已不在 Docker 权限、镜像拉取、Node 版本、plugin world-writable 路径或 backend 连通性上，而是在当前 OpenClaw Gateway 启动阶段本身。

## 2026-04-29 旧容器清理与二层启动复测更新

今天基于新的项目目录 `D:\Project\Research-agent` 完成了一次完整的旧容器清理、重新拉起和二层启动复测。

### 本轮已完成

- [backend] 清理了旧项目名 `researc-agent` 下残留的容器与网络，避免继续挂载已废弃的旧路径 `D:\Project\Researc-agent`。
- [backend] 从新的项目目录重新执行 `docker compose up -d --build`，确认：
  - `postgres`
  - `grobid`
  - `literature-backend`
  - `openclaw-gateway`
    均能被新 compose 项目 `research-agent` 正确创建。
- [backend] 确认旧的 `literature-backend` 退出根因确为旧挂载目录中缺失 `pyproject.toml`。
- [plugin] 修正 [.openclaw-docker/openclaw.json](D:/Project/Research-agent/.openclaw-docker/openclaw.json) 中 provider schema：
  - `openai-response` -> `openai-responses`
- [plugin] 在 [docker-compose.yml](D:/Project/Research-agent/docker-compose.yml) 中为 `openclaw-gateway` 增加启动前锁清理：
  - 自动删除 `plugin-runtime-deps` 下遗留的 `.openclaw-runtime-mirror.lock`
- [plugin] 在 [.openclaw-docker/openclaw.json](D:/Project/Research-agent/.openclaw-docker/openclaw.json) 中增加：
  - `plugins.allow = ["literature"]`
- [plugin] 通过 `openclaw doctor --fix` 自动补齐并修复：
  - `~/.openclaw/agents/literature/sessions`
  - `~/.openclaw` 与 `openclaw.json` 的权限收紧
- [plugin] 修正 [Dockerfile.openclaw](D:/Project/Research-agent/Dockerfile.openclaw)，在镜像构建阶段执行：
  - `npm install --omit=dev`
    以安装插件依赖，解决 `@sinclair/typebox` 缺失导致的 `literature` 插件加载失败。

### 本轮关键发现

- 旧容器退出的直接原因仍是“旧目录挂载”，不是新仓库代码本身：
  - 旧 `literature-backend` 日志报错 `No pyproject.toml found`
  - 旧 `openclaw-gateway` 日志报错 `Cannot find module '/root/.openclaw/render-config.mjs'`
- 新目录下重新启动后，`openclaw-gateway` 的阻塞点分成了三层，已逐步排除：
  1. provider schema 配置错误
  2. `.openclaw-runtime-mirror.lock` 旧锁与新容器 `PID 42` 复用导致的假死
  3. `literature` 插件缺少 `@sinclair/typebox` 运行时依赖

### 本轮验证结果

- [backend] `docker compose ps -a` 显示四个容器均保持 `Up`
- [backend] `GET http://127.0.0.1:8000/health` 返回：

```text
200 {"status":"ok"}
```

- [plugin] 宿主机访问 `http://127.0.0.1:18789/` 返回：

```text
200
```

- [plugin] `openclaw plugins list` 中 `literature` 状态为：

```text
enabled
```

- [plugin] `openclaw-gateway` 日志已推进到：

```text
[gateway] http server listening (1 plugin: literature; 41.5s)
```

这说明“OpenClaw 容器启动后立即退出”的问题已经解决，且 `literature` 插件已被加载。

### 当前仍未完全打通的部分

- [plugin] Gateway 日志尚未出现最终的 `[gateway] ready`
- [plugin] `openclaw gateway probe` 仍返回超时，WebSocket 可达性未完全确认
- [plugin] 从同一 Docker 网络中的其他容器访问 `http://openclaw-gateway:18789` 仍存在 `timeout`，说明容器内网络访问稳定性仍需进一步排查
- [plugin] 当前更接近“HTTP 控制台已可访问、插件已加载、但后续 sidecars/channels/ready 阶段尚未完全稳定”的状态

### 本轮新增文档

- 新增测试报告目录：
  - `TEST_REPORTS/`
- 本轮详细记录见对应时间戳测试报告文件

## 2026-04-29 最小闭环排查脚本与复测更新

今天围绕“OpenClaw 容器日志已出现 `ready`，但实际调用仍异常”的问题，补充了一套可重复执行的最小闭环排查脚本，并完成了实际复测。

### 本轮已完成

- [plugin] 新增最小闭环排查脚本：
  - [openclaw_minimal_diagnose.ps1](D:/Project/Research-agent/scripts/openclaw_minimal_diagnose.ps1)
- [plugin] 该脚本覆盖以下最小链路检查：
  - `docker compose ps -a`
  - Gateway 容器内访问 `127.0.0.1:18789/health`
  - Gateway 容器内访问 `127.0.0.1:18789/ready`
  - 宿主机访问 `http://127.0.0.1:18789/`
  - Gateway 容器访问 `http://literature-backend:8000/health`
  - `openclaw plugins list` 中 `literature` 是否启用
  - `POST /tools/invoke`
  - `literature-backend` 与 `openclaw-gateway` 的尾部日志

### 本轮验证结果

- [backend] `research-agent-*` 四个容器均保持 `Up`
- [backend] Gateway 容器内访问 backend health 成功：

```text
200
{"status":"ok"}
```

- [plugin] `literature` 插件仍为：

```text
enabled
```

- [plugin] 但以下 Gateway HTTP 路径均超时：

  - 容器内 `http://127.0.0.1:18789/health`
  - 容器内 `http://127.0.0.1:18789/ready`
  - 宿主机 `http://127.0.0.1:18789/`
  - 宿主机 `POST /tools/invoke`
- [backend] 尽管 `POST /tools/invoke literature_search` 在客户端侧超时，`literature-backend` 日志中已经出现：

```text
POST /v1/search HTTP/1.1" 200 OK
```

这说明请求链路已至少走到：

```text
Gateway HTTP
  -> literature plugin
  -> literature_backend /v1/search
  -> backend 成功返回 200
```

### 本轮关键结论

- 当前问题已经不再是：
  - plugin 未加载
  - Gateway 无法连到 backend
  - backend 检索失败
- 当前更像是：
  - Gateway 的 HTTP 响应路径或请求处理线程在工具调用返回阶段发生阻塞
  - 或 Gateway 的 HTTP 服务整体存在“ready 后仍不稳定”的问题

### 本轮新增文档

- [2026-04-29_11-42-15.md](D:/Project/Research-agent/TEST_REPORTS/2026-04-29_11-42-15.md)

## 2026-04-29 官方 Docker 文档对齐与 OpenClaw 容器配置重构

今天按 OpenClaw 官方 Docker 文档重新核对了容器配置，并将 Docker 方案从“自行安装 openclaw CLI”调整为“基于官方镜像派生”。

官方文档参考：

- https://docs.openclaw.ai/zh-CN/install/docker

### 本轮已完成

- [plugin] 更新 [Dockerfile.openclaw](D:/Project/Research-agent/Dockerfile.openclaw)，改为基于官方镜像：
  - `ghcr.io/openclaw/openclaw:2026.4.26-slim@sha256:2e32f4f2e4f653f12d5dc6e5c93cc71e60f49d1dfaf061b18e53c3e61a38fb48`
- [plugin] 将 OpenClaw 配置目录统一改为官方镜像的默认路径：
  - `/home/node/.openclaw`
- [plugin] 修正 `openclaw-gateway` 的启动脚本：
  - 启动前修正 `.openclaw-docker` 挂载目录权限。
  - 显式设置 `HOME=/home/node`、`USER=node`、`OPENCLAW_STATE_DIR`、`OPENCLAW_CONFIG_PATH`。
  - 使用 `setpriv` 降权到 uid/gid 1000 运行 OpenClaw，避免 `runuser` 作为 PID 1 导致进程回收异常。
  - 增加 `init: true`，由 Docker init 负责回收子进程。
- [plugin] 将 OpenClaw 运行时缓存目录从 Windows bind mount 拆到 Docker named volume：
  - `openclaw-plugin-runtime-deps`
  - `openclaw-plugins`
  - `openclaw-tasks`
- [plugin] 新增 `openclaw-cli` profile service，并使用 `network_mode: service:openclaw-gateway`，与官方 Docker CLI 访问方式保持一致。
- [plugin] 调整 `.openclaw-docker/render-config.mjs` 与 `.openclaw-docker/openclaw.template.json`，保持容器内路径和 provider/plugin 配置一致。
- [backend] 新增 [Dockerfile.backend](D:/Project/Research-agent/Dockerfile.backend)，改为基于带 `uv` 的 Python 镜像构建 backend，并把 uv cache 与虚拟环境放入 Docker volume：
  - `backend-uv-cache`
  - `backend-venv`
- [backend] 更新 [docker-compose.yml](D:/Project/Research-agent/docker-compose.yml)，使 backend 不再在每次启动时通过 `pip install uv` 临时安装 uv。
- [docs] 更新 [README.md](D:/Project/Research-agent/README.md) 与 [README-cn.md](D:/Project/Research-agent/README-cn.md)，补充官方 Docker 镜像、挂载路径、named volume、首次 sidecar 安装耗时、健康检查和密钥安全注意事项。

### 本轮验证结果

- `docker compose config --quiet` 通过。
- `Dockerfile.openclaw` 构建通过，且确认官方镜像默认：
  - 用户：`node`
  - workdir：`/app`
  - 默认命令：`node openclaw.mjs gateway --allow-unconfigured`
  - 内置 healthcheck 访问：`/healthz`
- `openclaw-gateway` 能成功进入：

```text
[gateway] http server listening (1 plugin: literature; ...)
```

- `openclaw-gateway` 进程不再由 `runuser` 托管，已改为通过 `setpriv` 降权运行。
- `openclaw-plugin-runtime-deps` 已改为 Docker named volume，避免把大量 runtime `node_modules` 写入 Windows bind mount。
- `openclaw` 配置校验在容器内以 node 用户执行通过：

```text
Config valid: ~/.openclaw/openclaw.json
```

### 本轮仍未打通

- [backend] 新的 `Dockerfile.backend` 依赖镜像 `ghcr.io/astral-sh/uv:python3.13-bookworm-slim` 首次拉取时遇到网络中断：

```text
short read: expected ... unexpected EOF
```

随后重试 `docker compose build literature-backend` 成功，`literature-backend` 已用新镜像拉起并通过 health check。

- [plugin] OpenClaw Gateway 在 runtime named volume 预热后曾成功进入：

```text
[gateway] ready
```

并且 `/healthz` 与 `/readyz` 均返回 200，`openclaw-cli gateway status` 显示 `Connectivity probe: ok`，`openclaw-cli plugins list` 显示 `literature` 为 `enabled`。

但在后续重新拉起 backend 时，Compose 触发了 gateway 重新创建；这一次 gateway 再次停在：

```text
[gateway] starting channels and sidecars...
```

并在 8 分钟内未重新进入 `ready`。因此当前结论是 OpenClaw 官方 gateway 的 embedded/codex sidecar ready 阶段仍存在启动不稳定性。

- [plugin] 因 gateway 最终状态不稳定，本轮未完成 Docker 内 `literature_search` 经 OpenClaw `/tools/invoke` 的完整工具调用复测。

### 当前结论

- 官方 Docker 镜像的路径、用户、配置挂载和 CLI 网络模式已经对齐。
- 旧的 `/root/.openclaw`、`runuser` PID 1、Windows bind mount 大量 runtime 依赖缓存等问题已经处理。
- 当前剩余阻塞主要集中在 OpenClaw 官方镜像的 embedded/codex sidecar ready 阶段：
  - runtime 依赖预热后，gateway 可以进入 ready。
  - 但重建后仍可能再次卡在 `starting channels and sidecars...`。
  - 需要继续确认是否与 OpenClaw sidecar、设备 token、healthcheck 或容器内 sandbox 运行环境相关。

### 本轮新增文档

- [2026-04-29_16-37-48.md](D:/Project/Research-agent/TEST_REPORTS/2026-04-29_16-37-48.md)

## 2026-04-29 OpenClaw 2026.4.23 镜像联调复测

用户将 [Dockerfile.openclaw](D:/Project/Research-agent/Dockerfile.openclaw) 中的官方 OpenClaw 镜像 digest 切换为 2026 年 4 月 23 日版本后，本轮基于该改动重新进行了 Docker 联调。

### 本轮已完成

- [plugin] 新增 [`.dockerignore`](D:/Project/Research-agent/.dockerignore)，避免 Docker build context 打包 `.venv`、uv cache、pytest cache、日志、历史测试报告和本地密钥配置等无关内容。
- [plugin] 将 [docker-compose.yml](D:/Project/Research-agent/docker-compose.yml) 中 OpenClaw 本地镜像标签调整为 `research-agent-openclaw-gateway:2026.4.23-slim`，与当前测试基础镜像版本保持一致。
- [plugin] 移除 OpenClaw 启动脚本中的 `openclaw.mjs plugins registry --refresh`，因为 OpenClaw 2026.4.23 CLI 不支持该子命令，原配置会导致容器以 `error: unknown command 'registry'` 直接退出。
- [backend] 复测确认 `literature-backend` 容器正常启动并通过 health check，`GET /health` 返回 `{"status":"ok"}`。
- [plugin] 复测确认 `openclaw-cli plugins list` 能识别并加载本地 literature 插件：

```text
@local/openclaw-literature
ID: literature
Status: loaded
Source: global:literature/dist/index.js
Version: 0.1.0
```

### 本轮复现的阻塞

兼容性调整后，`openclaw-gateway` 容器不再立刻退出，并在日志中进入：

```text
[gateway] ready (1 plugin: literature; 57.4s)
[heartbeat] started
[gateway] starting channels and sidecars...
```

随后 gateway 停留在：

```text
[gateway] starting channels and sidecars...
```

Compose 状态显示：

```text
openclaw-gateway: Up, health: starting
```

`openclaw-cli gateway status` 显示：

```text
Connectivity probe: failed
Probe target: ws://127.0.0.1:18789
timeout
```

容器内部访问 `http://127.0.0.1:18789/healthz` 也在 30 秒内超时。

这与此前的 OpenClaw Gateway 在 ready 后 channels/sidecars 阶段连接不可用的问题属于同类现象。按照用户要求，本轮在确认复现后停止继续修复。

### 额外观察

宿主机 `18789` 端口存在 `wslrelay.exe` 监听，因此从宿主机直接请求 `http://127.0.0.1:18789/healthz` 可能命中非当前 Docker 容器中的旧 OpenClaw 实例。本轮最终以容器日志、Compose 状态、`openclaw-cli` 在 `network_mode: service:openclaw-gateway` 下的 probe，以及容器内部 health 请求结果作为判断依据。

### 本轮新增文档

- [2026-04-29_19-39-04.md](D:/Project/Research-agent/TEST_REPORTS/2026-04-29_19-39-04.md)

## 2026-05-02 `PROJECT.md` 对齐补完更新

今天根据 [NOW.md](D:/Project/Research-agent/NOW.md) 中的缺口清单，继续补完了原“未实现部分”的 1 到 5 项，并同步纠正了一批已经实现但 API 命名与 [PROJECT.md](D:/Project/Research-agent/PROJECT.md) 不一致的地方。

### 本轮已完成

- [backend] 新增与 `PROJECT.md` 对齐的 API：
  - `POST /v1/plan`
  - `POST /v1/enrich`
  - `POST /v1/ingest-pdf`
- [plugin] 新增与后端对应的 OpenClaw 工具：
  - `literature_plan`
  - `literature_enrich`
  - `literature_ingest_pdf`
- [backend] 新增 metadata / source client：
  - `CrossrefClient`
  - `PubMedClient`
  - `EuropePmcClient`
  - `UnpaywallClient`
  - `ZoteroClient`
- [backend] 新增 `EnrichmentService`，支持用 Crossref / PubMed / Europe PMC / Unpaywall 对已检索论文做元数据增强。
- [backend] `ExportService` 新增 `zotero_json` 导出格式。
- [backend] 新增项目级文献库 API：
  - `POST /v1/projects`
  - `GET /v1/projects/{project_id}`
  - `POST /v1/projects/{project_id}/papers`
  - `GET /v1/projects/{project_id}/papers`
  - `POST /v1/projects/{project_id}/members`
- [backend] 新增追踪与调度 API：
  - `POST /v1/tracking`
  - `GET /v1/tracking/{subscription_id}`
  - `POST /v1/tracking/{subscription_id}/run`
- [backend] 新增 Celery / Redis 基础接线：
  - [celery_app.py](D:/Project/Research-agent/literature_backend/celery_app.py)
  - [tasks.py](D:/Project/Research-agent/literature_backend/tasks.py)
- [backend] 扩展 repository 抽象与两套存储实现，新增持久化对象：
  - `projects`
  - `tracking_subscriptions`
- [backend] 更新 [docker-compose.yml](D:/Project/Research-agent/docker-compose.yml)，加入：
  - `redis`
  - `celery-worker`
  - `celery-beat`
- [plugin] 更新 [openclaw.config.example.json](D:/Project/Research-agent/openclaw.config.example.json)，增加多 agent 示例：
  - `literature`
  - `literature-planner`
  - `paper-searcher`
  - `paper-reader`
  - `synthesis-writer`

### 本轮验证

- `uv sync` 成功。
- `uv run ruff check literature_backend tests` 成功。
- `uv run pytest` 成功，结果为：

```text
13 passed
```

- 基于 FastAPI `TestClient` 的 smoke test 已验证以下端点返回 `200`：
  - `/v1/plan`
  - `/v1/search`
  - `/v1/enrich`
  - `/v1/projects`
  - `/v1/projects/{id}/papers`
  - `/v1/tracking`
  - `/v1/tracking/{id}/run`
  - `/v1/ingest-pdf`

### 当前仍未完成或仍需验证

- [plugin] OpenClaw Docker Gateway 的 sidecars / channels 阶段不稳定问题仍然存在，本轮没有继续修复这一块。
- [backend] Crossref / PubMed / Europe PMC / Unpaywall / Zotero 的真实外网回归测试仍不足。
- [backend] `redis + celery-worker + celery-beat` 已接入代码和 Compose，但本轮没有做容器级联调。
- [backend] 团队协作与权限控制当前是“最小实现”：
  - 有 project、member、role、paper library
  - 但还没有接入真实认证系统

### 本轮文档更新

- [NOW.md](D:/Project/Research-agent/NOW.md)

## 2026-05-02 后端真实学术 API 复测

今天仅针对 [literature_backend](D:/Project/Research-agent/literature_backend) 做了一轮真实学术 API 测试，查询主题为 `large language models in healthcare`。

### 本轮已完成

- [backend] 通过 `FastAPI TestClient` 调用并验证：
  - `POST /v1/plan`
  - `POST /v1/search`
  - `POST /v1/enrich`
  - `POST /v1/export`
  - `POST /v1/summarize`
- [backend] 实际访问的学术数据源包括：
  - OpenAlex
  - Semantic Scholar
  - arXiv
  - Crossref
  - PubMed
  - Europe PMC
- [backend] 搜索结果成功返回 5 篇 LLM 领域相关论文。
- [backend] 对命中的首篇论文成功执行 enrich，并补全了 `pmid`、`source_ids`、`source` 等元数据。
- [backend] 成功导出 BibTeX。
- [backend] 成功生成前两篇论文的 heuristic summary。

### 本轮观察到的问题

- [backend] Semantic Scholar 返回了 `429 Too Many Requests`，但后端能够容忍该错误并继续返回其他数据源的有效结果。

### 本轮新增文档

- [TESTS/2026-05-02_14-15-00.md](D:/Project/Research-agent/TESTS/2026-05-02_14-15-00.md)
