# TECHNICAL_ARCHITECTURE.md
# Cinematic JSON Blender Studio — Technical Architecture
Updated: 2026-12-24
Repository: https://github.com/koenbroto25/cinematic-json-blender-studio
Authoritative branch: `main`

## 1. Purpose and boundary

This application converts **prepared concepts and raw materials into high-quality cinematic videos**. It owns visual production and rendering, not academic concept creation. The source repository (normally `saintmi/cadas-video-production`) owns mature thematic concepts, academic preparation and raw material. This studio consumes the user-selected source package/link and turns it into a visual production plan and finished video.

Do not implement curriculum design, pedagogy, lesson planning, academic progression, question banks, worksheets, assessments or academic-content QA here. Do not duplicate CADAS. The application may preserve and visually represent supplied source facts, but does not become their academic authority.

Local-first desktop/local web application. Project files, sources, assets, caches, frames and exports stay on local storage. No database, login, accounts or cloud GPU in MVP. Vercel, if used later, is static UI/distribution only; Blender and rendering remain on the user's computer.

## 2. Source-to-render architecture

```
User-selected repository URL / prepared source package
                         |
                         v
              Local source intake & manifest
          (preserve originals, hash, provenance)
                         |
                         v
          Visual production brief / style selection
                         |
                         v
              Manual AI Prompt Lab
          (versioned task packet -> copy/export)
                         |
             user manually uses external LLM
                         |
             paste/import raw response JSON
                         v
             Parser + schema + semantic QA
                         |
                 Approved Production JSON
                         |
             +-----------+-----------+
             |                       |
             v                       v
       Blender 3D worker       Deterministic 2D worker
   environment/object/camera   SVG/Inkscape typography,
   lighting/material/animation charts/diagrams/labels
             |                       |
             +-----------+-----------+
                         |
               Shared frame timeline
                         |
                 Composition / FFmpeg
                         |
              Technical + visual QA
                         |
                  Local video output
```

Repository URL is a reference/input pointer, not permission to bypass access controls. Private repository content must be supplied/imported by the user or accessed through an explicitly authorized mechanism. Never silently upload source files to an external LLM.

## 3. Eight visual style profiles

All profiles share renderer infrastructure. They are configuration and art-direction packages, not separate rendering engines.

1. **Cinematic Learning World (3D)** — priority education profile: cinematic 3D spaces, environments, objects and camera movement to visualize a prepared concept.
2. **Illustrated Learning Motion (2D)** — priority education profile: illustration-led 2D scenes, diagrams, labels, typography and motion.
3. **Cinematic 3D Explainer** — cinematic 3D environments, objects and explanatory motion.
4. **Hybrid Data Storytelling** — 3D environments plus precise 2D charts, diagrams and data graphics.
5. **Surreal Digital World** — abstract, atmospheric and imaginative digital spaces.
6. **Editorial & Kinetic Typography** — typography-led compositions, titles and editorial motion.
7. **Playful Clay & Tactile 3D** — tactile, handcrafted and clay-like 3D language.
8. **Voxel & Stylized Game World** — voxel, low-poly and stylized game-like environments.

A profile defines palette, materials, lighting, camera grammar, depth, motion, transitions, typography/graphic treatment, asset guidance and visual QA expectations. Share components wherever possible. Retro-Tech/Y2K is a sub-variation; hand-drawn/doodle is a variation of Illustrated Learning Motion, not a ninth core style.

## 4. Kota Numeria pilot boundary

Kota Numeria is not an MVP fixture and is not used to design the academic concept. It is a real pilot project **only after the application is fully finalized and accepted**.

Before finalization, use neutral technical fixtures only (primitive objects, generic scenes, synthetic values and exact-string test cases). Do not write Kota Numeria production prompts, detailed storyboards or final scene specifications at this stage.

After finalization:
1. User provides the exact CADAS repository URL/concept link.
2. Inspect the actual available source material; do not guess or reconstruct missing details.
3. Derive visual-production prompt packets from the supplied concept and raw materials.
4. User manually tests each task with an external LLM; prompts are evaluated and revised before app integration/use.
5. Import approved declarative production JSON and render the pilot.
6. Record technical and visual QA.

The pilot tests the finished renderer; it does not expand this repository into academic-content development.

## 5. Manual AI Prompt Lab

### 5.1 Operating model
- Provider/model-neutral; no mandatory provider, API key, paid API or app-side AI request.
- The app prepares a focused prompt packet for one task at a time.
- User copies the packet to an external LLM and manually attaches only selected source images/files.
- User pastes/imports the raw response.
- Local parser, JSON Schema and semantic validators determine validity.
- Invalid output remains unapproved; at most one bounded repair prompt may be prepared for manual submission.
- External free tiers, quotas, privacy terms and image support are not guaranteed.
- Optional API adapters are deferred until product validation and explicit owner approval.

