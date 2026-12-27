[CmdletBinding()]
param([string]$Workspace = ".local-production")
$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$WorkspacePath = if ([System.IO.Path]::IsPathRooted($Workspace)) { $Workspace } else { Join-Path $RepoRoot $Workspace }
$RuntimeDir = Join-Path $WorkspacePath "runtime"
foreach ($name in @("worker","api")) {
    $pidFile = Join-Path $RuntimeDir "$name.pid"
    if (Test-Path $pidFile) {
        $processId = [int](Get-Content $pidFile -Raw).Trim()
        $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
        if ($process) {
            Stop-Process -Id $processId -Force
            Write-Host "Stopped $name process (PID $processId)."
        }
        Remove-Item $pidFile -ErrorAction SilentlyContinue
    }
}
