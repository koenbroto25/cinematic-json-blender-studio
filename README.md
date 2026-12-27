> **CURRENT EXECUTION DECISION — LOCAL LAPTOP TRIAL (2026-12-27):** The immediate next acceptance environment is the owner's Windows laptop. Run the application and production pipeline locally, prove visual quality with a representative full render, and only then revisit VM/cloud hosting. Cloud-first deployment work is deferred; no VM, paid resource, deployment or production change is authorized. See [Local Production Trial Audit](docs/reports/LOCAL_PRODUCTION_TRIAL_AUDIT.md). The existing cloud-first sections below describe the longer-term architecture, not the current trial sequence.

# Cinematic JSON Blender Studio

**Cloud-hosted, browser-only cinematic production studio.** Users create projects, map approved assets, orchestrate production and request renders from a browser. Python automation, native Blender rendering, SVG/Inkscape processing, FFmpeg composition, AI-agent orchestration and durable project/output storage are intended to run in cloud services.

## Product direction

- **Cloud-First / Browser-Only UX / Server-Side Rendering.** The user's laptop is a browser client, not a render node or required acceptance environment.
- The canonical input remains declarative Production JSON with schema/semantic validation, approvals and provenance.
- Blender Native + Python automation is the 3D path; SVG/Inkscape is the deterministic 2D path; FFmpeg is the composition/export path.
- Nemotron/NVIDIA NIM is the primary hosted AI integration target, with bounded specialist agents and human approval gates. Live inference remains an explicit acceptance gate.
- No model-generated code or arbitrary shell commands are executed.

## Current engineering baseline — 2026-12-27