### 5.2 Prompt task catalogue
A. **Visual Production Brief** — translate supplied source concept into a concise visual-production brief; do not redesign the underlying subject concept.
B. **Reference Analysis** — describe only observable image characteristics; separate observations from inference; no claims about unseen geometry.
C. **Storyboard / Shot Plan** — propose visual sequencing, framing, camera language and 2D/3D allocation using approved source material.
D. **Scene Specification** — output declarative, allowlisted scene/object/camera/light/material/animation/graphic instructions.
E. **Visual QA Advisory** — identify apparent visual defects from rendered frames; advisory only.
F. **Style Bible** — describe production-level visual language for the selected style profile (palette, materials, lighting, camera, motion, transitions, typography and asset treatment).
G. **Style Adaptation** — adapt a supplied approved visual direction to one of the eight profiles without changing source facts or the underlying concept.

These are visual-production tasks only. No academic lesson design or content authoring prompt is included.

### 5.3 Prompt testing before integration
For each task:
1. Assign prompt ID, version and content hash.
2. Prepare a minimal test input from user-approved source material or a neutral fixture.
3. Manually test with external LLM interface(s); record provider/model label if user wishes.
4. Evaluate against explicit rubric: completeness, source fidelity, uncertainty, visual usefulness, schema validity, safety and no executable code.
5. Revise and repeat until accepted.
6. Save accepted prompt, input, raw output and evaluation as a regression fixture (respecting source privacy/licensing).
7. Only then integrate as an app template.
8. Re-run the same fixtures against the integrated workflow.

Do not mark a provider test complete unless the user actually performed it and the result was inspected. No provider-specific behavior is assumed.

### 5.4 Prompt packet fields
Task ID; prompt ID/version/hash; selected style profile; approved source summary and source IDs; exact facts/text that must remain unchanged; reference IDs and declared treatment; allowed output schema/version; constraints; unresolved questions; response correlation ID. User must preview what will be copied or externally attached.

## 6. Production JSON and integrity

One canonical, versioned Production JSON is the renderer source of truth. It describes production intent declaratively and is not executable code.

Must represent:
- Project metadata, selected style profile and render settings.
- Source files, checksums, locators, provenance and approval.
- Exact facts/text/labels separated from normalized calculation values.
- Assets, source licences, treatment modes and transformations.
- Scenes/shots, stable IDs and integer-frame ranges.
- Blender 3D declarations: environment, objects, camera, lights, materials, animation.
- 2D declarations: SVG graphics, text, charts, tables, diagrams and labels.
- Shared timeline, transitions, audio references and output profile.
- Prompt/model metadata where voluntarily provided; raw response provenance and approval state.

Rules:
- No arbitrary Python, JavaScript, shell commands, expressions or code fields.
- All IDs unique and references resolvable.
- Every factual visual points to source IDs.
- Exact display strings are immutable after approval.
- Numeric calculation value, units, locale, precision and exact display string are separate.
- Uncertain/conflicting source facts are surfaced and approval-gated.
- Schema validation is supplemented by semantic, asset, timing and renderer-capability validation.
- External JSON can be imported without any AI provider.

## 7. Rendering pipeline

### 7.1 Blender 3D
Blender is the 3D production engine for environments, objects, camera/lens, lighting, materials, animation, world, render layers and compositor. Use a trusted, versioned adapter and validated job manifest. AI never supplies executable Blender scripts. Run Blender as a child process; capture version, engine, device, settings, frame range, logs, elapsed time and output hashes. EEVEE/Cycles selection is evidence-based and target-hardware dependent.

### 7.2 Deterministic 2D
Use deterministic SVG documents generated from approved Production JSON for exact text, typography, charts, tables, diagrams and labels. Inkscape CLI is the provisional rasterizer. Blender text/curve objects may be used when graphics must exist in world space or share Blender's scene/color pipeline. Never use generated image pixels for exact text or numeric data.

Motion Canvas remains deferred until maintenance, clean installation, headless export, alpha, Unicode and interoperability are demonstrated. Do not add it as a dependency merely because it is a candidate.

### 7.3 Shared timeline and composition
- One rational frame rate and integer frame index across Blender and 2D.
- Explicit resolution, frame origin/range, color space, display transform, alpha convention and safe areas.
- Render image sequences with deterministic names and per-shot manifests.
- Verify frame count, ordering, missing/duplicate/corrupt frames, shot boundaries and duration.
- Benchmark Blender compositor/VSE against FFmpeg composition before fixing the production path.
- FFmpeg handles final composition/mux/encoding after validated sequences.
- No alpha/color parity claim until tested on the same target fixture.

