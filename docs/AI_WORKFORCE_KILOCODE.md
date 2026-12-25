# AI Workforce v1 — Kilo Code / Nemotron Operator Guide

## Purpose and boundaries

The first Production Assistant is a human-stepped Brief Analyzer. Nemotron is invoked by the user through Kilo Code in VS Code. The application makes no model/API calls and does not need Docker Desktop, a local model server, cloud GPU, database, login, or a new UI.

The assistant analyzes supplied production context only. It does not create academic content, invent facts, execute code, run shell commands, or render scenes. A valid response is not approved until the user explicitly approves it.

## Prepare a task

From the repository root, after opening an existing local Cinematic Studio project:

```powershell
python -m cinematic_studio agent-prepare --project "D:\Projects\MyFilm" --brief "Paste the approved production brief here" --output "D:\Projects\MyFilm\sources\prompts\brief-analysis-kilocode.txt"
```

The command:
1. Builds a versioned Brief Analyzer prompt and hashes the full task instructions, schema and context.
2. Creates a local AI Workforce run in `manifests/ai_workforce/runs.json`.
3. Writes a plain-text prompt packet for manual use.

Open the generated prompt file, inspect its source context, then copy it into Kilo Code in VS Code. Select the configured Nemotron model there. Do not attach source files unless you have reviewed and explicitly chosen them.

## Import the response

Save the model's raw JSON response to a UTF-8 file. JSON fences are accepted only when the fence is properly closed.

```powershell
python -m cinematic_studio agent-import --project "D:\Projects\MyFilm" --run-id "<RUN_ID_FROM_PREPARE>" --response "D:\Projects\MyFilm\sources\prompts\brief-analysis-response.json"
```

The importer retains the raw response and SHA-256, parses one JSON object, validates it against `schemas/tasks/brief-analysis.schema.json`, and records either `REVIEW_REQUIRED` or `VALIDATION_FAILED`. Arrays, scalar JSON, truncated output, malformed fences, trailing prose and schema-invalid objects are rejected.

## Human decision

Review the imported result and its source references. Then choose exactly one:

```powershell
python -m cinematic_studio agent-decide --project "D:\Projects\MyFilm" --run-id "<RUN_ID>" --decision APPROVE --note "Reviewed against source brief"
python -m cinematic_studio agent-decide --project "D:\Projects\MyFilm" --run-id "<RUN_ID>" --decision REQUEST_REVISION --note "Clarify the second source reference"
python -m cinematic_studio agent-decide --project "D:\Projects\MyFilm" --run-id "<RUN_ID>" --decision REJECT --note "Output does not match source"
```

Only a valid response in `REVIEW_REQUIRED` can receive a decision. Approval is a human action; validation never auto-approves.

## Local state and safety

- Run history is stored at `manifests/ai_workforce/runs.json` using atomic replacement.
- The store refuses paths that are not existing Cinematic Studio projects (a `project.json` is required).
- Raw response, SHA-256, prompt hash, validation errors and decision are retained locally.
- No model credentials or direct provider endpoint is stored.
- Do not paste secrets or private source data into Kilo Code unless the user's configured provider/privacy settings permit it.
- AI responses are untrusted data. No code execution, agent shell, arbitrary filesystem access, or renderer invocation is available.
- The first version has one task only: `BRIEF_ANALYSIS`. Other departmental agents and UI are intentionally deferred.

## Acceptance status

Automated tests cover prompt hashing, Kilo Code routing instructions, response parsing/schema validation, approval gating, persistence and dependency staleness. These tests are simulations and do not replace a real user-run Nemotron evaluation. Record the actual Kilo Code/Nemotron output and owner decision after laptop synchronization.
