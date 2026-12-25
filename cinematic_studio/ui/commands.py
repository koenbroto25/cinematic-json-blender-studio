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
