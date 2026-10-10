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
assert "event_card" in pick and "photo_frame" not in pick and "figure_diagram" not in pick
assert all(t["tool"] == "manim" for t in menu["templates"].values())
hasnt(steps.menu_text(menu), "photo_frame"); has(steps.menu_text(menu), "event_card", "do not use it for a plain list")

# ---- the pilot's failed beats, checked again
eq(chk(B(["S01-01"], "event_card", "MIT Project NANDA examines more than 300 AI initiatives", "2025")), [])            # SB-01
has(chk(B(["S01-01"], "timeline", "Project NANDA", items=["2025: MIT examines 300+ initiatives"]))[0], "use event_card")
q = ["1. Does the system reason under genuine uncertainty?", "2. Does the system act, or does a human?", "3. Is the boundary at the risk and uncertainty line?"]
eq(chk(B(["S09-02", "S09-03"], "process_flow", "Three questions", items=q)), [])                                           # SB-02
eq(chk(B(["S03-03", "S03-04"], "concept_diagram", "Kant's two conditions", items=["Component 1: self-legislation", "Component 2: committed action"])), [])
eq(chk(B(["S10-01"], "big_number", "enterprise generative AI initiatives examined", "300")), [])                          # SB-03: said aloud
eq(chk(B(["S07-04"], "kinetic_text", text="A forecast 3 to 6 months forward")), [])                                       # "three to six" is said
has(chk(B(["S04-08"], "big_number", "model confidence", "98%"))[0], 'shows "98"')                                         # still caught
long = B(["S01-07", "S01-08"], "bar_chart", "Enterprise AI outcomes", items=["RAND, projects failing: 80%", "Gartner, use cases failing: 72%"])
p = chk(long); assert any(x.startswith("hold:") for x in p) and steps.retry_worthy([x for x in p if x.startswith("hold:")]) == []   # SB-04: 19 s on a 12 s chart is a flag
eq(chk(B(["S04-15"], "process_flow", "The gate", items=["A score arrives", "A human reviews"])), [])                        # 14 s on 12 s: within 25%, nothing at all
has("\n".join(chk(B(["S02-09"], "cost_accumulator", "The Economic Gap", items=["Label", "Reality", "The Gap"]))), "needs a number after the colon")   # SB-08 (pilot B016)
has("\n".join(chk(B(["S01-07", "S01-08"], "bar_chart", "Outcomes", items=["RAND failure: 80%", "Gartner budget: $28"]))), "same unit")
has("\n".join(chk(B(["S08-08"], "role_triptych", items=["Headcount: cut", "CEO: spoke", "Issue: forecasting"]))), "only for the Architect")          # VZ-05 (pilot B060)
eq(chk(B(["S10-03", "S10-04", "S10-05"], "role_triptych", items=["Architect: where agency ends", "Engineer: the mechanism", "Principal: the price"])), [])
# SB-05: only the article's quotations, word for word
barton = "the unpredictability in forecasting home prices far exceeds what we anticipated"
assert any(barton in steps.norm(x) for x in steps.quotations(L(["S07-10"])))
eq(chk(B(["S07-10"], "quote_card", "Rich Barton, Zillow", "The unpredictability in forecasting home prices far exceeds what we anticipated.")), [])
has("\n".join(chk(B(["S07-10"], "quote_card", "Rich Barton, Zillow", "Forecasting home prices was far less predictable than Zillow expected."))), "copied word for word")
has("\n".join(chk(B(["S03-02"], "document_highlight", "Kant, Groundwork", "Autonomy is stricter than modern marketing implies."))), "copied word for word")     # pilot B022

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
eq(stage.pieces(ctx)[:7], ["menu", "figures", "diagram-1", "diagram-2", "diagram-3", "diagram-5", "beats-01"])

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
    beats = [B(rest[0:1], "event_card", "Frank Knight publishes Risk, Uncertainty, and Profit", "1921")]
    beats += [B(rest[i:i + 2], "concept_diagram", "Risk and what follows", items=["Measurable", "Insurable", "Priceable"]) if i % 4 == 1
              else B(rest[i:i + 2], "kinetic_text", text="Measurable — so priceable") for i in range(1, len(rest), 2)]
    return {"music_mood": "measured", "beats": beats}
def plan4_bad(text):
    a = plan4(text)
    a["beats"][0] = B(rest[0:1], "timeline", "Knight", items=["1921: Knight publishes"])
    a["beats"][1]["items"] = ["Measurable", "Insurable", "the color of risk"]
    a["beats"][1]["title"] = "Analyzed risk (F037)"
    return a
model.answers += [plan4_bad, plan4]
steps.beats(job, ctx, log, 4)
ask = model.asked[-1]
has(ask.split("Your previous answer")[1], "use event_card"); hasnt(ask.split("Your previous answer")[1], "color", "British")     # spelling is Python's job
has(ask, "Figure 3 of the article is already placed as a diagram over " + s3[0], "[hint:", "Quotations this section may show")
hasnt(ask.split("Sentences (id")[1].split("Facts and analysis")[0], s3[0] + " (")
sec = ctx["sb_beats"]["4"]
eq(sec["problems"], []); eq([s for b in sec["beats"] for s in b["sentences"]], [r["id"] for r in voice["sentences"] if r["section"] == 4])
eq(sec["beats"][-1]["template"], "figure_diagram")
eq({b["text"] for b in sec["beats"] if b["template"] == "kinetic_text"}, {"Measurable, so priceable"})          # a dash is replaced by Python, never a retry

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
        model.answers.append({"music_mood": "", "beats": [B(g, "kinetic_text", text="A line that lands") if i % 2 else
                                                          B(g, "thesis_card", text="A line that lands on a dark band") for i, g in enumerate(groups)]})
    steps.beats(job, ctx, log, n)
# a beat the planner could not give a template becomes a text card of its own narration, never a "template needed" card
nb = ctx["sb_beats"]["1"]["beats"][0]
nb["template"], nb["text"], nb["title"], nb["items"] = "template_needed", "A montage of logos", "", []
nb_ids = list(nb["sentences"])
steps.checks(job, ctx, log)
tl = ctx["sb_timeline"]
_by = {x["id"]: x for x in ld("script.json")["sentences"]}
tc = next(b for b in tl if b.get("sentences") == nb_ids)
eq(tc["template"], "text_card"); eq(tc["wanted"], "template_needed")
eq(tc["text"], steps.narration_lines(nb_ids, _by)[0]); hasnt(tc["text"], "montage")
assert len(tc["items"]) == len(nb_ids[:3]) - 1 and all(x in " ".join(_by[i]["text"] for i in nb_ids) for x in tc["items"][:1])
has("\n".join(ctx["sb_flags"]), "template needed: A montage of logos")                                        # still told what was wanted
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
steps.report(job, ctx, log)
md = (ep / "storyboard.md").read_text()
has(md, "share of planned beats", "figure_diagram", "redrawn as a staged diagram", "the article's image, framed", "stages: 3")
data = ld("storyboard.json")
assert data["timeline"][-1]["template"] == "end_screen"
model.done()
print("storyboard: all tests pass")
