param(
  [string]$BasePath = "D:\SwayZone_Ops",
  [string]$VenvPath = ""
)

Set-Location $BasePath
Set-Content -Path (Join-Path $BasePath "identity.txt") -Value "SwayZone" -Encoding utf8
Write-Host "Identity set to SwayZone"

# Validate JSON parse
try {
  Get-Content (Join-Path $BasePath "mcp_config.json") -Raw | ConvertFrom-Json | Out-Null
  Write-Host "mcp_config.json parsed successfully"
} catch {
  Write-Host "ERROR: mcp_config.json failed to parse" -ForegroundColor Red
}