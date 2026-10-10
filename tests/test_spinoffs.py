"""Spin-offs: the fix round on the pilot's material. The model is a scripted stand-in that repeats the pilot's
own mistakes (ids printed inside posts, ids in the wrong list, an analysis item as the "finding"), so the
prompts themselves (P-03, P-05, P-07, P-10) are proven only by the first real run."""
import json
from helpers import SOURCE, Job, Model, context, eq, has, hasnt, log, world

ep = world()
from factory.stages.spinoffs import blog, common, meta, report, social
from factory.stages import spinoffs as stage

job, ctx = Job(), context(ep)
pilot = json.loads((ep / "spinoffs.json").read_text())
old_posts = {p["id"]: p for p in pilot["posts"]}

# ---- Python's own repairs
eq(common.clean("Pilots fail at a rate of 95 percent (F005). It is a approximately 25 percent fall; judgment matters. F096. A076."),
   ("Pilots fail at a rate of 95%. It is an approximately 25% fall; judgement matters.", ["F005", "F096", "A076"]))
eq(len(common.sentences("Zillow Group Inc. lost $304 million in Q3. The U.S. market moved. Was it risk? No.")), 4)
eq(common.title_examples(common.profile_text("datadomine")), ["95%. 80%. 28%. Why 'autonomous' AI keeps failing"])

# ---- ideas: the pilot's answer, with its ids in the wrong lists (three attempts were lost to this)
ideas = json.loads(json.dumps(pilot["ideas"]))
ideas[0]["facts"] = ["F005", "A004", "A001"]; ideas[0]["analysis"] = []
ideas[5]["facts"] = ["F064", "A062", "F555"]
model = Model([{"ideas": ideas}])
social.ideas(job, ctx, log)
eq(len(model.asked), 1)
eq(ctx["spin_ideas"][0]["facts"], ["F005"]); eq(ctx["spin_ideas"][0]["analysis"], ["A004", "A001"])
has("\n".join(ctx["spin_ideas_flags"]), "F555"); hasnt("\n".join(ctx["spin_ideas_flags"]), "A004")

# ---- pick (P-11, P-15): the pilot left I7 and I8 unused; both are rated 5 for LinkedIn
ctx["spin_ideas"][5]["analysis"], keep = [], ctx["spin_ideas"][5]["analysis"]      # I6 with no analysis may not go to LinkedIn
social.pick(job, ctx, log)
picks = ctx["spin_picks"]
assert "I6" not in picks["linkedin"] and len(picks["linkedin"]) == 4 and len(picks["x"]) == 4
assert "I8" in picks["linkedin"], picks                                           # the EU AI Act part is now covered
facts, analysis, _ = common.material(ctx)
covered = set().union(*[social.parts_of(i, facts, analysis) for i in ctx["spin_ideas"] if i["id"] in picks["linkedin"]])
assert len(covered) >= 5, covered
ctx["spin_ideas"][5]["analysis"] = keep

# ---- a LinkedIn post exactly as the pilot wrote it: ids in brackets after every sentence (P-01)
first = next(i for i in ctx["spin_ideas"] if i["id"] == picks["linkedin"][0])
filler = " This matters for every budget you sign." * 15
bad = {"opening": "Enterprise generative AI pilots fail at a rate of 95 percent. (F005)",
       "rest": "This failure rate is not a result of poor model quality. (A004) Instead, a structural gap exists. (A004)" + filler,
       "facts": ["F005", "A004"], "analysis": ["A004"]}
ctx["spin_picks"]["linkedin"][0] = "I1"
model.answers.append(bad)
social.post(job, ctx, log, "linkedin", 1)
post = ctx["spin_posts"]["linkedin-01"]
eq(len(model.asked), 2); eq(post["problems"], [])
hasnt(post["text"], "F005", "A004", "(", "percent"); has(post["text"], "95%")
eq(post["facts"], ["F005"]); eq(post["analysis"], ["A004"])
has(model.asked[-1], "The ids go here and only here")
# a number that no fact gives still goes back to the model
model.answers += [{"text": "Pilots fail 97% of the time.", "facts": ["F005"], "analysis": []}, {"text": "Pilots fail 95% of the time.", "facts": ["F005"], "analysis": []}]
ctx["spin_picks"]["x"][0] = "I1"
social.post(job, ctx, log, "x", 1)
has(model.asked[-1], 'states "97"')

