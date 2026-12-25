# Audio production subsystem

The primary hosted TTS provider is Gemini through the server-side Interactions API adapter. This implementation is adapted from `saintmi/cadas-voice-studio`.

## Available commands

- `list-tts-options`: list Gemini models, the 30 registered voice choices, configured API-key slot numbers, and duplicate slot metadata. It never prints key contents.
- `gemini-narrate`: synthesize a UTF-8 approved script using a selected model, voice and explicit credential slot.
- `gemini-voiceover`: parse an SRT subtitle file, group adjacent cues across short pauses, synthesize narration and place generated WAV segments on the original subtitle timeline.
- `mix-audio`: mix several narration tracks and optional music beds; the voice-priority side-chain compressor ducks music under narration.
- `mux-audio`: mux the reviewed mix to a rendered video.

Use `--credential-slot N` for each Gemini task. If the selected key receives a quota/rate-limit response, the task stops. It does not silently use another key.

## Local environment

Copy `.env.example` to `.env` or `.env.local` on the user's workstation. Set `GOOGLE_API_KEY_1` through `GOOGLE_API_KEY_152` as appropriate, or use `GEMINI_API_KEYS_JSON`. These credentials are never committed to this repository. Keep the real env file local and excluded by `.gitignore`.

## Governance

Generated narration and mixes remain `NOT_APPROVED`. A human reviewer must listen to the output, confirm exact script fidelity, pronunciation, timing, clipping, music balance and synchronization before using it in a final video.

CI uses synthetic credentials and mocked HTTP responses only. It cannot verify real project quota, real account access, actual voice availability or subjective audio quality.
