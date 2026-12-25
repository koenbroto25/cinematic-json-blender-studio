"""Reproducible SVG/FFmpeg smoke test; requires Inkscape, FFmpeg, ffprobe and Pillow."""
from pathlib import Path
from PIL import Image
import hashlib, json, shutil, subprocess, tempfile

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def resolve_inkscape() -> str:
    """Resolve Inkscape executable: PATH discovery, then the default install path."""
    found = shutil.which("inkscape")
    if found:
        return found
    default = r"C:\Program Files\Inkscape\bin\inkscape.exe"
    if Path(default).exists():
        return default
    return "inkscape"


def main():
    for binary in ("ffmpeg", "ffprobe"):
        if not shutil.which(binary):
            raise SystemExit(f"Required executable not found: {binary}")
    inkscape = resolve_inkscape()
    if not Path(inkscape).exists() and shutil.which("inkscape") is None:
        raise SystemExit("Required executable not found: inkscape")
    with tempfile.TemporaryDirectory(prefix="cinematic-g0-") as td:
        root=Path(td); frames=root/"frames"; frames.mkdir()
        for i in range(24):
            x=220+i*28
            svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
<rect width="1920" height="1080" fill="#101827" fill-opacity="0"/>
<circle cx="{x}" cy="540" r="130" fill="#22a6b3" fill-opacity="0.88"/>
<rect x="720" y="380" width="900" height="320" rx="32" fill="#ffffff" fill-opacity="0.94"/>
<text x="780" y="490" font-family="DejaVu Sans" font-size="56" fill="#101827">Rp1.250.000</text>
<text x="780" y="590" font-family="DejaVu Sans" font-size="48" fill="#101827">12,75% • 0,005 • 01/02/2026</text>
</svg>'''
            src=root/f"{i:04d}.svg"; dst=frames/f"frame_{i:04d}.png"; src.write_text(svg,encoding="utf-8")
            run([inkscape,str(src),f"--export-filename={dst}","--export-width=1920","--export-height=1080"])
        first=Image.open(frames/"frame_0000.png").convert("RGBA")
        assert first.size==(1920,1080)
        assert first.getpixel((0,0))[3]==0
        assert first.getpixel((220,540))[3]>0
        assert len(list(frames.glob("*.png")))==24
        bg_svg=root/"background.svg"; bg_png=root/"background.png"
        bg_svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080"><rect width="1920" height="1080" fill="#20334b"/></svg>',encoding="utf-8")
        run([inkscape,str(bg_svg),f"--export-filename={bg_png}","--export-width=1920","--export-height=1080"])
        out=root/"composited.mp4"
        run(["ffmpeg","-hide_banner","-loglevel","error","-loop","1","-framerate","24","-i",str(bg_png),"-framerate","24","-i",str(frames/"frame_%04d.png"),"-filter_complex","[0:v][1:v]overlay=shortest=1:format=auto,format=yuv420p[v]","-map","[v]","-frames:v","24","-c:v","libx264","-movflags","+faststart",str(out),"-y"])
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_frames","-of","json",str(out)],text=True))
        stream=probe["streams"][0]
        assert (stream["width"],stream["height"])==(1920,1080)
        assert stream["r_frame_rate"]=="24/1" and int(stream["nb_frames"])==24
        assert stream["codec_name"]=="h264" and stream["pix_fmt"]=="yuv420p"
        print(json.dumps({"status":"PASS","frames":24,"resolution":"1920x1080","fps":"24/1","source_alpha":"RGBA preserved","final":"H.264/yuv420p opaque after composite","frame0_sha256":hashlib.sha256((frames/"frame_0000.png").read_bytes()).hexdigest()},indent=2))

if __name__=="__main__": main()
