"""A sample of every template, drawn quickly at low quality, with a contact sheet.

    ~/.venvs/factory/bin/python -m factory.stages.visuals.gallery <channel>

Use before a full run, and after any change to a template or the theme. Output: factory/media/tests/gallery/
"""
import json
import logging
import shutil
import subprocess
import sys

from ... import config
from .steps import THEME_KEYS, load_theme, run_worker

SAMPLES = json.loads((__import__("pathlib").Path(__file__).parent / "gallery_samples.json").read_text())


def main(channel):
    log = logging.getLogger("gallery")
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    th = load_theme(channel)
    out = config.MEDIA_DIR / "tests" / "gallery"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    video = {"width": 960, "height": 540, "fps": 15}
    ok = 0
    for i, (name, (seconds, data)) in enumerate(SAMPLES.items(), 1):
        name = name.split("#")[0]                    # "architecture_evolve#two": a second sample of one template
        if data.get("image") == "SAMPLE":            # the figure frame needs a picture: use the first one in the channel's episodes
            pics = sorted(config.CHANNEL_REPOS[channel].glob("episodes/*/source/images/*.png"))
            if not pics:
                print(f"{name:22} skipped: no figure image found in the channel's episodes")
                continue
            data = {**data, "image": str(pics[-1])}
        job = {"template": name, "seconds": seconds, "data": data, "video": video, "out": str(out / f"{i:02d}-{name}.mp4"),
               "master": str(out / f"{i:02d}-{name}.mov"),
               "theme": {k: th[k] for k in THEME_KEYS if k in th}}
        result, error = run_worker(job, out / f"job-{name}.json", log)
        if result is None:
            print(f"{name:22} FAILED: {error}")
            continue
        ok += 1
        print(f"{name:22} ok   {result['seconds']:5.1f} s of video in {result['render_s']:5.1f} s")
        vf = f"scale=640:360,drawtext=text='{name}':x=8:y=8:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=5"
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-1", "-i", job["out"], "-update", "1", "-vf", vf,
                            str(out / f"t{ok:02d}.png")], capture_output=True)
        if r.returncode != 0:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-1", "-i", job["out"], "-update", "1", "-vf", "scale=640:360",
                            str(out / f"t{ok:02d}.png")], capture_output=True)
    if ok:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "t%02d.png"), "-vf",
                        f"tile=4x{-(-ok // 4)}:padding=6:color=0x777777", "-frames:v", "1", "-q:v", "3", str(out / "gallery.jpg")], capture_output=True)
        for p in out.glob("t*.png"):
            p.unlink()
    print(f"\n{ok} of {len(SAMPLES)} templates drawn. Sheet: {out / 'gallery.jpg'}; clips beside it.")
    return 0 if ok == len(SAMPLES) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "datadomine"))
