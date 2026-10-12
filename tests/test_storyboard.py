"""Storyboard: the fix round on the pilot's script, narration and facts. The planner is a scripted stand-in
that repeats the pilot's own failures; the prompts and the diagram request are proven only by the real run."""
import json
from helpers import Job, Model, context, eq, has, hasnt, log, world

ep = world()
from factory.stages import storyboard as stage
from factory.stages.storyboard import figures as fig, steps

job, ctx = Job(), context(ep)
ld = lambda n: json.loads((ep / n).read_text())
menu = steps.load_menu("datadomine")
voice, script, ing = ld("voice.json"), ld("script.json"), ld("ingest.json")
times = steps._timed(voice)
facts = {f["id"]: f for f in ing["facts"]}
analysis = {a["id"]: a for a in ing["analysis"]}
by_id = {s["id"]: s for s in script["sentences"]}
L = lambda ids: steps._linked(ids, by_id, facts, analysis)
said = lambda ids: " ".join(by_id[s]["text"] for s in ids)
B = lambda ids, template, title="", text="", items=(): {"sentences": ids, "template": template, "title": title, "text": text, "items": list(items)}
chk = lambda b: steps.check_beat(b, menu, times, L(b["sentences"]), said(b["sentences"]))

# ---- the menu
pick = steps.pickable(menu)
eq(set(pick), {"statement", "number", "event", "comparison", "chart", "process", "structure", "ranking", "evidence", "slot"})   # the ten families
assert "figure_diagram" not in pick and all(t["tool"] == "manim" for t in menu["templates"].values())
hasnt(steps.menu_text(menu), "template_needed", "photo_frame", "event_card"); has(steps.menu_text(menu), "VISUAL FAMILIES", "- evidence:", "Do not use it for a plain list")

