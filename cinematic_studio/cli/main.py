"""CLI entry point — W1 Application Shell.

Command-line interface for project management, rendering, and export.
Can be wrapped in a GUI later (Node.js UI runtime target).
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from jsonschema import Draft202012Validator
from pathlib import Path

# Add repo root to path
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from cinematic_studio.core.project import create_project, open_project  # noqa: E402
from cinematic_studio.core.schema import ProductionContract  # noqa: E402
from cinematic_studio.ai.prompts import PromptComposer, ResponseImporter  # noqa: E402
from cinematic_studio.ai.nemotron import NemotronConfig, NemotronError, NemotronProvider  # noqa: E402
from cinematic_studio.ai.workflow import AgentRunStore  # noqa: E402
from cinematic_studio.ai.task_validation import TaskOutputValidator  # noqa: E402
from cinematic_studio.audio.narration import NarrationRequest, PiperNarrator  # noqa: E402
from cinematic_studio.audio.gemini_config import GEMINI_TTS_MODELS, GEMINI_TTS_VOICES, get_api_keys, inspect_api_keys, resolve_model, resolve_voice, select_random_api_key  # noqa: E402
from cinematic_studio.audio.environment import load_local_environment  # noqa: E402
from cinematic_studio.audio.gemini_tts import GeminiTTSClient, GeminiTTSError  # noqa: E402
from cinematic_studio.audio.srt import group_srt_cues, parse_srt  # noqa: E402
from cinematic_studio.audio.timeline import TimedAudioClip, save_timed_wav  # noqa: E402
from cinematic_studio.ai.standards import get_task_contract, load_task_schema, load_standards  # noqa: E402
from cinematic_studio.renderers.blender_worker import BlenderWorker, BlenderJob  # noqa: E402
from cinematic_studio.renderers.compiler import compile_production  # noqa: E402
from cinematic_studio.renderers.production_runner import render_approved_svg_production  # noqa: E402
from cinematic_studio.renderers.blender_adapter import render_approved_blender_production  # noqa: E402
from cinematic_studio.renderers.production_runner import render_approved_production  # noqa: E402
from cinematic_studio.renderers.orchestrator import ProductionOrchestrator, OrchestrationError  # noqa: E402
from cinematic_studio.renderers.svg_renderer import SVGRenderer, SVGFrame  # noqa: E402
from cinematic_studio.timeline import Timeline, Scene, Shot  # noqa: E402
from cinematic_studio.timeline.composer import Composer  # noqa: E402
from cinematic_studio.ffmpeg import FFmpegPipeline, ExportSpec  # noqa: E402
from cinematic_studio.qa.security import validate_path_safe, validate_no_executable_code  # noqa: E402
from cinematic_studio.qa.acceptance import AcceptanceError, ProductAcceptance  # noqa: E402
from cinematic_studio.style.integration import build_style_preview_frame  # noqa: E402


def cmd_new_project(args: argparse.Namespace) -> int:
    root = Path(args.root)
    proj = create_project(root, args.id)
    print(f"Project created: {proj.root}")
    print(f"Project ID: {proj.project_id}")
    return 0


def cmd_project_set_production(args: argparse.Namespace) -> int:
    project = open_project(Path(args.root))
    selection = project.set_production_direction(
        production_type=args.production_type,
        style_id=args.style,
        format_id=args.format,
    )
    print(json.dumps(selection, indent=2))
    return 0


def cmd_open_project(args: argparse.Namespace) -> int:
    root = Path(args.root)
    proj = open_project(root)
    data = proj.load()
    print(json.dumps(data, indent=2))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    contract = ProductionContract()
    path = Path(args.file)
    result = contract.load_and_validate(path)
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 1


def cmd_compile_production(args: argparse.Namespace) -> int:
    """Compile a validated Production JSON document to a renderer-neutral plan."""
    try:
        data = json.loads(Path(args.file).read_text(encoding="utf-8"))
        plan = compile_production(data, require_approval=not args.preview)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"compiled": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "compiled": True,
        "preview_only": bool(args.preview),
        "output": str(output),
        "source_hash": plan.source_hash,
        "scene_count": len(plan.scenes),
        "shot_count": sum(len(scene.shots) for scene in plan.scenes),
    }, ensure_ascii=False, indent=2))
    return 0



def cmd_render_production_svg(args: argparse.Namespace) -> int:
    """Render an approved SVG-only Production JSON manifest to MP4."""
    try:
        production = json.loads(Path(args.file).read_text(encoding="utf-8"))
        report = render_approved_svg_production(
            production, Path(args.frames_dir), Path(args.output),
            renderer=SVGRenderer(args.inkscape) if args.inkscape else SVGRenderer(),
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0



def cmd_render_production_blender(args: argparse.Namespace) -> int:
    """Render an approved Blender-only Production JSON manifest to MP4."""
    try:
        production = json.loads(Path(args.file).read_text(encoding="utf-8"))
        worker = BlenderWorker(args.blender) if args.blender else BlenderWorker()
        report = render_approved_blender_production(
            production, Path(args.frames_dir), Path(args.output), worker=worker,
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def cmd_render_production(args: argparse.Namespace) -> int:
    """Render an approved 2D/3D/hybrid Production JSON manifest."""
    try:
        production = json.loads(Path(args.file).read_text(encoding="utf-8"))
        worker = BlenderWorker(args.blender) if args.blender else BlenderWorker()
        renderer = SVGRenderer(args.inkscape) if args.inkscape else SVGRenderer()
        report = render_approved_production(
            production, Path(args.frames_dir), Path(args.output),
            blender_worker=worker, svg_renderer=renderer,
            audio_path=Path(args.audio) if args.audio else None,
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def cmd_run_production(args: argparse.Namespace) -> int:
    """Run an approved production with persistent job state and isolated retries."""
    try:
        orchestrator = ProductionOrchestrator(Path(args.workspace))
        if args.inspect_job:
            result = orchestrator.inspect(args.inspect_job)
        else:
            def report_event(event: dict[str, object]) -> None:
                print(json.dumps(event, ensure_ascii=False), flush=True)
            result = orchestrator.run(
                Path(args.file), Path(args.output), job_id=args.job_id,
                resume=args.resume, overwrite=args.overwrite,
                blender_path=args.blender, inkscape_path=args.inkscape,
                audio_path=Path(args.audio) if args.audio else None,
                on_event=report_event,
            )
    except Exception as exc:
        # Keep the command boundary resilient to renderer and provider failures.
        print(json.dumps({"status": "failed", "error_type": type(exc).__name__, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("status") == "SUCCEEDED" else 1


def cmd_validate_task_output(args: argparse.Namespace) -> int:
    try:
        data = json.loads(Path(args.file).read_text(encoding="utf-8"))
        result = TaskOutputValidator().validate(args.task_id, data, args.version)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"valid": False, "status": "VALIDATION_FAILED", "errors": [str(exc)]}, indent=2))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 1


def cmd_compose_prompt(args: argparse.Namespace) -> int:
    schema_path = REPO_ROOT / "schemas" / "production.schema.json"
    task_schema_path = REPO_ROOT / "schemas" / "tasks" / "brief-analysis.schema.json"
    composer = PromptComposer(task_schema_path)
    packet = composer.compose_packet(
        task_id=args.task or "BRIEF_ANALYSIS",
        project_constraints={"style": "hybrid_2d_3d_cinematic"},
        approved_context={},
        source_facts=[],
        reference_ids=[],
        task_schema_path=task_schema_path,
    )
    out = Path(args.output)
    composer.save_text(packet, out)
    print(f"Prompt packet saved to: {out}")
    return 0


def cmd_compose_layered_prompt(args: argparse.Namespace) -> int:
    """Compose a versioned standards-layered prompt for manual Kilo Code use."""
    schema_path = REPO_ROOT / "schemas" / "tasks" / "brief-analysis.schema.json"
    composer = PromptComposer(schema_path)
    if args.task_id:
        task_contract = get_task_contract(args.task_id, args.task_version)
        task_contract = {
            **task_contract,
            "output_schema": load_task_schema(args.task_id, args.task_version),
        }
    elif args.task_contract:
        task_contract = json.loads(Path(args.task_contract).read_text(encoding="utf-8"))
        schema_file = task_contract.get("schema_file")
        if schema_file:
            if not isinstance(schema_file, str) or Path(schema_file).name != schema_file:
                raise ValueError("Custom task schema_file must be a filename without path components")
            schema_path = Path(args.task_contract).resolve().parent / schema_file
            output_schema = json.loads(schema_path.read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(output_schema)
            if output_schema.get("$id") != task_contract.get("schema_id"):
                raise ValueError("Custom task output schema $id must match schema_id")
            task_contract["output_schema"] = output_schema
    else:
        raise ValueError("Provide either --task-id or --task-contract")
    approved_context = (
        json.loads(Path(args.context).read_text(encoding="utf-8"))
        if args.context else {}
    )
    source_references = (
        json.loads(Path(args.references).read_text(encoding="utf-8"))
        if args.references else []
    )
    if not isinstance(approved_context, dict):
        raise ValueError("--context must contain a JSON object")
    if not isinstance(source_references, list) or not all(
        isinstance(item, str) for item in source_references
    ):
        raise ValueError("--references must contain a JSON array of strings")
    packet = composer.compose_layered_packet(
        production_type=args.production_type,
        style_id=args.style,
        format_id=args.format,
        task_contract=task_contract,
        approved_context=approved_context,
        source_references=source_references,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(composer.to_layered_text(packet), encoding="utf-8")
    if args.packet_output:
        packet_path = Path(args.packet_output)
        packet_path.parent.mkdir(parents=True, exist_ok=True)
        packet_path.write_text(json.dumps(packet, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "prompt_file": str(output),
        "packet_file": args.packet_output,
        "prompt_layers_sha256": packet["prompt_layers_sha256"],
        "production_type": packet["production_type"],
        "style_id": packet["style_id"],
        "format_id": packet["format_id"],
        "model_invocation": packet["model_invocation"],
        "approval_required": packet["approval_required"],
    }, indent=2))
    return 0


def cmd_agent_prepare(args: argparse.Namespace) -> int:
    project_root = Path(args.project).resolve()
    task_schema = REPO_ROOT / "schemas" / "tasks" / "brief-analysis.schema.json"
    composer = PromptComposer(task_schema)
    packet = composer.compose_packet(
        task_id="BRIEF_ANALYSIS",
        project_constraints={"product_scope": "visual production only", "model_access": "Kilo Code in VS Code"},
        approved_context={"brief": args.brief},
        source_facts=[],
        reference_ids=[],
        task_schema_path=task_schema,
    )
    run = AgentRunStore(project_root).create_run("BRIEF_ANALYSIS", packet)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(composer.to_text(packet), encoding="utf-8")
    print(json.dumps({"run_id": run["run_id"], "status": run["status"], "prompt_file": str(output)}, indent=2))
    return 0


def cmd_agent_revise(args: argparse.Namespace) -> int:
    project_root = Path(args.project).resolve()
    store = AgentRunStore(project_root)
    parent = store.get(args.run_id)
    if parent.get("status") != "REVISION_REQUESTED":
        raise ValueError("Parent run must have REQUEST_REVISION decision before revision")
    task_schema = REPO_ROOT / "schemas" / "tasks" / "brief-analysis.schema.json"
    composer = PromptComposer(task_schema)
    previous_packet = parent.get("prompt_packet", {})
    previous_context = previous_packet.get("context", {})
    revision_context = {
        **previous_context,
        "revision_request": {
            "parent_run_id": parent["run_id"],
            "parent_response": parent.get("raw_response"),
            "parent_validated_output": parent.get("output"),
            "parent_response_sha256": parent.get("raw_response_sha256"),
            "human_revision_note": args.note,
            "parent_decision": parent.get("decision"),
            "revision_number": int(parent.get("revision_number", 0)) + 1,
        },
    }
    packet = composer.compose_packet(
        task_id=parent["task_id"],
        project_constraints=previous_packet.get("constraints", {}),
        approved_context=revision_context,
        source_facts=previous_packet.get("source_facts", []),
        reference_ids=previous_packet.get("reference_ids", []),
        task_schema_path=task_schema,
    )
    child = store.create_revision_run(parent["run_id"], packet, args.note)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(composer.to_text(packet), encoding="utf-8")
    print(json.dumps({
        "run_id": child["run_id"],
        "parent_run_id": child["parent_run_id"],
        "revision_number": child["revision_number"],
        "status": child["status"],
        "prompt_file": str(output),
    }, indent=2))
    return 0


def cmd_agent_import(args: argparse.Namespace) -> int:
    project_root = Path(args.project).resolve()
    schema_path = REPO_ROOT / "schemas" / "tasks" / "brief-analysis.schema.json"
    task_schema = json.loads(schema_path.read_text(encoding="utf-8"))
    raw = Path(args.response).read_text(encoding="utf-8")
    result = ResponseImporter(task_schema=task_schema).import_response(raw)
    run = AgentRunStore(project_root).import_response(args.run_id, raw, result)
    print(json.dumps({"run_id": run["run_id"], "status": run["status"], "errors": run["validation_errors"]}, indent=2))
    return 0 if result["valid"] else 1


def cmd_agent_decide(args: argparse.Namespace) -> int:
    run = AgentRunStore(Path(args.project)).decide(args.run_id, args.decision, args.note or "")
    print(json.dumps({"run_id": run["run_id"], "status": run["status"], "decision": run["decision"]}, indent=2))
    return 0


def _project_output_format(project_root: str | None) -> dict[str, object] | None:
    if not project_root:
        return None
    project = open_project(Path(project_root))
    direction = project.load().get("production_direction")
    if not isinstance(direction, dict):
        raise ValueError("Project has no production_direction; configure it before profile-based rendering")
    formats = load_standards()["formats"]["formats"]
    matches = [item for item in formats if item.get("id") == direction.get("format_id")]
    if len(matches) != 1:
        raise ValueError("Project output format is unknown or ambiguous")
    return matches[0]



def _require_approved_production(path: str) -> dict[str, object]:
    """Require valid Production JSON and explicit human approvals before final output."""
    result = ProductionContract().load_and_validate(Path(path))
    if not result.get("valid"):
        errors = result.get("schema", []) + result.get("semantic", [])
        raise ValueError("Production JSON is invalid: " + "; ".join(errors))
    data = result["data"]
    approval = data.get("approval", {})
    if approval.get("facts_approved") is not True:
        raise ValueError("Render blocked: facts_approved must be true in Production JSON")
    if approval.get("storyboard_approved") is not True:
        raise ValueError("Render blocked: storyboard_approved must be true in Production JSON")
    if data.get("audio") is not None and approval.get("audio_approved") is not True:
        raise ValueError("Render blocked: audio is present but audio_approved is not true")
    return data
def _gemini_key_by_slot(slot: int):
    from cinematic_studio.audio.gemini_config import get_api_key_by_slot
    return get_api_key_by_slot(slot)


def cmd_list_tts_options(args: argparse.Namespace) -> int:
    if args.env_file:
        load_local_environment(args.env_file, override=args.env_override)
    keys, duplicates = inspect_api_keys()
    result = {
        "provider": "Gemini Developer API",
        "models": list(GEMINI_TTS_MODELS),
        "voices": [{"id": voice, "style": style} for voice, style in GEMINI_TTS_VOICES],
        "key_count": len(keys),
        "key_slots": [item.slot for item in keys],
        "duplicate_slots": [{"slot": item.slot, "duplicate_of": item.duplicate_of} for item in duplicates],
        "credential_values_exposed": False,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_gemini_narrate(args: argparse.Namespace) -> int:
    if args.env_file:
        load_local_environment(args.env_file, override=args.env_override)
    text = Path(args.text_file).read_text(encoding="utf-8")
    selected = _gemini_key_by_slot(args.credential_slot) if args.credential_slot is not None else select_random_api_key()
    result = GeminiTTSClient().synthesize(
        text, selected.key, model=args.model, voice=args.voice, style=args.style
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(result.wav_bytes)
    import hashlib
    report = {
        "status": "success", "provider": "gemini", "model": result.model,
        "voice": result.voice, "credential_slot": selected.slot,
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "audio_sha256": hashlib.sha256(result.wav_bytes).hexdigest(),
        "output": str(output), "approval_status": "NOT_APPROVED",
    }
    if args.manifest:
        manifest = Path(args.manifest)
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def cmd_gemini_voiceover(args: argparse.Namespace) -> int:
    if args.env_file:
        load_local_environment(args.env_file, override=args.env_override)
    source = Path(args.srt_file).read_text(encoding="utf-8")
    cues = parse_srt(source)
    groups = group_srt_cues(cues, args.pause_threshold_ms)
    if len(groups) > args.max_segments:
        raise ValueError(f"SRT menghasilkan {len(groups)} blok; batas saat ini {args.max_segments}")
    selected = _gemini_key_by_slot(args.credential_slot) if args.credential_slot is not None else select_random_api_key()
    client = GeminiTTSClient()
    clips = []
    durations = []
    for group in groups:
        wav_data = client.synthesize(
            group.text, selected.key, model=args.model, voice=args.voice, style=args.style
        ).wav_bytes
        from cinematic_studio.audio.timeline import wav_duration_ms
        duration = wav_duration_ms(wav_data)
        available_ms = group.end_ms - group.start_ms - args.safety_margin_ms
        if duration > available_ms:
            retry_hint = (
                (args.style or "Warm, clear narrator") +
                f". Speak slightly faster but keep every word. Fit the complete text within {max(1, available_ms // 1000)} seconds."
            )
            wav_data = client.synthesize(
                group.text, selected.key, model=args.model, voice=args.voice, style=retry_hint
            ).wav_bytes
            duration = wav_duration_ms(wav_data)
        if duration > available_ms:
            raise ValueError(
                f"SRT block at {group.start_ms} ms exceeds its allotted window; no truncation performed"
            )
        clips.append(TimedAudioClip(group.start_ms, wav_data))
        durations.append(round(duration))
    timeline_duration = cues[-1].end_ms
    report = save_timed_wav(clips, timeline_duration, Path(args.output))
    report.update({
        "provider": "gemini", "model": resolve_model(args.model), "voice": resolve_voice(args.voice),
        "credential_slot": selected.slot, "cue_count": len(cues), "group_count": len(groups),
        "segment_durations_ms": durations, "approval_status": "NOT_APPROVED",
    })
    if args.manifest:
        path = Path(args.manifest)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def cmd_narrate(args: argparse.Namespace) -> int:
    text = Path(args.text_file).read_text(encoding="utf-8")
    narrator = PiperNarrator(args.piper_executable)
    request = NarrationRequest(
        text=text,
        voice_id=args.voice_id,
        language=args.language,
        model_path=Path(args.voice_model),
        output_path=Path(args.output),
    )
    result = narrator.synthesize(request)
    if args.manifest:
        narrator.write_manifest(result, Path(args.manifest))
    print(json.dumps(result, indent=2))
    return 0


def cmd_mix_audio(args: argparse.Namespace) -> int:
    pipeline = FFmpegPipeline()
    pipeline.detect()
    result = pipeline.mix_audio_tracks(
        narration_paths=[Path(path) for path in args.narration],
        music_paths=[Path(path) for path in (args.music or [])],
        output_path=Path(args.output),
        sample_rate=args.sample_rate,
        narration_gain_db=args.narration_gain_db,
        music_gain_db=args.music_gain_db,
    )
    print(json.dumps(result, indent=2))
    return 0


def cmd_measure_loudness(args: argparse.Namespace) -> int:
    pipeline = FFmpegPipeline()
    pipeline.detect()
    result = pipeline.measure_loudness(
        Path(args.audio),
        target_lufs=args.target_lufs,
        true_peak_limit_dbtp=args.true_peak_limit_dbtp,
    )
    print(json.dumps(result, indent=2))
    return 0


def cmd_mux_audio(args: argparse.Namespace) -> int:
    pipeline = FFmpegPipeline()
    pipeline.detect()
    result = pipeline.mux_audio(Path(args.video), Path(args.audio), Path(args.output))
    print(json.dumps(result, indent=2))
    return 0


def cmd_style_preview(args: argparse.Namespace) -> int:
    """Render a deterministic profile-specific SVG preview, not a final production scene."""
    frame = build_style_preview_frame(
        args.style, title=args.title, subtitle=args.subtitle,
        width=args.width, height=args.height,
    )
    result = SVGRenderer(args.inkscape) if args.inkscape else SVGRenderer().render_sequence([frame], Path(args.output))
    print(json.dumps({**result, 'style_id': args.style, 'preview_only': True}, indent=2))
    return 0

def cmd_render_blender(args: argparse.Namespace) -> int:
    _require_approved_production(args.production_json)
    worker = BlenderWorker()
    info = worker.detect()
    print(json.dumps(info, indent=2))
    output_format = _project_output_format(getattr(args, "project", None))
    width = output_format["width"] if output_format else args.width
    height = output_format["height"] if output_format else args.height
    fps = output_format["fps_num"] / output_format["fps_den"] if output_format else args.fps
    job = BlenderJob(
        engine=args.engine,
        resolution_x=int(width),
        resolution_y=int(height),
        fps=int(fps),
        fps_base=1,
        frame_start=args.start,
        frame_end=args.end,
    )

    scene_script = args.script
    output_dir = Path(args.output)
    result = worker.render(job, scene_script, output_dir)
    print(json.dumps(result, indent=2))
    return 0


def cmd_render_svg(args: argparse.Namespace) -> int:
    _require_approved_production(args.production_json)
    renderer = SVGRenderer()
    info = renderer.detect()
    print(json.dumps(info, indent=2))
    output_format = _project_output_format(getattr(args, "project", None))
    width = int(output_format["width"]) if output_format else 1920
    height = int(output_format["height"]) if output_format else 1080
    frames = [
        SVGFrame(index=i, svg_content=args.svg_template.format(i=i), width=width, height=height)
        for i in range(args.frames)
    ]
    result = renderer.render_sequence(frames, Path(args.output))
    print(json.dumps(result, indent=2))
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    _require_approved_production(args.production_json)
    pipeline = FFmpegPipeline()
    pipeline.detect()
    output_format = _project_output_format(getattr(args, "project", None))
    spec = ExportSpec(
        width=int(output_format["width"]) if output_format else args.width,
        height=int(output_format["height"]) if output_format else args.height,
        fps_num=int(output_format["fps_num"]) if output_format else args.fps_num,
        fps_den=int(output_format["fps_den"]) if output_format else args.fps_den,
    )
    result = pipeline.encode_sequence(
        args.input, Path(args.output), spec, start_frame=args.start
    )
    print(json.dumps(result, indent=2))
    return 0



def cmd_acceptance_report(args: argparse.Namespace) -> int:
    """Write a fail-closed evidence report; this command never approves release."""
    try:
        report = ProductAcceptance(Path(args.project)).write_report(Path(args.output))
    except (OSError, ValueError, AcceptanceError) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "OWNER_ACCEPTED_NOT_RELEASED" else 1


def cmd_nemotron_probe(args: argparse.Namespace) -> int:
    """Probe the configured NVIDIA NIM model without uploading project context."""
    try:
        endpoint = args.endpoint or os.environ.get("NVIDIA_NIM_ENDPOINT", "")
        model_id = args.model or os.environ.get("NVIDIA_NIM_MODEL_ID", "")
        config = NemotronConfig(
            endpoint_url=endpoint, model_id=model_id,
            credential_ref=args.credential_ref,
            allow_external_context=False,
        )
        provider = NemotronProvider(config)
        model = provider.probe()
        capabilities = provider.probe_capabilities() if model["available"] else {
            "provider_id": "nvidia_nim", "model_id": model_id, "available": False,
            "structured_output": False, "tool_calling": False, "vision": False,
        }
        ready = bool(capabilities["available"] and capabilities.get("structured_output")
                     and capabilities.get("tool_calling"))
        status = ("ready" if ready else
                  "capability_incomplete" if capabilities["available"] else "model_unavailable")
        report = {"status": status, "model": model, "capabilities": capabilities,
                  "project_context_uploaded": False}
        output = json.dumps(report, ensure_ascii=False, indent=2)
        print(output)
        if args.output:
            report_path = Path(args.output).expanduser()
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(output + "\n", encoding="utf-8")
        return 0 if ready else 1
    except (NemotronError, ValueError, OSError) as exc:
        report = {"status": "failed", "error": getattr(exc, "code", "configuration_or_io_error"),
                  "message": str(exc), "project_context_uploaded": False}
        print(json.dumps(report, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="cinematic-studio",
        description="Cinematic JSON Blender Studio — CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # evidence-based product acceptance report
    p = sub.add_parser("acceptance-report", help="Write a fail-closed product acceptance evidence report")
    p.add_argument("--project", required=True, help="Project root")
    p.add_argument("--output", required=True, help="Acceptance report JSON path")
    p.set_defaults(func=cmd_acceptance_report)

    # new-project
    p = sub.add_parser("new-project", help="Create a new project")
    p.add_argument("--root", required=True)
    p.add_argument("--id", default=None)
    p.set_defaults(func=cmd_new_project)

    # open-project
    p = sub.add_parser("open-project", help="Open an existing project")
    p.add_argument("--root", required=True)
    p.set_defaults(func=cmd_open_project)

    # configure project production direction
    p = sub.add_parser("project-set-production", help="Set a validated style and output profile for a project")
    p.add_argument("--root", required=True)
    p.add_argument("--production-type", required=True)
    p.add_argument("--style", required=True)
    p.add_argument("--format", required=True)
    p.set_defaults(func=cmd_project_set_production)

    # validate
    p = sub.add_parser("validate", help="Validate production JSON")
    p.add_argument("--file", required=True)
    p.set_defaults(func=cmd_validate)

    # Compile a validated production manifest into a deterministic render plan
    p = sub.add_parser("compile-production", help="Compile Production JSON to a renderer-neutral plan")
    p.add_argument("--file", required=True, help="Production JSON input")
    p.add_argument("--output", required=True, help="Render plan JSON output")
    p.add_argument("--preview", action="store_true", help="Allow unapproved data for inspection only; never renders")
    p.set_defaults(func=cmd_compile_production)

    # Approved SVG-only production render and MP4 export
    p = sub.add_parser("render-production-svg", help="Render approved SVG-only Production JSON to MP4")
    p.add_argument("--file", required=True, help="Approved Production JSON input")
    p.add_argument("--frames-dir", required=True, help="Intermediate PNG/SVG frame directory")
    p.add_argument("--output", required=True, help="Output MP4 path")
    p.add_argument("--inkscape", default=None, help="Optional Inkscape executable path")
    p.set_defaults(func=cmd_render_production_svg)

    # Approved Blender-only production render and MP4 export
    p = sub.add_parser("render-production-blender", help="Render approved Blender-only Production JSON to MP4")
    p.add_argument("--file", required=True, help="Approved Production JSON input")
    p.add_argument("--frames-dir", required=True, help="Intermediate Blender frame directory")
    p.add_argument("--output", required=True, help="Output MP4 path")
    p.add_argument("--blender", default=None, help="Optional Blender executable path")
    p.set_defaults(func=cmd_render_production_blender)

    # Full approved production render with SVG/Blender layers and optional reviewed audio
    p = sub.add_parser("render-production", help="Render approved SVG, Blender or hybrid Production JSON to MP4")
    p.add_argument("--file", required=True, help="Approved Production JSON input")
    p.add_argument("--frames-dir", required=True, help="Intermediate frame directory")
    p.add_argument("--output", required=True, help="Output MP4 path")
    p.add_argument("--blender", default=None, help="Optional Blender executable path")
    p.add_argument("--inkscape", default=None, help="Optional Inkscape executable path")
    p.add_argument("--audio", default=None, help="Optional reviewed WAV; Production JSON audio approval is required")
    p.set_defaults(func=cmd_render_production)


    # Durable full production orchestration with persisted job state and safe retry.
    p = sub.add_parser("run-production", help="Run approved production with durable job state, isolated attempts and provenance")
    p.add_argument("--file", help="Approved Production JSON input")
    p.add_argument("--output", help="Final MP4 destination")
    p.add_argument("--workspace", required=True, help="Persistent orchestration workspace for job state and attempts")
    p.add_argument("--job-id", default=None, help="Optional canonical UUID for a named job")
    p.add_argument("--resume", action="store_true", help="Retry a FAILED/CANCELLED job in a fresh isolated attempt")
    p.add_argument("--overwrite", action="store_true", help="Allow replacing an existing final MP4 after successful render")
    p.add_argument("--inspect-job", default=None, help="Inspect a persisted job by UUID; does not render")
    p.add_argument("--blender", default=None)
    p.add_argument("--inkscape", default=None)
    p.add_argument("--audio", default=None, help="Reviewed WAV; manifest audio approval is still required")
    p.set_defaults(func=cmd_run_production)

    # validate intermediate visual-production task output
    p = sub.add_parser("validate-task-output", help="Validate a registered visual-production task result")
    p.add_argument("--task-id", required=True)
    p.add_argument("--version", default=None)
    p.add_argument("--file", required=True)
    p.set_defaults(func=cmd_validate_task_output)

    # compose-prompt
    p = sub.add_parser("compose-prompt", help="Compose manual LLM prompt packet")
    p.add_argument("--task", default="BRIEF_ANALYSIS")
    p.add_argument("--output", required=True)
    p.set_defaults(func=cmd_compose_prompt)

    # Layered standards prompt
    p = sub.add_parser(
        "compose-layered-prompt",
        help="Compose universal, production-type, style, format and task prompt layers",
    )
    p.add_argument("--production-type", required=True)
    p.add_argument("--style", required=True)
    p.add_argument("--format", required=True)
    p.add_argument("--task-contract", default=None, help="Path to a custom versioned task contract JSON")
    p.add_argument("--task-id", default=None, help="Use a registered visual-production task contract")
    p.add_argument("--task-version", default=None, help="Exact registered task contract version")
    p.add_argument("--context", default=None, help="Optional JSON object of approved project context")
    p.add_argument("--references", default=None, help="Optional JSON array of source reference IDs")
    p.add_argument("--output", required=True, help="Output plain-text prompt for manual Kilo Code use")
    p.add_argument("--packet-output", default=None, help="Optional output path for auditable JSON packet")
    p.set_defaults(func=cmd_compose_layered_prompt)

    # AI Workforce — manual Kilo Code workflow
    p = sub.add_parser("agent-prepare", help="Prepare a Brief Analyzer task for Kilo Code")
    p.add_argument("--project", required=True)
    p.add_argument("--brief", required=True)
    p.add_argument("--output", required=True)
    p.set_defaults(func=cmd_agent_prepare)

    p = sub.add_parser("agent-revise", help="Create a new immutable revision run after REQUEST_REVISION")
    p.add_argument("--project", required=True)
    p.add_argument("--run-id", required=True, help="Parent run with REQUEST_REVISION decision")
    p.add_argument("--note", required=True, help="Exact human revision request")
    p.add_argument("--output", required=True)
    p.set_defaults(func=cmd_agent_revise)

    p = sub.add_parser("agent-import", help="Import and validate a Kilo Code response")
    p.add_argument("--project", required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--response", required=True)
    p.set_defaults(func=cmd_agent_import)

    p = sub.add_parser("agent-decide", help="Approve, request revision, or reject a response")
    p.add_argument("--project", required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--decision", choices=["APPROVE", "REQUEST_REVISION", "REJECT"], required=True)
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_agent_decide)

    # Gemini TTS integrated from CADAS Voice Studio
    p = sub.add_parser("list-tts-options", help="List Gemini TTS models, voices and configured key slot numbers")
    p.add_argument("--env-file", default=None, help="Explicit local .env file path; values are never printed")
    p.add_argument("--env-override", action="store_true")
    p.set_defaults(func=cmd_list_tts_options)

    p = sub.add_parser("gemini-narrate", help="Generate narration WAV using a selected Gemini model, voice and API-key slot")
    p.add_argument("--text-file", required=True)
    p.add_argument("--credential-slot", type=int, default=None, help="Optional fixed slot; omitted means a random unique configured key is selected for this generation")
    p.add_argument("--model", default=None)
    p.add_argument("--voice", default=None)
    p.add_argument("--style", default=None)
    p.add_argument("--output", required=True)
    p.add_argument("--manifest", default=None)
    p.add_argument("--env-file", default=None, help="Explicit local .env file path")
    p.add_argument("--env-override", action="store_true")
    p.set_defaults(func=cmd_gemini_narrate)

    p = sub.add_parser("gemini-voiceover", help="Generate SRT-synchronized narration WAV")
    p.add_argument("--srt-file", required=True)
    p.add_argument("--credential-slot", type=int, default=None, help="Optional fixed slot; omitted means a random unique configured key is selected for this generation")
    p.add_argument("--model", default=None)
    p.add_argument("--voice", default=None)
    p.add_argument("--style", default=None)
    p.add_argument("--pause-threshold-ms", type=int, default=8000)
    p.add_argument("--safety-margin-ms", type=int, default=150)
    p.add_argument("--max-segments", type=int, default=12)
    p.add_argument("--output", required=True)
    p.add_argument("--manifest", default=None)
    p.add_argument("--env-file", default=None, help="Explicit local .env file path")
    p.add_argument("--env-override", action="store_true")
    p.set_defaults(func=cmd_gemini_voiceover)

    # local neural narration
    p = sub.add_parser("narrate", help="Generate narration WAV using a local Piper voice model")
    p.add_argument("--text-file", required=True, help="Approved narration script in UTF-8 text")
    p.add_argument("--voice-model", required=True, help="Local Piper .onnx voice model")
    p.add_argument("--voice-id", required=True)
    p.add_argument("--language", required=True)
    p.add_argument("--output", required=True, help="Output WAV path")
    p.add_argument("--manifest", default=None, help="Optional JSON provenance manifest path")
    p.add_argument("--piper-executable", default="piper")
    p.set_defaults(func=cmd_narrate)

    # mix narration and music before muxing
    p = sub.add_parser("mix-audio", help="Mix narration and optional music with voice-priority ducking")
    p.add_argument("--narration", action="append", required=True, help="Narration WAV; repeat for multiple tracks")
    p.add_argument("--music", action="append", default=[], help="Music WAV; repeat for multiple tracks")
    p.add_argument("--output", required=True)
    p.add_argument("--sample-rate", type=int, choices=[44100, 48000], default=48000)
    p.add_argument("--narration-gain-db", type=float, default=0.0)
    p.add_argument("--music-gain-db", type=float, default=-18.0)
    p.set_defaults(func=cmd_mix_audio)

    # non-destructive audio loudness and true-peak analysis
    p = sub.add_parser("measure-loudness", help="Measure integrated LUFS and true peak; does not approve audio")
    p.add_argument("--audio", required=True)
    p.add_argument("--target-lufs", type=float, default=-16.0)
    p.add_argument("--true-peak-limit-dbtp", type=float, default=-1.0)
    p.set_defaults(func=cmd_measure_loudness)

    # mux approved narration/music into final video
    p = sub.add_parser("mux-audio", help="Mux a reviewed audio track into a rendered video")
    p.add_argument("--video", required=True)
    p.add_argument("--audio", required=True)
    p.add_argument("--output", required=True)
    p.set_defaults(func=cmd_mux_audio)

    # deterministic style preview gallery
    p = sub.add_parser("style-preview", help="Render a profile-specific SVG style preview; not a final production render")
    p.add_argument("--style", required=True)
    p.add_argument("--title", default="Cinematic preview")
    p.add_argument("--subtitle", default="Style direction preview")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--inkscape", default=None)
    p.add_argument("--output", required=True)
    p.set_defaults(func=cmd_style_preview)

    # Explicit, bounded live NVIDIA NIM capability probe
    p = sub.add_parser("nemotron-probe", help="Probe the configured NVIDIA NIM model and supported capabilities")
    p.add_argument("--endpoint", default=None, help="Optional HTTPS NIM base URL; defaults to NVIDIA_NIM_ENDPOINT")
    p.add_argument("--model", default=None, help="Optional model ID; defaults to NVIDIA_NIM_MODEL_ID")
    p.add_argument("--credential-ref", default="env:NVIDIA_NIM_API_KEY")
    p.add_argument("--output", default=None, help="Optional path for a secret-free probe report")
    p.set_defaults(func=cmd_nemotron_probe)

    # render-blender
    p = sub.add_parser("render-blender", help="Render with Blender")
    p.add_argument("--script", required=True, help="Blender Python script path or inline")
    p.add_argument("--engine", default="BLENDER_EEVEE")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--end", type=int, default=23)
    p.add_argument("--output", required=True)
    p.add_argument("--project", default=None, help="Optional project root; applies its registered output format")
    p.add_argument("--production-json", required=True, help="Approved Production JSON manifest")
    p.set_defaults(func=cmd_render_blender)

    # render-svg
    p = sub.add_parser("render-svg", help="Render SVG sequence with Inkscape")
    p.add_argument("--svg-template", required=True)
    p.add_argument("--frames", type=int, default=24)
    p.add_argument("--output", required=True)
    p.add_argument("--project", default=None, help="Optional project root; applies its registered output format")
    p.add_argument("--production-json", required=True, help="Approved Production JSON manifest")
    p.set_defaults(func=cmd_render_svg)

    # export
    p = sub.add_parser("export", help="Encode sequence to MP4 via FFmpeg")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--fps-num", type=int, default=24)
    p.add_argument("--fps-den", type=int, default=1)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--project", default=None, help="Optional project root; applies its registered output format")
    p.add_argument("--production-json", required=True, help="Approved Production JSON manifest")
    p.set_defaults(func=cmd_export)

    args = parser.parse_args()
    if args.command == "run-production" and not args.inspect_job and (not args.file or not args.output):
        parser.error("run-production requires --file and --output unless --inspect-job is used")
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
