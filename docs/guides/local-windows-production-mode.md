# Local Production Mode — Windows Laptop

**Purpose:** start the browser/API surface and the native Windows render worker on one laptop, sharing one durable workspace and the same installed Blender, Inkscape and FFmpeg executables.

This is the immediate visual-trial runtime. It binds the API to 127.0.0.1 only. Do not expose it to a LAN/public interface. VM/cloud hosting remains deferred until owner visual acceptance.

## Prerequisites

- Windows 10/11 64-bit and PowerShell.
- Python 3.13+ with this repository installed in the active virtual environment.
- Blender 5.2.5 LTS, Inkscape 1.4.4+, FFmpeg and ffprobe installed locally.
- A local source checkout and a writable disk location with sufficient space for frames and MP4 output.

From the repository root:

\`\`\`powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
python -m pip install -r requirements-test.txt
\`\`\`

Verify tools before starting:

\`\`\`powershell
python --version
blender --version
inkscape --version
ffmpeg -version
ffprobe -version
\`\`\`

## Start the local browser and worker

Set a private local Basic Auth login in the current PowerShell session. Use a unique password of at least 16 characters; do not commit it or put it in a project manifest.

\`\`\`powershell
$env:CINEMATIC_USERNAME = "studio-local"
$env:CINEMATIC_PASSWORD = "replace-with-a-long-random-local-password"
\`\`\`

If an executable is not on PATH, pass its exact path. Example:

\`\`\`powershell
.\\scripts\\start_local_windows.ps1 -BlenderExe "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -InkscapeExe "C:\\Program Files\\Inkscape\\bin\\inkscape.exe" -Workspace ".local-production"
\`\`\`

When the API health check and worker process startup succeed, open:

http://127.0.0.1:8080

The script starts one API process and one worker process. Both inherit the same CINEMATIC_WORKSPACE and renderer paths. It writes stdout/stderr logs and PID files under .local-production/runtime. The workspace contains job state, projects, outputs and render intermediates; back it up before cleanup. Do not delete it while a job is running.

To stop:

\`\`\`powershell
.\\scripts\\stop_local_windows.ps1 -Workspace ".local-production"
\`\`\`

## Security and operational boundaries

- API binds to localhost, not 0.0.0.0.
- Credentials are read from process environment; scripts do not persist them.
- Exactly one worker is supported by this SQLite pilot.
- The worker and API must use the same workspace. Do not run a second worker against this workspace.
- Logs can contain project paths and diagnostics; review before sharing.
- The launcher checks Python version/dependencies, renderer executable discovery, port availability and process identity. It does not certify GPU capability, available disk/RAM, asset licences or visual quality.
- For AI inference, configure provider credentials separately and only when explicitly needed. Rendering does not require a live Nemotron call.
- Docker Compose is not the reference visual-trial renderer because its OS package versions may differ from the documented Windows tools.

## Trial procedure

1. Open the browser and authenticate with the local login.
2. Check the capability report and confirm Blender, Inkscape and FFmpeg versions.
3. Create/open a project and register/install approved assets with exact licence and checksum evidence.
4. Submit a small preview manifest first; inspect the resulting frames and logs.
5. Submit the representative approved render only after the preview is acceptable.
6. Verify the final MP4 with ffprobe; preserve the editable .blend, output, manifest, logs and checksums.
7. Record defects and owner visual/audio review. Do not infer acceptance from a successful job status.

## Known limitations

The browser pilot currently uses shared Basic Auth, a single SQLite queue and one worker. This is suitable only for a private single-user local trial, not a multi-user or public production service. The local launcher is newly added and has not yet been executed on the owner's Windows laptop in this session; actual startup, browser submission and full render remain acceptance gates.
