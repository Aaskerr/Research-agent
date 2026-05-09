# SERVICES KNOWLEDGE BASE

## OVERVIEW
Core business logic: search orchestration, enrichment, clustering, full-text, RAG, export, synthesis.

## STRUCTURE
```
services/
├── search_service.py     # Multi-source search orchestration
├── enricher.py           # Metadata enrichment pipeline
├── fulltext.py           # PDF full-text parsing (232 lines)
├── embeddings.py         # Vector embedding generation
├── rag.py                # Retrieval-augmented generation
├── summarizer.py         # Paper summarization (228 lines)
├── synthesizer.py        # Cross-paper synthesis
├── clustering.py         # Paper clustering/grouping
├── exporter.py           # BibTeX/RIS/Zotero export (205 lines)
├── ranking.py            # Paper relevance ranking
├── dedup.py              # Deduplication logic
├── planner.py            # Research planning
├── query_planner.py      # Search query construction
├── chunking.py           # Text chunking for embeddings
├── pdf_parser.py         # PDF text extraction
├── llm.py                # Structured LLM client
├── projects.py           # Project management
├── downloads.py          # Download management
├── tracking.py           # Run/task tracking
├── storage.py            # File/blob storage
├── zotero_sync.py        # Zotero collection sync
├── clients/              # External academic API adapters (11 clients)
│   ├── base.py           # Abstract base client
│   ├── arxiv.py, crossref.py, europe_pmc.py, openalex.py, pubmed.py, semantic_scholar.py, unpaywall.py, zotero.py
│   └── demo.py           # Local demo/mock client
└── repositories/         # Data access layer (4 files)
    ├── base.py           # Abstract repository interface
    ├── memory.py         # In-memory implementation
    └── postgres.py       # PostgreSQL implementation (339 lines)
```

## SERVICE CONVENTIONS
- Each file = one class (stateless, config via constructor).
- Services import from `schemas/` and `config.py` only. Never from `api/`.
- API clients extend `clients/base.py` (`LiteratureClient`): `search()`, `enrich()`.
- Repositories implement `repositories/base.py` (`LiteratureRepository`) interface.
- New client checklist: create `clients/<source>.py`, inherit `LiteratureClient`, wire in `dependencies.py`.

## REPOSITORY PATTERN
- Abstract interface in `base.py` covers papers, summaries, fulltext, chunks, projects, tracking.
- `memory.py`: dict-backed, used in tests and demo mode.
- `postgres.py` (339 lines): full SQL implementation, most complex file in the tree.
- Wiring: DI factory in `dependencies.py` picks implementation based on `config.py` settings.

## ANTI-PATTERNS (SERVICES)
- No business logic in route handlers, ever.
- No circular imports between services (if two services need each other, extract a shared utility or restructure).
- No `api/` imports into services. The arrow goes one way: routes → services → schemas/config.
- No hardcoded URLs, keys, or timeouts in service code. Use `config.py` (backed by `.env`).

## KEY NOTES
- `search_service.py` is the orchestrator: fans out to multiple API clients concurrently, merges/dedupes results.
- Demo mode (`APP_ENABLE_DEMO_SOURCE=true`): `clients/demo.py` returns mock papers, no external calls.
- `llm.py` wraps structured LLM calls (not generic chat); services use it for summarization, synthesis, clustering labels.
- For per-client API conventions (rate limits, field mappings, auth), see docstrings inside `clients/base.py` and each client file.
