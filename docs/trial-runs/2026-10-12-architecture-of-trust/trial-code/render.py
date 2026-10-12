"""Make script.md and the timing sheet the way the factory's reports would."""
import json, sys, os
sys.path.insert(0, "/home/user/Content-Factory")
os.environ["FACTORY_REPOS"] = os.path.abspath("repos"); os.environ["FACTORY_HOME"] = os.path.abspath("home")
from factory.stages.voice.spoken import spoken
d = json.load(open("script.json"))
WPM, GAP_S, GAP_SEC, SPONSOR = 140, 0.35, 2.5, 60
t = 0.0
rows = []
def clock(x): return f"{int(x)//60}:{int(x)%60:02d}"
by = {}
for s in d["sentences"]:
    by.setdefault(s["section"], []).append(s)
scene_t = {}
for sec in d["sections"]:
    n = sec["n"]
    start = t
    for s in by[n]:
        dur = s["words"] / WPM * 60
        s["start"], s["end"] = t, t + dur
        t += dur + GAP_S
    scene_t[n] = (start, t - GAP_S)
    t += GAP_SEC - GAP_S
    if n == d["sponsor_after"]:
        scene_t["sponsor"] = (t, t + SPONSOR); t += SPONSOR + GAP_SEC
total = scene_t[d["sections"][-1]["n"]][1]
L = [f"# Script: dd-ep03 (trial run, 2026-10-12)", "",
     f"- **Title (screen):** {d['title']}", f"- **Promise (spoken):** {d['promise']}", f"- **Thesis:** {d['thesis']}",
     f"- **Length:** {d['words']:,} spoken words, about {d['minutes']} minutes at {WPM} wpm (sponsor slot extra). With the 60 s sponsor slot and section gaps, the guide track runs to about {clock(total)}.",
     "- **Written by:** hand, standing in for the Script model. The factory's own Python checks were run on it (see the trial report).", "", "## Hooks", ""]
for h in d["hooks"]:
    mark = " **(used)**" if h["id"] == d["chosen_hook"] else ""
    L.append(f"- **{h['id']}**{mark}: {h['opening']} Consequence: {h['consequence']} Ruled out: {h['ruled_out']} Bridge: {h['bridge']}")
L += ["", f"Why {d['chosen_hook']}: {d['why']}", "", f"Order: {d['order_reason']}", ""]
for sec in d["sections"]:
    n = sec["n"]; a, b = scene_t[n]
    L += [f"## {n}. {sec['name']} (chapter: {sec['chapter']}; {sec['actual_words']} words, {clock(a)} to {clock(b)} on the guide track; budget {sec['words']})", "", f"*{sec['purpose']}*", ""]
    for s in by[n]:
        v = s["visual"]
        L += [f"**{s['id']}** {s['text']}  ", f"<small>{v['kind']} · {v['show']}: {v['what']} · {', '.join(s['facts'] + s['analysis'])}</small>", ""]
    if n == d["sponsor_after"]:
        L += [f"### [SPONSOR SLOT] ({clock(scene_t['sponsor'][0])} to {clock(scene_t['sponsor'][1])} on the guide track)", ""]
open("script.md", "w").write("\n".join(L))
json.dump(d, open("script.json", "w"), indent=1)
print("guide track total", clock(total), "scene clip lengths (first sentence start to last sentence end):")
for sec in d["sections"]:
    a, b = scene_t[sec["n"]]; print(f"  scene {sec['n']:2d} {clock(a)} to {clock(b)}  {b-a:5.1f} s  {len(by[sec['n']])} sentences")
print("sponsor", clock(scene_t['sponsor'][0]), clock(scene_t['sponsor'][1]))
for sid in ("S01-01", "S01-02", "S08-03", "S08-08", "S12-05"):
    s = next(x for x in d["sentences"] if x["id"] == sid); print(sid, "->", spoken(s["text"]))

# the build sheet: for each scene, what appears and when (guide track, seconds from the scene's start)
B = ["# Build sheet: dd-ep03 (trial run)", "",
     "What the Storyboard would hand to Visuals for each scene. Times are on the guide track at 140 wpm, counted from the start of the scene; the real narration will differ, so Resolve holds or trims. Visual kinds: evidence (the screen proves the sentence), tone (it sets the mood).", ""]
for sec in d["sections"]:
    n = sec["n"]; a, b = scene_t[n]
    B += [f"## Scene {n}: {sec['name']} ({b-a:.0f} s, {len(by[n])} steps)", "", "| At | Sentence | Family | What appears | Kind |", "|---|---|---|---|---|"]
    for s in by[n]:
        v = s["visual"]; B.append(f"| {s['start']-a:4.1f} s | {s['id']} | {v['show']} | {v['what']} | {v['kind']} |")
    B.append("")
open("build_sheet.md", "w").write("\n".join(B))
tone = sum(1 for s in d["sentences"] if s["visual"]["kind"] == "tone")
stm = sum(1 for s in d["sentences"] if s["visual"]["show"] == "statement")
tone_stm = sum(1 for s in d["sentences"] if s["visual"]["show"] == "statement" and s["visual"]["kind"] == "tone")
print("sentences", len(d["sentences"]), "tone", tone, "statement family", stm, "of which tone", tone_stm)
print("scenes over 60 s:", [(sec["n"], round(scene_t[sec["n"]][1]-scene_t[sec["n"]][0])) for sec in d["sections"] if scene_t[sec["n"]][1]-scene_t[sec["n"]][0] > 60])
print("share of essay kept:", round(d["words"] / 5413 * 100), "percent of 5,413 body words")
print("sentences with a figure from the essay (Fig):", "see report")
