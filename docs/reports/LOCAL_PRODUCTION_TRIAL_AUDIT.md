# Local Production Trial — Readiness Audit and Execution Plan
Updated: 2026-12-27
Repository: koenbroto25/cinematic-json-blender-studio
Decision: Windows laptop is the immediate production-trial target. VM/cloud work is deferred until the owner accepts visual quality. No deployment, VM provisioning, paid resource, or production change is authorized.

## Executive result

**Readiness: PARTIAL — native render foundation exists; integrated laptop trial is not yet proven.**

The repository already has a Windows source-checkout guide, a CLI production renderer, a durable local ProductionOrchestrator, an offline-first asset catalogue, a FastAPI browser API, a SQLite job store, and a separate worker. The renderer/orchestrator contains Windows-specific process locking support. These are useful foundations, but they do not prove the user's laptop can complete a real end-to-end render today.

## Evidence found in main

| Area | Repository evidence | Audit result |
|---|---|---|
| Windows toolchain | `docs/guides/installation.md` documents Python 3.13+, Blender 5.2.5, Inkscape 1.4.4+, FFmpeg/ffprobe 9.0.1+ | Documented; local executable versions not re-probed in this session |
| Native production CLI | `cinematic_studio/cli/main.py` exposes validate, compile, SVG, Blender, unified render and durable run-production commands | Implemented; laptop execution not observed |
| Durable local jobs | `cinematic_studio/renderers/orchestrator.py` persists job state, isolates attempts, hashes source/output, and has Windows lock handling | Implemented; Windows runtime acceptance not observed |
| Browser/API | `web_api/app.py` exposes Basic Auth, capability probing, project asset listing and job APIs | Implemented pilot surface; UI/API end-to-end not exercised |
| Worker | `web_api/worker.py` claims SQLite jobs, heartbeats leases, handles cancellation and invokes ProductionOrchestrator | Implemented; local worker launch not observed |
| Compose packaging | `docker-compose.yml` starts API and worker in containers; `Dockerfile` installs OS-distribution Blender/Inkscape/FFmpeg | Available, but tool versions are not pinned to the documented Windows toolchain |
| Asset catalog | `cinematic_studio/assets/catalog.py` provides local metadata, quarantine, hash/licence-aware install | Framework exists; curated starter-library completeness and visual suitability remain to be verified |
| CI | G0 run `52035670900` completed successfully with browser-container-build, production-contract, svg-ffmpeg-smoke and windows-contract jobs | CI green for that run; not a full laptop render or visual acceptance |
| Current branch | GitHub branch search returned only `main`; audited code ref `6cf23f51dafd15ba5168a42d90a568e54acb1393` | Single-branch policy preserved |

## Key blockers and risks

### P0 — must close before the laptop trial
1. **Runtime mode is ambiguous in the authoritative docs.** README and top-level roadmap/architecture currently describe cloud-first/browser-only and explicitly disqualify laptop rendering, while the Windows installation guide documents local rendering. This conflicts with the owner's latest decision. This audit record establishes laptop-first trial authority until visual acceptance.
2. **No verified laptop execution evidence.** The repository's current Windows tool versions, Python environment, API startup, worker startup, asset resolution and full MP4 render have not been run on the user's machine in this session.
3. **Browser-to-native-worker integration is not demonstrated.** The API/worker are packaged as a Docker Compose pilot. Native CLI rendering is a separate path. A single supported local launch procedure must ensure the browser/API and render worker use the same workspace and the intended renderer executables.
4. **No visual-quality acceptance evidence.** A passing unit test, successful process exit or valid MP4 is insufficient. Need a representative scene with real approved assets, camera movement, animation, lighting, transitions, sound/narration where approved, and human review.