# ---- the pilot's failed beats, checked again
eq(chk(B(["S01-01"], "event", "MIT Project NANDA examines more than 300 AI initiatives", "2025")), [])                  # SB-01
has(chk(B(["S01-01"], "event", "Project NANDA", items=["2025: MIT examines 300+ initiatives"]))[0], "for one event give the date in text")
q = ["1. Does the system reason under genuine uncertainty?", "2. Does the system act, or does a human?", "3. Is the boundary at the risk and uncertainty line?"]
eq(chk(B(["S09-02", "S09-03"], "process", "Three questions", items=q)), [])                                           # SB-02
eq(chk(B(["S03-03", "S03-04"], "structure", "Kant's two conditions", items=["Epistemic: Component 1: self-legislation", "Executive: Component 2: committed action"])), [])
eq(chk(B(["S10-01"], "number", "enterprise generative AI initiatives examined", "300")), [])                          # SB-03: said aloud
eq(chk(B(["S07-04"], "statement", text="A forecast 3 to 6 months forward")), [])                                       # "three to six" is said
has(chk(B(["S04-08"], "number", "model confidence", "98%"))[0], 'shows "98"')                                         # still caught
long = B(["S01-07", "S01-08"], "chart", "Enterprise AI outcomes", items=["RAND, projects failing: 80%", "Gartner, use cases failing: 72%"])
p = chk(long); assert any(x.startswith("hold:") for x in p) and steps.retry_worthy([x for x in p if x.startswith("hold:")]) == []   # SB-04: 19 s on a 12 s chart is a flag
eq(chk(B(["S04-15"], "process", "The gate", items=["A score arrives", "A human reviews"])), [])                        # 14 s on 12 s: within 25%, nothing at all
has("\n".join(chk(B(["S02-09"], "chart", "The Economic Gap", items=["Label: x", "Reality: y"]))), "drop: ", "at least two items with a real number")   # SB-08 (pilot B016)
has("\n".join(chk(B(["S01-07", "S01-08"], "chart", "Outcomes", items=["RAND failure: 80%", "Gartner budget: $28"]))), "same unit")
eq(chk(B(["S10-03", "S10-04", "S10-05"], "comparison", items=["Architect | where agency ends", "Engineer | the mechanism", "Principal | the price"])), [])
has("\n".join(chk(B(["S10-03"], "comparison", items=["Architect | where agency ends"]))), "needs 2 to 3 items")
# the families' own rules (Rev 7 section 12): a drop is never a retry; a shape problem is
dropped = chk(B(["S04-08"], "number", "model confidence", "98%"))
assert any(x.startswith("drop:") for x in dropped) and steps.retry_worthy(dropped) == [x for x in dropped if not x.startswith("drop:")]
has("\n".join(chk(B(["S10-01"], "number", "initiatives examined", "+300"))), "a change needs a baseline and a period")        # the Economist rule
eq(chk(B(["S01-01"], "number", "initiatives examined", "+300", ["on 2025"])), [])
eq(chk(B(["S01-01"], "number", "initiatives examined", "300", ["300: 2025"])), [])
has("\n".join(chk(B(["S09-02"], "structure", "Boundary", items=["Risk zone", "Uncertainty zone: a human"]))), "Zone name: part, part, part")
has("\n".join(chk(B(["S09-02"], "ranking", "Levels", items=["One | a", "Two | b"]))), "needs 3 to 6 items")
has("\n".join(chk(B(["S09-02"], "event", "A sequence", items=["2020: a", "no date here"]))), "date before the colon")
eq(chk(B(["S09-02"], "slot", "Frank Knight")), [])                                                                          # a slot is always valid
has("\n".join(chk(B(["S09-02"], "template_needed", "x"))), "not one of the visual families")
# SB-05: only the article's quotations, word for word
barton = "the unpredictability in forecasting home prices far exceeds what we anticipated"
assert any(barton in steps.norm(x) for x in steps.quotations(L(["S07-10"])))
eq(chk(B(["S07-10"], "evidence", "Rich Barton, Zillow", "The unpredictability in forecasting home prices far exceeds what we anticipated.")), [])
has("\n".join(chk(B(["S07-10"], "evidence", "Rich Barton, Zillow", "Forecasting home prices was far less predictable than Zillow expected."))), "copied word for word")
has("\n".join(chk(B(["S03-02"], "evidence", "Kant, Groundwork", "Autonomy is stricter than modern marketing implies."))), "copied word for word")     # pilot B022

# ---- figures: Python places them (choice A: the figure's own section or the next, by its labels)
steps.menu(job, ctx, log)
steps.figures(job, ctx, log)
f = ctx["sb_figures"]
eq((f["2"]["sat_in_section"], f["2"]["article_section"]), (2, 3))               # the Kant figure sits at the end of the section before
eq((f["3"]["sat_in_section"], f["3"]["article_section"]), (4, 5))               # the boundary figure sits in Mill's section; it is Knight's
assert f["3"]["sentences"][0].startswith("S04-") and f["3"]["seconds"] <= 60
assert f["6"]["chart"] and "4" not in f                                           # the illustrative SHAP chart is left out
has("\n".join(ctx["sb_figure_flags"]), "Figure 4 (a chart) is not in the video")
eq(ctx["sb_diagrams"], ["1", "2", "3", "5"])
eq(stage.pieces(ctx)[:7], ["menu", "figures", "diagram-1", "diagram-2", "diagram-3", "diagram-5", "beats-01"]); eq(stage.pieces(ctx)[-4:], ["lists", "clips", "report", "save"])

