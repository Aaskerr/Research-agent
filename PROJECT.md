# 基于 OpenClaw 的智能文献检索与整理 Agent 项目方案

## 1. 项目目标

本项目目标是实现一个能够根据用户自然语言指令或关键词，自动完成学术文献检索、筛选、去重、排序、摘要、综述整理和导出的智能 Agent。

用户可以通过 WebChat、Telegram、Slack、Discord、CLI 等渠道向 Agent 发起任务，例如：

```text
帮我找 2021-2026 年 multi-agent RAG 在医学问答中的论文，按方法分类，并导出 BibTeX。
```

系统应自动完成：

- 理解用户研究主题、时间范围、学科领域和输出格式。
- 调用结构化文献数据库检索论文，而不是依赖不稳定的网页搜索。
- 对论文进行 DOI、arXiv ID、PMID、标题相似度去重。
- 按相关性、引用量、年份、开放全文可用性等因素排序。
- 对论文生成结构化摘要。
- 按方法、任务、数据集、研究场景等维度生成综述。
- 支持 Markdown、CSV、BibTeX、RIS、Zotero JSON 等格式导出。
- 支持后续扩展为定时追踪某个主题的新论文。

## 2. 总体设计思路

建议采用“OpenClaw 作为 Agent 入口层和工具编排层，独立 Python 后端负责文献业务逻辑”的架构。

OpenClaw 不直接承担全部文献处理任务，而是作为：

- 多渠道用户入口。
- Agent Runtime。
- 工具调用调度层。
- Skill 和 Plugin 扩展层。
- 多 Agent 协作入口。

真正的文献检索、PDF 解析、RAG 入库、摘要整理和导出逻辑放在独立后端中实现。

整体架构如下：

```text
用户
  -> WebChat / Telegram / Slack / Discord / CLI
  -> OpenClaw Gateway
  -> Literature Research Agent
  -> OpenClaw Literature Plugin
  -> Python Literature Backend
  -> 文献 API / 数据库 / PDF Parser / RAG / Exporter
```

更详细的数据流：

```text
用户指令
  -> OpenClaw Agent 理解任务
  -> 调用 literature_plan 工具生成检索计划
  -> 调用 literature_search 工具检索文献
  -> 后端调用 OpenAlex / Semantic Scholar / Crossref / arXiv / PubMed / Europe PMC
  -> 后端完成元数据标准化、去重、排序
  -> Agent 展示初筛结果
  -> 用户确认或 Agent 自动选择 Top N
  -> 调用 literature_summarize / literature_synthesize
  -> 后端抽取论文信息、生成摘要和综述
  -> 调用 literature_export
  -> 输出 Markdown / CSV / BibTeX / RIS / Zotero JSON
```

## 3. 为什么适合基于 OpenClaw 实现

OpenClaw 适合作为本项目底座的原因：

- 支持多渠道 Gateway，便于把文献 Agent 接入聊天工具。
- 支持 Agent Runtime，适合执行“规划、检索、筛选、摘要、导出”等多步骤任务。
- 支持工具系统，可以把文献检索 API、PDF 解析、RAG 检索和导出能力注册为工具。
- 支持 Skill 系统，可以用 `SKILL.md` 固化文献调研工作流。
- 支持 Plugin 系统，可以把本项目封装成可安装、可启停的 OpenClaw 插件。
- 支持多 Agent 路由，后续可以拆分为检索 Agent、阅读 Agent、综述 Agent、引用 Agent。
- 支持权限控制，可以限制 Agent 只能调用指定工具，降低执行 shell、浏览网页、读写文件等高风险行为。

需要注意的是，OpenClaw 不应被当作文献数据库或 PDF/RAG 平台使用。它更适合作为 Agent 外壳，文献处理逻辑应保持在可测试、可审计、可替换的后端服务中。

## 4. 推荐技术栈

### 4.1 Agent 与入口层

| 模块 | 推荐技术 |
| --- | --- |
| Agent Runtime | OpenClaw |
| 多渠道入口 | OpenClaw Gateway |
| 插件开发 | TypeScript + OpenClaw Plugin SDK |
| 工作流说明 | OpenClaw Skill `SKILL.md` |
| Agent 配置 | OpenClaw config |

### 4.2 文献后端