### P1 — should close during local hardening
1. Dockerfile installs Blender, Inkscape and FFmpeg from unpinned OS packages; it can diverge from the Windows toolchain and should not be treated as the reference renderer for this trial.
2. Asset catalogue code exists, but curated starter assets, preview thumbnails, rigged characters, animation actions, materials and attribution need an inventory/visual audit.
3. Browser pilot uses shared Basic Auth and one SQLite worker. Keep it bound to localhost; do not expose it to a public network.
4. The root project metadata requires Python 3.13+. Confirm the laptop environment matches before installing.
5. Local secrets must remain in an ignored `.env` or environment variables; no credentials are to be committed.

## Trial execution sequence

1. Reconcile README, Master Roadmap, Technical Architecture and Build/QA Spec to make laptop-first visual validation the controlling near-term decision.
2. Define one supported Windows Local Production Mode: one workspace, one API process, one worker process, one durable job store, explicit Blender/Inkscape/FFmpeg paths, and a localhost-only browser UI.
3. Add/verify a preflight command or startup report for Python, Blender, Inkscape, FFmpeg, ffprobe, writable workspace, available assets and required environment settings. Fail clearly when a dependency is absent or a version is outside the supported range.
4. Audit the starter asset library and produce a curated, licence-attributed production pack. Missing assets must be explicit; do not silently substitute primitives for final-quality assets.
5. Run automated regression tests on Windows CI and locally where available. Record exact commit, commands, outputs and test counts.
6. Run a short preview, then a representative full-duration render on the laptop. Preserve the editable .blend, frame sequence or preview, final MP4, render manifest, logs and checksums.
7. Review composition, model quality, textures/materials, lighting, camera, motion, transitions, typography, audio sync, narration, encoding and playback. Record defects and iterate.
8. Only after owner visual acceptance, reopen the cloud/VM architecture and estimate its requirements. No VM or cloud provisioning before that explicit decision.

## Acceptance gates

- [ ] Clean Windows environment installs from documented steps.
- [ ] Preflight reports exact versions and all required executables.
- [ ] API and worker start reliably and share one persistent workspace.
- [ ] Browser can create/submit a project and inspect job status.
- [ ] Approved manifest with pinned assets completes through the local worker.
- [ ] Blender output includes a reopenable .blend and expected frames.
- [ ] FFmpeg/ffprobe validate the final MP4, duration, frame rate, dimensions and audio streams.
- [ ] Restart/retry preserves job history and does not trust partial output.
- [ ] Asset hashes, licence evidence and render provenance are retained.
- [ ] Owner reviews the actual rendered result and records ACCEPT / REVISE.

## Explicit non-claims

This audit does not claim that the user's laptop was accessed, that any local Windows command was run, that a full production render succeeded, that the current asset library is visually complete, or that the product is release-ready. CI evidence is limited to the named GitHub run and its jobs. No VM/cloud resources were provisioned.


## Implementation update — 2026-12-27

The following laptop-trial scaffolding has since been committed to main:

- `scripts/start_local_windows.ps1`: starts one native Windows FastAPI process bound to 127.0.0.1 and one native render worker; checks Python 3.13+, core Python imports, renderer executable discovery, port availability, duplicate recorded processes, API health and worker readiness. Both processes inherit the same workspace and Blender/Inkscape/FFmpeg paths.
- `scripts/stop_local_windows.ps1`: checks the SQLite queue and refuses shutdown while a render is RUNNING; verifies process command lines before stopping the recorded API/worker processes.
- `docs/guides/local-windows-production-mode.md`: operator setup, start/stop, security boundary and trial sequence.
- G0 workflow now includes a Windows PowerShell parser check for both scripts and watches `scripts/**`.

These additions are committed but **not yet workstation-verified**. The GitHub connector has not returned a workflow run for the final launcher/workflow commits, so no CI pass is claimed for the new PowerShell scripts. Earlier G0 run `52035670900` remains PASS 4/4 for its own tested commit, not for these subsequent changes. The currently observed G0/Blender runs `52053913164` and `52053913356` were still in progress when checked; their Windows contract job did not yet include the newly added launcher-parser step.

The final local launcher code still requires a Windows PowerShell syntax/runtime check, followed by API/worker startup, browser job submission and a real full render on the owner's laptop.
