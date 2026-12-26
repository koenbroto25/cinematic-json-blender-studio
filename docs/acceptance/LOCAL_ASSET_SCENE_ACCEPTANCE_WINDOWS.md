# Local Asset Scene Acceptance — Windows

## Purpose

This runbook verifies the operator-facing path for an already prepared project and an already installed, licence-cleared Blender asset:

Browser workspace → authenticated API → durable job queue → worker → ProductionOrchestrator → AssetSceneComposer → Blender → MP4 and editable `.blend`.

This is an owner-operated acceptance procedure, not a deployment procedure. Keep all services bound to loopback; do not expose the API publicly.

## Preconditions

- Windows workstation with Python 3.13+, Blender 5.2.5 LTS, Inkscape, FFmpeg and ffprobe installed.
- Repository checked out on `main`; install project dependencies from the repository root.
- A local project already exists under the configured workspace's `projects/<project-id>`.
- That project has an installed asset with an accepted licence status and a Blender-importable file (`blend`, `glb`, `gltf`, `fbx`, or `obj`). Its manifest and catalog must pass checksum verification.
- A schema-valid Production JSON file has explicit human approval and contains at least one Blender-backed shot.
- A private local username/password pair is available. Do not put credentials in the repository or Production JSON.

## 1. Configure a private local workspace

From PowerShell at the repository root, choose a persistent local folder and set credentials only in the local session:

```powershell
$env:CINEMATIC_WORKSPACE = (Join-Path $PWD ".local-acceptance-workspace")
$env:CINEMATIC_USERNAME = "local-owner"
$secure = Read-Host "Local studio password" -AsSecureString
$env:CINEMATIC_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
```

Set tool paths explicitly if they are not on PATH:

```powershell
$env:BLENDER_PATH = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
$env:FFMPEG_PATH = "C:\Tools\ffmpeg\bin\ffmpeg.exe"
$env:INKSCAPE_PATH = "C:\Program Files\Inkscape\bin\inkscape.exe"
```

Install dependencies and confirm tools:

```powershell
python -m pip install --disable-pip-version-check -r requirements-test.txt
python -m pip install --disable-pip-version-check -e .
& $env:BLENDER_PATH --version
& $env:FFMPEG_PATH -version
ffprobe -version
```

## 2. Start API and worker

Open two PowerShell terminals at the repository root. Set the same workspace, credentials and tool paths in both terminals.

Terminal A — API:

```powershell
python -m uvicorn web_api.app:app --host 127.0.0.1 --port 8000
```

Terminal B — worker:

```powershell
python -m web_api.worker
```

Confirm API health and authenticated renderer capabilities:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
$pair = "$($env:CINEMATIC_USERNAME):$($env:CINEMATIC_PASSWORD)"
$basic = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($pair))
$headers = @{ Authorization = "Basic $basic" }
Invoke-RestMethod http://127.0.0.1:8000/api/capabilities -Headers $headers
```

The capability response must report Blender, FFmpeg and Inkscape as available. Fix missing executable paths before proceeding.

## 3. Submit through the browser workspace

1. Open `http://127.0.0.1:8000/`.
2. Enter the local team username and password in the workspace.
3. Paste the approved Production JSON into the Production JSON field.
4. Select **Muat shot & aset project**. Confirm the expected Blender shots and installed project assets appear.
5. Select one Blender shot and one installed asset, then choose **Pasangkan aset ke shot**.
6. Inspect the generated mapping. Confirm project ID, shot ID, asset ID/version/hash, frame range, render resolution and transform values.
7. Choose **Validasi & mulai render**. The workspace must receive a job ID and show queued/running status.
8. Keep the worker terminal open. It should claim the job and execute the render. The browser should eventually show a terminal status.

## 4. Acceptance evidence

Record from the actual workstation:

- Git commit SHA and Blender version.
- API capabilities response.
- Project ID, shot ID, asset ID/version and manifest hash.
- Job ID and final API status (`SUCCEEDED` required).
- Downloaded MP4 file size and ffprobe metadata (dimensions, frame rate and frame count/duration).
- Corresponding saved `.blend` file exists and can be reopened in Blender.
- The reopened scene contains the mapped asset and its `cinematic_project_id`, `cinematic_scene_id` and `cinematic_asset_ids` provenance properties.
- Human visual review confirms the asset is visible, correctly transformed, framed, lit and animated as intended.

Do not mark acceptance PASS based on green CI alone. A procedural-only render, an MP4 without the mapped asset, or a `.blend` that cannot be reopened is a failure for this gate.

## 5. Failure handling

- **No assets listed:** confirm the project directory is under the same `CINEMATIC_WORKSPACE` used by both API and worker, and its installed asset manifest/catalog are present and valid.
- **Asset rejected:** inspect manifest/catalog, licence status, supported format, file size and SHA-256. Do not bypass checksum or licence validation.
- **Job remains queued:** confirm the worker is running against the same workspace.
- **Job fails during Blender import/render:** retain job ID, worker traceback, Blender version and project asset metadata; do not replace the asset with an unverified file to force a pass.
- **MP4 or `.blend` missing:** treat the run as failed and retain job state and logs for diagnosis.

After capturing evidence, stop worker and API with Ctrl+C. Keep the local workspace for diagnosis until evidence has been reviewed.

## Acceptance status

This document defines the operator-level gate; it does not assert that the gate has been executed. No deployment, external Nemotron inference, or production release is authorized by this runbook.
