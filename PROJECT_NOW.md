# PROJECT_NOW — 项目现状总结

## 项目概述

**Research Agent** 是一个基于 OpenClaw 的文献研究智能体（MVP），由两部分组成：
- **literature_backend**（Python/FastAPI）：核心业务逻辑与服务
- **openclaw-literature-plugin**（TypeScript/Node.js）：薄插件层，作为 OpenClaw 工具适配器

项目使用 `uv` 进行 Python 环境和包管理，支持三种运行模式：纯后端、本地 OpenClaw + 后端、Docker 全栈。

---

## 整体架构

```
用户/LLM Agent (OpenClaw)
        │
        ▼
openclaw-literature-plugin  ──HTTP──▶  literature_backend (FastAPI :8000)
  (工具注册 + HTTP 转发)                ├── api/        (路由层)
                                        ├── services/   (业务逻辑层)
                                        ├── schemas/    (Pydantic 数据模型)
                                        ├── repositories/ (存储层)
                                        └── celery_app  (异步任务调度)
                                              │
                                              ▼
                                    PostgreSQL / Redis / GROBID
```

---

## literature_backend 框架与功能

### 技术栈
- **Web 框架**: FastAPI + Uvicorn
- **异步任务**: Celery + Redis
- **包管理**: uv (pyproject.toml)
- **存储**: 内存仓库（MVP 默认）/ PostgreSQL + pgvector（生产）
- **环境配置**: `config.py` 中 `Settings` dataclass，统一读取环境变量
- **依赖注入**: `dependencies.py` 工厂模式 + `@lru_cache` 单例

### API 路由（13 个模块，前缀 `/v1`）

| 路由文件 | 端点 | 功能 |
|---|---|---|
| `routes_search` | `POST /v1/search`, `GET /v1/runs/{run_id}` | 多源学术论文检索与排名 |
| `routes_enrich` | `POST /v1/enrich` | 通过 Crossref/PubMed/Europe PMC/Unpaywall 补充元数据 |
| `routes_papers` | `GET /v1/papers/{paper_id}`, `POST /v1/summarize` | 单篇论文查询、批量摘要 |
| `routes_synthesis` | `POST /v1/synthesize` | 从选中论文生成结构化文献综述 |
| `routes_export` | `POST /v1/export` | 将论文导出为 Markdown/CSV/BibTeX/RIS/JSON/Zotero JSON，支持 `save_download` 直接落盘返回下载链接 |
| `routes_fulltext` | `POST /v1/fulltext/ingest`, `POST /v1/ingest-pdf`, `GET /v1/fulltext/{paper_id}` | PDF 全文摄入、分块、嵌入存储 |
| `routes_rag` | `POST /v1/rag/query` | 基于已摄入全文的 RAG 问答 |
| `routes_projects` | `POST/GET /v1/projects/*` | 论文项目管理（创建、添加论文、成员管理） |
| `routes_tracking` | `POST/GET/POST /v1/tracking/*` | 文献追踪订阅（定期自动检索新论文） |
| `routes_zotero` | `POST /v1/zotero/sync` | Zotero 文献库同步 |
| `routes_downloads` | `POST /v1/downloads/save`, `GET /v1/downloads/{filename}` | 通用文件托管：Agent 产生的任意文本落地为可下载文件 |
| `routes_plan` | `POST /v1/plan` | 将自然语言请求转化为结构化检索计划（后端保留，插件不再注册） |
| `main.py` | `GET /health` | 健康检查 |

### 服务层（核心业务逻辑）

| 服务 | 功能 |
|---|---|
| `SearchService` | 多源并行搜索 → 去重 → 排名，结果持久化 |
| `PlanningService` | 解析用户请求，生成检索计划 |
| `EnrichmentService` | 用外部 API 补充论文 DOI/PMID/引用/OA 等元数据 |
| `SummarizerService` | 论文结构化摘要（启发式 / LLM，含研究问题、方法、发现等字段） |
| `SynthesisService` | 按方法/主题/年份聚类生成文献综述 |
| `ExportService` | 多格式导出（Markdown/CSV/BibTeX/RIS/JSON/Zotero JSON） |
| `FullTextService` | PDF 获取与解析（GROBID/pypdf）、文本分块、嵌入生成与存储 |
| `RagService` | 基于全文块的检索增强生成问答 |
| `ProjectService` | 论文集合的 CRUD 管理 |
| `TrackingService` | 创建/管理文献追踪订阅，定时执行（Celery Beat，每 30 分钟） |
| `ZoteroSyncService` | Zotero 库同步（API Key 认证） |
| `DownloadService` | 通用文件托管：安全校验文件名、写入 `downloads/` 目录、MIME 类型推断、文件下载 |

