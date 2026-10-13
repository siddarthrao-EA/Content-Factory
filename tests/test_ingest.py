"""Ingest: the Python parts of the fix round, on the pilot article. The model is a scripted stand-in,
so the prompts themselves (I-01, I-04, I-05) are proven only by the first real run."""
from helpers import Job, Model, context, eq, has, hasnt, log, world

ep = world()
from factory.stages import ingest
from factory.stages.ingest import checks, model_steps, report
from factory.stages.ingest.common import cut_quote, section_of_block, sections
import json

job, ctx = Job(), context(ep)
secs = sections(ep)
eq(len(secs), 14)
names = ingest.pieces(ctx)
assert names.index("links") == names.index("consistency") + 1 and names.index("links") < min(i for i, p in enumerate(names) if p.startswith("image-"))
assert ingest.kind_for("links").startswith("model")

# ---- I-04: the model gives first and last words; Python cuts the article's own characters
t = secs[0]["text"]
eq(cut_quote(t, "\"roughly 95 percent of", "measurable business value\""), "“roughly 95 percent of enterprise generative AI pilots failed to produce measurable business value”.")
eq(cut_quote(t, "interviewed 52", "52 executives"), "interviewed 52 executives")
eq(cut_quote(t, "words that are", "not in the article"), None)

# ---- claims: local ids for facts and analysis (I-02), no known-facts list (I-05)
def claims_answer(n):
    if n == 1:
        return {"claims": [
            {"id": "c1", "type": "fact", "fact_kind": "number", "statement": "MIT Project NANDA interviewed 52 executives.", "quote_start": "interviewed 52", "quote_end": "52 executives", "uses": []},
            {"id": "c2", "type": "fact", "fact_kind": "number", "statement": "Roughly 95 percent of pilots failed.", "quote_start": "“roughly 95 percent of", "quote_end": "measurable business value”", "uses": []},
            {"id": "c3", "type": "analysis", "fact_kind": "none", "statement": "The 95 percent finding is not a fringe result.", "quote_start": "That is not", "quote_end": "a fringe result.", "uses": ["c2"]},
            {"id": "c4", "type": "analysis", "fact_kind": "none", "statement": "The failure is structural.", "quote_start": "it means the failure", "quote_end": "it’s structural.", "uses": ["c3", "c9"]},
            {"id": "c5", "type": "fact", "fact_kind": "attribution", "statement": "Gartner found that only 28 percent succeed because definitions differ.", "quote_start": "Gartner, surveying infrastructure", "quote_end": "return-on-investment expectations.", "uses": []},
            {"id": "c6", "type": "fact", "fact_kind": "other", "statement": "Nobody defined the word.", "quote_start": "this is not in", "quote_end": "the article at all", "uses": []}]}
    if n == 2:
        return {"claims": [
            {"id": "c1", "type": "fact", "fact_kind": "other", "statement": "Every vendor pitch deck uses the word.", "quote_start": "Every enterprise AI vendor’s", "quote_end": "pitch deck uses it.", "uses": []},
            {"id": "c2", "type": "analysis", "fact_kind": "none", "statement": "Roughly 95 percent of that spend buys automation.", "quote_start": "That’s not a failure", "quote_end": "built that way.", "uses": ["c1"]}]}
    return {"claims": []}

model = Model([claims_answer(n) for n in range(1, 15)])
for n in range(1, 15):
    model_steps.claims(job, ctx, log, n)
    assert "Facts already found" not in model.asked[-1] and "quote_start" in model.asked[-1]
# ---- Rev 8 speed work: a long section is asked for in two parts, and an answer that runs to the limit is split, never asked again as it was
from factory import ollama as _ol
p1 = " ".join(f"word{i}" for i in range(320)); p2 = " ".join(f"term{i}" for i in range(320))
eq(model_steps.split_text(p1 + "\n\n" + p2), [p1, p2]); eq(model_steps.split_text(p1), [p1])
long_sec = {"n": 3, "title": "A long section", "text": p1 + "\n\n" + p2}
_sections = model_steps.sections
model_steps.sections = lambda ep_: [long_sec]
def part_answer(first, last):
    return {"claims": [{"id": "c1", "type": "fact", "fact_kind": "other", "statement": "A fact.", "quote_start": first, "quote_end": last, "uses": []},
                       {"id": "c2", "type": "analysis", "fact_kind": "none", "statement": "A reading.", "quote_start": first, "quote_end": last, "uses": ["c1"]}]}
