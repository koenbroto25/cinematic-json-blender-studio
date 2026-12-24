# BUILD_AND_QA_SPEC.md
# Cinematic JSON Blender Studio — Build and QA Specification
Updated: 2026-12-24
Repository: https://github.com/koenbroto25/cinematic-json-blender-studio
Authoritative branch: `main`

## 1. Delivery and scope rules

- Build the smallest complete end-to-end product slice first: Hybrid 2D + 3D Cinematic Data Explainer.
- Do not build every style before the first hybrid product works.
- User workflow: prompt + reference image(s) + optional source file + one simple MVP style choice.
- User reviews/approves storyboard and uncertain extracted facts before rendering.
- Human visual review follows automated product acceptance; it cannot override failed automated gates.
- No database, login, registration, account system or cloud GPU.
- Work only in `koenbroto25/cinematic-json-blender-studio`, branch `main`.
- Exactly three authoritative planning/spec documents; no extra roadmap/spec files.
- No feature/staging branches, parallel repositories or unrelated environments.
- Vercel is final-stage static UI/distribution only and requires explicit release approval.
- No code execution from AI output or user JSON.
- Every meaningful implementation batch updates `MASTER_ROADMAP.md` with evidence and honest progress.

## 2. Selected MVP technology and dependency gates

| Layer | Selected/candidate | Gate |
|---|---|---|
| AI workflow | Manual LLM First, provider/model neutral | Prompt copy/export; manual response paste/import; local validation |
| LLM selection | User-selected external interface/model | Free tier not guaranteed; no app API key/API bill in MVP |
| Optional API adapter | Deferred post-validation | Explicit opt-in, user key, cost cap, consent and regression |
| 3D | Blender 5.2.5 LTS target | Windows install, Python 3.13 API, background render, EEVEE/Cycles benchmark still pending |
| 2D | SVG + Inkscape CLI 1.4+ provisional baseline | Linux RGBA/alpha/exact-text smoke test PASS; Windows parity pending |
| Deferred 2D candidate | Motion Canvas 3.17.2 MIT | Deferred pending stable maintenance cadence and install/export/alpha/Unicode proof |
| Composition | FFmpeg CLI for initial sequence composition; compare Blender compositor later | Linux smoke test PASS; Blender path not yet benchmarked |
| Encoding | System FFmpeg, no bundled binary | Exact build/license audit required before distribution; runner build is GPL-enabled |
| Data contract | JSON Schema Draft 2020-12 v1.0.0 | schemas/production.schema.json; seven tests pass |
| UI runtime | Node.js 26.x Active LTS target | Runner has Node 22.16 only; target not tested |
| Blender worker | Python 3.13 bundled with Blender 5.2 | Blender adapter and API tests pending |
| OCR | PaddleOCR candidate; compare Tesseract if useful | Local extraction quality; OCR never authoritative |
| Storage | Local filesystem | Project copy/reopen and path safety |

Candidates are not accepted dependencies until their gates pass. Record exact versions and evidence.

## 3. AI operating specification

### 3.1 Manual LLM First
- App composes provider-neutral prompt packets from task instructions, approved context, exact source strings/fact IDs, reference IDs and schema/version.
- User copies the prompt to an LLM interface of choice. App makes no AI API calls and requires no API key.
- User manually attaches selected images/files externally; app never silently uploads them.
- User pastes/imports response; app preserves raw response, parses JSON and validates schema + semantics.
- At most one bounded repair prompt; user sends manually. No autonomous retry loop.
- External free-tier quotas, image features, retention and privacy settings vary; never promise them.
- Store optional provider/model labels, prompt/schema versions, source hashes, timestamps and approval state; never store secrets.

### 3.2 Task routing independent of model
A: creative brief; B: visual reference analysis; C: storyboard; D: declarative scene specification; E: advisory visual QA. Exact values and source reconciliation are deterministic, not LLM decisions.

### 3.3 Optional future API adapter (deferred)
Not part of MVP or Phase 0 exit. If later approved: explicit opt-in, provider adapter, user-owned key outside project files, selected-input consent, cost cap, bounded retries, usage metadata and regression. Recheck model IDs/pricing then; do not hard-code today's provider/model.

### 3.4 Prompt registry
The five baseline prompts in TECHNICAL_ARCHITECTURE.md remain versioned templates. Every prompt change requires evaluation regression.

## 4. Canonical Production JSON acceptance contract

