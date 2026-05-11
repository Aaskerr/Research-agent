from __future__ import annotations

from datetime import UTC, datetime

from literature_backend.schemas.paper import Paper
from literature_backend.schemas.presentation import PresentationRequest, PresentationResponse
from literature_backend.services.downloads import DownloadService
from literature_backend.services.llm import StructuredLLMClient
from literature_backend.services.repositories.base import LiteratureRepository


class PresentationService:
    """Generate standalone HTML presentation pages from paper data."""

    def __init__(
        self,
        repository: LiteratureRepository,
        llm_client: StructuredLLMClient,
        download_service: DownloadService,
    ) -> None:
        self.repository = repository
        self.llm_client = llm_client
        self.download_service = download_service

    def generate(self, request: PresentationRequest, base_url: str) -> PresentationResponse:
        """Generate HTML presentation and save as downloadable file."""
        warnings: list[str] = []
        papers = self._resolve_papers(request, warnings)

        try:
            html = self._generate_llm_html(request, papers)
        except Exception as exc:
            warnings.append(f"LLM generation failed: {exc}; using template fallback")
            html = self._generate_fallback_html(request, papers)

        safe_name, _path, _mime, _size = self.download_service.save(
            filename=f"presentation_{datetime.now(tz=UTC):%Y%m%d%H%M%S}.html",
            content=html,
            media_type="text/html; charset=utf-8",
        )
        download_url = f"{base_url}/v1/downloads/{safe_name}"

        return PresentationResponse(
            filename=safe_name,
            html_content=html,
            download_url=download_url,
            warnings=warnings,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _resolve_papers(self, request: PresentationRequest, warnings: list[str]) -> list[Paper]:
        """Resolve paper_ids or run_id to a list of Paper objects."""
        if request.paper_ids:
            papers, missing = self.repository.get_papers(request.paper_ids)
            if missing:
                warnings.append(f"Papers not found: {', '.join(missing)}")
            return papers

        if request.run_id:
            return self.repository.get_papers_for_run(request.run_id)

        return []

    def _generate_llm_html(self, request: PresentationRequest, papers: list[Paper]) -> str:
        """Generate styled HTML via LLM, or raise if unavailable."""
        if not self.llm_client.enabled:
            raise RuntimeError("LLM not configured")

        system_prompt = (
            "You are an expert web designer creating academic presentation pages. "
            "Generate ONLY valid, complete HTML. "
            "Use ONLY inline CSS (no external stylesheets, no <link>, no @import). "
            "Output must start with <!DOCTYPE html> and contain <html>, <head>, "
            "<meta charset=\"UTF-8\">, <meta name=\"viewport\"> for responsive design, "
            "<style> block in <head>, and <body>. "
            "Do NOT wrap the output in markdown code fences. Output raw HTML directly."
        )

        user_prompt = _build_llm_user_prompt(request, papers)
        return self.llm_client.complete_text(system_prompt, user_prompt)

    def _generate_fallback_html(self, request: PresentationRequest, papers: list[Paper]) -> str:
        """Generate template-based HTML without any LLM dependency."""
        style_rules = _fallback_style_rules(request.style)
        lang = "zh-CN" if request.language == "zh-CN" else "en"
        title_html = _escape_html(request.title)
        paper_cards = _render_paper_cards(papers, request.language)

        return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title_html}</title>
<style>
{style_rules}
</style>
</head>
<body>
<header>
  <h1>{title_html}</h1>
</header>
<main>
{paper_cards}
</main>
<footer>
  <p>{_footer_text(request.language)}</p>
