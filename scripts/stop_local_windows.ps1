[CmdletBinding()]
param([string]$Workspace = ".local-production")
$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$WorkspacePath = if ([System.IO.Path]::IsPathRooted($Workspace)) { $Workspace } else { Join-Path $RepoRoot $Workspace }
$RuntimeDir = Join-Path $WorkspacePath "runtime"
$dbPath = Join-Path $WorkspacePath "control\jobs.sqlite3"
if (Test-Path $dbPath) {
    $python = (Get-Command python -ErrorAction Stop).Source
    $runningCount = & $python -c "import sqlite3,sys; db=sqlite3.connect(sys.argv[1]); print(db.execute('SELECT COUNT(*) FROM render_jobs WHERE status = ?', ('RUNNING',)).fetchone()[0])" $dbPath
    if ($LASTEXITCODE -ne 0) { throw "Could not inspect the local render queue; refusing to stop services." }
    if ([int]$runningCount -gt 0) { throw "A render job is RUNNING. Wait for completion or request cancellation in the browser before stopping the local services." }
}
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