- Baseline commit: `5498f509358ddf7b5ec9ce7973fb2346f717e0ab`.
- [G0 #651](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/52029242846): **PASS 4/4 jobs**.
- [Blender Native #111](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/52029242731): **PASS 2/2 jobs**.
- Existing reusable foundations include Production JSON/schema/compiler, Blender adapter/scene composer, SVG and FFmpeg pipeline, Nemotron provider/agent contracts, and a protected single-node FastAPI/SQLite browser pilot.
- **Cloud production is not ready:** managed database/object storage/distributed queue, per-user identity/ownership, isolated scalable workers, reproducible pinned runtime, cloud infrastructure, GPU scheduling, operational telemetry/cost controls and online end-to-end staging acceptance remain open.
- See [Marathon 0 Baseline Audit](docs/reports/MARATHON_0_BASELINE_AUDIT.md), [Master Roadmap](MASTER_ROADMAP.md), [Technical Architecture](TECHNICAL_ARCHITECTURE.md), and [Build & QA Spec](BUILD_AND_QA_SPEC.md).

The CI results above are not a deployed cloud service or release approval. No cloud infrastructure was provisioned and no production deployment is authorized by this checkpoint.

## Marathon 1 — Cloud contract baseline

The provider-neutral Cloud Contract v1 is implemented in `cinematic_studio/cloud/contracts.py`, with its JSON Schema at `schemas/cloud-job-envelope.schema.json` and regression tests at `tests/test_cloud_contracts.py`.

The contract defines immutable job envelopes, canonical object references, pinned/licence-approved assets, bounded retry policy, CPU/GPU worker profiles, queue/storage ports, and legal job-state transitions. It rejects local paths, unsafe object keys, credential-bearing references, unsupported versions, unknown fields and unapproved assets. It is an interface baseline only: the existing SQLite queue and shared-volume pilot have not been converted into distributed cloud adapters.

See [Cloud Contracts v1](docs/cloud/CLOUD_CONTRACTS_V1.md). The contract suite was locally validated with Python 3.13.5 (25 tests PASS); Linux/Windows CI is the authoritative repository regression check and is triggered by the contract implementation commits.


## Legacy local development and diagnostics

The repository retains local CLI and desktop utilities for engineering, diagnostics and compatibility work. These are not the target user runtime and local rendering is not a mandatory product acceptance criterion. Cloud staging must prove the actual browser-to-cloud rendering lifecycle.

## Local development requirements (not end-user requirements)

- Python 3.13+
- Blender 5.2.5 LTS for 3D rendering
- Inkscape 1.4.4+ for SVG rendering
- FFmpeg 9.0.1+ and ffprobe for composition and export
- Optional local Piper voice model or explicitly configured Gemini Developer API credentials for TTS; credentials must remain in a local `.env` file and must never be committed.

External tools are expected to be installed by the operator and are not bundled. The currently documented FFmpeg build includes GPL-enabled components and is not approved for bundling. Review `docs/evidence/dependency-license-audit.md` before distribution.

## Windows Local Production Mode

For the immediate laptop trial, use the native Windows API + worker launcher and shared local workspace. Follow [Local Windows Production Mode](docs/guides/local-windows-production-mode.md). The launcher binds the browser API to localhost and uses the installed Blender/Inkscape/FFmpeg executables. This path is newly added and still requires execution on the owner's laptop; it is not yet claimed as workstation-verified.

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

## Nemotron / NVIDIA NIM configuration

The provider accepts an NVIDIA NIM OpenAI-compatible base URL with or without the `/v1` suffix. Configure the selected model and credential in the current PowerShell session:

```powershell
$env:NVIDIA_NIM_ENDPOINT = "https://integrate.api.nvidia.com/v1"
$env:NVIDIA_NIM_MODEL_ID = "[model ID enabled for your NVIDIA account]"
$env:NVIDIA_NIM_API_KEY = "[set your key in the local environment]"
```

Do not put API keys in project JSON, source files, screenshots, prompts, or Git. The application does not upload project files automatically; hosted context remains disabled by default. A configured endpoint is not proof of a live successful call. Use **Probe Nemotron** in the desktop Agent Control Center or run `cinematic-studio nemotron-probe --output build/nim-probe.json` to verify the selected model and capability responses; the report contains no credential or project context. Record this live result as acceptance evidence separately. Manual Kilo Code use remains an operator-controlled fallback.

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

## Production compiler

Compile a schema- and semantic-validated Production JSON file into a deterministic renderer-neutral plan. By default, facts and storyboard approval are required; audio requires separate approval:

```powershell
python -m cinematic_studio compile-production --file .\\production.json --output .\\render-plan.json
```

For inspection only, an unapproved manifest may be compiled with `--preview`. Preview plans are not render authorization.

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
- [Manual Kilo Code fallback workflow](docs/AI_WORKFORCE_KILOCODE.md)
- [Narration/audio workflow](docs/NARRATION_AUDIO_WORKFLOW.md)
- [Release readiness report](docs/reports/RELEASE_READINESS_REPORT.md)

## Governance

- Use only repository branch `main`.
- Keep the three authoritative documents tracked in Git.
- No destructive reset/clean/force-push, no additional branches, no deployments or releases without explicit approval.
- Do not start the Kota Numeria pilot until the product is accepted and the user supplies the exact source URL.
- Preserve source provenance and exact text; never execute imported AI-generated code.

## Final execution checkpoint — 2026-12-25

- Latest code verification run: [51735720335](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51735720335), commit `6d2137b9fd056bf22f6ab9e133dbef0942e93c37`, **SUCCESS 3/3 jobs**.
- Linux contract job: PASS, including Production compiler, SVG security and project lifecycle hardening tests.
- Windows contract job: PASS, including Production compiler, SVG security and project lifecycle hardening tests.
- SVG/FFmpeg smoke job: PASS.
- Current branch HEAD may be ahead of this tested code SHA by documentation-only commit(s); no source-code changes were made after the tested code commit in this checkpoint.

### Acceptance conclusion

Wave 1 remains PARTIAL (project/source intake hardening and contract foundations implemented; real Gemini/operator acceptance remains open). Wave 2 remains PARTIAL (deterministic Production JSON compiler and hardened SVG ingestion implemented; production renderer adapters consuming RenderPlan and full eight-style rendered gallery remain open). Wave 3 NOT COMPLETE (no single integrated source-to-final-video orchestrator). Wave 4 PARTIAL (CI green on Linux and Windows for configured contracts and SVG/FFmpeg smoke; full E2E, real Blender, live TTS, visual/audio and physical-device acceptance remain open). Wave 5 NOT COMPLETE (clean-machine acceptance, license decisions, packaging and owner sign-off remain open).

The successful CI result is not a release approval. Do not claim 100% completion or release readiness.


## Approved SVG production render (limited backend)

For an approved Production JSON manifest containing **SVG-only shots**, the
production runner can now render a numbered PNG sequence with Inkscape and
encode it to MP4 with FFmpeg:

```bash
python -m cinematic_studio render-production-svg \
  --file production.json \
  --frames-dir build/frames \
  --output build/final.mp4
```

The command requires valid Production JSON and explicit facts/storyboard
approval (and audio approval when audio is present). It fails closed if any
shot requires Blender or mixed 2D/3D layers. It does not synthesize or mux
audio, approve the visual result, or declare release acceptance. Review the
generated `*.render-manifest.json` and complete the remaining human/device QA.


## Integrated production render

For approved 2D, 3D, or hybrid Production JSON, use the unified command:

    cinematic-studio render-production --file production.json --frames-dir build/frames --output build/final.mp4

The command builds SVG base/overlay layers, renders Blender shots through a fixed trusted scene template, composites all layers on one frame timebase, and writes a provenance manifest. If the Production JSON contains an audio section, it additionally requires audio_approved=true and a reviewed WAV passed with --audio. It does not generate or approve narration.

Specialized commands remain available: render-production-svg for SVG-only and render-production-blender for Blender-only manifests. The unified command is the preferred route for mixed 2D/3D projects.

See [Installation Guide](docs/guides/installation.md), [NOTICE](NOTICE.md), and [Master Roadmap](MASTER_ROADMAP.md). Blender, Inkscape and FFmpeg are operator-installed tools; no third-party binaries are bundled.


## Single-node browser pilot (development/staging precursor)

A protected single-node browser pilot is available through Docker Compose. It reuses the canonical Production JSON validator and durable render orchestrator; see [Browser Production Pilot](docs/guides/browser-production-pilot.md). It is a development/staging precursor only, not the target cloud production service. It uses one API node, one render worker, SQLite and a shared persistent filesystem volume. Distributed queueing, account identity, object storage and live Nemotron agent controls remain production blockers.

```bash
export CINEMATIC_API_TOKEN="replace-with-a-random-secret-at-least-32-characters"
docker compose up --build
```

Open `http://localhost:8080` after the container is healthy.

## Legacy local desktop utility (not the product runtime)

A project-oriented local Tkinter desktop workspace is available after editable installation with `cinematic-studio-gui`. It supports project create/open, source import with SHA-256 provenance, Production JSON editing and validation, and launching the durable production orchestrator. The render workspace records job state, attempt directories and output provenance; a failed or interrupted job can be retried with the same job UUID in a fresh isolated attempt. Process cancellation is available. Human approvals remain explicit and read-only in the UI.

## Durable production orchestration

Use `cinematic-studio run-production --file production.json --workspace .studio-jobs --output build/final.mp4`. The command validates the schema/semantics and human approvals before starting external render tools, persists a job record, renders in a unique attempt directory, verifies a non-empty MP4, atomically promotes the final output, and records SHA-256 provenance. Supply `--job-id UUID` to name a job; use `--resume --job-id UUID` only for a failed or interrupted job with the same unchanged Production JSON and output destination. Each retry starts in a fresh attempt directory rather than trusting partial frames. Use `--inspect-job UUID --workspace .studio-jobs` to inspect state. The manual Kilo Code LLM handoff remains explicit; this command begins after a human-approved Production JSON exists.


The procedural Blender adapter also selects a registered base geometry, material
treatment, camera placement and lighting variation from the selected style
profile. These are deterministic starting treatments, not a claim that all
eight styles have passed final visual acceptance.


Tool discovery: the renderer workers prefer BLENDER_PATH and INKSCAPE_PATH
environment overrides, then executable discovery on PATH, then the legacy
Windows fallback paths. The unified CLI also accepts explicit --blender and
--inkscape arguments.


## R1–R8 engineering foundations

The project now contains initial runtime foundations for the Nemotron provider, specialist DAG orchestration, scoped ToolGateway with one-use owner grants and scope-bound patch apply/rollback, local-only safe-category Asset Catalog with transactional install, versioned Nemotron proposal validation, asset-driven Blender scene compilation, technical render QA, Agent Control Center, and an evidence-based acceptance ledger.

Useful entry points:
- `cinematic-studio acceptance-report --project <project-root> --output <report.json>` — writes a fail-closed acceptance report.
- Desktop **Agent Control Center** tab — imports validated mission plans, dispatches bounded tasks after explicit confirmation, shows real mission/task/asset state, and records owner review decisions.
- `NVIDIA_NIM_ENDPOINT`, `NVIDIA_NIM_MODEL_ID`, and `NVIDIA_NIM_API_KEY` — configure the optional hosted NIM route. Credentials are not stored in project files.

Important: these are initial implementations, not final product acceptance. Live NVIDIA NIM verification, Blender asset-driven rendering on the target workstation, rigged character actions, rendered 3D asset preview, multimodal visual review, audio listening review, target-machine benchmarks and explicit owner acceptance remain required. Destructive asset and patch actions require a one-use, resource-scoped approval grant issued only after desktop confirmation; patch apply additionally requires full diff review bound to the proposal digest; model-generated code is never executed. Assets are registered from local metadata JSON (`assets/asset-metadata-template.json`), then staged from local files/folders with explicit owner confirmation and checks for safe categories, licence metadata and file hashes; no external marketplace is connected. Model outputs remain proposals; no model-generated code is executed automatically. No release or deployment is authorized by these changes.


## Bundled offline starter library

The desktop Agent Control Center includes **Install Starter Library**. It installs four original CC0 OBJ meshes (tree, crate, rock and stylized house) into the active project's local asset catalog. Installation is offline and uses the normal metadata, SHA-256 verification, quarantine/staging and owner-approval flow. The assets are deliberately simple unrigged starter meshes for blocking and composition, not production-ready character rigs. Licence details are in `cinematic_studio/assets/starter_library/LICENSE.md`.

The native Blender scene composer now saves an editable `scene.blend` beside the rendered frames, packs external image data into the project, and embeds scene/project/asset provenance as Blender custom properties. The real-Blender integration smoke lives in `tests/feasibility/blender_native_smoke.py`; the Windows runner uses `tests/feasibility/blender_windows_runtime_smoke.py` for native save/reopen validation without assuming a GPU is available in CI. Local EEVEE/GPU acceptance on the target workstation remains required.

The orchestrator recovers interrupted in-flight tasks after process restart with a bounded retry policy. Render QA checks video/audio stream timing and still requires human visual and listening approval.

### Windows workstation preflight

Run from the repository root in PowerShell after Blender is installed:

```powershell
python -m pip install --disable-pip-version-check -r requirements-test.txt
python -m pip install --disable-pip-version-check -e .

# Set this to the actual Blender executable path on the workstation.
$env:BLENDER_PATH = "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"
$env:BLENDER_SMOKE_ARTIFACT_DIR = "build/blender-native-smoke"
python tests/feasibility/blender_native_smoke.py

# After setting NVIDIA_NIM_ENDPOINT, NVIDIA_NIM_MODEL_ID and NVIDIA_NIM_API_KEY:
cinematic-studio nemotron-probe --output build/nim-probe.json
cinematic-studio-gui
```

The Blender smoke performs a real asset import, EEVEE render, editable `.blend` save and reopen inspection. Blender installation paths vary by version; update `BLENDER_PATH` accordingly. A successful CI smoke does not replace testing with the workstation's actual GPU driver and display environment.

Installed assets can be selected in the Asset Studio and opened as a 3D preview in the local Blender GUI. The preview uses the verified project-local file and launches Blender with automatic script execution disabled. Before installation, Preview shows metadata and licence details only.

The Asset Studio also offers **Generate Rigged Character**. It runs the bundled Blender-native generator locally to create a weighted humanoid armature with a walk-cycle action, then checksum-verifies and installs the resulting CC0 `.blend` asset. Use 3D Preview / Details to open installed assets in Blender.


## Browser production workspace (single-node pilot)

A protected browser interface and FastAPI backend are available for submitting approved Production JSON. The API validates the canonical contract and approvals, then writes a durable job record to SQLite. A separate render-worker service consumes jobs and calls the existing ProductionOrchestrator. The browser supports job polling, recent-job history and verified MP4 download.

Start the two-service local pilot with Docker Compose:

```bash
export CINEMATIC_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
docker compose up --build
```

Open `http://localhost:8080`. Keep the named `cinematic-workspace` volume. The API and worker must share this same persistent volume. Exactly one worker replica is supported; SQLite is not a distributed multi-host queue. The shared bearer token is not multi-user identity or tenant isolation. Do not expose this pilot to anonymous public traffic or treat it as hosted production. See [Browser Production Pilot](docs/guides/browser-production-pilot.md) for limits and acceptance gates.


## Private team login

Configure one shared team login in the local, uncommitted .env file:

```dotenv
CINEMATIC_USERNAME=studio-team
CINEMATIC_PASSWORD=replace-with-a-long-private-password
```

Every member of the internal team uses the same username and password in the browser workspace. The API has no public registration, per-user accounts, token administration, OIDC or tenant management. Never commit the real .env file or credentials. Docker Compose binds the web port to localhost by default; for remote team access, use a trusted private network and HTTPS reverse proxy.
