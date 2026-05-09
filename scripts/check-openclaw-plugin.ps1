param(
  [string]$PluginId = "literature"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$checks = @(
  @{
    Title = "Enabled plugins"
    Args = @("plugins", "list", "--enabled", "--json")
  },
  @{
    Title = "Plugin runtime inspect"
    Args = @("plugins", "inspect", $PluginId, "--json")
  },
  @{
    Title = "Plugin doctor"
    Args = @("plugins", "doctor")
  },
  @{
    Title = "Skill info"
    Args = @("skills", "info", "literature-research")
  }
)

foreach ($check in $checks) {
  Write-Host "=== $($check.Title) ==="
  docker compose run --rm openclaw-cli @($check.Args)
  if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
  }
  Write-Host ""
}

Write-Host "=== Gateway health ==="
$response = Invoke-WebRequest -Uri "http://127.0.0.1:18789/healthz" -UseBasicParsing
Write-Host "HTTP $($response.StatusCode)"
if ($response.StatusCode -ne 200) {
  exit 1
}
