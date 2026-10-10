"""Script: the fix round on the pilot's material. The model is a scripted stand-in that makes the pilot's
own mistakes, so the prompts themselves (S-08 to S-15) are proven only by the first real run."""
import json
from helpers import Job, Model, context, eq, has, hasnt, log, world

ep = world()
from factory.stages.script import common, report, steps
from factory.stages import script as stage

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
             "facts": list(s["facts"]), "analysis": list(s["analysis"])} for s in old["sections"]]
    secs[8]["facts"] = ["F036", "A047", "A048", "A047"]                       # X-01: the pilot's section 9 mistake
    return {"hooks": hooks, "chosen_hook": "hook_2", "why": "w", "thesis": old["thesis"], "title": "95%. 80%. 28%. Why 'autonomous' AI keeps failing",
            "promise": "Why do systems sold as autonomous keep failing to deliver?", "order_reason": "", "sections": secs, "sponsor_after": 4}

model = Model([plan_answer])
steps.plan(job, ctx, log)
p = ctx["script_plan"]
has(model.asked[0], "is not a section", "not caused by", "spoken words")
eq(len(model.asked), 1)                                                        # one attempt: nothing was sent back
eq([s["name"] for s in p["sections"]][4], "The Regulatory Convergence")        # S-02: the sponsor "section" is gone
eq(len(p["sections"]), 9); eq(p["sponsor_after"], 4)
eq(p["sections"][7]["facts"], ["F036"]); assert {"A047", "A048"} <= set(p["sections"][7]["analysis"])   # X-01
eq(p["hooks"][1]["event_date"], "August 1, 2012")                               # X-02
assert "F999" not in p["hooks"][1]["facts"] and "A076" not in p["hooks"][1]["facts"]
has("\n".join(ctx["script_plan_flags"]), "section for the sponsor slot", "F999")
eq(stage.pieces(ctx)[:3], ["plan", "section-01", "section-02"]); eq(len(stage.pieces(ctx)), 14)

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
    steps.section(job, ctx, log, n)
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
has(model.asked[0], "Begin with this event, told as action in a full sentence: In August 1, 2012,", "about 9 sentences", "Do not read out the title")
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
from factory.stages.script import steps as _steps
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
eq(common.hint_numbers_ok(_sent, _facts), True)
_sent["visual"]["what"] = "A bar of 73 percent"
eq(common.hint_numbers_ok(_sent, _facts), False)                                  # a real stray number is still caught
model.done()
print("script: all tests pass")