ctx_s = context(ep, "test-run-split")
mS = Model([part_answer("word10 word11 word12", "word14 word15 word16"), part_answer("term10 term11 term12", "term14 term15 term16")])
model_steps.claims(job, ctx_s, log, 3)                                     # 640 words: two parts from the start
eq(len(mS.asked), 2); has(mS.asked[0], "Within it, work only on the part that starts with the words \"word0 word1"); has(mS.asked[1], "term0 term1")
eq(sorted(a["uses_local"] for a in ctx_s["analysis"]), [["1.c1"], ["2.c1"]]); eq(len(ctx_s["facts"]), 2)
assert "claims-03.1" in ctx_s.data["model_calls"] and "claims-03.2" in ctx_s.data["model_calls"]
mS.done()
# an answer cut off at the limit: the passage is split and the halves asked for; the cut request is not repeated
long_sec["text"] = " ".join(f"word{i}" for i in range(300)) + "\n\n" + " ".join(f"term{i}" for i in range(300)) + "\n\n" + " ".join(f"pearl{i}" for i in range(100))
def cut(text):
    raise _ol.ModelError("the answer was cut off at 4096 tokens", {"seconds": 1.0, "prompt_tokens": 100, "answer_tokens": 4096, "done_reason": "length"})
ctx_t = context(ep, "test-run-cut")
model_steps.SPLIT_WORDS = 10000                                            # not split at the start: only the cut-off splits it
mT = Model([cut, part_answer("word10 word11 word12", "word14 word15 word16"), part_answer("term10 term11 term12", "pearl4 pearl5 pearl6")])
model_steps.claims(job, ctx_t, log, 3)
eq(len(mT.asked), 3); has(mT.asked[1], "starts with the words"); assert "starts with the words" not in mT.asked[0]
eq(len(ctx_t["facts"]), 2); assert not ctx_t.data.get("ingest_flags"), ctx_t.data.get("ingest_flags")
mT.done()
model_steps.SPLIT_WORDS = 550; model_steps.sections = _sections

# a claims piece that runs again replaces its own section's claims instead of doubling them
model.answers = [claims_answer(2)]
model_steps.claims(job, ctx, log, 2)
facts, analysis = model_steps.number_claims(ctx)
eq([f["id"] for f in facts], ["F001", "F002", "F003", "F004", "F005"])
eq([(a["id"], a["uses"]) for a in analysis], [("A001", ["F002"]), ("A002", ["A001"]), ("A003", ["F005"])])
eq(facts[0]["quote"], "interviewed 52 executives")

# ---- ep02: a claim filed under the wrong section is still found in the whole article, with its real passage
job2, ctx2 = Job(), context(ep)
model.answers = [{"claims": [{"id": "c1", "type": "fact", "fact_kind": "number", "statement": "MIT Project NANDA interviewed 52 executives.",
                              "quote_start": "interviewed 52", "quote_end": "52 executives", "uses": []}]}]
model_steps.claims(job2, ctx2, log, 3)                       # section 3 does not contain these words; section 1 does
eq(ctx2["facts"][0]["quote"], "interviewed 52 executives")

# ---- links (I-05): only real ids are merged; wrong ones are dropped without a retry
model.answers = [{"links": [{"id": "A003", "uses": ["F002", "F002", "F999", "A003", "the first fact"]}, {"id": "A777", "uses": ["F001"]}]}]
model_steps.links(job, ctx, log)
has(model.asked[-1], "A003: Roughly 95 percent of that spend buys automation. [F005]", "F002: Roughly 95 percent")
assert "ARTICLE (the only source" not in model.asked[-1]          # no article in this request
eq(analysis[2]["uses"], ["F005", "F002"])
eq(model_steps.number_claims(ctx)[1][2]["uses"], ["F005", "F002"])   # numbering again keeps the added links

# ---- checks
ctx["consistency"] = {"relations": [{"quote": "roughly 95 percent of enterprise generative AI pilots failed to produce measurable business value", "expression": "95 / 100", "stated": 0.95}],
                      "doubts": [{"quote": "roughly 95 percent of enterprise generative AI pilots failed to produce measurable business value", "doubt": "Check the 95 percent."},
                                 {"quote": "Three syllables carrying a great deal of unexamined weight.", "doubt": "Is it three syllables?"}]}
pilot = json.loads((ep / "ingest.json").read_text())
ctx["image_readings"] = {im["file"]: im["reading"] for im in pilot["images"] if im["reading"]}
checks.run(job, ctx, log)
flags = "\n".join(ctx["ingest_check_flags"])
f = {x["id"]: x for x in ctx["facts"]}
a = {x["id"]: x for x in ctx["analysis"]}
eq(f["F002"]["status"], "sourced")
eq(f["F001"]["status"], "unsourced")                       # section 1 cites four sources: Python does not guess (I-03)
eq(ctx["ingest_needs_marker"][0]["facts"], ["F001"])
eq(f["F004"]["quote_found"], False); has(flags, "F004: quote not found")
eq(f["F003"]["split"], False)                              # an attribution is not checked for cause and effect (I-06)
eq(a["A003"]["untraced_numbers"], [])                      # 95 traces through the link added across sections
eq(a["A002"]["untraced_numbers"], [])
hasnt(flags, "A002: links to", "—")                         # analysis may rest on analysis (I-02)
has(flags, "Doubt, to verify: Is it three syllables?"); hasnt(flags, "Check the 95 percent")     # I-07
eq(ctx["consistency"]["doubts"][0]["settled"], "Python checked: matches")
has(flags, "Figure 6: the figure shows number(s) that no fact in the text states")            # I-09
six = next(i for i in ctx["ingest_images"] if i["figure"] == 6)
assert "80.3" in six["numbers_not_in_facts"] and "72" in six["numbers_not_in_facts"] and "100" not in six["numbers_not_in_facts"]
eq([(i["figure"], i["section"]) for i in ctx["ingest_images"] if i["figure"]], [(1, 1), (2, 2), (3, 4), (4, 5), (5, 7), (6, 10)])

