"""Safe argv construction for the local desktop operator shell."""
from pathlib import Path

class RenderCommandError(ValueError):
    pass

def build_render_command(python_executable, production_file, frames_dir, output_file, *, blender_path=None, inkscape_path=None, audio_path=None):
    values = (python_executable, str(production_file), str(frames_dir), str(output_file))
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise RenderCommandError("Python executable and required paths must be non-empty")
    command = [python_executable, "-m", "cinematic_studio", "render-production",
               "--file", str(Path(production_file)), "--frames-dir", str(Path(frames_dir)),
               "--output", str(Path(output_file))]
    for flag, value in (("--blender", blender_path), ("--inkscape", inkscape_path), ("--audio", audio_path)):
        if value:
            command.extend([flag, str(Path(value))])
    return command


def build_orchestrator_command(
    python_executable, production_file, workspace, output_file, *,
    blender_path=None, inkscape_path=None, audio_path=None, job_id=None,
    resume=False, overwrite=False,
):
    """Build argv for the durable production orchestrator; never invokes a shell."""
    required = (python_executable, str(production_file), str(workspace), str(output_file))
    if any(not isinstance(value, str) or not value.strip() for value in required):
        raise RenderCommandError("Python executable, Production JSON, workspace and output are required")
    command = [
        python_executable, "-m", "cinematic_studio", "run-production",
        "--file", str(Path(production_file)), "--workspace", str(Path(workspace)),
        "--output", str(Path(output_file)),
    ]
    for flag, value in (("--blender", blender_path), ("--inkscape", inkscape_path), ("--audio", audio_path), ("--job-id", job_id)):
        if value:
            command.extend([flag, str(Path(value)) if flag != "--job-id" else value])
    if resume:
        command.append("--resume")
    if overwrite:
        command.append("--overwrite")
    return command
