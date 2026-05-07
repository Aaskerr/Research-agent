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
  description: "Search, enrich, ingest, retrieve, cluster, export, and deliver academic papers.",
  register(api) {
    const backendUrl = resolveBackendUrl(api.pluginConfig);

    api.registerTool({
      name: "literature_search",
      description: "Search academic papers from scholarly sources and return ranked results. Start with a specific query; if no results or too few, broaden and retry. Search ONE query at a time — do NOT fire multiple searches in parallel. Stop once you have enough papers.",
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
      name: "literature_cluster_papers",
      description: "Cluster selected papers by method, topic, and year. Returns clustering results and per-paper metadata summaries. Use the clusters as scaffolding to write your own literature review — do NOT use the markdown field from the response.",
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
      description: "Export paper records from the repository as BibTeX, RIS, or Zotero JSON. For Markdown, CSV, JSON, or your own generated content (reviews, summaries, analysis), use literature_save_download instead.",
      parameters: Type.Object({
        run_id: Type.Optional(Type.String()),
        paper_ids: Type.Optional(Type.Array(Type.String())),
        format: Type.Union([
          Type.Literal("bibtex"),
          Type.Literal("ris"),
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
      name: "literature_get_papers",
      description: "Retrieve paper data by run_id (fetch all papers from a previous search) or paper_ids (fetch specific papers by ID). Use this to get raw paper JSON before formatting or summarising yourself.",
      parameters: Type.Object({
        run_id: Type.Optional(Type.String()),
        paper_ids: Type.Optional(Type.Array(Type.String()))
      }),
      async execute(_id, params) {
        if (params.run_id) {
          const data = await get(backendUrl, `/v1/runs/${encodeURIComponent(params.run_id)}`);
          return {
            content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
          };
        }
        const papers: unknown[] = [];
        const errors: string[] = [];
        for (const paperId of (params.paper_ids ?? [])) {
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

    api.registerTool({
      name: "literature_save_download",
      description: "Save any text content (summaries, reviews, analysis, formatted exports) as a downloadable file. Returns a download_url. Use 'MEDIA: <download_url>' in your reply to deliver the file as a native attachment on any channel. Do NOT use write or exec for saving files.",
      parameters: Type.Object({
        filename: Type.String(),
        content: Type.String(),
        media_type: Type.Optional(Type.String())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/downloads/save", params);
        data.download_url = `http://127.0.0.1:18789/literature/downloads/${encodeURIComponent(data.filename)}`;
        return {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }]
        };
      }
    });

    api.registerHttpRoute({
      path: "/literature/downloads/",
      auth: "plugin",
      match: "prefix",
      handler: async (_req, res) => {
        const rawUrl = _req.url ?? "";
        const filename = rawUrl.replace(/^\/literature\/downloads\//, "");
        if (!filename) {
          res.statusCode = 400;
          res.end("missing filename");
          return true;
        }
        try {
          const upstream = await fetch(`${backendUrl}/v1/downloads/${encodeURIComponent(filename)}`);
          if (!upstream.ok) {
            res.statusCode = upstream.status;
            res.end("file not found");
            return true;
          }
          const contentType = upstream.headers.get("content-type") ?? "application/octet-stream";
          res.setHeader("content-type", contentType);
          res.setHeader("content-disposition", `attachment; filename="${filename}"`);
          const buf = Buffer.from(await upstream.arrayBuffer());
          res.end(buf);
          return true;
        } catch {
          res.statusCode = 502;
          res.end("backend unavailable");
          return true;
        }
      }
    });
  }
});