Schema must cover schema version/project identity; dimensions/rational FPS/color; source files/checksums; exact facts/source locators/display strings/units/locale/verification; assets/treatment; scenes/shots/stable IDs; camera/light/environment/object/animation; 2D graphics/text/charts/tables/diagrams; world-space vs screen-space; shared integer-frame timeline; render profile/capabilities; approval/provenance.

Required validation:
- Unique IDs and resolved references.
- Required source facts exist and are verified or user-confirmed.
- Every factual graphic links to source fact IDs.
- Exact display strings round-trip byte/Unicode-codepoint exactly.
- Numeric calculation values have explicit units/conversion/formatting policy.
- No silent rounding or locale conversion.
- Frame ranges valid, ordered and within duration.
- Unsupported renderer capabilities are not silently approximated.
- Assets exist, pass format checks and have provenance/license metadata.
- Paths resolve within project roots unless explicitly imported.
- Image treatment declared.
- Renderer instructions contain only allowlisted declarative operations.
- User approval required before final render if required fact is uncertain/unresolved.

## 5. First MVP fixture

Fixture ID: `MVP-HYBRID-ECON-001`. Purpose: prove cinematic 3D + precise 2D information + reference image + synchronized local rendering.

| Parameter | Fixture |
|---|---|
| Topic | Fictional city economic story |
| Duration | 15 seconds |
| Resolution | 1920×1080 |
| Frame rate | 24 fps |
| Total frames | 360 |
| Scenes | Opening, data story, key statistics, closing |
| 3D | City/environment, camera movement, lighting, animated geometry |
| 2D | Title, chart, exact key statistics, labels, closing text |
| References | At least one user reference image |
| Data | CSV or JSON with known expected values |
| Audio | Optional first slice; timeline audio-ready |
| Output | MP4/H.264 + QA report + source/render manifests |

Use synthetic fixture data, not unverified real-world economic claims.

Adversarial exact strings: `Rp1.250.000`, `12,75%`, `0,005`, `01/02/2026`, `Januari–Desember 2026`, `10.000.000,50`, plus Indonesian Unicode, punctuation, whitespace and multi-line labels. Pass only if source → approved JSON → renderer text matches exactly and appears in expected frame ranges.

## 6. Build sequence and dependency gates

### G0 — Feasibility before application build
- [~] Core OSS license/maintenance desk audit recorded; transitive dependency, font/asset and final distribution review remain open.
- [ ] Install Blender 5.2.5 LTS on target Windows machine; render same deterministic fixture with EEVEE and Cycles; capture hardware, logs, frame hashes and timings.
- [~] SVG/Inkscape 1.4 fallback rendered 24 RGBA frames at 1920×1080/24 fps; alpha and exact strings passed. Motion Canvas deferred (not installed).
- [ ] Prove Blender and SVG outputs share 1920×1080, rational 24/1 frame clock, alpha convention and agreed color pipeline; no cross-renderer pass yet.
- [ ] Benchmark EEVEE vs Cycles on the same scene, target hardware and output settings.
- [ ] Run real manual prompt-copy-response-import through two external LLM interfaces, including user-attached reference image, exact JSON response, invalid response and re-import. Current schema tests do not substitute for this.
- [~] FFmpeg 7.1.5 runner encode/probe passed, but the runner build is GPL-enabled via libx264; choose and test a distribution-safe target build before bundling.
- [x] JSON Schema Draft 2020-12 contract v1.0.0 and seven fixture tests created and passed.
- Record OS, hardware, versions, commands, output hashes and elapsed times.
- G0 exit is blocked until the three hardware/provider-dependent tests above pass. No UI/parallel product workstreams before G0 exit.

### G1 — Minimal hybrid vertical slice
Trusted fixture JSON; one Blender 3D scene; one deterministic 2D graphic/chart and exact text overlay; shared timeline; compose/encode 15-second MP4; validate frames and exact values.

### G2 — Data accuracy and image treatment
Source extraction/provenance; Preserve/Reference/Recreate; exact string/numeric reconciliation; OCR confidence/user confirmation; image checksum and declared-transform validation.

### G3 — AI-assisted workflow
Prompt/image analysis; creative brief/storyboard; strict schema; user review/approval; Production JSON generation; AI error/refusal/retry/cost/consent tests.

### G4 — Product UX and resilience
Local project lifecycle; progress/cancel/retry/resume; project reopen/rerender; diagnostics and packaging.

### G5 — Release acceptance
Full tests/CI; fresh-machine setup; license/security audit; MVP workflow; explicit release approval; Vercel only for static UI/distribution.

## 7. Test layers

### Unit tests
JSON Schema/version migration; stable IDs/references; frame/time and shot order; exact text/date/currency/decimal; numeric units/calculation; source locator/provenance; asset checksum/transformation; safe paths; AI response parsing/error states; prompt version/hash; cache key/invalidation.

