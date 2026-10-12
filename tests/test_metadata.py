"""Metadata (ported from Spin-offs in Rev 8): titles with R-001, chapters from the scenes, sources, and the files it writes.
The model is a scripted stand-in; the prompt itself is proven only by the first real run."""
import json
from helpers import Job, Model, context, eq, has, hasnt, log, world

ep = world()
from factory.stages import metadata as stage
from factory.stages.metadata import report, steps

job, ctx = Job(), context(ep)
script = json.loads((ep / "script.json").read_text())
ing = json.loads((ep / "ingest.json").read_text())
eq(stage.pieces(ctx), ["titles", "build", "report", "save"]); eq(stage.kind_for("titles") in ("model", "model-loaded"), True); eq(stage.kind_for("build"), "light")

used = []
for s in script["sentences"]:
    for f in s["facts"]:
        if f not in used:
            used.append(f)
facts = {f["id"]: f for f in ing["facts"]}
used = [f for f in used if f in facts]
nums = [f for f in used if any(c.isdigit() for c in facts[f]["statement"])][:3]
assert len(nums) >= 2, nums

def good(text, fid):
    return {"text": text, "facts": [fid]}

def answer(titles):
    return {"titles": titles, "hook_lines": [good("Knight Capital lost money within minutes.", used[0]), good("The firm had no gate on its trading code.", used[0])],
            "tags": [f"tag {i} about architecture" for i in range(10)]}

# a promise about a price: the numbers of a title must be money (R-001)
script["promise"] = "This video establishes why an autonomous system carries a price."
(ep / "script.json").write_text(json.dumps(script))
percent_title = {"text": "95%. 80%. Why autonomous AI has a price", "facts": nums[:2]}
same_title = {"text": "95%. 80%. Why autonomous AI keeps failing", "facts": nums[:2]}
from factory.textfix import numbers_in
money = lambda fid: "$" + numbers_in(facts[fid]["statement"], raw=True)[0][1]
m = Model([answer([percent_title, same_title, good("95%. 80%. 28%. Why autonomous systems fail", nums[0])]),
           answer([good(f"{money(nums[0])}. Why a firm pays for an autonomous system", nums[0]), good(f"{money(nums[1])}. Why autonomous AI has a price", nums[1]),
                   good(f"{money(nums[2])}. Why architecture is strategy", nums[2]) if len(nums) > 2 else good("Why architecture is strategy", nums[0])])])
steps.titles(job, ctx, log)
first_note = m.asked[1].split("Your previous answer")[1]
has(first_note, "is not an amount of money (R-001)")
has(m.asked[0], "The unit follows the claim")
eq(len(ctx["meta_titles"]["answer"]["titles"]), 3); eq(ctx["meta_titles"]["problems"], [])
m.done()

# chapters come from the scenes, at the script's pace; sources are checked once each
steps._check_link = lambda url, timeout: "ok"
steps.build(job, ctx, log)
t = ctx["meta_titles"]
eq(t["chapters"][0], {"time": "0:00", "name": script["sections"][0].get("chapter") or script["sections"][0]["name"]})
assert len(t["chapters"]) == len(script["sections"]) and all(c["time"].count(":") == 1 for c in t["chapters"])
has(t["description"], "CHAPTERS (provisional; final times come from the finished video)", "The full essay:", "SOURCES", "[SPONSOR: placeholder")
hasnt(t["description"], "—")
report.report(job, ctx, log)
data = json.loads((ep / "youtube.json").read_text())
eq(len(data["titles"]), 3); assert (ep / "youtube_description.txt").read_text().startswith("Knight Capital lost money within minutes")
has((ep / "youtube_report.md").read_text(), "Title options", "Chapters (provisional)", "Tags")
print("metadata: all tests pass")
