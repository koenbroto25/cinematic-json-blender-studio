# Narration and audio production

## Default narration engine

The MVP uses **Piper local neural Text-to-Speech** as its default narration adapter. Piper runs on the user's machine with a locally installed executable and a locally supplied ONNX voice model. The studio does not download voice models, transmit scripts, call a hosted speech API, or require an API key.

Piper was selected because it fits the local-first production boundary and supports repeatable voice-model selection. Voice quality, language coverage, pronunciation and licensing depend on the specific model. Before using a voice in a published video, the operator must verify the model's language, pronunciation quality and licence/attribution terms. Do not assume a voice model is free for commercial use.

## Production sequence

1. Finalize the narration text from user-approved source material. The TTS engine must not author or alter factual content.
2. Install Piper separately and place a compatible `.onnx` voice model on the local machine. Keep the model and its licence metadata in the local asset library; do not commit large voice binaries to Git.
3. Run `cinematic-studio narrate` with the approved UTF-8 text file, model path, voice ID and language.
4. Inspect the WAV output. The tool verifies that it is a readable WAV, records duration/sample rate/channel count and hashes both the input text and generated audio.
5. Import/register the WAV as a project audio asset and attach it to frame-accurate narration cues in `Production JSON`.
6. Review pronunciation, pacing, pauses, clipping, intelligibility, source-text fidelity and synchronization. Generation returns `NOT_APPROVED`; it never approves audio.
7. After human approval, mux the reviewed audio with the rendered video using `cinematic-studio mux-audio`. FFmpeg performs final encoding/muxing.

## CLI examples

```powershell
cinematic-studio narrate --text-file .\approved-narration.txt --voice-model .\voices\voice.onnx --voice-id id-ID-local-voice --language id-ID --output .\project\assets\audio\narration.wav --manifest .\project\manifests\narration.json

cinematic-studio mux-audio --video .\project\renders\picture-only.mp4 --audio .\project\assets\audio\narration.wav --output .\project\renders\final\video-with-narration.mp4
```

The `voice-id` is a provenance label supplied by the operator; it does not prove the model identity. The ONNX model path is the actual runtime input. Keep the model's original licence/readme beside the local model and record the selected voice in the project manifest.

## Audio contract

The optional top-level `audio` section in Production JSON defines narration cues with exact text, voice ID, language, asset ID, start/end frame and approval status; music beds with asset, frame range, gain and approval status; sound effects with asset, frame position, gain and approval status; and mix sample rate, channel count, loudness target and true-peak ceiling.

Audio cue IDs must be unique, asset references must resolve, and cue frame ranges must fit inside the output frame range. Setting `approval.audio_approved=true` is rejected by semantic validation if any cue remains unapproved.

## Current limitations

- Piper generation is implemented as a local adapter and covered by mocked contract tests. A real Piper executable and voice model have not been exercised in this CI environment.
- The CLI currently supports one reviewed audio file per mux operation. Multi-track mixing, voice/music ducking, loudness normalization and true-peak measurement are future audio-mix acceptance work.
- The studio does not bundle or automatically download voice models. The user supplies the model and verifies its licence.
# Narration and audio production

## Primary provider: Gemini 3.8 TTS

The primary narration provider is Gemini 3.8 TTS, adapted from the user's `saintmi/cadas-voice-studio` repository. The selectable models currently registered are `gemini-3.8-flash-lite-tts` (efficient/high-throughput narration) and `gemini-3.8-flash-tts` (higher-fidelity/expressive narration). The catalogue includes 30 prebuilt voices. Current Google documentation lists these models and voices and documents `generateContent` / `streamGenerateContent` as the supported API methods; the Interactions API is not supported by these TTS model IDs. See [Google's Gemini TTS guide](https://docs.cloud.google.com/gemini/platform/models/text-to-speech) and [model availability](https://docs.cloud.google.com/gemini/platform/models/gemini/3-8-flash-tts).

## Credentials and local environment

Keep the user's real `.env` or `.env.local` only on the local workstation. The studio accepts numbered `GOOGLE_API_KEY_1` through `GOOGLE_API_KEY_152`, or `GEMINI_API_KEYS_JSON`. It detects duplicate keys, reports duplicate slot numbers without revealing values, and requires an explicit `--credential-slot` for each generation. When the selected project reaches quota/rate limit, the job stops; it does not silently switch keys/projects.

Never commit `.env`, share it in chat, include it in prompts, or print its values. `.env.example` contains placeholders only.

## CLI workflow

List available models, voices and configured slot numbers:

```powershell
cinematic-studio list-tts-options --env-file .env
```

Generate a narration WAV from an already-approved script:

```powershell
cinematic-studio gemini-narrate --env-file .env --credential-slot 1 --model gemini-3.8-flash-lite-tts --voice Charon --text-file .\approved-script.txt --output .\project\assets\audio\narration.wav --manifest .\project\manifests\narration.json
```

Generate voiceover from SRT and preserve subtitle positions / long pauses:

```powershell
cinematic-studio gemini-voiceover --env-file .env --credential-slot 1 --model gemini-3.8-flash-tts --voice Kore --srt-file .\approved-video.srt --output .\project\assets\audio\voiceover.wav --manifest .\project\manifests\voiceover.json
```

Mix narration and optional background music, then mux the reviewed mix into the picture render:

```powershell
cinematic-studio mix-audio --narration .\project\assets\audio\voiceover.wav --music .\project\assets\audio\background.wav --output .\project\renders\audio\mix.m4a
cinematic-studio mux-audio --video .\project\renders\picture-only.mp4 --audio .\project\renders\audio\mix.m4a --output .\project\renders\final\video.mp4
```

The voiceover adapter rejects overlapping subtitle cues and narration that exceeds its allotted window; it does not silently truncate script text. Audio timeline generation and mixing return `NOT_APPROVED`.

## Offline fallback

Piper local neural TTS remains available as an optional offline fallback using a user-supplied ONNX voice model and its required configuration sidecar. It is not the primary provider.

## QA status and limitations

GitHub CI tests use synthetic credentials and mocked HTTP responses. They prove the request/response contract and error handling, not live quota, account entitlement, Indonesian pronunciation quality or subjective audio fidelity. A real audio generation, listening review, SRT/video synchronization check and human approval on the user's Windows workstation remain necessary before production use. Multi-track side-chain ducking and limiting are implemented as an FFmpeg baseline; objective loudness/true-peak measurement is not yet implemented.
