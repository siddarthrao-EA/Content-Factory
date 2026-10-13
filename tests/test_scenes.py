"""Scenes (the Script stage, rebuilt in Rev 8): the fix round on the pilot's material, plus the inventory-driven plan (figures, shape, hero), the rules
R-001 and R-002 and the scene list stop. The model is a scripted stand-in that makes the pilot's own mistakes, so the prompts themselves
are proven only by the first real run."""
import json
from helpers import Job, Model, context, eq, has, hasnt, log, world

ep = world()
from factory.stages.scenes import common, report, steps
from factory.stages import scenes as stage

job, ctx = Job(), context(ep)
pilot = json.loads((ep / "script.json").read_text())

# ---- V-01: a figure counts as the words it takes to say it
eq(common.spoken_words("In 2021 Zillow wrote down $304 million."), 12)
eq(common.spoken_words("See [NEXT EPISODE]."), 1)
# ---- S-05
assert "Kant" in common.name_stems("Kantian") and "MIT" in common.name_stems("MIT's") and "Knight" in common.name_stems("Knightian")

V = lambda what="the study's headline number", show="number": {"kind": "evidence", "show": show, "what": what}

def plan_answer(text):
    old = pilot
    hooks = [dict(h, opening=f"In {h['event_date']}, {h['event'][0].lower()}{h['event'][1:]}") for h in old["hooks"]]
    hooks[1]["facts"] = hooks[1]["facts"] + ["A076", "F999"]                  # an analysis id in facts, and an id that does not exist
    secs = [{"name": s["name"], "chapter": s["name"] if s["n"] != 10 else "What each role must decide", "kind": s["kind"], "purpose": "p",
             "words": {1: 150, 2: 250, 3: 250, 4: 250, 5: 0, 6: 200, 7: 150, 8: 150, 9: 150, 10: 100}[s["n"]],
             "figures": [], "shape": "data", "headings": []} for s in old["sections"]]
    return {"hooks": hooks, "chosen_hook": "hook_2", "why": "w", "thesis": old["thesis"], "title": "95%. 80%. 28%. Why 'autonomous' AI keeps failing",
            "promise": "Why do systems sold as autonomous keep failing to deliver?", "order_reason": "", "hero_figure": 0, "sections": secs, "sponsor_after": 4}

model = Model([plan_answer])
steps.plan(job, ctx, log)
p = ctx["script_plan"]
has(model.asked[0], "is not a scene", "not caused by", "spoken words", "visual first")
eq(len(model.asked), 1)                                                        # one attempt: nothing was sent back
eq([s["name"] for s in p["sections"]][4], "The Regulatory Convergence")        # S-02: the sponsor "section" is gone
eq(len(p["sections"]), 9); eq(p["sponsor_after"], 4)
eq(p["sections"][7]["facts"], [])                                               # part 2 fills the scenes' facts
eq(p["hooks"][1]["event_date"], "August 1, 2012")                               # X-02
assert "F999" not in p["hooks"][1]["facts"] and "A076" not in p["hooks"][1]["facts"]
has("\n".join(ctx["script_plan_flags"]), "section for the sponsor slot", "F999")
# ---- part 2: facts to scenes, in chunks that fit the window. The stand-in answers from the pilot's own scene lists (scene 5, the
# sponsor "section", is gone, so the later scenes are one lower), and makes the mistakes Python settles: a scene that does not exist
# (X-01), the same item twice, an analysis id filed as it should be.
import re as _re
pilot_scene = {}
for s in pilot["sections"]:
    for i in s["facts"] + s["analysis"]:
        pilot_scene.setdefault(i, []).append(s["n"] if s["n"] < 5 else s["n"] - 1)
def assign_answer(text):
    ids = _re.findall(r"^([FA]\d+):", text.split("Items (id: statement):")[1], _re.M)
    return {"assignments": [{"id": i, "scenes": pilot_scene.get(i, []) + ([99] if i == ids[0] else [])} for i in ids]}
chunks = ctx["script_chunks"]
assert len(chunks) >= 2 and all(len(c) <= steps.ASSIGN_CHUNK for c in chunks), len(chunks)
eq(stage.pieces(ctx)[:3], ["plan", "assign-01", "assign-02"]); eq(len(stage.pieces(ctx)), 15 + len(chunks) - 1 + 0)
mA = Model([assign_answer] * len(chunks))
for k in range(1, len(chunks) + 1):
    steps.assign(job, ctx, log, k)
