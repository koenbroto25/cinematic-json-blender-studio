> **Trial priority (2026-12-27):** This Windows source-checkout path is the immediate production-trial target. Use the owner's installed native Blender/Inkscape/FFmpeg toolchain for visual acceptance. The Docker Compose browser pilot is an alternative development packaging path, not yet proven to use the exact same tool versions or workspace as native Windows rendering. See [Local Production Trial Audit](../reports/LOCAL_PRODUCTION_TRIAL_AUDIT.md). VM/cloud adoption is deferred until visual acceptance.

# Installation Guide — Source Checkout

Product: Cinematic JSON Blender Studio  
Version: 0.1.0  
Target: Windows 10/11 64-bit; local-first  
Status: Source-checkout installation path; not a signed installer or standalone wheel release.

## 1. Prerequisites

| Component | Requirement | Purpose |
|---|---|---|
| Python | 3.13+ | Application and CLI |
| Git | Current supported release | Source checkout |
| Blender | 5.2.5 LTS | 3D rendering |
| Inkscape | 1.4.4+ | SVG-to-PNG rendering |
| FFmpeg + ffprobe | 9.0.1+ recommended | Layer composition, MP4 encoding, audio mux/probe |

Blender, Inkscape and FFmpeg are separately installed system tools. They are not
downloaded or bundled by this application.

## 2. Install from the repository

PowerShell commands:

    git clone https://github.com/koenbroto25/cinematic-json-blender-studio.git
    cd cinematic-json-blender-studio
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install -e .
    python -m pip install -r requirements-test.txt

The editable source-checkout installation is the supported installation path
for this development stage. A self-contained wheel/installer is NOT released;
the application still resolves authoritative schemas from the repository.

## 3. Verify local tools

    python --version
    blender --version
    inkscape --version
    ffmpeg -version
    ffprobe -version
    cinematic-studio --help
    cinematic-studio-gui

If Blender or Inkscape is not on PATH, pass its executable path to the
production CLI with --blender or --inkscape.

## 4. Validate and render

    cinematic-studio validate --file production.json
    cinematic-studio compile-production --file production.json --output build/render-plan.json
    cinematic-studio render-production --file production.json --frames-dir build/frames --output build/final.mp4 --blender "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --inkscape "C:\Program Files\Inkscape\bin\inkscape.exe"

If Production JSON includes audio metadata, it must carry audio_approved=true
and the operator must supply the already-reviewed WAV with --audio. The
renderer does not create or approve narration/music. Human visual/audio review
remains a separate acceptance gate.

## 5. Tests

Run the cross-platform contract and integration suite listed in
.github/workflows/g0-feasibility.yml. Real Blender EEVEE/Cycles, live Gemini
TTS, listening review, visual review, and clean-machine acceptance must still
be run on the target Windows workstation. Mocked CI is not a substitute.

## 6. Hardware and licensing

Render time depends on scene complexity, resolution, samples, and available
RAM. Start with low-resolution preview fixtures before long 1080p Cycles renders.

See NOTICE.md and docs/evidence/dependency-license-audit.md. No third-party
binaries are bundled. The project licence, standalone installer, signed
binaries, and redistribution approval remain open release gates.

## Optional desktop operator shell

Run `cinematic-studio-gui` on a Windows desktop with Tkinter available. It only validates the supplied manifest and launches the existing CLI; it cannot approve facts/storyboards/audio or resume a cancelled render. A cancelled run may leave partial frames, so select a fresh frames directory before rerunning.


## Executable discovery

The application checks BLENDER_PATH / INKSCAPE_PATH first, then PATH, then
legacy Windows fallback paths. Explicit --blender and --inkscape CLI arguments
take precedence. Do not put secrets in these environment variables; they are
executable paths only.
