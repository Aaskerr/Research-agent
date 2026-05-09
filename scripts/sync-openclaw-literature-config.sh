#!/usr/bin/env bash
set -euo pipefail

backend_url="${LITERATURE_BACKEND_URL:-http://127.0.0.1:8000}"
set_as_default=0
dry_run=0

command -v openclaw >/dev/null 2>&1 || { printf 'openclaw command not found in PATH.\n' >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { printf 'python3 command not found in PATH.\n' >&2; exit 1; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --backend-url)
      backend_url="${2:?missing value for --backend-url}"
      shift 2
      ;;
    --set-as-default)
      set_as_default=1
      shift
      ;;
    --dry-run)
      dry_run=1
      shift
      ;;
    -h|--help)
      cat <<'EOF'
Usage: scripts/sync-openclaw-literature-config.sh [options]

Options:
  --backend-url URL     Override the literature backend URL.
  --set-as-default      Mark the literature agent as default.
  --dry-run             Print the JSON patch without applying it.
  -h, --help            Show this help message.

Environment:
  LITERATURE_BACKEND_URL  Used when --backend-url is not provided.
EOF
      exit 0
      ;;
    *)
      printf 'Unknown argument: %s\n' "$1" >&2
      exit 1
      ;;
  esac
done

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
template_path="${repo_root}/openclaw.config.example.json"

current_subagents="$(openclaw config get agents.defaults.subagents --json 2>/dev/null || printf '{}')"
current_plugin="$(openclaw config get plugins.entries.literature --json 2>/dev/null || printf '{}')"
current_agents="$(openclaw config get agents.list --json 2>/dev/null || printf '[]')"

patch_json="$(
  TEMPLATE_PATH="$template_path" \
  BACKEND_URL="$backend_url" \
  SET_AS_DEFAULT="$set_as_default" \
  CURRENT_SUBAGENTS="$current_subagents" \
  CURRENT_PLUGIN="$current_plugin" \
  CURRENT_AGENTS="$current_agents" \
  python3 - <<'PY'
import json
import os
from copy import deepcopy


def merge(base, override):
    if isinstance(base, dict) and isinstance(override, dict):
        merged = dict(base)
        for key, value in override.items():
            if key in merged:
                merged[key] = merge(merged[key], value)
            else:
                merged[key] = value
        return merged
    return deepcopy(override)


with open(os.environ["TEMPLATE_PATH"], "r", encoding="utf-8") as fh:
    template = json.load(fh)

backend_url = os.environ["BACKEND_URL"]
set_as_default = os.environ["SET_AS_DEFAULT"] == "1"

desired_subagents = template["agents"]["defaults"]["subagents"]
desired_plugin = merge(
    template["plugins"]["entries"]["literature"],
    {"config": {"backendUrl": backend_url}},
)

desired_agents = []
for agent in template["agents"]["list"]:
    item = deepcopy(agent)
    if not set_as_default and item.get("id") == "literature":
        item.pop("default", None)
    desired_agents.append(item)

current_subagents = json.loads(os.environ["CURRENT_SUBAGENTS"])
current_plugin = json.loads(os.environ["CURRENT_PLUGIN"])
current_agents = json.loads(os.environ["CURRENT_AGENTS"])

merged_agents = list(current_agents)
for desired_agent in desired_agents:
    for idx, existing in enumerate(merged_agents):
        if existing.get("id") == desired_agent.get("id"):
            merged_agents[idx] = merge(existing, desired_agent)
            break
    else:
        merged_agents.append(desired_agent)

patch = {
    "agents": {
        "defaults": {
            "subagents": merge(current_subagents, desired_subagents),
        },
        "list": merged_agents,
    },
    "plugins": {
        "entries": {
            "literature": merge(current_plugin, desired_plugin),
        }
    },
}

print(json.dumps(patch, ensure_ascii=False))
PY
)"

if [[ "$dry_run" == "1" ]]; then
  printf '%s\n' "$patch_json"
  exit 0
fi

printf '%s' "$patch_json" | openclaw config patch --stdin
openclaw config validate

printf 'Synced literature agents and plugin entry into the active OpenClaw config.\n'
printf 'Backend URL: %s\n' "$backend_url"
if [[ "$set_as_default" == "1" ]]; then
  printf 'The literature agent is marked as default.\n'
else
  printf 'The literature agent default flag was left unchanged unless it already existed.\n'
fi
