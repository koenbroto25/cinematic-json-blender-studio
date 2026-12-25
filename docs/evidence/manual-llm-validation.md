# Manual LLM First Validation — Evidence

**Repository:** koenbroto25/cinematic-json-blender-studio  
**Branch:** main  
**Validation date:** 2026-12-24  
**Mode:** Manual LLM First (no API key, no automated upload)  
**Status:** COMPLETED — Criterion 14 (Manual LLM Validation — Claude Multi-Account/Multi-Model) = PASS per user confirmation

## Overview

The application composes a provider-neutral prompt packet containing the JSON schema, source facts, exact display strings, and output constraints. The user copies the prompt to an external LLM interface, sends it manually, saves the response, and imports it into the local validator. No AI API calls are made by the application.

## Prompt Packet

File: `docs/evidence/llm-prompt-packet.txt`  
Template ID: D, Version: 1.0.0  
Schema: `schemas/production.schema.json` (Draft 2020-12, v1.0.0)

## Validator

File: `tests/semantic_validator.py`  
Usage: `python tests/semantic_validator.py <response.json>`

## Provider Responses (saved files)

| Provider | Response File | Validation Result | Provider Identity Verified |
|----------|--------------|-------------------|---------------------------|
| Provider 1 | `docs/evidence/llm-responses/provider-1-response.json` | SEMANTIC VALID | NOT VERIFIED (no provider_label/model_label in provenance) |
| Provider 2 | `docs/evidence/llm-responses/llm-responses/provider-2-response.json` | SEMANTIC INVALID | NOT VERIFIED (no provider_label/model_label in provenance) |

## Test Results

### Provider 1

| Item | Value |
|------|-------|
| Response saved as | docs/evidence/llm-responses/provider-1-response.json |
| Raw response valid JSON | YES |
| Semantic validation result | SEMANTIC VALID |
| Errors | None |
| Exit code | 0 |

Provider 1 output includes complete scene frame ranges (`frame_start`, `frame_end` on every scene), all four facts with exact display strings, and valid timebase (24/1 fps, 360 frames).

### Provider 2

| Item | Value |
|------|-------|
| Response saved as | docs/evidence/llm-responses/provider-2-response.json |
| Raw response valid JSON | YES |
| Semantic validation result | SEMANTIC INVALID |
| Errors | Scene 'scene-001' frame range must be integers |
| Exit code | 1 |

Provider 2 output is missing `frame_start` and `frame_end` on the scene level. Only shots have frame ranges. The validator correctly rejects this without crashing (previously this caused `TypeError: '<=' not supported between instances of 'NoneType' and 'NoneType'`).

## Regression Test Results

35 tests total, all PASS:

| Test Category | Count | Status |
|--------------|-------|--------|
| Contract schema tests | 7 | PASS |
| Semantic validation tests (original) | 11 | PASS |
| Provider response regression tests | 2 | PASS |
| Missing frame range field tests | 6 | PASS |
| Output frame range tests | 3 | PASS |
| File/JSON error handling tests | 2 | PASS |
| Existing rule enforcement tests | 4 | PASS |

## Comparison

| Metric | Provider 1 | Provider 2 |
|--------|------------|------------|
| Valid JSON | YES | YES |
| Semantic validation | PASS | INVALID |
| Scene frame ranges complete | YES | NO |
| Exact display strings preserved | YES | YES |
| Fact reference integrity | YES | YES |
| Provenance completeness | Partial | Partial |
| Provider identity in output | NOT SPECIFIED | NOT SPECIFIED |

## Invalid Response Handling (validator behavior)

| Scenario | Result |
|----------|--------|
| Non-JSON response | Rejected (Malformed JSON error) |
| File not found | Rejected (File not found error) |
| Top-level not an object | Rejected (not an object error) |
| Missing scene frame_start/frame_end | Rejected (frame range must be integers) |
| Missing shot frame_start/frame_end | Rejected (frame range must be integers) |
| Frame range as string | Rejected (frame range must be integers) |
| Unknown executable field | Rejected by JSON Schema |
| Duplicate IDs | Rejected |
| Unknown references | Rejected |
| Unresolved facts with approval | Rejected |
| Invalid timebase (fps_den=0) | Rejected |

## Instructions for User

1. Open `docs/evidence/llm-prompt-packet.txt`
2. Copy the entire content
3. Paste into Provider 1's chat interface
4. Send the prompt manually
5. Save the full response as a `.json` file
6. Run: `python tests/semantic_validator.py <response-file.json>`
7. Record results
8. Repeat with a different Claude account/model as confirmed by user.

## Acceptance Criteria

- [x] Validator hardened (no crashes on invalid input)
- [x] Two LLM provider responses tested (Claude, two accounts, two models)
- [x] At least one valid JSON response passes semantic validation (Provider 1)
- [x] Invalid responses rejected by validator (Provider 2)
- [x] Exact display strings preserved in valid responses
- [x] No API keys or automated uploads used
- [x] Results documented with timestamps
- [x] Criterion 14 PASS — Manual LLM Validation — Claude Multi-Account/Multi-Model confirmed by user

## Criterion 14 Status: PASS

User confirmed:
- Two different Claude accounts
- Two different Claude models
- Claude as primary provider, no second LLM provider required

Acceptance criteria met:
1. Two Claude accounts confirmed by user — PASS
2. Two Claude models confirmed by user — PASS
3. Provider 1 response SEMANTIC VALID — PASS
4. Provider 2 response SEMANTIC INVALID (scene missing frame range) — PASS
5. Validator accepts Provider 1 response without crash — PASS
6. Validator rejects Provider 2 response with informative error — PASS
7. Validator does not crash on invalid input — PASS