</footer>
</body>
</html>"""


# ---------------------------------------------------------------------------
# LLM prompt construction
# ---------------------------------------------------------------------------

def _build_llm_user_prompt(request: PresentationRequest, papers: list[Paper]) -> str:
    lang = request.language
    style = request.style
    title = request.title
    desc = request.description or ""

    paper_entries: list[str] = []
    for p in papers:
        author_names = ", ".join(a.name for a in p.authors) if p.authors else "Unknown"
        year_str = str(p.year) if p.year else "N/A"
        abstract = p.abstract or "No abstract available."
        paper_entries.append(
            f'- "{_escape_html(p.title)}" by {_escape_html(author_names)} '
            f"({year_str}). {_escape_html(abstract)}"
        )

    paper_list = "\n".join(paper_entries) if paper_entries else "(No papers)"

    prompt = (
        "Generate a complete, standalone HTML presentation page. "
        "Use ONLY inline CSS (no external stylesheets). "
        "The page should be suitable for academic/technical presentation.\n"
        f"\nStyle: {style} (modern=gradient hero section with cards, "
        f"academic=serif fonts with two-column layout, minimal=clean typography)\n"
        f"Language: {lang} (zh-CN for Chinese, en for English)\n"
        f"Title: {title}\n"
    )
    if desc:
        prompt += f"Description: {desc}\n"
    prompt += (
        "\nPapers to present:\n"
        f"{paper_list}\n"
        "\nRequirements:\n"
        "- Responsive layout (works on mobile and desktop)\n"
        "- Chinese typography with proper font fallback: "
        "font-family: 'Segoe UI', 'Noto Sans SC', sans-serif\n"
        "- Each paper displayed in a card with title, authors, year, and abstract\n"
        "- Professional color scheme\n"
        "- Print-friendly\n"
        "- Complete <!DOCTYPE html> with <html>, <head>, <style>, <body>"
    )
    return prompt


# ---------------------------------------------------------------------------
# Fallback HTML helpers
# ---------------------------------------------------------------------------

def _fallback_style_rules(style: str) -> str:
    """Return inline <style> block CSS rules based on the style parameter."""
    base = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: 'Segoe UI', 'Noto Sans SC', sans-serif;
  line-height: 1.6;
  color: #1a1a2e;
  background: #f8f9fa;
  padding: 2rem 1rem;
  max-width: 960px;
  margin: 0 auto;
}
header {
  text-align: center;
  margin-bottom: 2.5rem;
  padding-bottom: 1.5rem;
  border-bottom: 2px solid #e0e0e0;
}
header h1 { font-size: 2rem; color: #16213e; }
main { display: flex; flex-direction: column; gap: 1.5rem; }
.card {
  background: #ffffff;
  border-radius: 8px;
  padding: 1.5rem;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  border-left: 4px solid #2b6cb0;
}
.card h2 { font-size: 1.15rem; margin-bottom: 0.35rem; color: #1a365d; }
.card .meta { font-size: 0.85rem; color: #718096; margin-bottom: 0.75rem; }
.card .abstract { font-size: 0.92rem; color: #4a5568; }
footer {
  text-align: center;
  margin-top: 2.5rem;
  padding-top: 1rem;
  border-top: 1px solid #e0e0e0;
  font-size: 0.8rem;
  color: #a0aec0;
}
@media print {
  body { background: #fff; padding: 1rem; }
  .card { box-shadow: none; border: 1px solid #ddd; page-break-inside: avoid; }
}
"""

    if style == "academic":
        return base + """
body { font-family: 'Times New Roman', 'Noto Serif SC', serif; max-width: 800px; }
.card { border-left: 3px solid #333; border-radius: 0; box-shadow: none; }
header h1 { font-size: 1.6rem; font-weight: 600; }
"""
    elif style == "minimal":
        return base + """
body { max-width: 720px; }
.card {
  border-left: none;
  box-shadow: none;
  border-bottom: 1px solid #e2e8f0;
  border-radius: 0;
  padding: 1.25rem 0;
}
"""
    return base  # "modern" uses the base rules


def _render_paper_cards(papers: list[Paper], language: str) -> str:
    cards: list[str] = []
    label_authors = "Authors" if language == "en" else "作者"
    label_year = "Year" if language == "en" else "年份"
    label_abstract = "Abstract" if language == "en" else "摘要"

    for p in papers:
        title = _escape_html(p.title)
        author_names = ", ".join(a.name for a in p.authors) if p.authors else "Unknown"
        year = str(p.year) if p.year else "—"
        abstract = _escape_html(p.abstract or "No abstract available.")

        cards.append(f"""<div class="card">
  <h2>{title}</h2>
  <div class="meta">
    {label_authors}: {_escape_html(author_names)} &nbsp;|&nbsp; {label_year}: {year}
  </div>
  <div class="abstract"><strong>{label_abstract}:</strong> {abstract}</div>
</div>""")

    return "\n".join(cards) if cards else f"<p>{_no_papers_text(language)}</p>"


def _no_papers_text(language: str) -> str:
    return "No papers to display." if language == "en" else "没有可展示的论文。"


def _footer_text(language: str) -> str:
    return "Generated by Research Agent" if language == "en" else "由 Research Agent 生成"


def _escape_html(text: str) -> str:
    """Minimal HTML entity escaping."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