# ---- I-03 on the pilot's own facts: a section with exactly one source
eq(checks.section_citations(ep)[4], [5]); eq(checks.section_citations(ep)[1], [1, 2, 3, 4])
ctx2 = context(ep, "test-run-2")
ctx2["facts"] = [dict(x, section=4, quote="Mill is, on the whole, an opponent of intervention") for x in pilot["facts"][:1]]
ctx2["analysis"] = []
import re
mill = next(s for s in secs if s["n"] == 4)["text"]
sentence = [s for s in re.split(r"(?<=[.!?])\s+", mill) if "⟦" not in s][0]
ctx2["facts"][0]["quote"] = sentence
checks.run(job, ctx2, log)
st = ctx2["facts"][0]["status"]
assert st in ("sourced", "sourced (paragraph)", "sourced (section)"), st

# ---- I-08
eq(checks._nums("Article 14 and Article 99(4) allow fines of 15 million or 3 percent under Chapter 2, Annex 3"), {"15", "3"})

# ---- report
ctx["skeleton"] = {"thesis": pilot["thesis"], "sections": pilot["sections"], "cases": pilot["cases"]}
report.report(job, ctx, log)
md = (ep / "ingest_report.md").read_text()
has(md, "Paragraphs that need a citation marker", "Model doubts already settled", "numbers in the figure that no fact states")
hasnt("\n".join(l for l in md.splitlines() if l.startswith(("#", "- F", "- A", "- Doubt", "- Figure", "| F", "| A"))), "—")   # the engine's own words
out = json.loads((ep / "ingest.json").read_text())
assert "local" not in out["facts"][0] and "uses_local" not in out["analysis"][0] and out["images"][3]["section"] == 2
model.done()

# ---- Rev 8: the inventory (Python alone): headings with levels, figures under their headings, numbers by kind, framework signals, the hero
from factory.stages.ingest import inventory
eq(names[-3:], ["report", "inventory", "save"]) if False else eq(ingest.pieces(ctx)[-3:], ["report", "inventory", "save"])
intake = json.loads((ep / "intake.json").read_text())
inv = inventory.build(ep, out, intake)
eq(inv["totals"]["headings"], 14); eq(inv["totals"]["figures"], 6)
assert all(s["level"] in (3, 4) for s in inv["scenes"]) and inv["scenes"][1]["title"] == "The word doing the heavy lifting"
eq([s["figures"] for s in inv["scenes"]][:5], [[1], [2], [], [3], [4]])                         # each figure sits under the heading it follows
assert inv["scenes"][5]["numbers"]["money"] >= 4 and inv["scenes"][0]["numbers"]["percent"] >= 3   # "The price of getting it wrong" is where the money is
eq(len(inv["hero_candidates"]), 3); assert inv["hero_candidates"][0]["score"] >= inv["hero_candidates"][1]["score"]
# a framework shows as bold lead-ins ("Ability, architecturally, is a measurement layer.") and as a First, Second, Third run
_md = (ep / "source" / "article.md").read_text()
_at = _md.index("\n### ")
(ep / "source" / "article.md").write_text(_md[:_at] + "\n\n### A framework\n\n**Ability, architecturally, is a measurement layer.** It makes competence checkable.\n\n**Integrity, architecturally, is an audit layer.** It keeps the record.\n\nFirst, measure. Second, record. Third, stop.\n" + _md[_at:])
fw = inventory.build(ep, out, intake)["scenes"]
assert any(s["lead_ins"] == ["Ability, architecturally, is a measurement layer", "Integrity, architecturally, is an audit layer"] for s in fw)
inventory.run(job, ctx, log)
saved = json.loads((ep / "inventory.json").read_text())
eq(saved["totals"]["headings"], ctx["inventory"]["headings"])

# ---- modeltest: a smaller model on saved sections, compared with the main model's own answer; it never runs during a run
from factory import modeltest, config as _cfg
mm = Model([claims_answer(1)])
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = modeltest.main(["small:test", "ep01", "1"])
eq(rc, 0); has(buf.getvalue(), "small:test: section 1", "quotes found", "Written:")
rep = next(_cfg.FACTORY_HOME.glob("modeltest-small-test-ep01.md")).read_text()
has(rep, "# small:test against", "## Section 1", "### small:test")
eq(_cfg.MODEL, "gemma4:26b")                                                  # the main model's name is put back
mm.done()
print("ingest: all tests pass")
