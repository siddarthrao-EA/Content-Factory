"""Visuals pieces (engine side). Python decides what each clip must contain and how long it is; the worker draws it."""
import hashlib
import json
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from ... import config
from ...gitsave import save as git_save
from ...runner.core import StopRun
from ..intake.common import channel_repo, read_yaml, write_yaml

VISUALS_PYTHON = Path(os.environ.get("FACTORY_VISUALS_PYTHON", config.HOME / "visuals-env" / "bin" / "python"))
HERE = Path(__file__).parent
WORKER = HERE / "worker.py"
WORKER_TIMEOUT_S = 1800
THEME_KEYS = ("colours", "fonts", "brand", "provenance_tag", "provenance_tag_px", "min_px", "mode")     # what the drawing code is given


def episode(ctx) -> Path:
    return Path(ctx["episode_dir"])


def media(channel, ctx) -> Path:
    d = config.MEDIA_DIR / channel / episode(ctx).name / "visuals"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_theme(channel) -> dict:
    p = channel_repo(channel) / "theme" / "theme.yaml"
    if not p.is_file():
        raise StopRun(f"The theme file is missing ({p}). Nothing was rendered.")
    t = read_yaml(p)
    for key in ("colours", "fonts", "video", "inserts"):
        if key not in t:
            raise StopRun(f"The theme file has no '{key}' section. Nothing was rendered.")
    return t


def code_version() -> str:
    """Changes whenever the drawing code changes, so every clip is rendered again after a template edit."""
    h = hashlib.sha1()
    for name in ("kit.py", "components.py", "families.py", "data_families.py", "diagrams.py", "templates.py", "sceneclip.py", "worker.py"):
        h.update((HERE / name).read_bytes())
    return h.hexdigest()[:12]


def run_worker(job, job_path, log):
    job_path.write_text(json.dumps(job))
    result = Path(str(job_path) + ".result.json")
    result.unlink(missing_ok=True)
    try:
        r = subprocess.run([str(VISUALS_PYTHON), str(WORKER), str(job_path)], capture_output=True, text=True, timeout=WORKER_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return None, f"no result within {WORKER_TIMEOUT_S // 60} minutes"
    if r.returncode != 0 or not result.exists():
        tail = [l for l in (r.stderr or r.stdout).splitlines() if l.strip()][-4:]
        log.error("Visuals worker failed for %s:\n%s", job["template"], (r.stderr or r.stdout)[-3000:])
        return None, " | ".join(tail)[:300]
    out = json.loads(result.read_text())
    result.unlink(missing_ok=True)
    job_path.unlink(missing_ok=True)
    return out, None


def _fonts_missing(theme):
    try:
        have = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, timeout=30).stdout.lower()
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [f for f in theme["fonts"].values() if f.lower() not in have]


def _sources(ctx, timeline):
    """Source lines for the source card: every source behind a beat's facts, in order of first use."""
    try:
        facts = {f["id"]: f for f in json.loads((episode(ctx) / "ingest.json").read_text())["facts"]}
        sources = {s["n"]: s for s in json.loads((episode(ctx) / "intake.json").read_text()).get("sources", [])}
    except (OSError, KeyError, ValueError):
        return []
    order = []
    for b in timeline:
        for f in b.get("facts", []):
            for n in facts.get(f, {}).get("sources", []):
                if n not in order and n in sources:
                    order.append(n)
    out = []
    for n in order:
        text = sources[n]["text"]
        for u in sources[n].get("urls", []):
            text = text.replace(u, "")
        out.append(" ".join(text.split()).strip(" .,;"))
    return out


def _beat_data(b, ctx):
    """What a drawing template is given for one beat (a step of a clip, or a beat on its own)."""
    data = {"title": b.get("title", ""), "text": b.get("text", ""), "items": b.get("items", []),
            "tag": b.get("provenance_tag") or "", "wanted": b.get("wanted", ""), **(b.get("extra") or {})}
    if b.get("figure"):           # one of the article's figures: the diagram, and the image for the framed fallback
        data.update(figure=b["figure"], caption=b.get("caption", ""), image=str(episode(ctx) / "source" / "images" / b["image"]))
        if b["template"] == "figure_diagram":
            data.update(diagram=b.get("diagram"), stages=b.get("stages", []))
        else:
            data["text"] = b.get("caption", "")
    return data


