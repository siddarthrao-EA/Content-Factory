"""Visuals and Assembly, for real: Manim draws a short timeline (the new templates, both fallbacks), FFmpeg
builds the rough cut and the ProRes clips, and the timeline file is written. Needs Manim, FFmpeg,
OpenTimelineIO and the theme's two fonts, so run it on the HP:
    FACTORY_VISUALS_PYTHON=~/visuals-env/bin/python PYTHONPATH=. ~/.venvs/factory/bin/python tests/test_visuals_assembly.py
Resolve itself cannot be tested here."""
import json
import os
import subprocess
import sys
from helpers import Job, context, eq, has, hasnt, log, world

ep = world()
os.environ.setdefault("FACTORY_VISUALS_PYTHON", sys.executable)
from factory import config
from factory.stages.assembly import steps as asm
from factory.stages.visuals import steps as vis

job, ctx = Job(), context(ep)
voice = json.loads((ep / "voice.json").read_text())
voice["sentences"] = voice["sentences"][:3]
end = voice["sentences"][-1]["end"]
voice["narration"]["seconds"] = end
(ep / "voice.json").write_text(json.dumps(voice))
vdir = config.MEDIA_DIR / "datadomine" / ep.name / "voice"
vdir.mkdir(parents=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency=220:duration={end}", "-ar", "48000", str(vdir / "narration.wav")], check=True)
s = voice["sentences"]
tag = "Source: MIT Project NANDA, The GenAI Divide: State of AI in Business 2025"
beat = lambda k, tpl, a, b, **kw: {"beat": f"B{k:03d}", "template": tpl, "placed_by": "model", "wanted": tpl, "start": a, "end": b, "seconds": b - a,
                                  "section": 1, "title": "", "text": "", "items": [], "facts": ["F005"], "analysis": [], "provenance_tag": tag, "problems": [], **kw}
card = lambda k, tpl, **kw: {"beat": f"B{k:03d}", "template": tpl, "placed_by": "python", "start": None, "end": None, "seconds": None, "section": None, **kw}
sb = {"timeline": [
    card(1, "brand_intro_outro"),
    beat(2, "event_card", s[0]["start"], s[1]["start"], sentences=["S01-01"], title="MIT's Project NANDA examines more than 300 AI initiatives", text="2025"),
    beat(3, "figure_diagram", s[1]["start"], s[2]["start"], sentences=["S01-02"], figure=3, image="image3.png", caption="Figure 3: the risk/uncertainty boundary.", diagram={}, stages=[]),
    beat(4, "bar_chart", s[2]["start"], s[2]["end"], sentences=["S01-03"], title="The Economic Gap", items=["Label", "Reality", "The Gap"]),
    card(5, "source_card", title="Sources (1 of 2)", items=["MIT Project NANDA, The GenAI Divide (2025), based on 52 executive interviews"] * 7, first=1),
    card(6, "source_card", title="Sources (2 of 2)", items=["Gartner, survey of 782 leaders (April 2026)"] * 2, first=8),
    card(7, "end_screen")]}
(ep / "storyboard.json").write_text(json.dumps(sb))

# ---- Visuals
vis.theme(job, ctx, log)
eq(ctx["vis_jobs"]["B006"]["data"]["first"], 8); assert ctx["vis_jobs"]["B003"]["data"]["image"].endswith("source/images/image3.png")
eq(ctx["vis_theme"]["provenance_tag_px"], 28)                                    # the Rev 7 theme: nothing under 28 px
for b in ctx["vis_order"]:
    vis.render(job, ctx, log, b)
done = ctx["vis_done"]
eq(done["B002"]["template"], "event_card")
eq(done["B003"]["template"], "figure_frame"); has(done["B003"]["note"], "the article's figure is shown framed")      # a figure never becomes a placeholder
eq(done["B004"]["template"], "statement"); has(done["B004"]["note"], "bar_chart could not be rendered")               # VZ-04: a beat that cannot be drawn shows its own words, never a placeholder
fps = ctx["vis_theme"]["video"]["fps"]
for b in ("B002", "B003", "B004"):
    spec = ctx["vis_jobs"][b]
    eq(done[b]["frames"], round(spec["seconds"] * fps))                                                              # exact length, fallback or not
vis.render(job, ctx, log, "B002"); assert ctx["vis_done"]["B002"]["reused"]
vis.sheet(job, ctx, log)
vis.report(job, ctx, log)
has((ep / "visuals_report.md").read_text(), "shown as the original image in a frame")

# ---- Assembly
asm.plan(job, ctx, log)
eq(ctx["asm"]["flags"], []); eq(ctx["asm"]["tail"], 3 * 8 * fps)                                                     # two source cards and the end screen
asm.captions(job, ctx, log)
srt = (ep / "captions.srt").read_text()
cues = [c.split("\n") for c in srt.strip().split("\n\n")]
texts = [" ".join(c[2:]) for c in cues]
assert all(len(line) <= 42 for c in cues for line in c[2:]), texts
assert not any(t.split()[-1].lower().strip(".,") in asm.WEAK_END or t.endswith("enterprise") for t in texts), texts        # the pilot's "...more than 300 enterprise"
eq(cues[0][1].split(" --> ")[0], "00:00:04,000")                                                                    # after the 4-second intro
to_s = lambda t: int(t[3:5]) * 60 + int(t[6:8]) + int(t[9:]) / 1000
second = to_s(cues[1][1].split(" --> ")[0]) - 4
word = next(w for w in s[0]["words"] if asm._key(w["w"]) == asm._key(texts[1].split()[0]))
assert abs(second - word["start"]) < 0.06, (second, word)                                                           # timed from the spoken word, not by length
eq(" ".join(texts).replace("  ", " "), " ".join(" ".join(x["written"].split()) for x in s))                          # the script's own words, all of them
# words the recogniser wrote differently are timed between their neighbours
t = asm.word_times("For a company with €500 million in turnover".split(),
                   [{"w": w, "start": i, "end": i + 0.5} for i, w in enumerate("For a company with 500 million euros in turnover".split())], 0, 9)
eq(t[3], (3, 3.5)); assert 3.5 <= t[4][0] < t[5][0] <= 7 and t[6] == (7, 7.5), t
asm.roughcut(job, ctx, log)
for b in ctx["asm_order"]:
    asm.prores(job, ctx, log, b)
pkg = asm.package_dir("datadomine", ctx)
(pkg / "timeline.fcpxml").write_text("old")
asm.timeline(job, ctx, log)
asm.report(job, ctx, log)
names = sorted(p.name for p in pkg.iterdir())
eq(names, ["README.txt", "audio", "captions.srt", "clips", "reference", "timeline.otio"])                            # AS-06: no Final Cut XML
readme = (pkg / "README.txt").read_text()
has(readme, "Master Settings", "Timeline frame rate 30", "timeline.otio", "Insert Selected Subtitles to Timeline Using Timecode", "00:00:04", "7 clips")
hasnt(readme, "fcpxml", "—")
import opentimelineio as otio
tl = otio.adapters.read_from_file(str(pkg / "timeline.otio"))
eq(len(tl.tracks[0]), 7); eq(tl.tracks[0][2].media_reference.target_url, "file:///Users/raakshus./Movies/Factory/dd-ep01/clips/B003.mov")
total = sum(c.source_range.duration.value for c in tl.tracks[0]); eq(total, ctx["asm"]["frames"])
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(pkg / "reference" / "rough_cut.mp4")], capture_output=True, text=True).stdout)
assert abs(dur - total / fps) < 0.1
data = json.loads((ep / "assembly.json").read_text())
eq(data["timelines"], ["timeline.otio"]); has((ep / "assembly_report.md").read_text(), "rsync -anci", "rm -rf ~/factory/media/datadomine/ep01-autonomous-enterprise/package ~/factory/media/datadomine/ep01-autonomous-enterprise/assembly")
print("FRAMES", config.MEDIA_DIR / "datadomine" / ep.name / "visuals")
print("\n".join(srt.split("\n")[:12]))
print("visuals and assembly: all tests pass")
