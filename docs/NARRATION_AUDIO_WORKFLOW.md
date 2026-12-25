# Narration and audio production

## Primary provider: Gemini 3.8 TTS

The primary narration provider is Gemini 3.8 TTS, adapted from the user's `saintmi/cadas-voice-studio` repository. The registered models are `gemini-3.8-flash-lite-tts` (efficiency/high throughput) and `gemini-3.8-flash-tts` (higher fidelity/expressive speech), with 30 prebuilt voice options.

The current studio CLI targets the **Gemini Developer API**: `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`, authenticated using the selected AI Studio key in the `x-goog-api-key` header. Google’s model matrix lists both Gemini 3.8 TTS models under Gemini Developer API and Agent Platform Gemini API. The separate Agent Platform route uses `aiplatform.googleapis.com` and OAuth/ADC; that is not the path used by this CLI. Sources: [Google model matrix](https://firebase.google.com/docs/ai-logic/models), [Gemini TTS guide](https://docs.cloud.google.com/gemini/platform/models/text-to-speech).

## Credentials and local environment

Keep the real `.env` or `.env.local` only on the local workstation. The studio accepts numbered `GOOGLE_API_KEY_1` through `GOOGLE_API_KEY_152`, or `GEMINI_API_KEYS_JSON`. It detects duplicate keys and reports duplicate slot numbers without revealing values. By default, each `gemini-narrate` or `gemini-voiceover` invocation selects one configured, unique key slot uniformly at random. The selected key remains fixed for that complete generation job (including an SRT timing retry). An optional `--credential-slot N` pins a specific slot for diagnostics. Duplicate and empty slots are excluded. Quota errors stop the job; there is no mid-job key hopping.

Never commit `.env`, send it in chat, include it in prompts, or print its values. `.env.example` contains placeholders only. CI uses synthetic credentials; real key validity and project-level TTS quota must be checked locally.

## CLI workflow

List models, voices and configured key slot numbers:

```powershell
cinematic-studio list-tts-options --env-file .env
```

Generate narration from an already-approved UTF-8 script:

```powershell
cinematic-studio gemini-narrate --env-file .env --model gemini-3.8-flash-lite-tts --voice Charon --text-file .\approved-script.txt --output .\project\assets\audio\narration.wav --manifest .\project\manifests\narration.json
```

Generate voiceover from an SRT file and preserve cue positions / long pauses:

```powershell
cinematic-studio gemini-voiceover --env-file .env --credential-slot 1 --model gemini-3.8-flash-tts --voice Kore --srt-file .\approved-video.srt --output .\project\assets\audio\voiceover.wav --manifest .\project\manifests\voiceover.json
```

Mix narration and optional background music, then mux the reviewed mix into the rendered video:

```powershell
cinematic-studio mix-audio --narration .\project\assets\audio\voiceover.wav --music .\project\assets\audio\background.wav --output .\project\renders\audio\mix.m4a
cinematic-studio mux-audio --video .\project\renders\picture-only.mp4 --audio .\project\renders\audio\mix.m4a --output .\project\renders\final\video.mp4
```

The SRT adapter rejects overlapping cues and narration that exceeds the allotted window; it does not silently truncate source text. Timeline generation and mixing return `NOT_APPROVED`. A human must listen and approve the result.

## Offline fallback

Piper local neural TTS is retained as an optional offline fallback using a locally supplied ONNX model and its configuration sidecar. It is not the primary provider.

## QA status and limitations

CI uses synthetic credentials and mocked HTTP. It validates request/response structure, key-slot handling, SRT timing, WAV composition and error paths; it does not verify live account access, actual quota, Indonesian pronunciation, or subjective voice quality. A real sample on the user's Windows machine, listening review, video synchronization check and human approval remain required. Multi-track side-chain ducking and limiting are an FFmpeg baseline; objective LUFS/true-peak analysis remains open.
