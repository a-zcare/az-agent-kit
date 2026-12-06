# AZ Agent Kit installer for Windows (PowerShell 5.1 or 7).
# Installs selected skills (by profile or name) into Codex or Claude Code skill folders.
# Works offline from a local checkout; it never downloads tools, models or MCP servers.
#
#   .\scripts\install.ps1 --profile developer --host codex --project C:\src\app --dry-run
#   .\scripts\install.ps1 status --host codex --project C:\src\app
#   .\scripts\install.ps1 rollback --host codex --project C:\src\app
$ErrorActionPreference = 'Stop'
$python = $null
foreach ($candidate in @(@('py', '-3'), @('python3'), @('python'))) {
    $exe = $candidate[0]
    if (Get-Command $exe -ErrorAction SilentlyContinue) {
        $extra = @($candidate | Select-Object -Skip 1)
        & $exe @extra -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>$null
        if ($LASTEXITCODE -eq 0) { $python = $candidate; break }
    }
}
if (-not $python) { Write-Error 'Python 3.9 or later is required (https://www.python.org/downloads/).'; exit 2 }
$exe = $python[0]; $extra = @($python | Select-Object -Skip 1)
& $exe @extra -c 'import yaml' 2>$null
if ($LASTEXITCODE -ne 0) { Write-Error "PyYAML is required: $exe $($extra -join ' ') -m pip install --user pyyaml==6.0.3"; exit 2 }
$action = 'install'
$rest = @($args)
if ($rest.Count -gt 0 -and @('install', 'update', 'status', 'rollback', 'uninstall') -contains $rest[0]) {
    $action = $rest[0]; $rest = @($rest | Select-Object -Skip 1)
}
& $exe @extra (Join-Path $PSScriptRoot 'azkit.py') skills $action @rest
exit $LASTEXITCODE