def theme(job, ctx, log):
    """Check the tools, then turn the storyboard into one render job per beat."""
    ch = job.info["channel"]
    th = load_theme(ch)
    if not VISUALS_PYTHON.exists():
        raise StopRun(f"The visuals environment is missing ({VISUALS_PYTHON}). Nothing was rendered; install it and resume.")
    missing = _fonts_missing(th)
    if missing:
        raise StopRun(f"The theme's fonts are not installed on this machine: {', '.join(missing)}. Nothing was rendered.")
    sb = json.loads((episode(ctx) / "storyboard.json").read_text())
    fps, ins = th["video"]["fps"], th["inserts"]
    title = ""
    yt, script = episode(ctx) / "youtube.json", episode(ctx) / "script.json"
    if yt.is_file():                                      # the Metadata stage's first title option (Rev 8: spin-offs left the factory)
        titles = json.loads(yt.read_text()).get("titles") or []
        title = titles[0]["text"] if titles else ""
    if not title and script.is_file():
        title = json.loads(script.read_text()).get("title", "")
    fixed = {"brand_intro_outro": ins["intro_s"], "sponsor_card": ins["sponsor_card_s"],
             "source_card": ins["source_card_s"], "end_screen": ins["end_screen_s"]}
    jobs, order = {}, []
    for b in sb.get("clips") or sb["timeline"]:          # clips from Rev 8; an older storyboard has beats only
        tpl = b["template"]
        if tpl in fixed:
            seconds = float(fixed[tpl])
            data = {"title": title} if tpl == "brand_intro_outro" else {}
            if tpl == "source_card":      # the storyboard splits the sources into cards (VZ-01); older storyboards have one card
                data = ({"title": b.get("title", "Sources"), "items": b["items"], "first": b.get("first", 1)} if "items" in b
                        else {"items": _sources(ctx, sb["timeline"])[:7]})
        elif tpl == "scene_clip":
            # Whole frames, counted from the clip's place on the timeline; the steps share them out, so nothing drifts.
            seconds = (round(b["end"] * fps) - round(b["start"] * fps)) / fps
            steps = []
            for s in b["steps"]:
                sec = (round(s["end"] * fps) - round(s["start"] * fps)) / fps
                if sec >= 2 / fps:
                    steps.append({"template": s["template"], "seconds": sec, "data": _beat_data(s, ctx)})
            data = {"steps": steps, "title": b.get("title", "")}
        else:
            seconds = (round(b["end"] * fps) - round(b["start"] * fps)) / fps
            data = _beat_data(b, ctx)
        if seconds < 2 / fps:
            continue
        jobs[b["beat"]] = {"template": tpl, "seconds": seconds, "data": data}
        order.append(b["beat"])
    ctx["vis_jobs"] = jobs
    ctx["vis_order"] = order
    ctx["vis_done"] = {}
    ctx["vis_theme"] = th
    log.info("Theme and tools ready: %d clips to make (code version %s)", len(order), code_version())