# ---- the diagram request for Figure 3, with a first answer that invents parts and numbers
s3 = f["3"]["sentences"]
good = {"title": "Figure 3: The risk and uncertainty boundary",
        "zones": [{"id": "z1", "label": "Risk zone, automated", "note": "Knowable probability distribution"},
                  {"id": "z2", "label": "Uncertainty zone, gated", "note": "Judgment required, human-owned"}],
        "boxes": [{"id": "b1", "zone": "z1", "label": "Confidence score"}, {"id": "b2", "zone": "z2", "label": "Human overseer"},
                  {"id": "b3", "zone": "", "label": "Regulator"}, {"id": "b4", "zone": "z9", "label": "Budget holder"}],
        "arrows": [{"from": "b3", "to": "z2", "label": "enforces boundary"}, {"from": "b4", "to": "z1", "label": "funds"}, {"from": "b4", "to": "nowhere", "label": ""}],
        "boundary": {"between": ["z1", "z2"], "gate": "The gate"},
        "stages": [{"sentence": s3[0], "show": ["z1", "b1"]}, {"sentence": s3[2], "show": ["z2", "boundary"]},
                   {"sentence": "S99-99", "show": ["b2"]}, {"sentence": s3[-1], "show": ["b2", "b3 -> z2"]}]}
bad = json.loads(json.dumps(good))
bad["boxes"][0]["label"] = "Kubernetes cluster"; bad["arrows"][0]["label"] = "fines of €35 million"
model = Model([bad, good, bad, bad, bad])                                        # figure 3: one retry; figure 5: fails three times
for n in ("1", "2"):                                                             # figures 1 and 2: a simple description, set directly
    ids = ctx["sb_figures"][n]["sentences"]
    ctx["sb_figures"][n]["diagram"] = fig.fix_diagram({"title": "Two conditions", "zones": [{"id": "z1", "label": "Condition", "note": ""}],
        "boxes": [{"id": "b1", "zone": "z1", "label": "Part one"}, {"id": "b2", "zone": "z1", "label": "Part two"}], "arrows": [],
        "boundary": {"between": [], "gate": ""}, "stages": [{"sentence": ids[0], "show": ["z1", "b1"]}, {"sentence": ids[-1], "show": ["b2"]}]}, ids)
steps.diagram(job, ctx, log, 3)
has(model.asked[-1].split("Your previous answer")[1], "Kubernetes", "35 million")
has(model.asked[-1], "Text in the figure: FIGURE 2", "RISK ZONE", s3[0] + " (")
d = ctx["sb_figures"]["3"]["diagram"]
eq(d["title"], "The risk and uncertainty boundary"); eq(d["zones"][1]["note"], "Judgement required, human-owned")       # X-03
eq([b["zone"] for b in d["boxes"]], ["z1", "z2", "", ""]); eq(len(d["arrows"]), 2)
eq([s["sentence"] for s in d["stages"]], [s3[0], s3[2], s3[-1]])
assert set(d["stages"][-1]["show"]) == {"b2", "b3>z2", "b3", "b4", "b4>z1"}                                             # nothing described is left undrawn
steps.diagram(job, ctx, log, 5)
assert "diagram" not in ctx["sb_figures"]["5"] and ctx["sb_figures"]["5"]["fallback"]                    # fallback: the article's figure, framed

# a number the figure itself shows is the article's own (Figure 5 showed 1848, 1921, 2024 and failed on them); an invented one is not
_d = {"title": "Mill 1848", "zones": [{"id": "z1", "label": "1848 Mill", "note": ""}], "boxes": [{"id": "b1", "zone": "z1", "label": "Mill 1848"}],
      "arrows": [], "boundary": {"between": [], "gate": ""}, "stages": [{"sentence": "S1", "show": ["z1"]}, {"sentence": "S2", "show": ["b1"]}]}
_im = {"caption": "Figure 5", "reading": {"labels": ["Mill 1848", "Knight 1921"], "summary": "three disciplines"}}
eq(fig.check_diagram(_d, _im, [], "Mill wrote in the year eighteen forty-eight."), [])
_d["boxes"][0]["label"] = "Mill 1853"
has("\n".join(fig.check_diagram(_d, _im, [], "Mill wrote.")), '"1853"')