has(mA.asked[0], "Scenes:", "1. ", "Rules:", "Items (id: statement):")
hasnt(mA.asked[0], "Thesis of the article")
mA.done()
mapped = {i for i in pilot_scene}
got = {i for s in ctx["script_plan"]["sections"] for i in s["facts"] + s["analysis"]}
eq(got, mapped)                                                                 # every item went to the scenes the stand-in named; scene 99 is gone
assert "F036" in ctx["script_plan"]["sections"][7]["facts"] and {"A047", "A048"} <= set(ctx["script_plan"]["sections"][7]["analysis"])
assert all(i.startswith("F") for s in ctx["script_plan"]["sections"] for i in s["facts"])
eq(ctx["script_plan"]["sections"][0]["facts"], sorted(ctx["script_plan"]["sections"][0]["facts"]))

# ---- a plan that must go back: the promise is the title, a chapter is missing a year
bad = plan_answer("")
bad["promise"] = bad["title"]
bad["hooks"][0]["event_date"] = "last year"
ctx_b = context(ep, "test-run-b")
m2 = Model([bad, plan_answer])
steps.plan(job, ctx_b, log)
has(m2.asked[1], "the promise must be one plain spoken sentence", "event_date must contain the year")
m2.done()
model = Model([])

# ---- sections
def sec(n, sentences):
    model.answers.append({"sentences": sentences})
    steps.scene(job, ctx, log, n)
    return ctx["script_sections"][str(n)]

words = lambda k: " ".join(["plain"] * k) + "."
out = sec(1, [
    {"text": "On August 1, 2012, Knight Capital Group experienced a software deployment error. [visual: a headline]", "facts": ["F087"], "analysis": [], "beat": "hook", "visual": V("the date", "event")},
    {"text": "The error cost the firm roughly $440 million (F089).", "facts": [], "analysis": [], "beat": "none", "visual": V("a screen showing 98% confidence")},
    {"text": "Why do systems sold as autonomous keep failing to deliver?", "facts": [], "analysis": [], "beat": "promise", "visual": V("the question", "statement")},
    {"text": "[SPONSOR SLOT]", "facts": [], "analysis": [], "beat": "none", "visual": V()},
    {"text": "The judgment was not analyzed, and 95% of pilots failed. " + words(95), "facts": ["F005", "A001"], "analysis": ["A001"], "beat": "none", "visual": V()}])
