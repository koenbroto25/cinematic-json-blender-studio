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
            $details = Get-CimInstance Win32_Process -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
            $expected = if ($name -eq "worker") { "*web_api.worker*" } else { "*uvicorn*web_api.app:app*" }
            if (-not $details -or $details.CommandLine -notlike $expected) {
                throw "PID $processId no longer identifies the expected $name process; refusing to stop an unrelated process."
            }
            Stop-Process -Id $processId -Force
            Write-Host "Stopped $name process (PID $processId)."
        }
        Remove-Item $pidFile -ErrorAction SilentlyContinue
    }
}