### 7.4 Image treatment
- **Preserve:** retain original immutable; record declared crop/scale/color/compositing transforms. Do not claim final video pixels are identical after encoding.
- **Reference:** use source for visual guidance; reconstructed output is not pixel/geometry identical.
- **Recreate:** create a new asset inspired by reference; disclose limits of inferring unseen geometry.
- User selection is authoritative; AI recommendation cannot silently change mode.

## 8. Asset workflow

Use a hybrid, low-footprint strategy:
- Procedural Blender primitives/materials for generic reusable elements.
- SVG assets for icons, labels, diagrams and 2D components.
- On-demand selected 3D models, textures, HDRIs, fonts and audio only when needed.
- Manual external AI asset-generation request packets; no automatic provider call.
- Lightweight local catalogue: title, category, source URL, licence, attribution, format, dimensions, size, dependencies, thumbnail, local path, checksum and approval.
- Before import: inspect licence, attribution, file type, size, texture dependencies, compatibility, provenance and checksum.
- No bulk downloads or assumed free AI generation. Unknown rights mean do not bundle/use in distributable output.

Potential sources (not pre-approved dependencies): Poly Haven, Kenney, ambientCG, SVG Repo and Openverse. Audit each asset and licence individually.

## 9. Local project and job orchestration

Project files are local and portable. Suggested structure:

```
Project/
  project.json
  source/
    repository-links.json
    originals/
    references/
    data/
  production/
    production.json
    approved/
    prompt-packets/
    prompt-evaluations/
  assets/
    imported/
    derived/
    catalogue.json
    licences.json
  renders/
    blender/
    graphics-2d/
    composites/
    previews/
    final/
  manifests/
    sources.json
    jobs.json
    checksums.json
  reports/
    validation.json
    visual-qa.json
    final-media.json
```

Originals are immutable; derived files are separate. Use relative paths, safe path resolution, atomic writes, backup/recovery and explicit imports. Reject path traversal. Do not store secrets in project files.

Orchestrator snapshots approved Production JSON and source/asset hashes. Workers execute as child processes with explicit argument arrays, timeouts and output paths. Capture logs/exit codes. Cache keys include approved snapshot, assets, adapter version and settings. Retry failed shots without discarding successful outputs. Cancellation and crash recovery must leave truthful job status.

## 10. Provisional technology and licensing gates

| Component | Provisional role | Current evidence / gate |
|---|---|---|
| Blender 5.2 LTS | 3D renderer | Not installed in isolated runner; Windows render and EEVEE/Cycles NOT RUN. |
| Inkscape 1.4+ | SVG rasterization | Linux RGBA/exact-string smoke test passed; Windows parity NOT RUN. |
| SVG | Deterministic 2D source | Suitable provisional exact-graphics format; validate fonts, locale and color. |
| FFmpeg 7.1.5 | Composition/encoding | Linux smoke test passed; runner build includes GPL/libx264; not approved for bundling. |
| Motion Canvas | Deferred 2D candidate | Not installed; clean install/export/alpha/Unicode not proven. |
| JSON Schema 2020-12 | Production contract | v1.0.0 and seven contract tests passed in runner. |
| Node.js 26.x | Target UI runtime candidate | Runner only had Node 22.16; target not tested. |
| Python 3.13 | Blender adapter runtime candidate | Python available in runner; Blender API not tested. |

Blender/Inkscape/FFmpeg licensing and distribution obligations depend on exact integration/build. Prefer user-installed binaries for MVP; do not bundle until exact dependency and licence audit. Track licences for fonts, models, textures, HDRIs, audio and other assets. H.264 patent considerations are separate from FFmpeg copyright licensing.

## 11. Security, privacy and failures

Treat repository content, files, images, OCR, prompts and external JSON as untrusted data. Ignore prompt injection embedded in source material. Never execute AI-generated code. Restrict file operations to project root or explicit imports. No automatic external transmission. Prompt packet and attachments remain user-controlled.

Use explicit statuses: PENDING, RUNNING, SUCCEEDED, FAILED, CANCELLED, NOT_RUN, NEEDS_USER_INPUT. AI statuses include VALID, SCHEMA_INVALID, SEMANTIC_INVALID, REFUSED, INCOMPLETE and PROVIDER_ERROR. Partial renders are not complete videos. Missing tools, unsupported effects, invalid assets, low disk, permission errors and failed encodes must return actionable diagnostics.

## 12. Verified baseline and open work

Existing verified artifacts are limited to:
- Production JSON Schema v1.0.0 and seven contract tests.
- Linux Inkscape SVG RGBA sequence and FFmpeg smoke test.
- GitHub Actions run 51594905265: two jobs passed.

Not proven: application scaffold, Windows toolchain, Blender render, EEVEE/Cycles comparison, Blender/2D color-alpha-timebase parity, two real manual external LLM workflows, complete style system, fresh-machine packaging and full product acceptance. G0 remains IN PROGRESS. Documentation revision does not change these statuses.