t = [s["text"] for s in out["sentences"]]
eq(t[0], "On August 1, 2012, Knight Capital Group experienced a software deployment error.")          # S-01, X-02
eq(t[1], "The error cost the firm roughly $440 million."); eq(out["sentences"][1]["facts"], ["F089"])  # an id in the text becomes a tag
eq(len(t), 4)                                                                                         # the sponsor line is not a sentence
has(t[3], "The judgement was not analysed, and 95 percent of pilots failed.")                          # X-03, P-13
eq(out["sentences"][1]["visual"]["what"], ""); has("\n".join(out["flags"]), "Python cleared the hint")   # S-04
eq(out["sentences"][3]["facts"], ["F005"]); eq(out["sentences"][3]["analysis"], ["A001"])
eq(out["problems"], []); eq(len(model.asked), 1)
has(model.asked[0], "Begin with this event, told as action in a full sentence: In August 1, 2012,", "about 9 sentences", "Do not read out the title", "Rules for the screen", "R-002" if False else "only after the narrator has said it")
for n in range(2, 9):
    budget = p["sections"][n - 1]["words"]
    sec(n, [{"text": words(budget // 2), "facts": [], "analysis": [], "beat": "none", "visual": V()}] * 2)

# ---- the ending: the hook's facts are allowed (S-03), questions are questions (S-06), the last line stands alone (S-12)
ending_bad = [
    {"text": "In August 2012 Knight Capital lost $440 million in 45 minutes. " + words(60), "facts": ["F087", "F088", "F089"], "analysis": [], "beat": "none", "visual": V()},
    {"text": "The Architect must decide where agency ends.", "facts": [], "analysis": ["A081"], "beat": "role_question", "visual": V()},
    {"text": "What must The Engineer build to hold that line?", "facts": [], "analysis": ["A081"], "beat": "role_question", "visual": V()},
    {"text": "Has The Principal priced that line into the business?", "facts": [], "analysis": ["A082"], "beat": "role_question", "visual": V()},
    {"text": "The next episode will cover design patterns in [NEXT EPISODE].", "facts": [], "analysis": [], "beat": "next_episode", "visual": V()}]
ending_good = json.loads(json.dumps(ending_bad))
ending_good[1]["text"] = "Where should The Architect end the system's agency?"
ending_good[4]["text"] = "That question has a practical answer. [NEXT EPISODE]"
model.answers.append({"sentences": ending_bad})
out = sec(9, ending_good)
note = model.asked[-1].split("Your previous answer")[1]
eq(len(model.asked), 10)
has(note, "each role_question sentence must be a real question", "standing alone after its full stop")
hasnt(note, "440", "not given to this section")                              # S-03: the hook's numbers are allowed
eq(out["problems"], []); eq(out["sentences"][-1]["text"], "That question has a practical answer. [NEXT EPISODE]")
has(model.asked[-2], "F087:", "Reframe it")
# the model leaves the marker out (the pilot's "The next chapter begins here."): Python adds it, no retry
from factory.stages.scenes import steps as _steps
lines = [{"text": "A real closing line.", "beat": "none"}, {"text": "The next chapter begins here", "beat": "next_episode"}]
_steps._put_marker_last(lines); eq(lines[-1]["text"], "The next chapter begins here. [NEXT EPISODE]")
lines = [{"text": "Where next?", "beat": "next_episode"}]; _steps._put_marker_last(lines); eq(lines[0]["text"], "Where next? [NEXT EPISODE]")
lines = [{"text": "Design patterns come in [NEXT EPISODE].", "beat": "next_episode"}]; _steps._put_marker_last(lines)
eq(lines[0]["text"], "Design patterns come in [NEXT EPISODE].")                    # a marker the model placed is left for the retry

# ---- editor: the pilot's 11 edits all carried "[visual: ...]" in the sentence (S-01)
old_edit = pilot["edits"]["accepted"][0]
assert "[visual:" in old_edit["text"]
model.answers.append({"edits": [
    {"sentence": "S01-03", "action": "replace", "text": "Why does software sold as autonomous keep failing? [visual: the question on screen]", "facts": [], "analysis": [], "visual": V("the question", "statement"), "reason": "plainer"},
    {"sentence": "S09-02", "action": "replace", "text": "The Architect decides where agency ends.", "facts": [], "analysis": ["A081"], "visual": V(), "reason": "shorter"},
    {"sentence": "S01-02", "action": "replace", "text": "The error cost the firm roughly $999 million.", "facts": ["F089"], "analysis": [], "visual": V(), "reason": "bigger"},
    {"sentence": "S09-05", "action": "delete", "text": "x", "facts": [], "analysis": [], "visual": V(), "reason": "cut"}]})
steps.editor(job, ctx, log)
has(model.asked[-1], "never inside text", "Do not turn a question into a statement")
steps.apply(job, ctx, log)
ed = ctx["script_edits"]
eq([e["sentence"] for e in ed["accepted"]], ["S01-03"])
eq(ctx["script_sections"]["1"]["sentences"][2]["text"], "Why does software sold as autonomous keep failing?")
why = {e["sentence"]: e["why"] for e in ed["rejected"]}
has(why["S09-02"], "question"); has(why["S01-02"], "999"); has(why["S09-05"], "next_episode")

# ---- report
report.report(job, ctx, log)
data = json.loads((ep / "script.json").read_text())
md = (ep / "script.md").read_text()
eq(data["title"], "95%. 80%. 28%. Why 'autonomous' AI keeps failing"); eq(data["sections"][8]["chapter"], "What each role must decide")
eq(data["sentences"][0]["visual"]["show"], "event")
assert all("[" not in s["text"].replace("[NEXT EPISODE]", "") for s in data["sentences"])
eq(data["sentences"][1]["words"], 12)                                          # "$440 million" is six spoken words
has(md, "Title (screen)", "Promise (spoken)", "chapter: What each role must decide"); hasnt(md, "Sponsor Slot (", "—")
# ---- a day the facts do not give is removed (ep02 opened "On 1 January 2021"; the article says "in 2021")
out = sec(1, [
    {"text": "On 3 August 2012, Knight Capital Group experienced a software deployment error.", "facts": ["F087"], "analysis": [], "beat": "hook", "visual": V("the date", "event")},
    {"text": "The error cost the firm roughly $440 million.", "facts": ["F089"], "analysis": [], "beat": "none", "visual": V()},
    {"text": "Why do systems sold as autonomous keep failing to deliver?", "facts": [], "analysis": [], "beat": "promise", "visual": V("the question", "statement")},
    {"text": "The judgment was not analyzed, and 95% of pilots failed. " + words(95), "facts": ["F005", "A001"], "analysis": ["A001"], "beat": "none", "visual": V()}])
eq(out["sentences"][0]["text"], "In August 2012, Knight Capital Group experienced a software deployment error.")
fp = {"sections": [], "sponsor_after": 1, "hooks": [{"id": "H001", "event_date": "January 1, 2021", "event": "The authority fined the tax office.",
      "opening": "On January 1, 2021, the authority fined the tax office.", "consequence": "", "facts": ["F1"]}]}
notes = []
steps.fix_plan(fp, {"F1": {"statement": "The authority fined the tax office in 2021.", "quote": ""}}, {}, notes)
eq((fp["hooks"][0]["event_date"], fp["hooks"][0]["opening"]), ("2021", "In 2021, the authority fined the tax office.")); has(" ".join(notes), "more exact than the facts")
# list numbering in a visual hint is not a figure (ep02: five hints for "1. Eliminate" ... "5. Redress" were cleared)
_sent, _facts = {"text": "Eliminate the hazard first.", "visual": {"what": "1. Eliminate"}}, [{"statement": "Five levels of control exist.", "quote": ""}]
eq(common.hint_numbers_ok(_sent, "Eliminate the hazard first."), True)
_sent["visual"]["what"] = "A bar of 73 percent"
eq(common.hint_numbers_ok(_sent, "Eliminate the hazard first."), False)           # a real stray number is still caught
eq(common.hint_numbers_ok(_sent, "Eliminate the hazard first. It cut 73 percent of cases."), True)   # R-002: said, so it may be shown
eq(common.hint_numbers_ok({"text": "x", "visual": {"what": "5 levels"}}, "Five levels of control exist."), True)   # a number said as a word
model.done()

# ---- Rev 8: the plan reads the inventory (figures, shape, hero), R-001 for the title, the scene list file and the stop
import factory.stages.ingest.inventory as inventory
inv = {"scenes": [{"n": 1, "level": 3, "title": "Opening", "words": 300, "figures": [1, 2], "numbers": {"money": 0, "percent": 2, "year": 1, "other": 3},
                   "quotes": [], "lead_ins": ["Ability, architecturally, is a measurement layer"], "ordinal_run": False}],
       "figures": [{"figure": 1, "file": "a.png", "block": 3, "caption": "Figure 1. Use against trust.", "kind": "diagram", "summary": "A bar chart."},
                   {"figure": 2, "file": "b.png", "block": 5, "caption": "Figure 2. Three layers.", "kind": "diagram", "summary": "Three stacked layers."}],
       "hero_candidates": [{"figure": 2, "score": 5}], "totals": {}}
(ep / "inventory.json").write_text(json.dumps(inv))
ctx_c = context(ep, "test-run-c")
first = plan_answer("")
first["title"] = "66%. 46%. 9%. Why trust carries a price"; first["promise"] = "This video establishes why trust carries a price."
first["hero_figure"] = 9                                              # no such figure: Python settles it, no retry for it
for s in first["sections"]:
    s["figures"] = [1, 7] if s["name"] == first["sections"][0]["name"] else []                # figure 7 does not exist; figure 2 is left out
fixed = plan_answer("")
fixed["title"] = "$440 million. Why trust carries a price"; fixed["promise"] = "This video establishes why trust carries a price."
fixed["hero_figure"] = 2
for k, s in enumerate(fixed["sections"]):
    s["figures"] = [1, 2] if k == 0 else []
    s["shape"] = "cause_chain" if k == 1 else "data"
m3 = Model([first, fixed])
steps.plan(job, ctx_c, log)
has(m3.asked[0], "HEADINGS", "Figure 2 (diagram)", "bold lead-ins Ability, architecturally", "HERO CANDIDATES", "The unit follows the claim")
has(m3.asked[1], "every figure of the article must be assigned to a scene", "not assigned: 2", 'is not an amount of money (R-001)')
pc = ctx_c["script_plan"]
eq(pc["hero_figure"], 2); eq(pc["sections"][0]["figures"], [1, 2]); eq(pc["sections"][1]["shape"], "cause_chain")
m3.done()
# a shape outside the list, and a hero figure that does not exist, are Python's to settle
odd = {"hooks": [], "sections": [{"name": "s", "figures": [1, 5], "shape": "story", "facts": [], "analysis": [], "words": 90, "chapter": "c"}],
       "sponsor_after": 1, "hero_figure": 5}
notes = []; steps.fix_plan(odd, {}, {}, notes, {1, 2})
eq((odd["sections"][0]["figures"], odd["sections"][0]["shape"], odd["hero_figure"]), ([1], "data", 0)); has(" ".join(notes), "do not exist were dropped")
# the scene writer is told the figures, the shape and the screen rules
ctx_c["script_plan"]["sections"][0]["shape"] = "contrast"
ctx_c["script_plan"]["sections"][0]["facts"] = ["F005", "F087"]; ctx_c["script_plan"]["sections"][0]["analysis"] = ["A001"]   # what part 2 would have given it
m4 = Model([{"sentences": [
    {"text": "On August 1, 2012, Knight Capital Group experienced a software deployment error.", "facts": ["F087"], "analysis": [], "beat": "hook", "visual": V("the date", "event")},
    {"text": "Why do systems sold as autonomous keep failing to deliver?", "facts": [], "analysis": [], "beat": "promise", "visual": V("the question", "statement")},
    {"text": "The judgment was not analyzed, and 95% of pilots failed. " + words(95), "facts": ["F005"], "analysis": ["A001"], "beat": "none", "visual": V("a bar of 95 percent")}]}])
steps.scene(job, ctx_c, log, 1)
has(m4.asked[0], "Figure 1 of the article is shown in this scene", "Figure 2 of the article is shown", "hero figure", "contrast (it draws best as: comparison)",
    "The screen adds to the sentence")
eq(ctx_c["script_sections"]["1"]["sentences"][2]["visual"]["what"], "a bar of 95 percent")      # R-002: said in the sentence itself, so it stays
m4.done()
# the report writes the scene list; the stop ends the run once and the resumed run goes on
ctx_d = context(ep, "test-run-d")
ctx_d["script_plan"] = ctx["script_plan"]; ctx_d["script_sections"] = ctx["script_sections"]
report.report(job, ctx_d, log)
txt = (ep / "scenes.txt").read_text()
has(txt, "S01 |", "--- sponsor slot (60 s) ---", "shape | hero")
(ep / "inventory.json").unlink()
from factory.runner.core import StopRun
eq(stage.pieces(ctx_d, "datadomine")[-1], "save")
import factory.stages.scenes.common as _c
_orig = _c.settings
_c.settings = lambda ch: {**_orig(ch), "approve": True}
import factory.stages.scenes as _s
_s.settings = _c.settings
eq(_s.pieces(ctx_d, "datadomine")[-1], "approve")
try:
    steps.approve(job, ctx_d, log); raise AssertionError("the stop did not stop")
except StopRun as e:
    has(str(e), "scene list is ready", "factory approve")
steps.approve(job, ctx_d, log)                                                  # resumed: it goes on
_c.settings = _orig; _s.settings = _orig

# ---- Rev 8 speed work: Python files the facts under the scenes (no model call), from each scene's headings
ing = json.loads((ep / "ingest.json").read_text())
secs_in_ing = sorted({x["section"] for x in ing["facts"] + ing["analysis"]})
inv2 = {"scenes": [{"n": n, "title": f"Heading {n}"} for n in range(1, 13)], "figures": [], "hero_candidates": [], "totals": {}}
mk = lambda name, hs: {"name": name, "chapter": name, "kind": "body", "purpose": "p", "words": 150, "figures": [], "shape": "data", "headings": hs, "facts": [], "analysis": []}
# the plan's headings are repaired: one that does not exist is dropped, one no scene covers goes to the scene before it
pl = {"hooks": [], "sponsor_after": 1, "hero_figure": 0, "sections": [mk("A", [1, 2, 99]), mk("B", [4, 5]), mk("C", [7, 8, 9, 10, 11, 12])]}
notes = []; steps.fix_plan(pl, {}, {}, notes, None, {n for n in range(1, 13)})
eq([s["headings"] for s in pl["sections"]], [[1, 2, 3], [4, 5, 6], [7, 8, 9, 10, 11, 12]]); has(" ".join(notes), "heading 3 was in no scene", "heading 6 was in no scene")
eq(steps.section_scenes(pl, inv2["scenes"]), {1: [1], 2: [1], 3: [1], 4: [2], 5: [2], 6: [2], 7: [3], 8: [3], 9: [3], 10: [3], 11: [3], 12: [3]})
# a plan made before the field existed: one scene a heading when the counts agree, else the closest name
old_plan = {"sections": [{"name": f"S{i}", "chapter": f"S{i}"} for i in range(1, 13)]}
eq(steps.section_scenes(old_plan, inv2["scenes"])[5], [5])
fz = {"scenes": [{"n": 1, "title": "Where trust starts"}, {"n": 2, "title": "The economic theory"}],
      "x": 0}
eq(steps.section_scenes({"sections": [{"name": "The economic theory of trust", "chapter": "Economic theory"}, {"name": "Where trust starts, an accepted vulnerability", "chapter": "Trust starts"}, {"name": "zzz", "chapter": "zzz"}]}, fz["scenes"]), {1: [2], 2: [1]})
# assign: no model call when every section is covered; an analysis point takes the facts it rests on
(ep / "inventory.json").write_text(json.dumps(inv2))
ctx_e = context(ep, "test-run-e")
ctx_e["script_plan"] = {**ctx["script_plan"], "sections": [mk("A", list(range(1, 5))), mk("B", list(range(5, 9))), mk("C", list(range(9, 13)))],
                         "hooks": []}
ctx_e["script_plan_flags"] = []; ctx_e["script_chunks"] = [[x["id"] for x in ing["facts"] + ing["analysis"] if x["section"] <= 12]]
mE = Model([])
steps.assign(job, ctx_e, log, 1)
mE.done()
got = {i for s in ctx_e["script_plan"]["sections"] for i in s["facts"] + s["analysis"]}
eq(got, {x["id"] for x in ing["facts"] + ing["analysis"] if x["section"] <= 12} | {u for x in ing["analysis"] if x["section"] <= 12 for u in x.get("uses", []) if u[0] in "FA" and u[1:].isdigit()})
sc = {s["name"]: s for s in ctx_e["script_plan"]["sections"]}
a_item = next(x for x in ing["analysis"] if x["uses"] and x["section"] <= 4)
assert a_item["id"] in sc["A"]["analysis"] and all(u in sc["A"]["facts"] + sc["A"]["analysis"] for u in a_item["uses"])
assert all(i.startswith("F") for i in sc["B"]["facts"]) and sc["B"]["facts"] == sorted(sc["B"]["facts"])
# a section no scene covers goes to the model, and only those items
ctx_f = context(ep, "test-run-f")
ctx_f["script_plan"] = {**ctx["script_plan"], "sections": [mk("A", list(range(1, 4))), mk("B", list(range(4, 12)))], "hooks": []}   # heading 12 is in no scene
ctx_f["script_plan_flags"] = []
rest = [x["id"] for x in ing["facts"] + ing["analysis"] if x["section"] == 12]
ctx_f["script_chunks"] = [[x["id"] for x in ing["facts"] + ing["analysis"] if x["section"] <= 12]]
mF = Model([lambda text: {"assignments": [{"id": i, "scenes": [2]} for i in rest]}])
steps.assign(job, ctx_f, log, 1)
mF.done()
eq(len(mF.asked), 1); assert all(f"{i}:" in mF.asked[0].split("Items (id: statement):")[1] for i in rest)
hasnt(mF.asked[0].split("Items (id: statement):")[1], "F001:")
(ep / "inventory.json").unlink()
print("scenes: all tests pass")