# ---- section 4, planned around Figure 3; the stand-in repeats pilot mistakes first
rest = [r["id"] for r in voice["sentences"] if r["section"] == 4 and r["id"] not in s3]
def plan4(text):
    beats = [B(rest[0:1], "event", "Frank Knight publishes Risk, Uncertainty, and Profit", "1921")]
    beats += [B(rest[i:i + 2], "structure", "Risk and what follows", items=["Risk: measurable, insurable", "Uncertainty: judgement, a human"]) if i % 4 == 1
              else B(rest[i:i + 2], "statement", text="Measurable — so priceable") for i in range(1, len(rest), 2)]
    return {"music_mood": "measured", "beats": beats}
def plan4_bad(text):
    a = plan4(text)
    a["beats"][0] = B(rest[0:1], "event", "Knight", items=["1921: Knight publishes"])
    a["beats"][1]["items"] = ["Measurable", "Insurable", "the color of risk"]
    a["beats"][1]["title"] = "Analyzed risk (F037)"
    return a
model.answers += [plan4_bad, plan4]
steps.beats(job, ctx, log, 4)
ask = model.asked[-1]
has(ask.split("Your previous answer")[1], "for one event give the date in text"); hasnt(ask.split("Your previous answer")[1], "color", "British")     # spelling is Python's job
has(ask, "Figure 3 of the article is already placed as a diagram over " + s3[0], "[hint:", "Quotations this section may show")
hasnt(ask.split("Sentences (id")[1].split("Facts and analysis")[0], s3[0] + " (")
sec = ctx["sb_beats"]["4"]
eq(sec["problems"], []); eq([s for b in sec["beats"] for s in b["sentences"]], [r["id"] for r in voice["sentences"] if r["section"] == 4])
eq(sec["beats"][-1]["template"], "figure_diagram")
eq({b["text"] for b in sec["beats"] if b["template"] == "statement"}, {"Measurable, so priceable"})          # a dash is replaced by Python, never a retry

# ---- every other section: one beat per sentence pair; section 6 ends on Figure 5's fallback
for n in ctx["sb_sections"]:
    if n == 4:
        continue
    ids = [r["id"] for r in voice["sentences"] if r["section"] == n]
    covered = {s for v in ctx["sb_figures"].values() if not v["chart"] for s in v["sentences"]}
    free = [s for s in ids if s not in covered]
    groups, cur = [], []
    for s in free:
        if cur and (len(cur) == 2 or ids.index(s) != ids.index(cur[-1]) + 1):
            groups.append(cur); cur = []
        cur.append(s)
    if cur: groups.append(cur)
    if groups:
        model.answers.append({"music_mood": "", "beats": [B(g, "statement", text="A line that lands") if i % 2 else
                                                          B(g, "slot", title="A named person") for i, g in enumerate(groups)]})
    steps.beats(job, ctx, log, n)