| 模块 | MVP 推荐 | 扩展推荐 |
| --- | --- | --- |
| 后端框架 | Python + FastAPI | FastAPI + async workers |
| 数据校验 | Pydantic | Pydantic + JSON Schema |
| 异步任务 | Celery + Redis | Celery / Temporal / Arq |
| 关系数据库 | PostgreSQL | PostgreSQL read replicas |
| 向量检索 | pgvector | Qdrant / Weaviate / Milvus |
| PDF 解析 | PyMuPDF + pdfplumber | GROBID + OCR + 表格解析 |
| Embedding | OpenAI embedding 或 BGE-M3 | embedding + reranker |
| LLM | OpenAI / Claude / Gemini / 本地模型 | 多模型路由 |

### 4.3 文献数据源

优先接入结构化、合法、稳定的学术 API。

| 数据源 | 用途 |
| --- | --- |
| OpenAlex | 广泛学术元数据、作者、机构、期刊、引用网络 |
| Semantic Scholar | 论文搜索、引用、相似论文推荐、论文图谱 |
| Crossref | DOI、出版商、期刊、元数据校验 |
| arXiv | 计算机、数学、物理等领域预印本 |
| PubMed / NCBI E-utilities | 生物医学论文 |
| Europe PMC | 生物医学全文链接、MeSH、引用排序 |
| Unpaywall | 查找合法开放获取 PDF |
| Zotero API | 同步文献库、集合、标签和导出格式 |

不建议默认爬取 Google Scholar，因为稳定性、版权和服务条款风险都较高。

## 5. OpenClaw 集成方案

### 5.1 插件结构

建议创建一个独立 OpenClaw 插件：

```text
openclaw-literature-plugin/
  package.json
  openclaw.plugin.json
  index.ts
  skills/
    literature-research/
      SKILL.md
```

插件负责把后端接口注册为 OpenClaw 工具。

### 5.2 插件配置示例

`openclaw.plugin.json` 示例：

```json
{
  "name": "@your-org/openclaw-literature",
  "version": "0.1.0",
  "type": "module",
  "openclaw": {
    "extensions": ["./index.ts"],
    "compat": {
      "pluginApi": ">=2026.3.24-beta.2",
      "minGatewayVersion": "2026.3.24-beta.2"
    }
  }
}
```

### 5.3 工具注册示例

`index.ts` 示例：

```ts
import { definePluginEntry } from "openclaw/plugin-sdk/plugin-entry";
import { Type } from "@sinclair/typebox";

const BACKEND_URL = process.env.LITERATURE_BACKEND_URL ?? "http://127.0.0.1:8000";

async function post(path: string, body: unknown) {
  const res = await fetch(`${BACKEND_URL}${path}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body)
  });

  if (!res.ok) {
    throw new Error(`Literature backend failed: ${res.status} ${await res.text()}`);
  }

  return res.json();
}

