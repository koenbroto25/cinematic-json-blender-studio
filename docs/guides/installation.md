# Installation Guide — Fresh Machine Setup

**Product:** Cinematic JSON Blender Studio  
**Version:** 0.1.0  
**Target:** Windows 10/11, local-first, no cloud dependencies  
**Mode:** Manual LLM First (no automatic AI API calls)

## 1. Prerequisites

| Component | Required Version | Source | Notes |
|-----------|-----------------|--------|-------|
| Windows | 10/11 (64-bit) | — | Build 26300+ recommended |
| Python | 3.13+ | https://python.org | Test runner, validation scripts |
| Node.js | 26.x LTS | https://nodejs.org | Target UI runtime (not yet scaffolded) |
| Git | 2.52+ | https://git-scm.com | Version control |
| Blender | 5.2.5 LTS | https://download.blender.org | 3D rendering (EEVEE/Cycles) |
| Inkscape | 1.4.4+ | https://inkscape.org | 2D SVG → PNG renderer |
| FFmpeg | 9.0.1+ | https://ffmpeg.org | Composition, encoding, probe |

## 2. Step-by-Step Installation

### Step 1: Clone Repository

```powershell
git clone https://github.com/koenbroto25/cinematic-json-blender-studio.git
cd cinematic-json-blender-studio
```

### Step 2: Install Python Dependencies

```powershell
python -m pip install --disable-pip-version-check -r requirements-test.txt
```

### Step 3: Install Blender 5.2.5 LTS

Download from https://download.blender.org/release/Blender5.2/
- Extract ZIP to a known location (e.g., `C:\Program Files\Blender 5.2.5\`)
- Verify: `blender.exe --version`

### Step 4: Install Inkscape 1.4.4

Download from https://inkscape.org/release/
- Install to default location
- Verify: `inkscape.exe --version`

### Step 5: Install FFmpeg

Download from https://ffmpeg.org/download.html
- Add `ffmpeg.exe` and `ffprobe.exe` to PATH
- Verify: `ffmpeg -version` and `ffprobe -version`

### Step 6: Verify Installation

```powershell
# Check all tools
blender --version
inkscape --version
ffmpeg -version
ffprobe -version
python --version
node --version
git --version

# Run test suite
python -m unittest discover -s tests -p "test_*.py" -v
```

## 3. Hardware Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 4 cores | 6+ cores |
| RAM | 8 GB | 12+ GB |
| GPU | Integrated | Dedicated GPU with 4+ GB VRAM |
| Disk | 10 GB free | 50 GB+ free (renders, cache) |

## 4. Known Limitations on Limited Hardware

- **Cycles 1080p rendering** on i3-class CPUs is slow. Use EEVEE for smoke tests and preview renders.
- **Full 1920×1080 EEVEE renders** are feasible on i3-1215U class hardware.
- **Cycles smoke test** at 320×180 / 8 samples validates engine functionality.
- **FFmpeg H.264 encode** is fast on all tested hardware (Intel QSV available).

## 5. Troubleshooting

| Issue | Solution |
|-------|----------|
| `blender.exe` not found | Ensure Blender is installed and on PATH, or set BLENDER_PATH env var |
| `inkscape.exe` not found | Ensure Inkscape 1.4.4 is installed at `C:\Program Files\Inkscape\bin\inkscape.exe` |
| `ffmpeg` not found | Install FFmpeg and add to PATH |
| Import error for `jsonschema` | Run `pip install -r requirements-test.txt` |
| Path traversal error | Ensure all file paths are within project root |
| Cycles render timeout | Reduce samples (default 64 → 16 or 8) or resolution |

## 6. Directory Structure

```
cinematic-json-blender-studio/
├── cinematic_studio/        # Application package (CLI, core, AI, renderers, timeline, ffmpeg, QA, style)
├── schemas/                 # JSON Schema Draft 2020-12 contracts
├── tests/                   # Unit, contract, semantic, feasibility, E2E, style tests
├── docs/evidence/           # G0 acceptance evidence, Windows env, dependency audit
├── docs/guides/             # Installation and setup guides
├── docs/reports/            # Acceptance and release reports
├── .github/workflows/       # CI workflows
├── .gitignore               # Git ignore rules
├── requirements-test.txt    # Python test dependencies
└── README.md                # Project overview
```

## 7. CLI Usage

```powershell
# Create a new project
python -m cinematic_studio new-project --root ./my_project --id proj-001

# Open an existing project
python -m cinematic_studio open-project --root ./my_project

# Validate production JSON
python -m cinematic_studio validate --file production.json

# Compose manual LLM prompt packet
python -m cinematic_studio compose-prompt --task D --output prompt.txt

# Render with Blender EEVEE
python -m cinematic_studio render-blender --script scene.py --output ./renders/

# Render SVG sequence with Inkscape
python -m cinematic_studio render-svg --svg-template "<svg>...</svg>" --frames 24 --output ./renders/

# Encode sequence to MP4 via FFmpeg
python -m cinematic_studio export --input frames/frame_%04d.png --output output.mp4
```

## 8. Release Checklist

- [ ] Python dependencies installed (`requirements-test.txt`)
- [ ] Blender 5.2.5 LTS installed and `blender --version` works
- [ ] Inkscape 1.4.4 installed and `inkscape --version` works
- [ ] FFmpeg installed and `ffmpeg -version` / `ffprobe -version` works
- [ ] All 63+ unit tests pass
- [ ] All feasibility/integration tests pass
- [ ] E2E tests pass
- [ ] Windows environment documented
- [ ] Dependency/license audit complete
- [ ] G0 acceptance gate criteria met (except Criterion 14 = WAITING_FOR_USER_CONFIRMATION)
- [ ] No secrets in repository
- [ ] `.gitignore` excludes `downloads/`, `__pycache__/`, logs, secrets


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