def render(job, ctx, log, beat):
    ch = job.info["channel"]
    th, spec = ctx["vis_theme"], ctx["vis_jobs"][beat]
    folder = media(ch, ctx)
    out = folder / f"{beat}.mp4"
    master = folder / "masters" / f"{beat}.mov"
    master.parent.mkdir(exist_ok=True)
    stamp_file = folder / f"{beat}.json"
    frames_wanted = round(spec["seconds"] * th["video"]["fps"])
    core = {"template": spec["template"], "seconds": spec["seconds"], "data": spec["data"],
            "theme": {k: th[k] for k in THEME_KEYS if k in th}, "video": th["video"]}
    stamp = hashlib.sha1((json.dumps(core, sort_keys=True) + code_version()).encode()).hexdigest()[:16]
    if out.is_file() and master.is_file() and stamp_file.is_file() and json.loads(stamp_file.read_text()).get("stamp") == stamp:
        ctx["vis_done"][beat] = {**json.loads(stamp_file.read_text()), "reused": True}
        log.info("%s: unchanged, clip reused", beat)
        return
    result, error = run_worker({**core, "out": str(out), "master": str(master)}, folder / f"job-{beat}.json", log)
    used, note = spec["template"], None
    if result is None and spec["template"] == "figure_diagram" and spec["data"].get("image"):
        # A figure whose diagram cannot be drawn is shown as the article's own image, framed (Rev 6.1 §4.7).
        note = f"the diagram of Figure {spec['data'].get('figure')} could not be drawn ({error}); the article's figure is shown framed"
        log.warning("%s: %s", beat, note)
        frame = {**core, "template": "figure_frame", "out": str(out), "master": str(master),
                 "data": {"text": spec["data"].get("caption", ""), "image": spec["data"]["image"], "tag": spec["data"].get("tag", "")}}
        result, error = run_worker(frame, folder / f"job-{beat}.json", log)
        used = "figure_frame"
    if result is None:
        # A beat that cannot be drawn is shown as Statement, in its own words; only a beat with no words at all
        # becomes a labelled placeholder (never a hole, never improvised).
        note = f"{spec['template']} could not be rendered ({error})"
        words = spec["data"].get("text") or spec["data"].get("title") or ""
        used = "statement" if words else "placeholder_card"
        log.warning("%s: %s; rendering %s instead", beat, note, "a Statement" if words else "a placeholder")
        fallback = {**core, "template": used, "out": str(out), "master": str(master),
                    "data": {"text": words, "title": "", "wanted": spec["template"], "tag": spec["data"].get("tag", "")} if words else
                            {"text": f"This beat could not be rendered as {spec['template']}.", "title": spec["data"].get("title", ""),
                             "wanted": spec["template"], "tag": spec["data"].get("tag", "")}}
        result, error2 = run_worker(fallback, folder / f"job-{beat}.json", log)
        if result is None:
            raise StopRun(f"{beat} could not be rendered, and neither could its placeholder ({error2}). "
                          "The visuals environment needs a look; details in the run log.")
    if result["frames"] != frames_wanted:
        note = (note + "; " if note else "") + f"clip is {result['frames']} frames, expected {frames_wanted}"
    info = {"stamp": stamp, "template": used, "planned": spec["template"], "file": out.name, "master": f"masters/{master.name}",
            "bg": result["bg"], "seconds": result["seconds"],
            "frames": result["frames"], "render_s": result["render_s"], "note": note,
            "warnings": result.get("warnings", [])}
    stamp_file.write_text(json.dumps(info))
    ctx["vis_done"][beat] = {**info, "reused": False}
    log.info("%s: %s, %.1f s of video in %.1f s", beat, used, result["seconds"], result["render_s"])


def sheet(job, ctx, log):
    """One still per clip (its last frame), labelled and tiled into a single image for review."""
    ch = job.info["channel"]
    folder = media(ch, ctx)
    tmp = folder / "_thumbs"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    order = [b for b in ctx["vis_order"] if b in ctx["vis_done"]]
    for i, beat in enumerate(order, 1):
        label = f"{beat}  {ctx['vis_done'][beat]['template']}"
        vf = (f"scale=480:270,drawtext=text='{label}':x=8:y=8:fontsize=15:fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=5")
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-1", "-i", str(folder / f"{beat}.mp4"), "-update", "1",
                            "-vf", vf, str(tmp / f"t{i:04d}.png")], capture_output=True, text=True, timeout=120)
        if r.returncode != 0:      # no drawtext on this FFmpeg: unlabelled thumbnail
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-1", "-i", str(folder / f"{beat}.mp4"), "-update", "1",
                            "-vf", "scale=480:270", str(tmp / f"t{i:04d}.png")], capture_output=True, text=True, timeout=120)
    cols = 6
    rows = max(1, -(-len(order) // cols))
    target = episode(ctx) / "visuals_sheet.jpg"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp / "t%04d.png"), "-vf",
                        f"tile={cols}x{rows}:padding=6:color=0x777777", "-frames:v", "1", "-q:v", "4", str(target)],
                       capture_output=True, text=True, timeout=300)
    shutil.rmtree(tmp, ignore_errors=True)
    ctx["vis_sheet"] = target.name if r.returncode == 0 and target.is_file() else None
    if not ctx["vis_sheet"]:
        log.warning("The contact sheet could not be built: %s", (r.stderr.strip().splitlines() or ["no message"])[-1][:200])