# ---- video post (P-10): the ending's material is allowed, and the closing is in the request
script = json.loads((ep / "script.json").read_text())
end = script["sections"][-1]
model.answers.append({"text": "The video shows why a system needs a line between what it may decide and what a person must. " + "", "facts": [], "analysis": [end["analysis"][0]]})
social.video_post(job, ctx, log, "x")
eq(ctx["spin_posts"]["x-video"]["problems"], []); has(model.asked[-1], "The video closes with:", end["analysis"][0] + ":")

# ---- blog plan: the pilot's plan, with its faults (A009 as the finding; 23 facts in one section)
old = pilot["blog"]["plan"]
def blog_plan(paras):
    p = {"argument": "The label autonomous hides a boundary you must price.", "title": old["title"], "deck": old["deck"],
         "sections": [{"heading": s["heading"], "purpose": s["purpose"], "paragraphs": k, "facts": list(s["facts"]), "analysis": list(s["analysis"])}
                      for s, k in zip(old["sections"], paras)],
         "stats": json.loads(json.dumps(old["stats"])), "stats_after": 1, "finding_after": 9, "figure_after": 3,
         "finding": {"text": "The gap is priceable.", "source_label": "Analysis", "fact": "A009"},
         "action": {"header": old["action"]["header"], "paragraphs": 2, "facts": [], "analysis": list(old["action"]["analysis"])},
         "figure": dict(old["figure"])}
    p["stats"][0]["fact"] = "fact F005"
    return p
model.answers += [blog_plan([4, 5, 5, 5, 4]), blog_plan([3, 3, 3, 3, 2])]
blog.plan(job, ctx, log)
p = ctx["spin_blog_plan"]
has(model.asked[-1], "the plan has 25 paragraphs in all; it needs 13 to 17"); has(model.asked[-2], "one line of argument", "F005 (sourced)", "F001 (unsourced)")
hasnt(model.asked[-1].split("Your previous answer")[1], "A009", "do not exist")
assert all(len(s["facts"]) <= 6 and len(s["analysis"]) <= 4 for s in p["sections"])       # the cap, by Python
eq(p["sections"][0]["words"], 195); eq(p["stats"][0]["fact"], "F005")
eq(p["finding"]["omit"], "it rests on no fact"); eq(p["finding_after"], 5)
has("\n".join(ctx["spin_blog_plan_flags"]), "finding callout is left out")

# ---- blog parts: one long block becomes paragraphs of 2 to 4 sentences (P-04); ids leave the text (P-01)
eq(stage.pieces(ctx, "datadomine").count("blog-06"), 1)
def part_answer(n, text, f=(), a=()):
    model.answers.append({"paragraphs": [{"text": text, "facts": list(f), "analysis": list(a)}]})
    blog.part(job, ctx, log, n)
    return ctx["spin_blog_parts"][str(n)]
sent = "The label hides a line that you must price before you sign anything at all today. "
one = part_answer(1, "Roughly 95 percent of pilots failed to produce value (F005). " + sent * 10, f=["A004"])
eq(one["problems"], []); eq([len(common.sentences(x["text"])) for x in one["paragraphs"]], [4, 4, 3])
eq(one["paragraphs"][0]["facts"], ["F005"]); eq(one["paragraphs"][0]["analysis"], ["A004"]); hasnt(one["paragraphs"][0]["text"], "F005", "percent")
for n in range(2, 6):
    part_answer(n, "One can see the gap in every deck that a vendor has ever shown to a board of directors. " * round(p["sections"][n - 1]["words"] / 19))
has("\n".join(ctx["spin_blog_parts"]["2"]["flags"]), 'never speaks to the reader as "you"'); eq(ctx["spin_blog_parts"]["1"]["flags"], [])
part_answer(6, sent * 8)
asked = len(model.asked)
short = part_answer(3, "This part is far too short, and you can see that at once. " * 2)         # length is a flag, never a retry
eq(len(model.asked) - asked, 1); eq(short["problems"], []); has("\n".join(short["flags"]), "it was planned at about")

