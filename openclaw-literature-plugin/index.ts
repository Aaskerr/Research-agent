import { Type } from "@sinclair/typebox";
import { definePluginEntry } from "openclaw/plugin-sdk/plugin-entry";

function resolveBackendUrl(pluginConfig: unknown): string {
  if (
    pluginConfig &&
    typeof pluginConfig === "object" &&
    "backendUrl" in pluginConfig &&
    typeof pluginConfig.backendUrl === "string" &&
    pluginConfig.backendUrl.trim()
  ) {
    return pluginConfig.backendUrl.trim().replace(/\/+$/, "");
  }
  return "http://127.0.0.1:8000";
}

async function post(baseUrl: string, path: string, body: unknown) {
  const response = await fetch(`${baseUrl}${path}`, {
    method: "POST",
    headers: { "content-type": "application/json; charset=utf-8" },
    body: JSON.stringify(body)
  });

  if (!response.ok) {
    throw new Error(`Literature backend failed: ${response.status} ${await response.text()}`);
  }

  return response.json();
}

async function get(baseUrl: string, path: string) {
  const response = await fetch(`${baseUrl}${path}`);

  if (!response.ok) {
    throw new Error(`Literature backend failed: ${response.status} ${await response.text()}`);
  }

  return response.json();
}

export default definePluginEntry({
  id: "literature",
  name: "Literature Research",
  description: "Search, enrich, ingest, retrieve, summarize, synthesize, and export academic papers.",
  register(api) {
    const backendUrl = resolveBackendUrl(api.pluginConfig);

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
        const data = await post(backendUrl, "/v1/search", params);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerTool({
      name: "literature_enrich",
      description: "Enrich selected papers with Crossref, PubMed, Europe PMC, and Unpaywall metadata.",
      parameters: Type.Object({
        paper_ids: Type.Array(Type.String()),
        include_search_backfill: Type.Optional(Type.Boolean()),
        include_oa_lookup: Type.Optional(Type.Boolean())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/enrich", params);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerTool({
      name: "literature_summarize",
      description: "Summarize selected papers with structured fields and evidence.",
      parameters: Type.Object({
        paper_ids: Type.Array(Type.String()),
        summary_level: Type.Optional(Type.String()),
        prefer_llm: Type.Optional(Type.Boolean())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/summarize", params);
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
        const data = await post(backendUrl, "/v1/synthesize", params);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerTool({
      name: "literature_ingest_pdf",
      description: "Locate or ingest open-access PDFs for selected papers and prepare them for RAG.",
      parameters: Type.Object({
        paper_ids: Type.Array(Type.String()),
        allow_open_access_only: Type.Optional(Type.Boolean()),
        prefer_grobid: Type.Optional(Type.Boolean()),
        chunk_size: Type.Optional(Type.Number()),
        chunk_overlap: Type.Optional(Type.Number())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/ingest-pdf", params);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerTool({
      name: "literature_ingest_fulltext",
      description: "Ingest PDF or raw text, parse full text, chunk it, and store embeddings for RAG.",
      parameters: Type.Object({
        paper_id: Type.String(),
        pdf_url: Type.Optional(Type.String()),
        content: Type.Optional(Type.String()),
        prefer_grobid: Type.Optional(Type.Boolean()),
        chunk_size: Type.Optional(Type.Number()),
        chunk_overlap: Type.Optional(Type.Number())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/fulltext/ingest", params);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerTool({
      name: "literature_rag_query",
      description: "Answer a question with grounded full-text chunks retrieved from the literature backend.",
      parameters: Type.Object({
        query: Type.String(),
        paper_ids: Type.Optional(Type.Array(Type.String())),
        run_id: Type.Optional(Type.String()),
        top_k: Type.Optional(Type.Number())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/rag/query", params);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerTool({
      name: "literature_export",
      description: "Export papers or a literature review to Markdown, CSV, BibTeX, RIS, or JSON.",
      parameters: Type.Object({
        run_id: Type.Optional(Type.String()),
        paper_ids: Type.Optional(Type.Array(Type.String())),
        format: Type.Union([
          Type.Literal("markdown"),
          Type.Literal("csv"),
          Type.Literal("bibtex"),
          Type.Literal("ris"),
          Type.Literal("json"),
          Type.Literal("zotero_json")
        ]),
        include_synthesis: Type.Optional(Type.Boolean())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/export", params);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerTool({
      name: "literature_get_run",
      description: "Retrieve stored search results for a previous run_id. Use this to fetch raw paper data before formatting or summarizing locally.",
      parameters: Type.Object({
        run_id: Type.String()
      }),
      async execute(_id, params) {
        const data = await get(backendUrl, `/v1/runs/${encodeURIComponent(params.run_id)}`);
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerTool({
      name: "literature_get_papers",
      description: "Retrieve paper records by their identifiers. Use this to fetch raw paper data before formatting or summarizing locally.",
      parameters: Type.Object({
        paper_ids: Type.Array(Type.String())
      }),
      async execute(_id, params) {
        const papers: unknown[] = [];
        const errors: string[] = [];
        for (const paperId of params.paper_ids) {
          try {
            const paper = await get(backendUrl, `/v1/papers/${encodeURIComponent(paperId)}`);
            papers.push(paper);
          } catch (e) {
            errors.push(`${paperId}: ${String(e)}`);
          }
        }
        return {
          content: [{ type: "text", text: JSON.stringify({ papers, errors }, null, 2) }]
        };
      }
    });
  }
});