### AI evaluation tests
AI output need not be byte-identical. Evaluate semantic requirements: required schema/enums; no invented facts; factual items linked to source IDs; uncertainty surfaced; exact data routed to deterministic graphics; image treatment preserved; stable IDs/frame timing; no executable code/unsupported operations; storyboard covers user requirements; prompt injection in files ignored.

Fixed evaluation set:
1. Simple data explainer prompt.
2. Ambiguous prompt requiring open question.
3. Image with visible text and uncertain OCR.
4. Conflicting visual references.
5. CSV with locale-sensitive values.
6. Prompt-injection text embedded in image/document.
7. Unsupported cinematic effect request.
8. Multi-shot continuity requirement.

Model/prompt upgrades require all critical cases to pass. Model-generated factual values without source references are rejected.

### Integration tests
Create/open/save/copy/reopen project; import prompt/image/data; manual prompt copy/export and response paste/import; malformed JSON/schema/semantic errors; bounded repair prompt; raw response provenance; user-controlled external image attachment; Blender worker logs/exit/frames; 2D output/alpha/Unicode; shared-frame composition; FFmpeg export/probe; retry failed shot preserving successes; reopen approved snapshot/rerender.

### Visual/technical checks
No missing/duplicate/corrupt/black/unintended blank frames; expected IDs exist; text bounds/safe areas; no unintended occlusion; contrast/minimum size; no alpha halo/gamma/color mismatch; camera/transitions match plan; image treatment matches user selection. These heuristics do not prove artistic quality; human review is separate after automated acceptance.

### Exact information checks
Compare source strings to approved JSON; compare renderer text/object data before render; verify expected frame range and no clipping/occlusion; validate chart geometry against deterministic data. OCR on rendered frames is secondary detection, never sole proof.

### Audio checks (when enabled)
Expected streams/duration; A/V sync tolerance; peak/clipping; subtitle timing; no unintended silence where dialogue is required.

### Resilience tests
Interrupt/resume; retry failed shot without rerendering successes; missing Blender/FFmpeg diagnostics; external LLM unavailable still allows external JSON/local render; cache invalidation; corrupt output never complete; low disk/permission errors actionable.

## 8. Acceptance matrix

| ID | Scenario | Mandatory pass |
|---|---|---|
| A01 | Prompt-to-brief | Explicit requirements represented or flagged unresolved |
| A02 | Image analysis | Observations separated from inference; no unseen-geometry claims |
| A03 | AI schema | Strict output parses and passes JSON Schema |
| A04 | AI factuality | No invented values; every fact has source reference |
| A05 | Currency/decimal | 100% exact string match |
| A06 | Indonesian text | Unicode/punctuation/line breaks/diacritics preserved |
| A07 | Charts/tables | Values/labels/order/geometry match fixture |
| A08 | Preserve image | Original hash unchanged; declared transforms only |
| A09 | Reference/recreate | Traceability and limitations recorded |
| A10 | Blender scene | Required objects/camera/lights/frames render |
| A11 | 2D graphics | Exact text/chart overlays with correct alpha |
| A12 | Hybrid timeline | Frame indices/order/duration align |
| A13 | Composition | No alpha/color/timing defects beyond approved tolerance |
| A14 | Final video | 1920×1080, 24 fps, 15 sec, 360 frames, valid MP4 |
| A15 | Reproducibility | Approved snapshot/toolchain/prompts/hashes recorded |
| A16 | Privacy | No automatic external transmission; prompt packet previewed and user-controlled; references manually attached by user |
| A17 | Failure handling | Provider/render/encode errors explicit; no false success |
| A18 | Local operation | No DB/login/cloud GPU required |
| A19 | Resume | Interrupted jobs resume without corrupting completed output |
| A20 | CI/release | All required CI/release gates pass |

## 9. OSS, CI, security and definition of done

For each candidate record repo URL, license, latest release/commit reviewed, maintenance evidence, supported versions, dependency/security review, clean install, tests actually run, reproducible output, OS/hardware/failures, asset rights and Adopt/Conditional/Reject decision. Popularity/stars alone do not qualify.

CI on pushes to `main`: formatting, lint, type/static checks, schema/unit/light integration. Blender/GPU tests may run locally or supported runners; if not executed mark `NOT RUN`. Wait for completed CI; on failure inspect logs, fix root cause, rerun failed jobs and affected regression. Record CI ID, commit SHA, test totals/skips in roadmap.

