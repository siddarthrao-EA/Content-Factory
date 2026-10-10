"""Visuals worker. Run ONLY with the visuals environment: ~/visuals-env/bin/python worker.py <job.json>

Standalone on purpose (no factory imports): renders one beat, writes <job>.result.json and exits, which
frees its memory. Job: {"template", "seconds", "out", "master",
"data", "theme", "video": {"width","height","fps"}}. `master` is the lossless transparent original (.mov).
"""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def encode(master, out, bg, v, codec, frames):
    """Lay the lossless master over the beat's background colour and encode exactly `frames` frames
    (Rec. 709, tagged). The master's last frame is held if it is a frame short, so lengths are exact."""
    fmt, enc = {"h264": ("yuv420p", ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-movflags", "+faststart"]),
                "prores": ("yuv422p10le", ["-c:v", "prores_ks", "-profile:v", "2", "-vendor", "apl0"])}[codec]
    graph = f"[1]tpad=stop_mode=clone:stop=-1[m];[0][m]overlay=format=auto,scale=out_color_matrix=bt709:out_range=tv,format={fmt}"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=0x{bg.lstrip('#')}:s={v['width']}x{v['height']}:r={v['fps']}",
           "-i", str(master), "-filter_complex", graph, "-frames:v", str(frames), *enc,
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-an", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("FFmpeg could not encode the clip: " + (r.stderr.strip().splitlines() or ["no message"])[-1][:300])


def render(job):
    """Draw the beat once, losslessly and with a transparent background (the master), then make the
    H.264 clip used for review and the rough cut. ProRes for Resolve is made from the same master later."""
    from manim import tempconfig
    from templates import TEMPLATES
    cls = TEMPLATES.get(job["template"])
    if cls is None:
        raise SystemExit(f"Unknown template {job['template']}")
    v = job["video"]
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        with tempconfig({"pixel_width": v["width"], "pixel_height": v["height"], "frame_rate": v["fps"],
                         "frame_height": 9.0, "frame_width": 16.0, "media_dir": tmp, "output_file": "clip",
                         "disable_caching": True, "verbosity": "ERROR", "progress_bar": "none", "write_to_movie": True,
                         "transparent": True, "movie_file_extension": ".mov"}):
            cls.job = job
            scene = cls()
            scene.render()
            made = Path(scene.renderer.file_writer.movie_file_path)
            Path(job["out"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(made), job["master"])
            frames, bg = round(scene.clock * v["fps"]), scene.bg
            warnings = list(getattr(scene, "warnings", []))
    drawn = time.time() - t0
    encode(job["master"], job["out"], bg, v, "h264", frames)
    return {"seconds": round(frames / v["fps"], 4), "frames": frames, "bg": bg,
            "render_s": round(time.time() - t0, 2), "draw_s": round(drawn, 2), "warnings": warnings}


if __name__ == "__main__":
    path = sys.argv[1]
    job = json.load(open(path))
    if job.get("prores"):          # {"prores": out, "master", "bg", "video", "frames"}: the Resolve copy of one clip
        encode(job["master"], job["prores"], job["bg"], job["video"], "prores", job["frames"])
        result = {"ok": True}
    else:
        result = render(job)
    json.dump(result, open(path + ".result.json", "w"))
