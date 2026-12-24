# TECHNICAL_ARCHITECTURE.md
# Cinematic JSON Blender Studio — Technical Architecture
Updated: 2026-12-24

## 1. Purpose and boundaries
A local-first production application that turns a validated, versioned JSON film blueprint into a cinematic video using Blender and FFmpeg installed on the user's machine. Creative ideation, prompt engineering and optional reference-image generation may occur in external tools; this product begins at JSON/reference import.

The application is not:
- a generative video model or cloud rendering service;
- a replacement for Blender, a 3D engine, rigging system, animation editor or video encoder;
- a hosted multi-tenant SaaS;
- a database-backed account product.

## 2. Runtime architecture
```
External creative workflow
  └─ JSON blueprint + reference images
       ↓
Local desktop/web UI
  ├─ Project and asset manager (local filesystem)
  ├─ Blueprint validator (JSON Schema + semantic checks)
  ├─ Preview and job monitor
  └─ Local orchestration API/process
       ├─ Asset resolver / license manifest
       ├─ Blender background worker (local CPU/GPU)
       │    ├─ scene/shot recipe adapter
       │    ├─ reusable character/environment/prop assets
       │    ├─ camera, lighting, animation and compositing
       │    └─ preview/final frame sequences
       └─ FFmpeg post-production worker
            ├─ shot assembly, transitions and audio
            ├─ deterministic titles/subtitles/graphics
            └─ final MP4 and QA report
```

The browser/UI may be served locally. A future Vercel deployment may distribute a static web interface or product information, but cannot execute Blender on the user's local GPU. Local rendering must be initiated through a local companion service/desktop runtime with explicit origin and security controls.

## 3. Core technology principles
- Blender Python API is the authoritative scene/render runtime.
- FFmpeg is the authoritative muxing/encoding/post-production tool.
- JSON Schema is the structural contract; semantic validation adds cross-reference and time checks.
- Python is the natural orchestration/Blender adapter language.
- UI framework and packaging mechanism remain implementation decisions until a repository/tooling audit.
- Prefer existing maintained open-source components and small adapters over new engines.
- No database; projects, manifests, caches and outputs live in local folders.
- No login/register/user-management.
- Local GPU rendering; CPU fallback may be offered where Blender supports it.
- Reproducibility requires pinned app/dependency versions, renderer settings, asset checksums and recorded hardware/tool versions.

## 4. Project directory contract
The following is a runtime project structure, not extra repository planning documentation:
```
MyFilm/
  project.json
  blueprint/
    film.json
    characters.json
    locations.json
    shots.json
    typography.json
    audio.json
  assets/
    references/
    characters/
    environments/
    props/
    materials/
    fonts/
    audio/
  blender/
    templates/
    scenes/
    libraries/
  renders/
    previews/
    frames/
    final/
  manifests/
    assets.json
    licenses.json
    checksums.json
  reports/
    validation.json
    render.json
    qa.json
```
All paths must be project-relative where possible. Reject path traversal and unexpected external paths unless explicitly imported/approved. Writes should be atomic, and manifests should make copied projects portable.

## 5. Film blueprint model
Use a top-level versioned JSON document. The schema is expanded as implementation proceeds, but stable IDs and explicit units are required from the beginning.

Illustrative shape (not a complete JSON Schema):
```json
{
  "schema_version": "1.0.0",
  "project": {
    "id": "film_demo",
    "title": "Demo Film",
    "frame_rate": {"numerator": 24, "denominator": 1},
    "resolution": {"width": 1920, "height": 1080},
    "color_management": {"view_transform": "AgX"}
  },
  "style": {"family": "3d_animated", "preset": "cinematic_warm"},
  "assets": [],
  "characters": [],
  "locations": [],
  "scenes": [{
    "id": "scene_001",
    "shots": [{
      "id": "shot_001",
      "duration_frames": 120,
      "camera": {},
      "lighting": {},
      "environment_id": "location_001",
      "character_ids": ["character_001"],
      "action": {},
      "graphics": [],
      "audio_cues": []
    }]
  }]
}
```

### Blueprint domains
- Project metadata: schema version, title, frame rate, resolution, color management and output profiles.
- Story: logline, beats, scenes, order and continuity.
- Characters: stable ID, canonical asset reference, identity description, model/rig, wardrobe, appearance variants and allowed deliberate changes.
- Locations: stable ID, environment asset, geometry/material/light setup and variants.
- Props/assets: stable ID, type, source, license, import configuration and checksum.
- Shots: ID, duration in frames, scene, camera, lens, framing, movement, blocking, action and transition.
- Visual style: family, preset, palette, lighting/material/compositing profile.
- Graphics: exact text, typography, charts/tables, placement, animation and safe margins.
- Audio: dialogue, voiceover, music, ambience, time ranges, gain and subtitle references.
- Render profile: engine, samples, resolution, output format, device and quality settings.

