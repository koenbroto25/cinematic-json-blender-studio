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