export default definePluginEntry({
  id: "literature",
  name: "Literature Research",
  description: "Search, rank, summarize, synthesize, and export academic papers.",
  register(api) {
    api.registerTool({
      name: "literature_search",
      description: "Search academic papers from scholarly sources and return ranked results.",
      parameters: Type.Object({
        query: Type.String(),
        year_from: Type.Optional(Type.Number()),
        year_to: Type.Optional(Type.Number()),
        sources: Type.Optional(Type.Array(Type.String())),
        limit: Type.Optional(Type.Number())
      }),
      async execute(_id, params) {
        const data = await post("/v1/search", params);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerTool({
      name: "literature_synthesize",
      description: "Create a structured literature review from selected paper IDs.",
      parameters: Type.Object({
        paper_ids: Type.Array(Type.String()),
        focus: Type.Optional(Type.String()),
        format: Type.Optional(Type.String())
      }),
      async execute(_id, params) {
        const data = await post("/v1/synthesize", params);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerTool({
      name: "literature_export",
      description: "Export papers or a literature review to Markdown, CSV, BibTeX, RIS, or JSON.",
      parameters: Type.Object({
        run_id: Type.String(),
        format: Type.Union([
          Type.Literal("markdown"),
          Type.Literal("csv"),
          Type.Literal("bibtex"),
          Type.Literal("ris"),
          Type.Literal("json")
        ])
      }),
      async execute(_id, params) {
        const data = await post("/v1/export", params);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });
  }
});
```

### 5.4 Skill 设计

`skills/literature-research/SKILL.md` 示例：

```md
---
name: literature_research
description: Search, screen, summarize, and synthesize academic literature using dedicated literature tools.
---

# Literature Research Skill

Use this skill when the user asks to find papers, review literature, compare studies, track new publications, or generate citations.

Workflow:

1. Clarify or infer the research topic, time range, field, and output format.
2. Use `literature_search` instead of general web search for academic papers.
3. Prefer DOI, arXiv ID, PMID, and official publisher metadata when available.
4. Deduplicate papers by DOI, arXiv ID, PMID, and normalized title.
5. Rank results by relevance, recency, citation signal, venue/source quality, and open-access availability.
6. Do not invent citations. If metadata is missing, mark it as missing.
7. For summaries, separate claims from evidence.
8. For literature reviews, group papers by method, task, dataset, domain, and year.
9. Always include paper identifiers and source URLs when possible.
10. Use `literature_export` when the user asks for BibTeX, CSV, Markdown, RIS, or Zotero-compatible output.
```

### 5.5 OpenClaw Agent 权限配置

建议为本项目配置专门的 `Literature Research Agent`，并限制其可调用工具。

示例配置：

```json
{
  "agents": {
    "list": [
      {
        "id": "literature",
        "name": "Literature Research Agent",
        "skills": ["literature_research"],
        "tools": {
          "allow": [
            "literature",
            "literature_search",
            "literature_synthesize",
            "literature_export",
            "session_status"
          ],
          "deny": [
            "exec",
            "process",
            "browser",
            "write",
            "edit",
            "apply_patch"
          ]
        }
      }
    ]
  },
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

安全原则：

- 文献 Agent 默认不允许执行 shell 命令。
- 文献 Agent 默认不允许任意读写本地文件。
- 文献 Agent 默认不直接使用通用浏览器搜索。
- 所有外部 API key 放在后端环境变量中，不暴露给 Agent 上下文。
- 只开放经过审计的 `literature_*` 工具。

## 6. 文献后端设计

### 6.1 后端目录建议

```text
literature-backend/
  app/
    main.py
    config.py
    api/
      routes_search.py
      routes_papers.py
      routes_synthesis.py
      routes_export.py
    services/
      query_planner.py
      openalex.py
      semantic_scholar.py
      crossref.py
      arxiv.py
      pubmed.py
      europe_pmc.py
      unpaywall.py
      dedup.py
      ranking.py
      pdf_fetcher.py
      pdf_parser.py
      chunking.py
      embeddings.py
      rag.py
      summarizer.py
      synthesizer.py
      exporter.py
    schemas/
      search.py
      paper.py
      extraction.py
      export.py
    db/
      models.py
      session.py
      migrations/
  tests/
  docker-compose.yml
  pyproject.toml
```

### 6.2 核心 API

#### `POST /v1/search`

用途：根据用户主题检索文献，返回去重和排序后的论文列表。

请求示例：

```json
{
  "query": "multi-agent RAG for medical question answering",
  "year_from": 2021,
  "year_to": 2026,
  "sources": ["openalex", "semantic_scholar", "arxiv", "pubmed"],
  "limit": 50
}
```

响应示例：

```json
{
  "run_id": "run_001",
  "query": "multi-agent RAG for medical question answering",
  "results": [
    {
      "paper_id": "paper_001",
      "title": "Example Paper Title",
      "authors": ["Alice Zhang", "Bob Wang"],
      "year": 2025,
      "venue": "Example Conference",
      "doi": "10.0000/example",
      "url": "https://example.org/paper",
      "pdf_url": "https://example.org/paper.pdf",
      "citation_count": 42,
      "relevance_score": 0.91,
      "reason": "The paper directly studies multi-agent RAG for clinical QA."
    }
  ]
}
```

#### `POST /v1/enrich`

用途：根据 DOI、arXiv ID、PMID 或标题补全元数据。

```json
{
  "paper_ids": ["paper_001", "paper_002"]
}
```

#### `POST /v1/ingest-pdf`

用途：查找开放全文，下载合法 PDF，解析并入库。

```json
{
  "paper_ids": ["paper_001", "paper_002"],
  "allow_open_access_only": true
}
```

#### `POST /v1/summarize`

用途：对论文生成结构化摘要。

```json
{
  "paper_ids": ["paper_001", "paper_002"],
  "summary_level": "detailed"
}
```

#### `POST /v1/synthesize`

用途：对一组论文生成综述、分类表和研究空白。

```json
{
  "paper_ids": ["paper_001", "paper_002"],
  "focus": "methods and datasets",
  "format": "markdown"
}
```

#### `POST /v1/export`

用途：导出文献列表或综述。

```json
{
  "run_id": "run_001",
  "format": "bibtex"
}
```

支持格式：

- `markdown`
- `csv`
- `bibtex`
- `ris`
- `json`
- `zotero_json`

## 7. 数据模型设计

### 7.1 `papers`

```sql
CREATE TABLE papers (
  id TEXT PRIMARY KEY,
  doi TEXT UNIQUE,
  arxiv_id TEXT,
  pmid TEXT,
  title TEXT NOT NULL,
  abstract TEXT,
  year INTEGER,
  venue TEXT,
  authors_json JSONB,
  citation_count INTEGER,
  source TEXT,
  url TEXT,
  pdf_url TEXT,
  is_open_access BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMPTZ DEFAULT now(),
  updated_at TIMESTAMPTZ DEFAULT now()
);
```

### 7.2 `search_runs`

```sql
CREATE TABLE search_runs (
  id TEXT PRIMARY KEY,
  user_query TEXT NOT NULL,
  parsed_query_json JSONB,
  status TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now(),
  completed_at TIMESTAMPTZ
);
```

### 7.3 `paper_rankings`

```sql
CREATE TABLE paper_rankings (
  run_id TEXT NOT NULL,
  paper_id TEXT NOT NULL,
  relevance_score DOUBLE PRECISION NOT NULL,
  reason TEXT,
  rank INTEGER,
  PRIMARY KEY (run_id, paper_id)
);
```

### 7.4 `paper_chunks`

```sql
CREATE TABLE paper_chunks (
  id TEXT PRIMARY KEY,
  paper_id TEXT NOT NULL,
  section TEXT,
  chunk_text TEXT NOT NULL,
  page INTEGER,
  embedding VECTOR,
  created_at TIMESTAMPTZ DEFAULT now()
);
```

如果使用 pgvector，需要根据实际 embedding 维度定义 `VECTOR(1536)`、`VECTOR(3072)` 等。

### 7.5 `paper_extractions`

```sql
CREATE TABLE paper_extractions (
  paper_id TEXT PRIMARY KEY,
  one_sentence_summary TEXT,
  research_problem TEXT,
  method TEXT,
  dataset_or_materials TEXT,
  main_findings JSONB,
  limitations JSONB,
  relevance_to_user_query DOUBLE PRECISION,
  evidence_json JSONB,
  created_at TIMESTAMPTZ DEFAULT now(),
  updated_at TIMESTAMPTZ DEFAULT now()
);
```

### 7.6 `user_feedback`

```sql
CREATE TABLE user_feedback (
  id TEXT PRIMARY KEY,
  run_id TEXT,
  paper_id TEXT,
  action TEXT,
  note TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);
```

## 8. 核心业务流程

### 8.1 检索计划生成

输入自然语言后，系统先生成结构化检索计划：

```json
{
  "topic": "multi-agent RAG for medical question answering",
  "keywords": [
    "multi-agent",
    "retrieval augmented generation",
    "medical question answering",
    "clinical QA"
  ],
  "year_from": 2021,
  "year_to": 2026,
  "domains": ["computer science", "medicine"],
  "paper_types": ["journal article", "conference paper", "preprint"],
  "must_have": ["RAG", "medical or clinical QA"],
  "exclude": ["non-academic blog posts"]
}
```

### 8.2 文献检索

后端对不同数据库生成对应查询：

- OpenAlex：广泛论文元数据和引用信息。
- Semantic Scholar：语义相关论文、引用和相似论文。
- Crossref：DOI 和出版元数据补全。
- arXiv：预印本。
- PubMed / Europe PMC：医学和生命科学论文。
- Unpaywall：开放全文 PDF 位置。

### 8.3 去重策略

主键优先级：

```text
DOI > arXiv ID > PMID > normalized title fuzzy hash
```

去重规则：

- DOI 完全相同则合并。
- arXiv ID 相同则合并。
- PMID 相同则合并。
- 标题标准化后相似度高于阈值则人工或规则合并。
- 不同来源的元数据合并时保留来源记录。

标题标准化规则：

- 全部转小写。
- 去除标点。
- 合并连续空格。
- 去除副标题中的冗余符号。

### 8.4 排名策略

推荐初始排序公式：

```text
final_score =
  0.40 * semantic_relevance
+ 0.20 * keyword_match
+ 0.15 * citation_score_normalized
+ 0.10 * recency_score
+ 0.10 * venue_or_source_score
+ 0.05 * open_access_bonus
```

字段含义：

- `semantic_relevance`：查询与标题、摘要、关键词的语义相似度。
- `keyword_match`：核心关键词匹配情况。
- `citation_score_normalized`：标准化引用量，避免老论文天然占优。
- `recency_score`：年份越近分数越高。
- `venue_or_source_score`：期刊、会议、数据源可靠性。
- `open_access_bonus`：可合法获取全文的论文加分。

### 8.5 PDF 与全文处理

全文处理流程：

```text
DOI / arXiv ID / PMID
  -> Unpaywall / arXiv / Europe PMC 查找开放全文
  -> 下载合法 PDF
  -> GROBID / PyMuPDF / pdfplumber 解析
  -> 按章节和段落分块
  -> embedding
  -> 写入 pgvector / Qdrant
```

原则：

- 只下载开放获取版本，或用户明确拥有访问权限的文件。
- 保留 PDF 来源 URL 和许可信息。
- 对无法合法获取全文的论文，只基于摘要和元数据处理。
- 不将版权受限全文导出给第三方。

### 8.6 结构化摘要

每篇论文摘要建议使用固定 schema：

```json
{
  "paper_id": "paper_001",
  "one_sentence_summary": "string",
  "research_problem": "string",
  "method": "string",
  "dataset_or_materials": "string",
  "main_findings": ["string"],
  "limitations": ["string"],
  "relevance_to_user_query": 0.91,
  "evidence": [
    {
      "claim": "string",
      "source_section": "abstract",
      "quote_or_paraphrase": "string",
      "page": 1
    }
  ]
}
```

### 8.7 综述生成

综述不应直接由 LLM 对大量原文一次性生成，而应采用三阶段策略：

```text
paper-level extraction
  -> theme clustering
  -> cross-paper synthesis
```

输出内容建议包括：

- 研究主题概览。
- 论文时间线。
- 方法分类。
- 数据集和评估指标对比。
- 代表性论文表格。
- 主要发现。
- 分歧和争议。
- 当前局限。
- 未来研究方向。
- 可追溯引用。

## 9. 多 Agent 拆分方案

MVP 阶段可以只使用一个 `Literature Research Agent`。

当系统复杂度提升后，可以拆为：

| Agent | 职责 |
| --- | --- |
| `literature-planner` | 把用户需求转为检索计划 |
| `paper-searcher` | 调用检索 API，扩展关键词，去重 |
| `paper-reader` | 读取摘要和全文，抽取贡献、方法、实验、局限 |
| `synthesis-writer` | 写综述、趋势分析、研究空白 |
| `citation-manager` | 生成 BibTeX、RIS、GB/T 7714、APA、Zotero 条目 |
| `critic` | 检查伪造引用、结论无依据、关键论文遗漏 |

建议先实现单 Agent，稳定后再拆分。

## 10. MVP 开发路线

### 阶段 1：最小闭环

目标：用户输入关键词后，系统返回去重和排序后的论文列表。

任务：

- 搭建 OpenClaw。
- 创建 `openclaw-literature-plugin`。
- 创建 Python FastAPI 后端。
- 实现 `POST /v1/search`。
- 接入 OpenAlex、Semantic Scholar、arXiv。
- 实现基础去重和排序。
- 通过 `literature_search` 工具返回结果。

验收标准：

- 用户可以在 OpenClaw 聊天入口输入主题。
- Agent 能调用 `literature_search`。
- 返回至少包含标题、作者、年份、来源、URL、相关性评分。

### 阶段 2：元数据增强与导出

目标：补全 DOI、引用量、开放全文链接，并支持导出。

任务：

- 接入 Crossref。
- 接入 Unpaywall。
- 增加 `POST /v1/enrich`。
- 增加 `POST /v1/export`。
- 支持 Markdown、CSV、BibTeX。

验收标准：

- 同一篇论文来自多个源时可以正确合并。
- 结果可以导出为 BibTeX 和 CSV。

### 阶段 3：摘要与结构化抽取

目标：对论文生成结构化摘要。

任务：

- 增加 `POST /v1/summarize`。
- 基于标题、摘要、可获取全文生成结构化字段。
- 存储 `paper_extractions`。
- 在 OpenClaw 中注册 `literature_summarize` 工具。

验收标准：

- 每篇论文有一句话摘要、研究问题、方法、数据集、主要发现、局限性。
- 摘要内容必须绑定论文 ID 和来源 URL。

### 阶段 4：PDF/RAG

目标：支持开放全文 PDF 解析和基于证据的问答。

任务：

- 接入 GROBID 或 PyMuPDF。
- 实现 `POST /v1/ingest-pdf`。
- 实现分块和 embedding。
- 使用 PostgreSQL + pgvector 存储向量。
- 增加基于论文全文片段的问答。

验收标准：

- 对开放获取 PDF 能完成解析和入库。
- 用户可以询问“这篇论文的实验设置是什么？”并获得带来源依据的回答。

### 阶段 5：综述生成

目标：对 Top N 论文生成结构化综述。

任务：

- 增加 `POST /v1/synthesize`。
- 实现方法分类、趋势分析、研究空白。
- 生成 Markdown 综述和对比表。
- 在 OpenClaw 中注册 `literature_synthesize` 工具。

验收标准：

- 可对 10-50 篇论文生成综述。
- 综述中每个关键结论可追溯到具体论文。

### 阶段 6：产品化增强

目标：变成可长期使用的个人或团队文献助理。

任务：

- Zotero 同步。
- 定时追踪新论文。
- 用户反馈学习排序偏好。
- 项目级文献库管理。
- 团队共享和权限控制。
- 评估集和回归测试。

## 11. 部署方案

### 11.1 本地开发部署

```text
OpenClaw Gateway
  -> localhost:18789

Literature Backend
  -> localhost:8000

PostgreSQL + pgvector
  -> localhost:5432

Redis
  -> localhost:6379

GROBID
  -> localhost:8070
```

### 11.2 Docker Compose 服务

建议后续提供：

```text
docker-compose.yml
  services:
    openclaw
    literature-backend
    postgres
    redis
    celery-worker
    grobid
```

### 11.3 环境变量

```text
LITERATURE_BACKEND_URL=http://127.0.0.1:8000
DATABASE_URL=postgresql://user:password@localhost:5432/literature
REDIS_URL=redis://localhost:6379/0
OPENAI_API_KEY=...
SEMANTIC_SCHOLAR_API_KEY=...
UNPAYWALL_EMAIL=...
ZOTERO_API_KEY=...
ZOTERO_LIBRARY_ID=...
```

API key 原则：

- 后端服务读取 API key。
- OpenClaw 插件不直接暴露 API key 给 Agent。
- 日志中禁止打印 API key。
- 导出结果中禁止包含密钥和内部环境变量。

## 12. 安全与合规

### 12.1 工具权限

文献 Agent 应默认只允许调用：

- `literature_search`
- `literature_enrich`
- `literature_ingest_pdf`
- `literature_summarize`
- `literature_synthesize`
- `literature_export`
- `session_status`

默认禁止：

- shell 执行。
- 任意文件读写。
- 通用浏览器自动化。
- 未审计插件。
- 任意 URL 下载。

### 12.2 文献版权

原则：

- 优先使用开放数据源和开放获取全文。
- PDF 下载通过 Unpaywall、arXiv、Europe PMC 等合法来源。
- 对无全文权限的论文，只使用元数据和摘要。
- 不批量导出版权受限全文。
- 保留来源 URL、license 和访问时间。

### 12.3 反幻觉策略

必须遵守：

- 不允许伪造论文。
- 不允许伪造 DOI。
- 不允许伪造引用量。
- 不允许把模型猜测当成事实。
- 缺失字段明确标记为 `unknown` 或 `not_available`。
- 综述中的关键结论必须绑定 paper ID、DOI、URL 或原文片段。

### 12.4 可观测性

建议记录：

- 每次 search run 的原始查询。
- 解析后的检索计划。
- 调用过的数据源。
- 每个数据源返回数量。
- 去重前后数量。
- 排名得分和原因。
- 摘要生成模型和 prompt 版本。
- 导出文件版本。
- 用户反馈。

## 13. 测试与评估

### 13.1 单元测试

覆盖：

- DOI 去重。
- 标题 fuzzy match。
- API 响应标准化。
- 排名公式。
- BibTeX 导出。
- RIS 导出。
- JSON schema 校验。

### 13.2 集成测试

覆盖：

- OpenClaw plugin 调用后端。
- `/v1/search` 多数据源检索。
- `/v1/export` 生成正确文件。
- PDF 解析到分块入库。
- pgvector 检索。

### 13.3 质量评估

指标：

- Top 10 相关性。
- 去重准确率。
- DOI 补全率。
- 开放全文命中率。
- 摘要事实一致性。
- 综述引用可追溯率。
- 导出格式正确率。

建议建立一组固定主题作为回归测试：

- `multi-agent RAG for medical question answering`
- `large language models for systematic review automation`
- `retrieval augmented generation evaluation metrics`
- `LLM agents for scientific discovery`

## 14. 里程碑

| 里程碑 | 时间 | 主要产出 |
| --- | --- | --- |
| M1 | 第 1 周 | OpenClaw 插件骨架、FastAPI 后端、基础检索 |
| M2 | 第 2 周 | 多数据源检索、去重、排序、CSV/Markdown 导出 |
| M3 | 第 3 周 | Crossref/Unpaywall 增强、BibTeX/RIS 导出 |
| M4 | 第 4 周 | 结构化摘要、论文抽取表 |
| M5 | 第 5 周 | PDF 解析、pgvector 入库、全文问答 |
| M6 | 第 6 周 | 综述生成、方法分类、研究空白分析 |
| M7 | 第 7 周以后 | Zotero 同步、定时追踪、团队协作、评估系统 |

## 15. 最小可行版本范围

如果希望尽快做出可演示版本，建议 MVP 只包含：

- OpenClaw Literature Plugin。
- `literature_search` 工具。
- Python FastAPI 后端。
- OpenAlex + Semantic Scholar + arXiv 三个数据源。
- DOI/title 去重。
- 基础相关性排序。
- Markdown 和 CSV 导出。

MVP 暂不包含：

- PDF 全文解析。
- pgvector。
- Zotero 同步。
- 多 Agent 拆分。
- 定时追踪。
- 复杂综述生成。

MVP 验收示例：

```text
用户：
帮我找近五年关于 multi-agent RAG 在医学问答中的论文，返回 Top 20，并导出 CSV。

Agent：
1. 调用 literature_search。
2. 返回 Top 20 论文列表。
3. 给出每篇论文标题、作者、年份、来源、URL、相关性评分。
4. 调用 literature_export。
5. 返回 CSV 文件路径或下载链接。
```

## 16. 后续扩展方向

- 系统综述辅助：支持 PRISMA 风格筛选流程。
- 文献追踪：每周自动搜索新论文并推送摘要。
- 研究地图：生成主题演化图、引用网络图、方法谱系图。
- 知识库问答：对个人文献库进行 RAG 问答。
- Zotero 双向同步：同步 collections、tags、notes。
- 团队协作：多人共享文献项目和评论。
- 论文精读：自动生成阅读卡片和复现实验清单。
- 论文质量评估：根据研究设计、样本量、实验设置、基准对比进行初步评价。

## 17. 推荐实施顺序

建议按以下顺序推进：

1. 先实现独立文献后端的 `/v1/search`，确保没有 OpenClaw 时也能正常检索。
2. 再实现 OpenClaw 插件，把 `/v1/search` 暴露成 `literature_search` 工具。
3. 加入 `SKILL.md`，让 Agent 稳定遵循文献调研流程。
4. 增加导出能力，形成可用闭环。
5. 接入 Crossref 和 Unpaywall，提升元数据质量。
6. 再做摘要、综述、PDF/RAG。
7. 最后做 Zotero、定时追踪、多 Agent 和团队协作。

这个顺序可以降低项目风险：先把“搜得准、去重稳、能导出”做扎实，再逐步加智能摘要和综述能力。