## 6. Deterministic data and typography
Never rely on generative footage to spell text or reproduce numeric values. Exact content must be sourced directly from validated JSON and rendered via Blender text objects, SVG/graphics layers, or deterministic compositor overlays.

- Formatting-sensitive values (currency, account-like identifiers, dates, percentages with fixed punctuation) are strings.
- Numeric values used for calculations include explicit units and locale-independent representations.
- Preserve text, punctuation, whitespace and line breaks; tests compare exact strings.
- Fonts must be identified by family/file and license metadata; package only fonts whose terms allow redistribution.
- Text layout validates font availability, bounds, clipping, contrast and safe areas.

## 7. Local orchestration and worker model
- UI sends a validated project/job request to a local orchestrator.
- Orchestrator creates an immutable job snapshot and unique job ID.
- Blender runs in background mode as a child process with explicit script, environment and output paths.
- Capture stdout/stderr, exit status, elapsed time, Blender version and detected device.
- Each shot is an independently addressable render unit with cache key derived from blueprint subset, assets, adapter version and render settings.
- Completed shots are preserved. Failed shots are reported and can be retried without invalidating successful shots.
- FFmpeg receives a manifest of ordered shot outputs and audio cues; commands are constructed safely without shell-string injection.
- Cancellation terminates the worker cleanly and writes resumable job state.

## 8. Characters, assets and OSS integration
Candidate projects are hypotheses, not approved dependencies:
- MPFB2: evaluate as one character-generation route; verify current Blender compatibility, code license, asset licenses and reproducible generation.
- Renku Studio: evaluate workflow/previsualization features; inspect source, maintenance, feature scope and AGPL obligations before reuse.
- CONNECT AI Blender Agent: evaluate shot recipe/agent integration; verify source, runtime, security, asset rights and reproducibility before adoption.
- CineStudio: optional experimental footage workflow only; generated footage cannot be authoritative for exact text/data.
- Semantic Video Studio, BlendRelay MCP and AI Cartoon Studio 3D: optional research candidates only, not required stack components.
- Blender and FFmpeg are core external engines; do not fork or recreate their core functionality.

Every imported or generated asset gets a manifest entry: stable ID, file path, source URL/repository, creator, license identifier, attribution text, modification notes, checksum, dimensions/format and approval status. No asset with unknown rights is silently bundled into a public release.

## 9. Visual styles
Style presets supply parameter sets and reusable production grammar, not hard-coded independent pipelines:
1. 3D animated film: reusable 3D characters/sets, rigged performance, expressive camera/light/material profiles.
2. Realistic cinematic: physically based materials, camera/lens/light conventions, environment quality and filmic compositing.
3. 2D motion graphics: layered SVG/shape/text assets, keyframed transforms and compositing.
4. Infographics/data animation: charts, tables and numerical content generated deterministically from structured data.
5. Hybrid: coordinated 2D, 3D and imported footage layers with shared timebase/color/audio synchronization.

## 10. Output and post-production
- Primary target: MP4/H.264 with documented FFmpeg build and codec availability.
- Optional image sequences and additional video formats are supported when installed codecs permit.
- Assemble shots in exact order and frame durations.
- Apply transitions, audio mixing, titles, captions and final color/audio filters.
- Probe output metadata and compare against requested frame rate, resolution and duration.
- Emit final video plus thumbnail, project manifest, render logs and QA report.

## 11. Security and privacy
- Local-only by default; do not upload reference images, blueprints or rendered footage.
- Bind local service to loopback unless a deliberate, authenticated network mode is designed later.
- Validate local origins/host headers and use CSRF-resistant request design for browser-to-local-service calls.
- Restrict file operations to project roots; explicit import is required for external files.
- Never execute arbitrary Python/code embedded in JSON.
- Treat Blender scripts, add-ons, fonts and imported project files as executable/supply-chain risks; pin and audit sources.
- Public GitHub repository must not contain credentials, personal media, proprietary assets or unlicensed sample files.

## 12. License strategy
Project license is not selected until dependency and distribution analysis is complete. Blender is GPL; FFmpeg license depends on build options; add-ons, fonts, models, textures and sample assets may carry distinct licenses. Record exact licenses and comply with notices/source-distribution requirements. Do not assume the license of an application automatically covers its assets.

## 13. Failure handling and observability
Every stage emits structured events with project ID, job ID, shot ID (when applicable), stage, status, timestamps, duration, tool version and actionable error. Distinguish validation, asset resolution, Blender execution, frame output, audio and encoding failures. Reports must never mark a job successful when any required shot/output is missing.

## 14. Deployment boundary
Vercel is optional and final-stage only. Suitable hosted scope: static product UI, documentation or download distribution. Blender process, local assets, project files, GPU and render queue stay on the local workstation. A hosted page must not imply it can remotely access a user's filesystem or GPU without a separately designed local bridge.
