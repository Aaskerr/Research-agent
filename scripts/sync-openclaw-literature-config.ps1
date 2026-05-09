param(
    [string]$BackendUrl = "",
    [switch]$SetAsDefault,
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($BackendUrl)) {
    $BackendUrl = $env:LITERATURE_BACKEND_URL
}
if ([string]::IsNullOrWhiteSpace($BackendUrl)) {
    $BackendUrl = "http://127.0.0.1:8000"
}

function Get-RepoPath([string]$RelativePath) {
    return Join-Path (Split-Path $PSScriptRoot -Parent) $RelativePath
}

function Invoke-OpenClawJsonGet {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,
        [Parameter(Mandatory = $true)]
        [object]$DefaultValue
    )

    $output = & openclaw config get $Path --json 2>$null
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace(($output | Out-String))) {
        return $DefaultValue
    }

    return ($output | Out-String | ConvertFrom-Json -AsHashtable -Depth 100)
}

function Merge-Hashtable {
    param(
        [object]$BaseValue,
        [object]$OverrideValue
    )

    if ($BaseValue -is [hashtable] -and $OverrideValue -is [hashtable]) {
        $merged = @{}
        foreach ($key in $BaseValue.Keys) {
            $merged[$key] = $BaseValue[$key]
        }
        foreach ($key in $OverrideValue.Keys) {
            if ($merged.ContainsKey($key)) {
                $merged[$key] = Merge-Hashtable -BaseValue $merged[$key] -OverrideValue $OverrideValue[$key]
            }
            else {
                $merged[$key] = $OverrideValue[$key]
            }
        }
        return $merged
    }

    return $OverrideValue
}

function Get-AgentIndex {
    param(
        [object[]]$Agents,
        [string]$AgentId
    )

    for ($index = 0; $index -lt $Agents.Count; $index++) {
        if ($Agents[$index].id -eq $AgentId) {
            return $index
        }
    }

    return -1
}

$templatePath = Get-RepoPath "openclaw.config.example.json"
$template = Get-Content $templatePath -Raw | ConvertFrom-Json -AsHashtable -Depth 100

$desiredSubagentDefaults = $template.agents.defaults.subagents
$desiredPluginEntry = $template.plugins.entries.literature
$desiredPluginEntry = Merge-Hashtable -BaseValue $desiredPluginEntry -OverrideValue @{
    config = @{
        backendUrl = $BackendUrl
    }
}

$desiredAgents = @()
foreach ($agent in $template.agents.list) {
    $copy = Merge-Hashtable -BaseValue @{} -OverrideValue $agent
    if (-not $SetAsDefault -and $copy.id -eq "literature" -and $copy.ContainsKey("default")) {
        $copy.Remove("default")
    }
    $desiredAgents += $copy
}

$currentSubagentDefaults = Invoke-OpenClawJsonGet -Path "agents.defaults.subagents" -DefaultValue @{}
$currentPluginEntry = Invoke-OpenClawJsonGet -Path "plugins.entries.literature" -DefaultValue @{}
$currentAgents = @(Invoke-OpenClawJsonGet -Path "agents.list" -DefaultValue @())

$mergedSubagentDefaults = Merge-Hashtable -BaseValue $currentSubagentDefaults -OverrideValue $desiredSubagentDefaults
$mergedPluginEntry = Merge-Hashtable -BaseValue $currentPluginEntry -OverrideValue $desiredPluginEntry
$mergedAgents = @($currentAgents)

foreach ($desiredAgent in $desiredAgents) {
    $index = Get-AgentIndex -Agents $mergedAgents -AgentId $desiredAgent.id
    if ($index -ge 0) {
        $mergedAgents[$index] = Merge-Hashtable -BaseValue $mergedAgents[$index] -OverrideValue $desiredAgent
    }
    else {
        $mergedAgents += $desiredAgent
    }
}

$patch = @{
    agents = @{
        defaults = @{
            subagents = $mergedSubagentDefaults
        }
        list = $mergedAgents
    }
    plugins = @{
        entries = @{
            literature = $mergedPluginEntry
        }
    }
}

$patchJson = $patch | ConvertTo-Json -Depth 100

if ($DryRun) {
    Write-Output $patchJson
    exit 0
}

$patchJson | & openclaw config patch --stdin
if ($LASTEXITCODE -ne 0) {
    throw "Failed to patch OpenClaw config."
}

& openclaw config validate
if ($LASTEXITCODE -ne 0) {
    throw "OpenClaw config validation failed after patching."
}

Write-Host "Synced literature agents and plugin entry into the active OpenClaw config."
Write-Host "Backend URL: $BackendUrl"
if ($SetAsDefault) {
    Write-Host "The literature agent is marked as default."
}
else {
    Write-Host "The literature agent default flag was left unchanged unless it already existed."
}
