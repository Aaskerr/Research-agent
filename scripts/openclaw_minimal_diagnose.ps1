param(
  [int]$TimeoutSec = 15
)

$ErrorActionPreference = "Stop"

function Write-Step {
  param([string]$Title)
  Write-Host ""
  Write-Host "=== $Title ==="
}

function Invoke-Step {
  param(
    [string]$Name,
    [scriptblock]$Action
  )

  Write-Step $Name
  try {
    $global:LASTEXITCODE = 0
    & $Action
    if ($global:LASTEXITCODE -ne 0) {
      throw "Command exited with code $global:LASTEXITCODE"
    }
  } catch {
    Write-Host "FAILED: $($_.Exception.Message)"
  }
}

$config = Get-Content -Encoding utf8 .openclaw-docker\openclaw.json | ConvertFrom-Json
$gatewayToken = $config.gateway.auth.token
$searchBody = @{
  tool = "literature_search"
  args = @{
    query = "medical rag"
    sources = @("demo")
    limit = 1
  }
} | ConvertTo-Json -Depth 8 -Compress

Invoke-Step "1. Compose service status" {
  docker compose ps -a
}

Invoke-Step "2. Gateway HTTP health from openclaw container" {
  docker exec research-agent-openclaw-gateway-1 node -e "const ctl=new AbortController(); setTimeout(()=>ctl.abort(),$($TimeoutSec * 1000)); fetch('http://127.0.0.1:18789/healthz',{signal:ctl.signal}).then(async r=>{console.log('healthz',r.status); console.log(await r.text())}).catch(e=>{console.error(String(e)); process.exit(1)})"
}

Invoke-Step "3. Gateway ready probe from openclaw container" {
  docker exec research-agent-openclaw-gateway-1 node -e "const ctl=new AbortController(); setTimeout(()=>ctl.abort(),$($TimeoutSec * 1000)); fetch('http://127.0.0.1:18789/readyz',{headers:{authorization:'Bearer $gatewayToken'},signal:ctl.signal}).then(async r=>{console.log('readyz',r.status); console.log(await r.text())}).catch(e=>{console.error(String(e)); process.exit(1)})"
}

Invoke-Step "4. Gateway root page from host" {
  $response = Invoke-WebRequest -UseBasicParsing -Uri http://127.0.0.1:18789 -TimeoutSec $TimeoutSec
  "Status: $($response.StatusCode)"
  if ($response.Content.Length -gt 120) {
    $response.Content.Substring(0, 120)
  } else {
    $response.Content
  }
}

Invoke-Step "5. Backend health from openclaw container" {
  docker exec research-agent-openclaw-gateway-1 node -e "fetch('http://literature-backend:8000/health').then(async r=>{console.log(r.status); console.log(await r.text())}).catch(e=>{console.error(e); process.exit(1)})"
}

Invoke-Step "6. Literature plugin enabled" {
  docker exec research-agent-openclaw-gateway-1 sh -lc "openclaw plugins list | grep -A2 -B1 literature || true"
}

Invoke-Step "7. /tools/invoke minimal invalid request" {
  try {
    Invoke-WebRequest `
      -UseBasicParsing `
      -Method Get `
      -Uri http://127.0.0.1:18789/tools/invoke `
      -TimeoutSec $TimeoutSec
  } catch {
    if ($_.Exception.Response) {
      "HTTP Status: $([int]$_.Exception.Response.StatusCode)"
    } else {
      "Error: $($_.Exception.Message)"
    }
  }
}

Invoke-Step "8. /tools/invoke literature_search demo request" {
  $headers = @{ Authorization = "Bearer $gatewayToken" }
  try {
    $response = Invoke-WebRequest `
      -UseBasicParsing `
      -Method Post `
      -Uri http://127.0.0.1:18789/tools/invoke `
      -Headers $headers `
      -ContentType "application/json; charset=utf-8" `
      -Body $searchBody `
      -TimeoutSec $TimeoutSec
    "HTTP Status: $($response.StatusCode)"
    $response.Content
  } catch {
    if ($_.Exception.Response) {
      $stream = $_.Exception.Response.GetResponseStream()
      $reader = New-Object System.IO.StreamReader($stream)
      try {
        "HTTP Status: $([int]$_.Exception.Response.StatusCode)"
        $reader.ReadToEnd()
      } finally {
        $reader.Dispose()
        $stream.Dispose()
      }
    } else {
      "Error: $($_.Exception.Message)"
    }
  }
}

Invoke-Step "9. Recent backend logs" {
  docker compose logs --tail 40 literature-backend
}

Invoke-Step "10. Recent gateway logs" {
  docker compose logs --tail 60 openclaw-gateway
}
