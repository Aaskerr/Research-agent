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

function toolResult(details: unknown) {
  return {
    details,
    content: [{ type: "text" as const, text: JSON.stringify(details, null, 2) }]
  };
}

function asParamsRecord(params: unknown): Record<string, unknown> {
  if (!params || typeof params !== "object") {
    return {};
  }
  return params as Record<string, unknown>;
}

export default definePluginEntry({
  id: "literature",
  name: "Literature Research",
  description: "Search, enrich, ingest, retrieve, cluster, export, and deliver academic papers.",
  register(api) {
    const backendUrl = resolveBackendUrl(api.pluginConfig);

    api.registerTool({
      name: "literature_search",
      label: "Literature Search",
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
        return toolResult(data);
      }
    });

    api.registerTool({
      name: "literature_enrich",
      label: "Literature Enrich",
      description: "Enrich selected papers with Crossref, PubMed, Europe PMC, and Unpaywall metadata.",
      parameters: Type.Object({
        paper_ids: Type.Array(Type.String()),
        include_search_backfill: Type.Optional(Type.Boolean()),
        include_oa_lookup: Type.Optional(Type.Boolean())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/enrich", params);
        return toolResult(data);
      }
    });

    api.registerTool({
      name: "literature_cluster_papers",
      label: "Literature Cluster Papers",
      description: "Cluster selected papers by method, topic, and year. Returns clustering results and per-paper metadata summaries. Use the clusters as scaffolding to write your own literature review — do NOT use the markdown field from the response.",
      parameters: Type.Object({
        paper_ids: Type.Array(Type.String()),
        focus: Type.Optional(Type.String()),
        format: Type.Optional(Type.String())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/synthesize", params);
        return toolResult(data);
      }
    });

    api.registerTool({
      name: "literature_ingest_pdf",
      label: "Literature Ingest PDF",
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
        return toolResult(data);
      }
    });

    api.registerTool({
      name: "literature_ingest_fulltext",
      label: "Literature Ingest Fulltext",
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
        return toolResult(data);
      }
    });

    api.registerTool({
      name: "literature_rag_query",
      label: "Literature RAG Query",
      description: "Answer a question with grounded full-text chunks retrieved from the literature backend.",
      parameters: Type.Object({
        query: Type.String(),
        paper_ids: Type.Optional(Type.Array(Type.String())),
        run_id: Type.Optional(Type.String()),
        top_k: Type.Optional(Type.Number())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/rag/query", params);
        return toolResult(data);
      }
    });

    api.registerTool({
      name: "literature_summarize_paper",
      label: "Summarize Paper",
      description: "Generate a structured summary for previously uploaded or ingested papers. Returns one-sentence summary, research problem, method, findings, and limitations per paper. Use after literature_upload_pdf.",
      parameters: Type.Object({
        paper_ids: Type.Array(Type.String()),
        summary_level: Type.Optional(Type.Union([Type.Literal("brief"), Type.Literal("detailed")])),
        prefer_llm: Type.Optional(Type.Boolean())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/papers/summarize", params);
        return toolResult(data);
      }
    });

    api.registerTool({
      name: "literature_upload_pdf",
      label: "Literature Upload PDF",
      description: "Process a user-uploaded PDF. Downloads the PDF from the given URL, parses full text, chunks, embeds, and stores for RAG. Returns a paper_id for subsequent literature_rag_query calls. Use this when a user uploads a PDF file (e.g. attach in chat).",
      parameters: Type.Object({
        upload_url: Type.String(),
        title: Type.Optional(Type.String())
      }),
      async execute(_id, params) {
        const input = asParamsRecord(params);
        const uploadUrl = typeof input.upload_url === "string" ? input.upload_url : "";
        const title = typeof input.title === "string" ? input.title : undefined;

        if (!uploadUrl) {
          throw new Error("upload_url is required");
        }

        const response = await fetch(uploadUrl);
        const pdfBuffer = await response.arrayBuffer();
        const formData = new FormData();
        formData.append("file", new Blob([pdfBuffer], { type: "application/pdf" }), "upload.pdf");
        if (title) {
          formData.append("title", title);
        }
        const result = await fetch(`${backendUrl}/v1/upload/pdf`, {
          method: "POST",
          body: formData,
        });
        if (!result.ok) {
          throw new Error(`Upload backend failed: ${result.status} ${await result.text()}`);
        }
        const data = await result.json();
        return toolResult(data);
      }
    });

    api.registerTool({
      name: "literature_generate_html",
      label: "Generate HTML Presentation",
      description: "Generate a beautiful, self-contained HTML presentation page from paper data. Choose style (modern/academic/minimal). The HTML uses inline CSS and is ready to open in any browser.",
      parameters: Type.Object({
        paper_ids: Type.Optional(Type.Array(Type.String())),
        run_id: Type.Optional(Type.String()),
        title: Type.String(),
        description: Type.Optional(Type.String()),
        style: Type.Optional(Type.Union([
          Type.Literal("modern"), Type.Literal("academic"), Type.Literal("minimal")
        ])),
        sections: Type.Optional(Type.Array(Type.String())),
        language: Type.Optional(Type.String())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/presentations/generate", params);
        return toolResult(data);
      }
    });

    api.registerTool({
      name: "literature_export",
      label: "Literature Export",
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
        return toolResult(data);
      }
    });

    api.registerTool({
      name: "literature_get_papers",
      label: "Literature Get Papers",
      description: "Retrieve paper data by run_id (fetch all papers from a previous search) or paper_ids (fetch specific papers by ID). Use this to get raw paper JSON before formatting or summarising yourself.",
      parameters: Type.Object({
        run_id: Type.Optional(Type.String()),
        paper_ids: Type.Optional(Type.Array(Type.String()))
      }),
      async execute(_id, params) {
        const input = asParamsRecord(params);
        const runId = typeof input.run_id === "string" ? input.run_id : undefined;
        const paperIds = Array.isArray(input.paper_ids)
          ? input.paper_ids.filter((paperId): paperId is string => typeof paperId === "string")
          : [];

        if (runId) {
          const data = await get(backendUrl, `/v1/runs/${encodeURIComponent(runId)}`);
          return toolResult(data);
        }

        const papers: unknown[] = [];
        const errors: string[] = [];
        for (const paperId of paperIds) {
          try {
            const paper = await get(backendUrl, `/v1/papers/${encodeURIComponent(paperId)}`);
            papers.push(paper);
          } catch (e) {
            errors.push(`${paperId}: ${String(e)}`);
          }
        }
        return toolResult({ papers, errors });
      }
    });

    api.registerTool({
      name: "literature_save_download",
      label: "Literature Save Download",
      description: "Save any text content (summaries, reviews, analysis, formatted exports) as a downloadable file. Returns a download_url. Use 'MEDIA: <download_url>' in your reply to deliver the file as a native attachment on any channel. Do NOT use write or exec for saving files.",
      parameters: Type.Object({
        filename: Type.String(),
        content: Type.String(),
        media_type: Type.Optional(Type.String())
      }),
      async execute(_id, params) {
        const data = await post(backendUrl, "/v1/downloads/save", params);
        data.download_url = `http://127.0.0.1:18789/literature/downloads/${encodeURIComponent(data.filename)}`;
        return toolResult(data);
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

    api.registerHttpRoute({
      path: "/literature/upload-pdf",
      auth: "plugin",
      match: "exact",
      handler: async (_req, res) => {
        if (_req.method !== "POST") {
          res.statusCode = 405;
          res.end("method not allowed");
          return true;
        }
        const chunks: Buffer[] = [];
        for await (const chunk of _req) {
          chunks.push(Buffer.from(chunk));
        }
        const body = Buffer.concat(chunks);
        try {
          const upstream = await fetch(`${backendUrl}/v1/upload/pdf`, {
            method: "POST",
            headers: {
              "content-type": _req.headers["content-type"] ?? "application/pdf",
              "content-length": String(body.length),
            },
            body,
          });
          res.statusCode = upstream.status;
          res.setHeader("content-type", "application/json; charset=utf-8");
          res.end(await upstream.text());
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
