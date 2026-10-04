"""Visuals worker. Run ONLY with the visuals environment: ~/visuals-env/bin/python worker.py <job.json>

Standalone on purpose (no factory imports): renders one beat, writes <job>.result.json and exits, which
frees its memory. Job: {"template", "seconds", "out", "data", "theme", "video": {"width","height","fps"},
"still": optional path for the clip's last frame}.
"""
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def render(job):
    from manim import config, tempconfig
    from templates import TEMPLATES
    cls = TEMPLATES.get(job["template"])
    if cls is None:
        raise SystemExit(f"Unknown template {job['template']}")
    v = job["video"]
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        with tempconfig({"pixel_width": v["width"], "pixel_height": v["height"], "frame_rate": v["fps"],
                         "frame_height": 9.0, "frame_width": 16.0, "media_dir": tmp, "output_file": "clip",
                         "disable_caching": True, "verbosity": "ERROR", "progress_bar": "none", "write_to_movie": True}):
            cls.job = job
            scene = cls()
            scene.render()
            made = Path(scene.renderer.file_writer.movie_file_path)
            Path(job["out"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(made), job["out"])
            frames = round(scene.clock * v["fps"])
    return {"seconds": round(frames / v["fps"], 4), "frames": frames, "render_s": round(time.time() - t0, 2)}


if __name__ == "__main__":
    path = sys.argv[1]
    result = render(json.load(open(path)))
    json.dump(result, open(path + ".result.json", "w"))
