from __future__ import annotations

import uvicorn
from fastapi import FastAPI

from literature_backend.api.routes_downloads import router as downloads_router
from literature_backend.api.routes_enrich import router as enrich_router
from literature_backend.api.routes_export import router as export_router
from literature_backend.api.routes_fulltext import router as fulltext_router
from literature_backend.api.routes_papers import router as papers_router
from literature_backend.api.routes_plan import router as plan_router
from literature_backend.api.routes_presentation import router as presentation_router
from literature_backend.api.routes_projects import router as projects_router
from literature_backend.api.routes_rag import router as rag_router
from literature_backend.api.routes_search import router as search_router
from literature_backend.api.routes_summarize import router as summarize_router
from literature_backend.api.routes_synthesis import router as synthesis_router
from literature_backend.api.routes_tracking import router as tracking_router
from literature_backend.api.routes_upload import router as upload_router
from literature_backend.api.routes_zotero import router as zotero_router
from literature_backend.config import settings

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Backend API for the OpenClaw literature research agent.",
)

app.include_router(downloads_router)
app.include_router(search_router)
app.include_router(summarize_router)
app.include_router(plan_router)
app.include_router(presentation_router)
app.include_router(enrich_router)
app.include_router(papers_router)
app.include_router(synthesis_router)
app.include_router(export_router)
app.include_router(fulltext_router)
app.include_router(rag_router)
app.include_router(projects_router)
app.include_router(tracking_router)
app.include_router(upload_router)
app.include_router(zotero_router)


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


def run() -> None:
    uvicorn.run("literature_backend.main:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    run()