Security tests: no secrets in repo/logs; no automatic external transmission in MVP; prompt packet preview and user-controlled copy/attachment; optional future API key never stored in project JSON; paths cannot escape project root; prompt injection ignored; AI cannot execute code/commands; imported Blender scripts/add-ons not executed without explicit trusted installation; correct license notices.

Task is done only when implementation exists, tests pass, CI completes, hardware status is honest, failures are handled, roadmap updated and evidence includes commit SHA/test command/result/output reference. MVP release requires all A01–A20, reproducible local install, no unresolved critical privacy/license/security issue and explicit approval.

## 10. Initial known gaps

No app scaffold/runtime, manual prompt composer/import UI, Blender worker, Blender/2D parity, EEVEE/Cycles comparison, two-provider manual LLM validation or Windows install evidence exists. A machine-readable schema v1.0.0, valid fixture, seven contract tests and reproducible SVG/FFmpeg smoke test exist and pass in the isolated Debian runner. GitHub Actions run 51594905265 passed both jobs. These are G0 artifacts, not application implementation.


## 11. Phase 0 evidence snapshot (2026-12-24)

Desk research only; no target-machine install/render test has been executed.

- Blender: official Blender pages list 5.2.5 LTS (24 Nov 2026), supported until July 2028, and Blender 5.3 stable (10 Nov 2026). Keep 5.2 LTS as compatibility baseline candidate; validate both on target hardware before pinning. Sources: https://www.blender.org/releases/5-2/ ; https://www.blender.org/releases/.
- Motion Canvas: official docs describe PNG/JPEG/WebP image-sequence export, integer frame rates, and sRGB/DCI-P3 settings. This does not prove transparent PNG alpha, repeatable headless export, Unicode fidelity or Blender parity. Release page indicates v3.17.2 stable and v3.18 alpha; install/export tests required before adoption. Sources: https://motioncanvas.io/docs/rendering/image-sequence/ ; https://motioncanvas.io/docs/rendering/ ; https://github.com/motion-canvas/motion-canvas/releases.
- FFmpeg: official licensing states LGPL v2.1+ by default with optional GPL components; exact build flags/codecs must be inspected before distribution. Sources: https://ffmpeg.org/legal.html ; https://github.com/FFmpeg/FFmpeg/blob/master/LICENSE.md.
- AI: manual workflow avoids app-side API integration/cost in MVP. Free quotas and image features are external and not guaranteed. No provider/model locked.
- GitHub: repository root contains only three authoritative Markdown documents; no app scaffold, tests or Actions workflow. No CI runs available. Documentation status is not build/test PASS.


### Additional phase 0 local-runner evidence — 2026-12-24
- Debian Linux x86_64; Node 22.16.0/npm 10.9.0/Python 3.13.5; Blender not installed.
- FFmpeg 7.1.5 is configured with --enable-gpl and --enable-libx264. Synthetic 1-second H.264 encode and ffprobe validation passed (320×180, yuv420p, 24/1 fps). This is runner-only evidence, not target Windows acceptance or a redistributable license-cleared build.
- Motion Canvas was not installed. Clean-install, headless export, alpha, Unicode and renderer interoperability tests remain NOT RUN.


### G0 execution results — 2026-12-24 (isolated Debian runner)
- Python unittest contract suite: 7/7 PASS (schema validity, invalid FPS rejection, unknown executable field rejection, exact display strings, fact references, 360-frame arithmetic, nested shot ranges).
- SVG/FFmpeg smoke test: PASS (Inkscape 1.4, 24 RGBA PNG frames, 1920×1080, 24/1 fps, transparent source alpha, exact text source, FFmpeg H.264 composition/probe).
- Environment: Debian 13 x86_64; Node 22.16.0; npm 10.9.2; Python 3.13.5; FFmpeg 7.1.5; Inkscape 1.4. Blender missing.
- Blender installation attempts were blocked: no apt package indexes, apt update timed out, and direct official archive download failed in this runner. Do not infer Windows installation status.
- FFmpeg build reports --enable-gpl and --enable-libx264; not approved for bundling.
- Motion Canvas not installed; stable package 3.17.2 is MIT and release history shows v3.18 alpha rather than a newer stable. Deferred.
- NOT RUN: Blender render, EEVEE/Cycles comparison, Blender+SVG alpha/color/timebase parity, two actual external LLM interfaces, Windows toolchain validation.
- G0 remains IN PROGRESS. G1 and parallel product workstreams remain gated.

- GitHub Actions run 51594905265: SUCCESS. Jobs production-contract and svg-ffmpeg-smoke both completed successfully on Ubuntu. https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51594905265