### 外部源客户端（`services/clients/`，统一抽象基类 `LiteratureClient`）
- **OpenAlex** — 开放学术数据库
- **Semantic Scholar** — 语义学术搜索引擎
- **arXiv** — 预印本平台
- **Crossref** — DOI 元数据
- **PubMed** / **Europe PMC** — 生物医学文献
- **Unpaywall** — 开放获取 PDF 查找
- **Zotero** — 文献管理器 API
- **Demo** — 确定性测试源（`APP_ENABLE_DEMO_SOURCE=true` 启用）

### 存储层（`services/repositories/`）
- `InMemoryRepository`: 内存字典存储（MVP 默认，开发调试用）
- `PostgresRepository`: PostgreSQL + pgvector（生产环境，`REPOSITORY_BACKEND=postgres`）

### 异步任务（Celery）
- `run_tracking_subscription`: 执行单次追踪订阅检索
- `scan_tracking_subscriptions`: 定时扫描到期订阅（`crontab(minute="*/30")`）

---

## openclaw-literature-plugin 框架与功能

### 技术栈
- **运行时**: Node.js / TypeScript
- **SDK**: OpenClaw Plugin SDK (`openclaw/plugin-sdk/plugin-entry`)
- **参数校验**: `@sinclair/typebox`

### 插件结构
```
openclaw-literature-plugin/
├── index.ts                  # 插件入口，注册 11 个 literature_* 工具
├── openclaw.plugin.json      # 插件声明 + configSchema
├── package.json              # 依赖与兼容性声明
└── skills/
    └── literature-research/
        └── SKILL.md          # 文献研究技能工作流
```

### 注册的工具（11 个）

| 工具名 | 后端端点 | 功能 |
|---|---|---|
| `literature_search` | `POST /v1/search` | 多源论文检索 |
| `literature_enrich` | `POST /v1/enrich` | 补充论文元数据 |
| `literature_ingest_pdf` | `POST /v1/ingest-pdf` | 通过论文 ID 获取并摄入 OA PDF |
| `literature_ingest_fulltext` | `POST /v1/fulltext/ingest` | 直接摄入全文文本或指定 PDF URL |
| `literature_rag_query` | `POST /v1/rag/query` | 基于全文块的 RAG 问答 |
| `literature_summarize` | `POST /v1/summarize` | 结构化论文摘要（仅启发式；LLM 摘要由 Agent 自行完成） |
| `literature_synthesize` | `POST /v1/synthesize` | 文献综述生成 |
| `literature_export` | `POST /v1/export` | 严格格式导出（BibTeX/RIS/Zotero JSON）；支持 `save_download` 直接落盘 |
| `literature_get_run` | `GET /v1/runs/{run_id}` | 获取历史检索结果原始 JSON，供 Agent 自行格式化 |
| `literature_get_papers` | `GET /v1/papers/{paper_id}` | 按 ID 获取论文原始数据 |
| `literature_save_download` | `POST /v1/downloads/save` | 将 Agent 生成的任意文本保存为可下载文件 |

### 技能工作流（SKILL.md）
定义文献研究的标准流程和工具选择决策树，Agent 自行规划查询和生成摘要/格式化，仅对必须后端能力（搜索、增补、PDF 解析、严格格式导出、文件托管）调用工具。

---

## 三种运行模式

1. **纯后端** — `uv run uvicorn literature_backend.main:app`，适合 API 开发与测试
2. **本地 OpenClaw + 后端** — 终端分别启动后端和 `openclaw gateway`，需手动安装插件
3. **Docker 全栈** — `docker compose up -d --build`，启动 PostgreSQL + GROBID + Redis + Celery Worker/Beat + 后端 + OpenClaw Gateway

---

## 关键环境变量

| 变量 | 说明 |
|---|---|
| `APP_ENABLE_DEMO_SOURCE` | 启用确定性 Demo 源（`true`） |
| `REPOSITORY_BACKEND` | 存储后端（`memory` / `postgres`） |
| `DATABASE_URL` | PostgreSQL 连接串 |
| `EMBEDDING_PROVIDER` | 嵌入提供方（`deterministic` / API） |
| `SUMMARY_PROVIDER` | 摘要提供方（`auto` / `heuristic` / `llm`） |
| `LLM_API_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` | LLM 配置 |
| `GROBID_URL` | GROBID PDF 解析服务地址 |
| `REDIS_URL` | Celery 消息代理地址 |
| `SEMANTIC_SCHOLAR_API_KEY` / `UNPAYWALL_EMAIL` / `CROSSREF_MAILTO` / `NCBI_API_KEY` | 外部 API 凭证 |
| `ZOTERO_API_KEY` / `ZOTERO_LIBRARY_ID` / `ZOTERO_LIBRARY_TYPE` | Zotero 同步配置 |
