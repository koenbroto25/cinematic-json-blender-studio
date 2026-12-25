# Cinematic JSON Blender Studio

Local-first cinematic video production studio built around declarative Production JSON, Blender for 3D, deterministic SVG/Inkscape for 2D, a shared frame timeline, and FFmpeg for composition/export.

## Product boundary

This repository is a visual-production and rendering tool. It consumes prepared concepts, scripts, facts, storyboards, source media and references; it does not create curricula, academic concepts, lesson plans or assessments. No cloud account, database, login or cloud GPU is required for the MVP. Manual LLM use is user-controlled: the app prepares prompts and validates imported responses; it does not automatically upload source content or execute generated code.

## Current status

**Not yet release-ready.** The authoritative roadmap is [MASTER_ROADMAP.md](MASTER_ROADMAP.md). Current W0–W7 status is partial/incomplete. The latest configured CI run `51731527614` passed its three jobs on code SHA `ae54ccd792c755a515f8bd508f4d5e14c0a784d5`: selected contract tests on Linux and Windows and an SVG/FFmpeg smoke test. This does not replace full E2E, real Blender, visual/audio, fresh-machine or owner acceptance.

## Requirements

- Python 3.13+
- Blender 5.2.5 LTS for 3D rendering
- Inkscape 1.4.4+ for SVG rendering
- FFmpeg 9.0.1+ and ffprobe for composition and export
- Optional local Piper voice model or explicitly configured Gemini Developer API credentials for TTS; credentials must remain in a local `.env` file and must never be committed.

External tools are expected to be installed by the operator and are not bundled. The currently documented FFmpeg build includes GPL-enabled components and is not approved for bundling. Review `docs/evidence/dependency-license-audit.md` before distribution.

## Setup

```powershell
git clone https://github.com/koenbroto25/cinematic-json-blender-studio.git
cd cinematic-json-blender-studio
python -m pip install --disable-pip-version-check -r requirements-test.txt
```

Verify renderer tools separately:

```powershell
blender --version
inkscape --version
ffmpeg -version
ffprobe -version
```

## Basic CLI

Create and open a local project:

```powershell
python -m cinematic_studio new-project --root .\my-project --id project-001
python -m cinematic_studio open-project --root .\my-project
```

Validate a prepared Production JSON manifest:

```powershell
python -m cinematic_studio validate --file .\production.json
```

Compose a registered layered prompt (example identifiers must be selected from the registries):

```powershell
python -m cinematic_studio compose-layered-prompt --production-type cinematic_3d --style cinematic_learning_world_3d --format landscape_1080p_24 --task-id VISUAL_PRODUCTION_BRIEF --output .\prompt.txt
```

Consult `docs/AI_WORKFORCE_KILOCODE.md` for the manual prompt → import → human decision workflow and `docs/NARRATION_AUDIO_WORKFLOW.md` for narration/mixing. Rendering/export commands require schema-valid Production JSON and explicit human approval; audio-bearing outputs require separate audio approval.

## Tests

Run all unit/contract tests:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

Run E2E and feasibility tests separately:

```powershell
python -m unittest discover -s tests/e2e -p "test_*.py" -v
python tests/feasibility/renderer_2d_test.py
python tests/feasibility/blender_eevee_test.py
python tests/feasibility/blender_cycles_test.py
python tests/feasibility/integration_2d_3d_test.py
python tests/feasibility/ffmpeg_validation.py
```

Real Gemini calls, physical renderer checks, listening/visual review and clean-machine installation are manual acceptance tasks; mocked CI is not evidence that they passed.

## Authoritative documents

- [Master product roadmap](MASTER_ROADMAP.md)
- [Technical architecture](TECHNICAL_ARCHITECTURE.md)
- [Build and QA specification](BUILD_AND_QA_SPEC.md)
- [Installation guide](docs/guides/installation.md)
- [Manual Kilo Code workflow](docs/AI_WORKFORCE_KILOCODE.md)
- [Narration/audio workflow](docs/NARRATION_AUDIO_WORKFLOW.md)
- [Release readiness report](docs/reports/RELEASE_READINESS_REPORT.md)

## Governance

- Use only repository branch `main`.
- Keep the three authoritative documents tracked in Git.
- No destructive reset/clean/force-push, no additional branches, no deployments or releases without explicit approval.
- Do not start the Kota Numeria pilot until the product is accepted and the user supplies the exact source URL.
- Preserve source provenance and exact text; never execute imported AI-generated code.