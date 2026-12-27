## Current Cloud-First Baseline Audit — 2026-12-27

**Marathon 0 status: COMPLETE (repository baseline audit). C0 phase status: PARTIAL / owner decisions open.**

Baseline SHA: `5498f509358ddf7b5ec9ce7973fb2346f717e0ab`; branch inventory: `main` only. CI on that SHA: G0 #651 PASS 4/4 and Blender Native #111 PASS 2/2 (6/6 jobs total). The runs verify repository contracts, container build and hosted Blender smoke; they do not establish a deployed cloud staging environment.

### Audited implementation state

- **Reusable:** Production JSON/schema/compiler, RenderPlan, Blender adapter/scene composer, SVG/FFmpeg pipeline, Nemotron provider/agent contracts and ToolGateway.
- **Adapt:** FastAPI browser API, static browser pilot, worker lifecycle, Asset Catalog, agent execution and container runtime.
- **Replace for cloud scale:** shared Basic Auth, SQLite single-node queue, shared local filesystem volume and local asset/output paths.
- **Missing from the audited tree:** managed database adapter, object-storage adapter, distributed queue integration, cloud IaC/deployment, scalable isolated worker pool, GPU scheduling, centralized observability and cost controls.

The existing browser pilot is a single-node precursor: one API node, one render worker, SQLite WAL and a shared persistent workspace volume. It is not a multi-user cloud production service. Detailed evidence and P0/P1 blockers are in [Marathon 0 Baseline Audit](MARATHON_0_BASELINE_AUDIT.md).

### Current blocker state

P0 blockers: provider/region/cost approval; cloud database/object storage; distributed queue; identity and ownership enforcement; isolated version-pinned worker runtime; staging deployment path; browser-to-object-store lifecycle.

P1 blockers: cloud Asset Studio, live Nemotron, complete browser UX, observability/cost controls, cloud recovery/security acceptance, CPU/GPU capacity profiles.

No paid cloud provisioning, deployment or production data changes were performed. Product remains **NOT CLOUD-ACCEPTED / NOT RELEASE-READY**.

---

# Release Readiness Report — Cinematic JSON Blender Studio