# a beat that fails a check the model cannot fix drops to Statement, in its own narration, and is flagged; never a placeholder
nb = ctx["sb_beats"]["1"]["beats"][0]
nb["template"], nb["text"], nb["title"], nb["items"] = "chart", "", "Outcomes", ["Label: x", "Reality: y"]
nb["problems"] = ["drop: beat: a chart needs at least two items with a real number after the colon"]
nb_ids = list(nb["sentences"])
# a slot whose check somehow fails stays a slot (always valid); a failed number drops
sl = ctx["sb_beats"]["2"]["beats"][0]
sl["template"], sl["title"], sl["text"], sl["items"], sl["problems"] = "slot", "Frank Knight, 1885 to 1972", "", [], ['drop: beat: shows "1885", which is neither said nor in the facts']
nm = ctx["sb_beats"]["2"]["beats"][1]
nm["template"], nm["title"], nm["text"], nm["items"], nm["problems"] = "number", "model confidence", "98%", [], ['drop: beat: shows "98", which is neither said nor in the facts']
nm_ids = list(nm["sentences"])
steps.checks(job, ctx, log)
tl = ctx["sb_timeline"]
_by = {x["id"]: x for x in ld("script.json")["sentences"]}
tc = next(b for b in tl if b.get("sentences") == nb_ids)
eq((tc["template"], tc["family"], tc["fell_back"], tc["wanted"]), ("statement", "statement", True, "chart"))
eq(tc["text"], steps.narration_lines(nb_ids, _by)[0]); hasnt(tc["text"], "Outcomes"); eq(tc["items"], [])
tn = next(b for b in tl if b.get("sentences") == nm_ids)
eq((tn["template"], tn["fell_back"]), ("statement", True))
ts = next(b for b in tl if b.get("sentences") == list(sl["sentences"]))
eq((ts["template"], ts["family"], ts["fell_back"], ts["title"]), ("slot", "slot", False, "Frank Knight"))      # kept, without the unverified dates
has("\n".join(ctx["sb_flags"]), "fell back to Statement", "a chart needs at least two items")
assert not any(b["template"] in ("placeholder_card", "text_card", "template_needed") for b in tl)
# the variants Python picks from the shape of the beat
t, ti, tx, it, ex = steps.compose("number", "Willing to trust AI", "1 in 10", ["of drivers"])
eq((t, ex["pictogram"]), ("number", {"count": 1, "of": 10, "icon": "person"}))
assert "pictogram" not in steps.compose("number", "Incidents", "+55%", ["on 2024"])[4]
t, ti, tx, it, ex = steps.compose("process", "Clause to score", "gate after 2: Human gate; bypass 1 to 3: No review", ["1. Clause | contract text", "Model | scores risk", "Risk score"])
eq((t, tx, it[0]), ("diagram", "", "Clause | contract text")); eq(ex["gate"], {"after": 1, "text": "Human gate"}); eq(ex["bypass"], {"from": 0, "to": 2, "label": "No review"})
eq(ex["icons"], ["contract", "model", None])
t, ti, tx, it, ex = steps.compose("structure", "Boundary", "gate: Human gate", ["Risk zone: pricing, model", "Uncertainty zone: judgement, regulator"])
d = ex["diagram"]; eq((t, it), ("diagram", [])); eq([z["label"] for z in d["zones"]], ["Risk zone", "Uncertainty zone"]); eq(d["boundary"], {"between": ["z1", "z2"], "gate": "Human gate"})
eq([b["icon"] for b in d["boxes"]], [None, "model", None, "regulator"])
t, ti, tx, it, ex = steps.compose("ranking", "Controls", "most effective | least effective", ["Eliminate | a", "Substitute | b", "Redress | c"])
eq((ex["top_label"], ex["bottom_label"], ex["active"]), ("most effective", "least effective", 2))
eq(steps.compose("comparison", "", "", ["Manual | a", "Automated | b"])[4]["active"], 1)
eq(steps.compose("event", "x", "2018", [])[4], {})
eq(steps.narration_lines(["a", "b", "c", "d"], {k: {"text": f"Line {k}."} for k in "abcd"}), ["Line a.", "Line b.", "Line c."])
eq(steps.narration_lines(["a"], {"a": {"text": "The end. [NEXT EPISODE]"}}), ["The end."])
eq(steps.narration_lines(["a"], {"a": {"text": "word " * 80}})[0].endswith("..."), True)
eq(steps.narration_lines(["zz"], {}), [])                                                                         # no narration: the placeholder stays
f3 = next(b for b in tl if b.get("figure") == 3)
eq(f3["template"], "figure_diagram"); eq(f3["stages"][0]["at"], 0.0); assert f3["stages"][1]["at"] > 5 and f3["stages"][-1]["at"] < f3["seconds"]
f5 = next(b for b in tl if b.get("figure") == 5)
eq(f5["template"], "figure_frame"); eq(f5["image"], "image2.png"); has(f5["caption"], "Figure 5: three disciplines"); hasnt(f5["caption"], "—")
cards = [b for b in tl if b["template"] == "source_card"]
assert len(cards) >= 2 and all(len(c["items"]) <= 7 for c in cards) and cards[1]["first"] == 8, [(c["title"], len(c["items"])) for c in cards]   # VZ-01
hasnt(" ".join(cards[0]["items"]), "—")                                                                                # X-05
eq([s for b in tl for s in b.get("sentences", [])], [r["id"] for r in voice["sentences"]])
hasnt("\n".join(ctx["sb_flags"]), "Coverage")
has("\n".join(ctx["sb_flags"]), "Figure 5 is shown as the article's own image, framed")
steps.lists(job, ctx, log)
# ---- Rev 8: R-002 for beats (a number is on screen only once it has been said in this scene, by the end of the beat)
nb2 = B(["S10-01"], "number", "initiatives examined", "300")
has("\n".join(steps.check_beat(nb2, menu, times, L(["S10-01"]), "", "")), "has not said yet (R-002)")                     # in the facts only: not enough
eq([x for x in steps.check_beat(nb2, menu, times, L(["S10-01"]), "", "MIT examined 300 initiatives first.") if x.startswith("drop")], [])   # said earlier in the scene
# ---- Rev 8: clips (a scene is one clip, or several when it runs longer than the limit)
mk = lambda s, e, ids: {"beat": f"B{int(s):03d}", "template": "statement", "placed_by": "model", "start": float(s), "end": float(e), "sentences": ids, "title": "", "text": "x", "items": [], "facts": [], "analysis": []}
g = [mk(0, 25, ["a"]), mk(25, 45, ["b"]), mk(45, 75, ["c"]), mk(75, 90, ["d"])]
eq([[b["sentences"] for b in part] for part in steps.split_points(g, 60)], [[["a"], ["b"]], [["c"], ["d"]]])            # two clips of 45 s
eq(len(steps.split_points(g, 100)), 1)                                                                                   # within the limit: one clip
eq(len(steps.split_points([mk(0, 80, ["a"])], 60)), 1)                                                                   # one beat longer than the limit stays whole
eq(len(steps.split_points([mk(0, 40, ["a"]), mk(40, 80, ["b"]), mk(80, 130, ["c"])], 60)), 3)
steps.clips(job, ctx, log)
cl = ctx["sb_clips"]
scene_clips = [c for c in cl if c["template"] == "scene_clip"]
model_beats = [b for b in tl if b["placed_by"] == "model"]
eq([s["beat"] for c in scene_clips for s in c["steps"]], [b["beat"] for b in model_beats])                              # every beat is in one clip, in order
eq([c["template"] for c in cl if c["template"] != "scene_clip"], [b["template"] for b in tl if b["placed_by"] != "model"])   # the cards stay
for c in scene_clips:
    assert c["steps"][0]["start"] == c["start"] and c["steps"][-1]["end"] == c["end"], c["beat"]
    assert all(a["end"] == b["start"] for a, b in zip(c["steps"], c["steps"][1:])), c["beat"]                            # steps are contiguous
    assert c["seconds"] <= ctx["sb_clip_limit"] + 0.5 or len(c["steps"]) == 1, (c["beat"], c["seconds"])
eq(sum(c["seconds"] for c in scene_clips), round(sum(b["seconds"] for b in model_beats), 3))
assert all(c["beat"].startswith("C") for c in scene_clips) and len({c["beat"] for c in cl}) == len(cl)
steps.report(job, ctx, log)
md = (ep / "storyboard.md").read_text()
has(md, "share of planned beats", "figure_diagram", "redrawn as a staged diagram", "the article's image, framed", "stages: 3", "Clips (what Visuals draws)", "scene clips")
data = ld("storyboard.json")
assert data["timeline"][-1]["template"] == "end_screen"
assert data["clips"][-1]["template"] == "end_screen" and any(c["template"] == "scene_clip" for c in data["clips"]) and data["clip_max_s"] == 60.0
model.done()
print("storyboard: all tests pass")