def report(job, ctx, log):
    ch = job.info["channel"]
    ep = episode(ctx)
    done, order = ctx["vis_done"], ctx["vis_order"]
    folder = media(ch, ctx)
    rel = folder.relative_to(config.FACTORY_HOME.parent).as_posix()
    created = datetime.now().isoformat(timespec="seconds")
    clips = [{"beat": b, **done[b]} for b in order if b in done]
    counts = {}
    for c in clips:
        counts[c["template"]] = counts.get(c["template"], 0) + 1
    flags = [f"{c['beat']}: {c['note']}" for c in clips if c.get("note")]
    flags += [f"{c['beat']}: {w}" for c in clips for w in c.get("warnings", [])]          # text that had to be shrunk or cut
    held = counts.get("placeholder_card", 0)
    if held:
        flags.append(f"{held} clips are placeholder cards (from the storyboard, or beats that could not be drawn).")
    if any(c["template"] in ("slot", "photo_frame") for c in clips):
        flags.append("Slots show an empty frame, \"image slot: add in Resolve\", until a licensed image is recorded in assets.csv (licence gate).")
    if any(c["template"] == "document_highlight" for c in clips):
        flags.append("Document highlights are drawn pages that show the article's own quotations, not captures of the real documents.")
    for c in clips:
        if c["template"] == "figure_frame":
            flags.append(f"{c['beat']}: one of the article's figures is shown as the original image in a frame, not redrawn.")
    if not ctx.get("vis_sheet"):
        flags.append("The contact sheet could not be built.")
    video_s = sum(c["seconds"] for c in clips)
    render_s = sum(c["render_s"] for c in clips if not c["reused"])
    reused = sum(1 for c in clips if c["reused"])
    data = {"episode_id": ctx["episode_id"], "run_id": job.run_id, "created": created, "folder": rel, "code_version": code_version(),
            "video": ctx["vis_theme"]["video"], "clips": clips, "template_counts": counts, "flags": flags,
            "video_seconds": round(video_s, 2), "render_seconds": round(render_s, 1)}
    (ep / "visuals.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
    md = [f"# Visuals: {ctx['episode_id']}", "",
          f"- **Clips:** {len(clips)} ({reused} reused unchanged, {len(clips) - reused} rendered), {video_s / 60:.1f} min of video",
          f"- **Render time:** {render_s / 60:.1f} min of drawing",
          "- **Templates:** " + ", ".join(f"{k} ×{v}" for k, v in sorted(counts.items(), key=lambda x: -x[1])),
          f"- **Clips are in:** `{rel}/` on the HP, one file per beat (`B001.mp4` ...)",
          f"- **Contact sheet:** `{ctx.get('vis_sheet') or 'not built'}` (the last frame of every clip, in order)",
          "", f"## Flags ({len(flags)})", ""]
    md += [f"- {x}" for x in flags] or ["- None"]
    md += ["", "## Clips", "", "| Beat | Template | Length | Drawn in | Note |", "|---|---|---|---|---|"]
    for c in clips:
        tpl = c["template"] + (f" (planned: {c['planned']})" if c["planned"] != c["template"] else "")
        drawn = "reused" if c["reused"] else f"{c['render_s']:.1f} s"
        md.append(f"| {c['beat']} | {tpl} | {c['seconds']:.1f} s | {drawn} | {c.get('note') or ''} |")
    (ep / "visuals_report.md").write_text("\n".join(md) + "\n")
    meta = read_yaml(ep / "metadata.yaml")
    meta["stage"] = "visuals-done"
    meta["updated"] = created
    write_yaml(ep / "metadata.yaml", meta)
    ctx["vis_summary"] = {"clips": len(clips), "minutes": round(video_s / 60, 1), "render": round(render_s / 60, 1),
                          "placeholders": held, "flags": len(flags)}


def save(job, ctx, log):
    repo = channel_repo(job.info["channel"])
    ep = episode(ctx)
    head = git_save(repo, ep.relative_to(repo).as_posix(), f"{ctx['episode_id']}: Visuals (run {job.run_id})", log)
    c = ctx["vis_summary"]
    ctx["summary"] = (f"{ctx['episode_id']} Visuals done: {c['clips']} clips ({c['placeholders']} placeholders), {c['minutes']} min of video "
                      f"drawn in {c['render']} min, {c['flags']} flags. Review: {ep.name}/visuals_sheet.jpg and visuals_report.md "
                      f"(saved to GitHub, {head}); clips in factory/media")