blog.page(job, ctx, log)
html = (ep / "spinoffs" / "blog.html").read_text()
hasnt(html, '<div class="finding-block"', "F005"); has(html, "stat-row", "based on 52 executive interviews")
has(html, "MIT Project NANDA, The GenAI Divide: State of AI in Business 2025 (2025), based on")       # X-05
has("\n".join(ctx["spin_blog"]["flags"]), "no finding callout")
assert html.count("—") <= (SOURCE / "theme" / "cab-article.html").read_text().count("—"), "the engine added an em dash to the blog page"

# ---- YouTube metadata (P-07, P-08, P-09, S-15)
same = [{"text": "95%. 80%. 28%. Why 'autonomous' AI keeps failing", "facts": ["F005", "F010", "F012"]},
        {"text": "95%. 80%. 28%. Why the autonomy gap prevents AI ROI", "facts": ["F005", "F010", "F012"]},
        {"text": "95%. 80%. 28%. Why enterprise AI fails to deliver value", "facts": ["F005", "F010", "F012"]}]
good = [{"text": "$440 million. 45 minutes. Why did nobody stop the trade?", "facts": ["F089", "F088"]},
        {"text": "95 percent. 80 percent. Why does enterprise AI fail to deliver value?", "facts": ["F005", "F010"]},
        {"text": "$304 million. 25%. How did a pricing model sink Zillow Offers?", "facts": ["F082", "F084"]}]
rest = {"hook_lines": [{"text": "The video shows where the line between risk and uncertainty belongs (A031).", "facts": []},
                       {"text": "It ends on what each role must decide.", "facts": []}], "tags": ["enterprise AI"] * 8}
model.answers += [{"titles": same, **rest}, {"titles": good, **rest}]
meta.write(job, ctx, log)
note = model.asked[-1].split("Your previous answer")[1]
has(note, "is the example from the voice profile", "every title uses the same numbers")
eq(ctx["spin_meta"]["answer"]["titles"][1]["text"], "95%. 80%. Why does enterprise AI fail to deliver value?")   # P-13
hasnt(ctx["spin_meta"]["answer"]["hook_lines"][0]["text"], "A031")
# ep02: the model wrote the hook lines as one block of two sentences; Python splits it, with no retry
asked = len(model.asked)
model.answers += [{"titles": good, "hook_lines": [{"text": "This video shows where harm is priced. It then asks who pays for it.", "facts": []}], "tags": ["enterprise AI"] * 8}]
meta.write(job, ctx, log)
eq(len(model.asked) - asked, 1); eq([x["text"] for x in ctx["spin_meta"]["answer"]["hook_lines"]], ["This video shows where harm is priced.", "It then asks who pays for it."])
from factory.stages.spinoffs import meta as meta_mod
meta_mod._check_link = lambda url, timeout: "couldn't check (the site answered 403)" if "gartner" in url or "rand" in url else "ok"
script["sections"][4]["chapter"] = "Where the law draws the line"
(ep / "script.json").write_text(json.dumps(script))
meta.build(job, ctx, log)
m = ctx["spin_meta"]
names = [c["name"] for c in m["chapters"]]
assert "Sponsor Slot" not in names and "Where the law draws the line" in names, names       # the pilot's zero-length section is skipped
blocked = [f for f in m["flags"] if "could not be checked automatically" in f]
eq(len(blocked), 1); has(blocked[0], "Open each by hand once"); eq(sum("couldn't check" in f for f in m["flags"]), 0)
hasnt(m["description"], "—", "couldn't check")

report.report(job, ctx, log)
md = (ep / "spinoffs.md").read_text()
data = json.loads((ep / "spinoffs.json").read_text())
has(md, "Parts of the article that no post and no blog section draws on"); hasnt(md, "Finding ·")
assert isinstance(data["untouched_parts"], list)
model.done()
print("spinoffs: all tests pass")
