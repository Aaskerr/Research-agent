# literature_backend

## OVERVIEW
FastAPI backend for literature research — all product logic lives here. Includes summarization API and HTML presentation generation.

## STRUCTURE
```
literature_backend/
├── main.py            # FastAPI app creation + router registration
├── config.py          # Settings (python-dotenv, pydantic)
├── dependencies.py    # Dependency injection factories (~214 lines)
├── celery_app.py      # Celery task queue config
├── tasks.py           # Async task definitions
├── api/               # FastAPI route handlers (16 routers)
├── schemas/           # Pydantic request/response models (16 files)
├── services/          # Core business logic (see services/AGENTS.md)
└── utils/             # Shared utilities (2 files)
```

## WHERE TO LOOK
| Task | Location | Notes |
|------|----------|-------|
| Add new endpoint | `api/routes_*.py` → register in `main.py` | Each route file exports a `router` |
| Add new Pydantic schema | `schemas/*.py` | One file per domain (search, export, paper, etc.) |
| Add new service | `services/` + factory in `dependencies.py` | Follow the 3-step rule below |
| Generate HTML presentations | `POST /v1/presentations/generate` via `routes_presentation.py` + `PresentationService` | LLM generates standalone HTML |
| Summarize papers | `POST /v1/papers/summarize` via `routes_summarize.py` | Uses existing SummarizerService |
| Add new external API client | `services/clients/` | Extend `base.py` abstract class |
| Config/env changes | `config.py` | Uses `python-dotenv` with `override=True` |

## CONVENTIONS
- New service requires 3 things: (1) factory in `dependencies.py`, (2) router registration in `main.py`, (3) schema in `schemas/`
- Dependency injection via `@lru_cache` singletons in `dependencies.py`
- `.env` auto-loaded by `config.py`; `.env` values beat shell env vars
- Docker backend URL is `http://literature-backend:8000`, not `127.0.0.1`
- All routers import from `literature_backend.api.routes_*` with explicit module paths
- Route files export `router: APIRouter`; main.py calls `app.include_router(...)` for each
- Pydantic models in `schemas/` — one module per API domain

## ANTI-PATTERNS
- NEVER put business logic in route handlers — routes are thin wrappers around services
- NEVER import route modules into services (services don't know about HTTP)
- NEVER create circular dependencies between services
- NEVER background-start uvicorn + sleep + curl for endpoint tests (use TestClient)

## NOTES
- `literature_summarize_paper` tool calls `POST /v1/papers/summarize` which delegates to the existing `SummarizerService.summarize()`. No new business logic was added.
- `literature_generate_html` calls `POST /v1/presentations/generate` which uses `PresentationService` (LLM-based HTML generation with template fallback).
- `PresentationService` uses the existing `StructuredLLMClient`, `DownloadService`, and `LiteratureRepository` — no new infrastructure dependencies.
- `literature_plan`, `literature_summarize`, `literature_synthesize` are not part of active plugin surface — do not reintroduce
- `literature_get_papers` is retrieval-only; does not initiate search runs
- For build/test/run commands see root AGENTS.md
- For service-layer details, see `services/AGENTS.md`
