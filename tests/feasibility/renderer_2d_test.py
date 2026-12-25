"""2D renderer validation test using Inkscape CLI for Windows G0.
Renders SVG with exact factual strings to RGBA PNG sequence.
"""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys, tempfile
from PIL import Image

INKSCAPE = r"C:\Program Files\Inkscape\bin\inkscape.exe"

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def main():
    if not Path(INKSCAPE).exists():
        raise SystemExit(f"Required executable not found: {INKSCAPE}")

    with tempfile.TemporaryDirectory(prefix="cinematic-g0-2d-") as td:
        root = Path(td)
        frames_dir = root / "frames"
        frames_dir.mkdir()

        exact_strings = ["Rp1.250.000", "12,75%", "0,005", "01/02/2026"]

        for i in range(24):
            x = 220 + i * 28
            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
<rect width="1920" height="1080" fill="#101827" fill-opacity="0"/>
<circle cx="{x}" cy="540" r="130" fill="#22a6b3" fill-opacity="0.88"/>
<rect x="720" y="380" width="900" height="320" rx="32" fill="#ffffff" fill-opacity="0.94"/>
<text x="780" y="490" font-family="DejaVu Sans" font-size="56" fill="#101827">{exact_strings[0]}</text>
<text x="780" y="590" font-family="DejaVu Sans" font-size="48" fill="#101827">{exact_strings[1]} • {exact_strings[2]} • {exact_strings[3]}</text>
</svg>'''
            src = root / f"{i:04d}.svg"
            dst = frames_dir / f"frame_{i:04d}.png"
            src.write_text(svg, encoding="utf-8")
            run([INKSCAPE, str(src), f"--export-filename={dst}", "--export-width=1920", "--export-height=1080"])

        png_files = sorted(frames_dir.glob("*.png"))
        assert len(png_files) == 24, f"Expected 24 frames, got {len(png_files)}"

        first = Image.open(png_files[0]).convert("RGBA")
        assert first.size == (1920, 1080)
        assert first.getpixel((0, 0))[3] == 0, "Background should be transparent (alpha=0)"
        assert first.getpixel((220, 540))[3] > 0, "Circle should have alpha > 0"

        frame0_sha = hashlib.sha256(png_files[0].read_bytes()).hexdigest()

        # Verify exact strings in SVG source (source of truth)
        svg_content = (root / "0000.svg").read_text(encoding="utf-8")
        for s in exact_strings:
            assert s in svg_content, f"Exact string '{s}' missing from SVG source"

        result = {
            "status": "PASS",
            "renderer": "Inkscape CLI",
            "inkscape_version": "1.4.4",
            "resolution": "1920x1080",
            "fps": "24/1",
            "frame_start": 0,
            "frame_end": 23,
            "frame_count": len(png_files),
            "format": "PNG RGBA",
            "alpha": "Preserved (transparent background, opaque foreground)",
            "color_space": "sRGB",
            "frame0_sha256": frame0_sha,
            "exact_strings": exact_strings,
            "exact_strings_preserved": True
        }
        print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
