## OVERVIEW
Thin TypeScript OpenClaw plugin — HTTP tool adapters that forward calls to the Python backend. No business logic.

## STRUCTURE
```
openclaw-literature-plugin/
├── index.ts                  # Plugin entry: tool registrations, HTTP forwarders
├── openclaw.plugin.json      # Manifest: tools, skills, contracts
├── package.json              # Dependencies, build scripts, OpenClaw fields
├── tsconfig.json             # TypeScript strict config
├── dist/                     # Compiled runtime entry (dist/index.js)
└── skills/                   # Agent SKILL.md definitions (6 agents)
    ├── literature-research/  # Orchestrator agent
    ├── literature-searcher/  # Search agent
    ├── literature-reader/    # PDF/RAG agent
    ├── literature-writer/    # Cluster/export agent
    ├── literature-analyst/   # PDF summarization + deep analysis agent (NEW)
    └── literature-presenter/ # HTML presentation generation agent (NEW)
```

## WHERE TO LOOK
| Task | Location | Notes |
|------|----------|-------|
| Add new tool | `index.ts` + `openclaw.plugin.json` + relevant `SKILL.md` | Update ALL three |
| Change agent tool set | `skills/*/SKILL.md` + config templates | Also update `openclaw.config.example.json` and `.openclaw-docker/openclaw.template.json` |
| Change manifest | `openclaw.plugin.json` | Verify official docs first — never guess manifest fields |
| Debug tool routing | Check agent `tools.allow` in config templates | `deny` removal alone insufficient; must be in `allow` |
| Add new agent | `skills/*/SKILL.md` + config templates | One SKILL.md per agent directory |

## CONVENTIONS
- Plugin is a TOOL ADAPTER only — HTTP forwarders, zero business logic
- Tool surface change → update: `index.ts` + `openclaw.plugin.json` + `SKILL.md` + both config templates
- Skill names: lowercase, digits, hyphens only; must match folder names
- Never guess manifest field shapes (`skills`, `contracts`, `configSchema`) — check official docs
- Never guess `package.json` OpenClaw fields (`extensions`, `runtimeExtensions`) — check official docs
- Rebuild `dist/` after any code change; never leave stale runtime artifacts
- Runtime entry source: `index.ts` → compiled to `dist/index.js`
- Two new agents were added (2026-05): `literature-analyst` (PDF summarization + RAG) and `literature-presenter` (HTML generation). Their tools follow the same HTTP-forwarder pattern as all other tools.

## ANTI-PATTERNS
- NEVER put search/parsing/clustering/export logic in the plugin (use backend)
- NEVER change plugin without verifying official OpenClaw docs first
- NEVER guess plugin install commands, skill discovery behavior, or CLI behavior
- NEVER treat `.openclaw-docker/openclaw.json` as editable source
- NEVER casually change runtime plugin path (`/opt/openclaw-literature-plugin` in Docker)

## CRITICAL: Check docs before editing
Before changing ANY of these files, verify official OpenClaw docs:
- Manifest: `openclaw.plugin.json`, `package.json`
- Plugin code: `index.ts`, `skills/*/SKILL.md`
- Config: `openclaw.config.example.json`, `.openclaw-docker/openclaw.template.json`
- Docker: `Dockerfile.openclaw`, `docker-compose.yml`

Official docs:
- https://docs.openclaw.ai/plugins/building-plugins
- https://docs.openclaw.ai/plugins/manifest
- https://docs.openclaw.ai/tools/plugin
- https://docs.openclaw.ai/tools/skills

## COMMANDS
```powershell
cd openclaw-literature-plugin
npm install
npm run check
npm run build

# Validation
powershell -ExecutionPolicy Bypass -File ../scripts/check-openclaw-plugin.ps1
```

## NOTES
- Docker: plugin installed at `/opt/openclaw-literature-plugin` via `openclaw plugins install -l`
- `.openclaw-docker/extensions/` may be empty — normal in Docker mode
- `http://127.0.0.1:18789/healthz` is the most reliable Docker readiness check
- When config behaves oddly: inspect `.openclaw-docker/openclaw.json`, `.last-good`, and gateway logs before assuming template is wrong
