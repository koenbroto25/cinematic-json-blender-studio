[CmdletBinding()]
param(
    [string]$PythonExe = "python",
    [string]$Workspace = ".local-production",
    [string]$BlenderExe = "",
    [string]$InkscapeExe = "",
    [string]$FFmpegExe = "",
    [string]$FFprobeExe = "",
    [int]$Port = 8080
)
$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $RepoRoot
function Resolve-Tool([string]$Explicit, [string]$CommandName, [string[]]$Fallbacks) {
    if ($Explicit) {
        if (-not (Test-Path -LiteralPath $Explicit -PathType Leaf)) { throw "Executable not found: $Explicit" }
        return (Resolve-Path -LiteralPath $Explicit).Path
    }
    $cmd = Get-Command $CommandName -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    foreach ($candidate in $Fallbacks) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { return (Resolve-Path -LiteralPath $candidate).Path }
    }
    throw "$CommandName was not found on PATH. Install it or pass its executable path."
}
if (-not $env:CINEMATIC_USERNAME -or -not $env:CINEMATIC_PASSWORD) {
    throw "Set CINEMATIC_USERNAME and CINEMATIC_PASSWORD in this PowerShell session before starting the private local browser pilot."
}
if ($env:CINEMATIC_PASSWORD.Length -lt 16) { throw "CINEMATIC_PASSWORD must be at least 16 characters for the local pilot." }
$Python = (Get-Command $PythonExe -ErrorAction Stop).Source
$PythonVersion = & $Python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($LASTEXITCODE -ne 0 -or [version]$PythonVersion -lt [version]"3.13") { throw "Python 3.13+ is required; found $PythonVersion" }
& $Python -c "import fastapi, uvicorn, jsonschema, PIL"
if ($LASTEXITCODE -ne 0) { throw "Python dependencies are missing. Run: python -m pip install -e .; python -m pip install -r requirements-test.txt" }
$env:BLENDER_PATH = Resolve-Tool $BlenderExe "blender" @(
    "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
    "C:\Program Files\Blender Foundation\Blender\blender.exe"
)
$env:INKSCAPE_PATH = Resolve-Tool $InkscapeExe "inkscape" @("C:\Program Files\Inkscape\bin\inkscape.exe")
$env:FFMPEG_PATH = Resolve-Tool $FFmpegExe "ffmpeg" @()
$env:FFPROBE_PATH = Resolve-Tool $FFprobeExe "ffprobe" @()
$WorkspacePath = if ([System.IO.Path]::IsPathRooted($Workspace)) { $Workspace } else { Join-Path $RepoRoot $Workspace }
New-Item -ItemType Directory -Force -Path $WorkspacePath | Out-Null
$WorkspacePath = (Resolve-Path $WorkspacePath).Path
$env:CINEMATIC_WORKSPACE = $WorkspacePath
$env:PYTHONPATH = $RepoRoot + [System.IO.Path]::PathSeparator + $env:PYTHONPATH
$RuntimeDir = Join-Path $WorkspacePath "runtime"
New-Item -ItemType Directory -Force -Path $RuntimeDir | Out-Null
$ApiLog = Join-Path $RuntimeDir "api.stdout.log"
$ApiErr = Join-Path $RuntimeDir "api.stderr.log"
$WorkerLog = Join-Path $RuntimeDir "worker.stdout.log"
$WorkerErr = Join-Path $RuntimeDir "worker.stderr.log"
$ApiPid = Join-Path $RuntimeDir "api.pid"
$WorkerPid = Join-Path $RuntimeDir "worker.pid"
foreach ($pidFile in @($ApiPid, $WorkerPid)) {
    if (Test-Path $pidFile) {
        $existingId = [int](Get-Content $pidFile -Raw).Trim()
        $existing = Get-CimInstance Win32_Process -Filter "ProcessId = $existingId" -ErrorAction SilentlyContinue
        if ($existing -and (($existing.CommandLine -like "*web_api.worker*") -or ($existing.CommandLine -like "*uvicorn*web_api.app:app*"))) {
            throw "A local studio process is already recorded (PID $existingId). Stop it with scripts\stop_local_windows.ps1 before starting again."
        }
        Remove-Item $pidFile -ErrorAction SilentlyContinue
    }
}
$listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($listener) { throw "Port $Port is already in use. Stop the existing service or choose another -Port." }
$Api = Start-Process -FilePath $Python -ArgumentList @("-m","uvicorn","web_api.app:app","--host","127.0.0.1","--port","$Port","--workers","1") -WorkingDirectory $RepoRoot -RedirectStandardOutput $ApiLog -RedirectStandardError $ApiErr -PassThru
$Api.Id | Set-Content -Encoding ascii $ApiPid
try {
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 2
            if ($health.status -eq "ok") { $ready = $true; break }
        } catch {}
        if ($Api.HasExited) { throw "API exited during startup. Inspect $ApiErr" }
    }
    if (-not $ready) { throw "API did not become healthy within 30 seconds. Inspect $ApiErr" }
    $Worker = Start-Process -FilePath $Python -ArgumentList @("-m","web_api.worker") -WorkingDirectory $RepoRoot -RedirectStandardOutput $WorkerLog -RedirectStandardError $WorkerErr -PassThru
    $Worker.Id | Set-Content -Encoding ascii $WorkerPid
    $workerReady = $false
    for ($i = 0; $i -lt 15; $i++) {
        Start-Sleep -Seconds 1
        if ($Worker.HasExited) { throw "Worker exited during startup. Inspect $WorkerErr" }
        if (Test-Path $WorkerLog) {
            if (Select-String -Path $WorkerLog -Pattern "worker ready" -Quiet) { $workerReady = $true; break }
        }
    }
    if (-not $workerReady) { throw "Worker did not report readiness within 15 seconds. Inspect $WorkerErr and $WorkerLog" }
} catch {
    if ($Api -and -not $Api.HasExited) { Stop-Process -Id $Api.Id -Force }
    Remove-Item $ApiPid -ErrorAction SilentlyContinue
    throw
}
Write-Host "Local Production Mode started."
Write-Host "Browser: http://127.0.0.1:$Port"
Write-Host "Workspace: $WorkspacePath"
Write-Host "Blender: $env:BLENDER_PATH"
Write-Host "Inkscape: $env:INKSCAPE_PATH"
Write-Host "FFmpeg: $env:FFMPEG_PATH"
Write-Host "ffprobe: $env:FFPROBE_PATH"
Write-Host "API log: $ApiLog"
Write-Host "Worker log: $WorkerLog"
Write-Host "Stop with: scripts\stop_local_windows.ps1 -Workspace $Workspace"