**Repository:** koenbroto25/cinematic-json-blender-studio  
**Branch:** `main` only  
**Report date:** 2026-12-26  
**Latest validated implementation SHA:** `502801c3316d9ee163eaed2d21bca1b3bb6604dc`  
**Latest validated G0:** [run #439 — PASS 3/3](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51895627620)  
**Latest validated Blender Native:** [run #48 — PASS](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51895627574)


## Authoritative current checkpoint — 2026-12-26 (supersedes stale summaries below)

- Repository: `main` only. No branch or deployment was created.
- Current implementation HEAD at checkpoint: `e78fe81d4dabb55410ec062a015936fbd02873a7`.
- Latest G0 run: [#51913894632](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51913894632), same SHA, **PASS 3/3**: `production-contract`, `windows-contract`, and `svg-ffmpeg-smoke`.
- The latest G0 run verifies the Bubblewrap integration test and the corrected PID-namespace assertion. The earlier failed run #51913800626 is superseded by this successful run on the corrected commit.
- Separate real Blender Native smoke remains verified on earlier code SHA `1df407dc5327f035ff66add04dce024ab248a832`: [run #51909648590](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51909648590), PASS 2/2 (Linux asset import/EEVEE render/native save-reopen; Windows native save-reopen). This Blender workflow has **not** been rerun on current HEAD.

### Finalization decision

**Engineering checkpoint: CI GREEN. Product release: BLOCKED / NOT ACCEPTED.** Do not infer release readiness from the G0 result. The following are genuine external or implementation acceptance gates and cannot truthfully be marked complete by a documentation change or mocked test:

1. Windows OS-enforced agent execution sandbox (currently fail-closed/blocked on Windows); CPU and memory quotas; broader descendant/process adversarial coverage.
2. Live NVIDIA NIM inference using the owner's protected credential and selected currently available model. Provider contract tests are not live inference evidence.
3. Target Windows workstation Blender/EEVEE/GPU-driver verification and real project workflow; current hosted Blender smoke is from an earlier SHA.
4. Human visual, animation, narration/audio listening and creative acceptance.
5. Clean-machine installation/package verification and project/distribution licence decisions.
6. Explicit owner acceptance after reviewing the above evidence.

These gates require the target workstation, protected account credentials, human review, or owner decisions. They cannot be completed or safely fabricated by this remote repository session. The product must remain **NOT RELEASE-ACCEPTED** until they are satisfied. No deployment, release, publishing, or pilot is authorized.

### One-session closeout scope

The current remote session has verified the latest G0 result and corrected the release-readiness record. No additional feature scope is being opened. Next validation should be limited to the listed blockers, then one final acceptance review; do not restart broad audits or create another roadmap.

## Current R1–R8 engineering checkpoint — 2026-12-26

The latest implementation SHA above passed the three G0 jobs (Linux production-contract, Windows contract and SVG/FFmpeg smoke) and the separate Blender Native workflow. Linux Blender 5.0.1 exercised asset import, rig generation, native BLEND import/action preservation, EEVEE rendering, packed project save/reopen, provenance and technical QA. Windows Blender 5.3.0 exercised rig generation and native project save/reopen. Hosted-runner evidence is not a substitute for the user's physical Windows GPU/driver and display environment.

R1–R8 engineering foundations are implemented. The 2026-12-26 continuation supersedes earlier checkpoint statements where they conflict: R2 now has bounded startup recovery (three attempts); R4 bundles four original CC0 OBJ starter assets; R5 supports native scene persistence, rig generation and action-preserving BLEND import; R6 checks audio stream presence and A/V timing; R7 launches installed assets in external Blender with auto-run disabled. The earlier R1–R8 bullets below are retained as historical implementation notes.

**Product status: NOT RELEASE-ACCEPTED.** Remaining gates are live Nemotron inference using the owner's protected NVIDIA NIM configuration; OS-level process sandbox validation beyond ToolGateway scope controls; target-workstation EEVEE/GPU and driver verification; human visual and audio review; creative review of rigged animation; and explicit owner acceptance. No deployment or release was performed.

> Historical material below is retained for audit context. Its older SHAs, CI counts, open/closed statuses and repository-state statements must not be read as current status where they conflict with this checkpoint.

## Release Readiness Summary

| Area | Status | Evidence |
|------|--------|----------|
| Code implementation (W1-W7) | PARTIAL | cinematic_studio/ package |
| Latest CI scope | PASS | Run 51889310485: 216 tests Linux + 216 tests Windows + 24-frame SVG/FFmpeg smoke; full E2E and real Blender render not in workflow |
| G0 acceptance gate | PASS | All checks PASS including Criterion 14 (Claude Multi-Account/Multi-Model) |
| Documentation | PARTIAL | 3 main docs + evidence + reports |
| Windows compatibility | PARTIAL / historical | Prior toolchain records conflict; re-verify current workstation |
| CLI runtime | PARTIAL | CLI components exist; complete source-to-final-video acceptance open |
| Style system (P4) | PARTIAL | 8 profiles and previews exist; complete rendered adapters and visual acceptance open |
| Release packaging | NOT STARTED | No installer, no fresh-machine test |

## Blocking Items (Require User Action)

| Item | Description | Required Action |
|------|-------------|-----------------|
| Commit and push | All changes are local (5 commits behind origin/main) | User must approve commit/push |
| Fresh-machine test | Installation not tested on clean machine | User must test installation guide |
| FFmpeg bundling | GPL-enabled build not approved for bundling | User must decide distribution license |
| Project license | Undecided | User must select license |

## Non-Blocking Items (Partial Implementation)

| Item | Status | Next Step |
|------|--------|-----------|
| Render job progress tracking | Implemented, not tested | Add progress test |
| Render job cancellation | Not implemented | Add if needed |
| Render job resume | Not implemented | Add if needed |
| Bounded repair prompt | Implemented, not tested | Add repair prompt test |
| Preview/final FFmpeg profiles | Implemented, not tested | Add profile test |
| Style profile CLI exposure | Not implemented | Add CLI command |
| Sample project | Not implemented | Create sample project |
| Fresh-machine reproducibility | Not tested | Test on clean machine |

## Release Checklist

- [x] All 68 tests pass (63 unit + 5 feasibility)
- [x] Windows toolchain verified (Blender 5.2.5, Inkscape 1.4.4, FFmpeg 9.0.1)
- [x] JSON Schema v1.0.0 + semantic validator hardened
- [x] 8 style profiles defined and validated
- [x] E2E pipeline tested end-to-end
- [x] Installation guide created
- [x] Dependency/license audit complete
- [x] Criterion 14 confirmed — Manual LLM Validation — Claude Multi-Account/Multi-Model (PASS per user confirmation)
- [ ] Commit and push to main (NOT DONE - awaiting approval)
- [ ] Fresh-machine installation test (NOT DONE)
- [ ] FFmpeg distribution license decision (PENDING)
- [ ] Project license selection (PENDING)

## Release Status: NOT READY

The application is functionally complete for the rendering pipeline (P1-P5), but release is blocked by:
1. Commit/push requires explicit user approval
2. Fresh-machine installation not yet tested
3. FFmpeg distribution license decision pending
4. Project license selection pending

**Current estimate:** substantial engineering and owner acceptance remain; the old 'commit/push only' estimate is superseded. No release is approved.


## Current audit correction — 2026-12-25

This document includes historical 2026-12-24 evidence and is not a current release certificate. The authoritative present-day phase status is the W0–W7 table in MASTER_ROADMAP.md: W0 PARTIAL, W1 PARTIAL, W2 NOT COMPLETE, W3 PARTIAL, W4 PARTIAL, W5 NOT COMPLETE, W6 PARTIAL, W7 NOT COMPLETE.

Current GitHub main code HEAD at audit: ae54ccd792c755a515f8bd508f4d5e14c0a784d5. Latest configured CI run 51731527614: SUCCESS, 3/3 jobs — 142 selected contract tests on Linux, 142 selected contract tests on Windows, and SVG/FFmpeg smoke. The workflow does not run tests/e2e/test_e2e.py or a real Blender render. The historical 68-test workstation total is not a fresh current-HEAD rerun.

Remaining product gates include cancellation/resume and full project workflow, production task approval lifecycle, Production JSON-to-scene adapter/compiler, complete distinct 2D/3D style rendering and visual acceptance for all eight profiles, one end-to-end source-to-final-video workflow, integrated GUI/review, adversarial security review, current Windows hardware verification, live Gemini TTS and audio listening approval, clean-machine setup, distribution and project license decisions, and owner release sign-off. Product is NOT ACCEPTED / NOT RELEASE READY. No deployment or Kota Numeria pilot.

## Maraton paralel — rencana eksekusi finalisasi (audit 2026-12-25)

Semua workstream dijalankan hanya pada branch `main`, dengan integrasi serial dan validasi ulang pada setiap gerbang. Paralel berarti pembagian jalur kerja; tidak berarti beberapa commit bersamaan menulis file yang sama.

| Lane | Fokus | Deliverable / exit gate | Status |
|---|---|---|---|
| A — Project lifecycle | P1 project create/open/save/copy/reopen, import dan provenance, asset catalogue, job state/progress/cancel/resume | Fixture project dapat dibuka ulang dan direproduksi, source hash konsisten, job failure/recovery diuji | OPEN |
| B — Production contracts | P2 task contracts, prompt lineage/hash, import/responses, approvals, stale dependency, uncertainty | Jalur user-stepped dari brief → task outputs → canonical Production JSON dengan explicit approve/revise/reject | PARTIAL |
| C — Renderer/compiler | P3 mapping Production JSON ke typed renderer scene graph; Blender EEVEE/Cycles + SVG/Inkscape adapters | Tidak ada arbitrary code; fixture 2D, 3D, hybrid berhasil render dari satu manifest yang disetujui | OPEN |
| D — Style & assets | P4 delapan profil dengan material/camera/lighting/motion/typography/transition, provenance dan licence catalogue | Render gallery untuk delapan profil; dua prioritas education; visual acceptance per style | OPEN |
| E — Orchestrator & UI | P5 end-to-end job orchestration, preview/review, cancel/retry/resume, logs/manifests, desktop UI | Satu workflow sumber → prompt → JSON → approval → render → mix → export → evidence bundle | OPEN |
| F — Audio | Gemini TTS dan local fallback; SRT/timeline/mix/loudness; credential safety | Real Windows sample, sync/probe, listening review, loudness/true-peak report, explicit human approval | PARTIAL |
| G — Security & QA | P6 adversarial corpus, path confinement, import size/type checks, no-code policy, regression | Unit/contract/E2E/security tests on Linux+Windows, no blocker/severe finding | PARTIAL |
| H — Release | Fresh install, supported hardware profiles, dependency/license/NOTICE, user docs, packaging decisions | Reproducible clean-machine acceptance, license decisions, owner sign-off | OPEN |

### Order and parallel integration strategy

1. Gate 0 — baseline freeze: verify latest main SHA, clean tree on operator workstation, dependency/tool inventory, preserve the three authoritative docs. No cleanup/reset/force-push.
2. Wave 1 — independent foundations: run A, B, F and G in parallel in isolated file scopes; every lane adds tests and concise evidence. Avoid concurrent file edits; integrate sequentially.
3. Wave 2 — rendering backbone: C depends on stable B schemas; D depends on C stable adapter interfaces. Implement renderer graph and two priority profiles first, then remaining profiles using shared primitives.
4. Wave 3 — product workflow: E integrates A/B/C/D/F. Run complete E2E from neutral fixture, include cancellation/resume/retry and deterministic export manifest.
5. Wave 4 — acceptance: G runs full test matrix and adversarial tests; H performs clean-machine and target-workstation checks; collect actual screen/render/audio artifacts and approval records.
6. Wave 5 — release gate: release only when all exit criteria pass, reports and three authoritative docs agree, and owner explicitly approves release. Kota Numeria remains after finalization and a user-supplied exact source URL.

### Required automated gates

- Run the complete unittest discovery suite on supported Python versions; run all tests under tests/e2e explicitly so workflow omission cannot hide failures.
- Run all feasible renderer tests: tests/feasibility/renderer_2d_test.py, blender_eevee_test.py, blender_cycles_test.py, integration_2d_3d_test.py, and ffmpeg_validation.py.
- Validate all registered schemas, task IDs/versions, style × format × production-type compatibility and approval lifecycle.
- Add GitHub Actions coverage for E2E and safe renderer smoke tests where binaries are installable; do not represent mock tests as real Blender/LLM/TTS validation.
- Upload CI logs/artifacts and record exact commit SHA, run ID, platform, test count and exit code in docs/reports/TEST_EVIDENCE.md.

### Human/physical acceptance gates (cannot be replaced by mock CI)

- Run Kilo Code/Nemotron manually on representative non-thematic fixtures and record raw response hashes plus approve/revise/reject.
- Real Gemini TTS test using local credential slots on the user's machine only; never copy .env or print keys. Listen to Indonesian output and confirm subtitle/video sync.
- Render style gallery and actual hybrid video on target Windows hardware; visually check exact text, continuity, motion, colour, lighting, safe zones and output dimensions.
- Fresh-machine setup from documented steps, test Blender/Inkscape/FFmpeg discovery and export, and record performance/resource limits.
- Set project distribution licence, attribution/NOTICE and explicit decision on GPL-enabled FFmpeg; no binaries bundled before compliance approval.

### Stop conditions

Do not mark a lane DONE because its code exists. A lane passes only with tests + artifacts + human decisions where applicable. No deployment, no new branches, no database/cloud additions, and no Kota Numeria pilot before product acceptance.



## Implementation progress — execution session 2026-12-25

This is an implementation update, not a release sign-off.

### Changes committed to main
- `cinematic_studio/renderers/compiler.py`: added deterministic, schema+semantic validated Production JSON compiler to a renderer-neutral RenderPlan. It maps each shot's declared visual layers to renderer backend requirements, resolves exact fact display strings, preserves timeline/output metadata and emits a canonical SHA-256 source hash. Compilation requires facts/storyboard approval and separate audio approval by default; preview mode is inspection-only.
- `cinematic_studio/cli/main.py`: added `compile-production --file ... --output ...`; `--preview` explicitly bypasses approval only for non-rendering plan inspection.
- `cinematic_studio/renderers/svg_renderer.py`: exact text is XML-escaped; SVG ingestion rejects active elements, DTD/entities, external resource references, malformed SVG and oversized documents before Inkscape.
- `cinematic_studio/core/project.py`: project JSON/manifests now use atomic replacement; source intake enforces safe unique IDs, allowlisted source kinds, regular-file input, 1 GiB limit, deterministic project-relative copied paths, duplicate prevention and SHA-256 provenance.
- Added tests: `tests/test_production_compiler.py`, `tests/test_svg_security.py`, `tests/test_project_lifecycle_hardening.py`.
- CI contract jobs were expanded to include compiler, SVG-security and project-lifecycle tests on Linux/Windows.

### CI evidence
- Run [51735593368](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51735593368) on SHA `856db66`: SUCCESS, 3/3 configured jobs. Compiler and SVG security tests passed in Linux contract; Windows contract passed the then-current Windows test list; SVG/FFmpeg smoke passed.
- Run [51735664878](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51735664878) on SHA `7fd7537`: Linux and Windows contract jobs passed, including project lifecycle hardening on Linux; SVG/FFmpeg smoke was still in progress at the time of this update.
- Run [51735720335](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51735720335) on SHA `6d2137b`: queued at the time of this update; this run includes project lifecycle hardening in both contract job commands.
- CI has not yet proved the full E2E suite, Blender EEVEE/Cycles rendering, live Gemini TTS, human audio listening, all-style visual acceptance, fresh-machine installation or owner release approval.

### Wave status after this implementation slice
- Wave 1: PARTIAL — source intake/persistence hardened; AI workflow, audio contracts and security baseline exist. Real provider and operator acceptance still open.
- Wave 2: PARTIAL — compiler and SVG ingestion safety added; full Blender/SVG renderer adapters consuming RenderPlan and rendered eight-style gallery remain open.
- Wave 3: NOT COMPLETE — a complete one-command source→prompt→JSON→approval→render→audio→final-video orchestration is not yet implemented.
- Wave 4: PARTIAL — expanded CI tests pass on the evidenced revisions; full E2E, Blender, human visual/audio and hardware checks remain open.
- Wave 5: NOT COMPLETE — clean-machine, dependency/license decisions, packaging and owner sign-off remain open.

No release, deployment, external account access or Kota Numeria pilot is authorized or implied.


## Final execution checkpoint — 2026-12-25

- Latest code verification run: [51735720335](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51735720335), commit `6d2137b9fd056bf22f6ab9e133dbef0942e93c37`, **SUCCESS 3/3 jobs**.
- Linux contract job: PASS, including Production compiler, SVG security and project lifecycle hardening tests.
- Windows contract job: PASS, including Production compiler, SVG security and project lifecycle hardening tests.
- SVG/FFmpeg smoke job: PASS.
- Current branch HEAD may be ahead of this tested code SHA by documentation-only commit(s); no source-code changes were made after the tested code commit in this checkpoint.

### Acceptance conclusion

Wave 1 remains PARTIAL (project/source intake hardening and contract foundations implemented; real Gemini/operator acceptance remains open). Wave 2 remains PARTIAL (deterministic Production JSON compiler and hardened SVG ingestion implemented; production renderer adapters consuming RenderPlan and full eight-style rendered gallery remain open). Wave 3 NOT COMPLETE (no single integrated source-to-final-video orchestrator). Wave 4 PARTIAL (CI green on Linux and Windows for configured contracts and SVG/FFmpeg smoke; full E2E, real Blender, live TTS, visual/audio and physical-device acceptance remain open). Wave 5 NOT COMPLETE (clean-machine acceptance, license decisions, packaging and owner sign-off remain open).

The successful CI result is not a release approval. Do not claim 100% completion or release readiness.


## W1–W5 status update — 2026-12-25

The repository now includes a unified approved Production JSON render command,
a trusted procedural Blender adapter, SVG base/overlay rendering, FFmpeg
three-layer composition, optional muxing of an already-reviewed WAV, streamed
project source import, editable install metadata and third-party notices.

Release status remains **NOT READY**. The unified adapter is a procedural
baseline and still needs real Blender EEVEE/Cycles validation, eight-style
visual acceptance, human visual/audio review, real narration/TTS validation,
clean-machine installation, project licence selection, SBOM/dependency
verification, standalone packaging and owner signoff. No third-party binaries
are bundled. No deployment or release has been performed.


## Latest verified CI — 2026-12-25

Run 51738966533 on code SHA 2f0e402d completed SUCCESS (3/3): 182 contract
tests passed on Linux, 182 on Windows, and SVG/FFmpeg smoke passed. Editable
installation, CLI entry point and desktop UI syntax checks passed on both OS
jobs. This validates the code/test contracts only; it does not prove real
Blender EEVEE/Cycles rendering or human visual/audio acceptance.

W1–W5 remain PARTIAL. Release is NOT READY until real Blender and eight-style
visual acceptance, live TTS/audio review, clean-machine setup, project licence,
standalone packaging and owner signoff are complete.


## Post-orchestration implementation update — 2026-12-25

The durable production job runner and expanded Tkinter operator workspace have been implemented on main. The runner records persistent job/attempt state and provenance, uses isolated retry attempts and crash-released advisory locks, validates immutable source hashes, and promotes a staged MP4 only after a successful render. The UI now covers project/source management, manual LLM handoff, JSON editing/validation, render job control and Gemini narration/audio review launch.

Release remains **NOT READY**. The latest local Windows acceptance for the expanded UI and orchestrator has not yet been performed. CI for the most recent GUI/audio changes is pending. Real Gemini TTS, listening approval, human review of all eight visual styles, Cycles production benchmark, clean-machine packaging, licensing/SBOM and owner release sign-off remain open. No deployment/release/pilot has been performed.


## Authoritative one-session blocker closeout — 2026-12-26

**Validated implementation SHA:** `480c95a3f1643baedf75aced5d37579e46cb1b09`.

- G0 [run #51917471197](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51917471197): **PASS 3/3** — Linux production contract, Windows contract, SVG/FFmpeg smoke.
- Blender Native [run #51917471181](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51917471181): **PASS 2/2** — Linux real asset import + EEVEE render + native BLEND save/reopen; Windows native project save/reopen.
- Linux Bubblewrap now requires `prlimit` and applies inherited CPU (120s), address-space (4 GiB), file-size (1 GiB), process-count (64), and open-file (256) limits. The real integration test reads back all five limits inside the sandbox, and verifies workspace-only writes, read-only host root, PID namespace, hidden runner home and unavailable network.
- CI now reruns G0 and Blender Native on changes to the three controlling documents and `docs/**`, so documentation checkpoints receive fresh technical validation.

**Remaining external acceptance blockers — NOT CLOSED:** Windows has no verified AppContainer/restricted-token backend and agent executable actions remain fail-closed there; live NVIDIA NIM inference still requires an owner-provided protected credential and selected model; target physical Windows GPU/driver acceptance, human visual/animation/audio review, clean-machine installation, project/distribution licence decisions and explicit owner approval remain outstanding. Linux root is read-only but visible; confidentiality against reading all host paths is not claimed. These items cannot be honestly marked complete from hosted CI or remote repository access. Product remains **NOT RELEASE-ACCEPTED**; no release or deployment was performed.

## Browser production pilot checkpoint — 2026-12-26

A protected, single-node browser production pilot foundation has been committed on `main` (commit `67021d79329c2d33ef3e68ea7e3b3c16a4cd2a40`). It provides a FastAPI browser surface, server-side bearer-token gate, canonical Production JSON validation, explicit facts/storyboard approval checks, bounded one-job-at-a-time execution through the existing durable orchestrator, job status inspection and verified MP4 download. Docker Compose adds a persistent workspace volume. CI run [#51929736943](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51929736943) was started for this commit; its result must be checked before treating the API tests as passing.

**Release remains NOT READY and no online deployment has been performed.** The pilot is not multi-user or horizontally scalable. A cloud host/provider has not been selected. Public production still requires managed identity and tenant ownership, durable distributed queue, database/object storage, per-job worker isolation, renderer-version compatibility, quotas, HTTPS/secret management, real cloud Blender-to-MP4 validation, visual/audio review and owner acceptance. Do not expose the pilot publicly or claim production-ready MP4 generation until these gates pass.
