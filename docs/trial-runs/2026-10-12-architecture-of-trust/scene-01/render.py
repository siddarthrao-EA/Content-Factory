"""Draw scene 1 the way the factory's Visuals worker does: a lossless transparent master, then the H.264 clip over the background colour.
Usage: render.py <width> <height> <fps> <outdir>"""
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, "/home/user/Content-Factory/factory/stages/visuals")
sys.path.insert(0, str(Path(__file__).parent))
from manim import tempconfig  # noqa: E402
import worker  # noqa: E402  (the factory's own encoder)
from scene01 import Scene01  # noqa: E402

w, h, fps, outdir = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
outdir.mkdir(parents=True, exist_ok=True)
SECONDS = 38.26
theme = {
    "colours": {"base": "#F3F1EC", "ink": "#0E0E10", "accent": "#D40000", "secondary": "#A4A7AD", "surface": "#1A1A1D",
                "line": "#2E2E33", "grey": "#6C6C76", "steel": "#8FA3B5", "tint": "#1A1A1D"},
    "fonts": {"serif": "IBM Plex Serif", "sans": "Inter", "mono": "IBM Plex Mono"},
    "min_px": 28, "provenance_tag": "off", "brand": {"name": "DataDomine"},
}
job = {"template": "scene01", "seconds": SECONDS, "data": {}, "theme": theme, "video": {"width": 1920, "height": 1080, "fps": fps}}
t0 = time.time()
with tempfile.TemporaryDirectory() as tmp:
    with tempconfig({"pixel_width": w, "pixel_height": h, "frame_rate": fps, "frame_height": 9.0, "frame_width": 16.0, "media_dir": tmp,
                     "output_file": "clip", "disable_caching": True, "verbosity": "ERROR", "progress_bar": "none",
                     "write_to_movie": True, "transparent": True, "movie_file_extension": ".mov"}):
        Scene01.job = job
        scene = Scene01()
        scene.render()
        made = Path(scene.renderer.file_writer.movie_file_path)
        master = outdir / "scene01_master.mov"
        shutil.move(str(made), master)
        frames, bg, warnings = round(scene.clock * fps), scene.bg, list(scene.warnings)
drawn = time.time() - t0
worker.encode(master, outdir / "scene01.mp4", bg, {"width": w, "height": h, "fps": fps}, "h264", frames)
print(json.dumps({"frames": frames, "seconds": round(frames / fps, 3), "draw_s": round(drawn, 1), "warnings": warnings}))
