# AZ Agent Kit installer for Windows (PowerShell 5.1 or 7).
# Installs selected skills (by profile or name) into Codex or Claude Code skill folders.
# Works offline from a local checkout; it never downloads tools, models or MCP servers.
#
#   .\scripts\install.ps1 --profile developer --host codex --project C:\src\app --dry-run
#   .\scripts\install.ps1 status --host codex --project C:\src\app
#   .\scripts\install.ps1 rollback --host codex --project C:\src\app
$ErrorActionPreference = 'Stop'
# Prefer the Python on PATH (the active virtual environment or setup), then the py launcher.
$python = $null
$fallback = $null
foreach ($candidate in @('python', 'python3', 'py -3')) {
    $parts = $candidate -split ' '
    $exe = $parts[0]
    if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
    $extra = @($parts | Select-Object -Skip 1)
    & $exe @extra -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>$null
    if ($LASTEXITCODE -ne 0) { continue }
    if (-not $fallback) { $fallback = $candidate }
    & $exe @extra -c 'import yaml' 2>$null
    if ($LASTEXITCODE -eq 0) { $python = $candidate; break }
}
if (-not $python) {
    if ($fallback) {
        Write-Error "PyYAML is required: $fallback -m pip install --user pyyaml==6.0.3"
    } else {
        Write-Error 'Python 3.9 or later is required (https://www.python.org/downloads/).'
    }
    exit 2
}
$parts = $python -split ' '
$exe = $parts[0]; $extra = @($parts | Select-Object -Skip 1)
$action = 'install'
$rest = @($args)
if ($rest.Count -gt 0 -and @('install', 'update', 'status', 'rollback', 'uninstall') -contains $rest[0]) {
    $action = $rest[0]; $rest = @($rest | Select-Object -Skip 1)
}
& $exe @extra (Join-Path $PSScriptRoot 'azkit.py') skills $action @rest
exit $LASTEXITCODE
